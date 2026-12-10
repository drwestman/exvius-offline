"""BDD for the first iOS milestone; synthetic data, private saves, no listeners."""
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE), str(SOURCE / 'server')]

from engine_profile import IOS_REVIVAL, LEGACY
from ios_server.config import Configuration
from ios_server.queries import doctor, rotation, status
from replay_calendar import historical_start, rotation_week
from revival_campaign import initialize_campaign

UTC = timezone.utc
NOW = datetime(2026, 11, 9, 3, 0, tzinfo=UTC)  # Sunday 10 PM Eastern.


class IosServerBehavior(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name)
        self.config = Configuration(self.root / 'private', self.root / 'content')

    def prepared_data(self, managed=False):
        base = self.config.data / 'static' if managed else self.config.data
        for relative in ('mst_decoded', 'text_decoded', 'cpk_extract', 'client/shared_prefs'):
            (base / relative).mkdir(parents=True)
        (base / 'client/shared_prefs/gamedata.xml').write_text('<map/>')
        native = self.config.data / 'native' if managed else base / 'client/files'
        for relative in ('mst', 'common_lang'):
            (native / relative).mkdir(parents=True)
        return base, native

    def test_given_unconfigured_install_when_queries_run_then_no_writes_or_engine_imports(self):
        before = set(self.root.rglob('*'))
        with patch('pathlib.Path.mkdir', side_effect=AssertionError('query wrote')), \
                patch('subprocess.run', side_effect=AssertionError('query spawned a process')):
            report = doctor(self.config)
            saved = status(self.config)
            preview = rotation(self.config, now=NOW, weeks=2)
        self.assertFalse(report['ok'])
        self.assertFalse(saved['has_save'])
        self.assertFalse(preview['anchored'])
        self.assertEqual(preview['windows'][0]['from'], '2016-12-16')
        self.assertEqual(before, set(self.root.rglob('*')))

    def test_given_each_data_layout_when_inspected_then_shared_inputs_and_private_outputs(self):
        for managed in (False, True):
            with self.subTest(managed=managed):
                if managed:
                    self.config = Configuration(self.root / 'other-private', self.root / 'managed')
                static, native = self.prepared_data(managed)
                env = self.config.engine_environment()
                self.assertEqual(env['MST_DIR'], str(static / 'mst_decoded'))
                self.assertEqual(env['CDN_ROOT'], str(native))
                self.assertEqual(env['FFBE_IOS_ROOT'], str(self.config.root))
                self.assertEqual(env['FFBE_DATA'], str(self.config.root))
                self.assertEqual(env['FFBE_IOS_CONTENT_ROOT'], str(self.config.data))
                self.assertEqual(env['STATE_FILE'], str(self.config.state_file))
                self.assertFalse(self.config.root.exists())
                self.assertEqual(doctor(self.config)['missing_data'], [])

    def test_given_shared_root_or_unsafe_slot_when_configured_then_rejected(self):
        for root, data, slot in ((self.root, self.root, 'campaign'),
                                 (self.root / 'assets/private', self.root / 'assets', 'campaign'),
                                 (self.root / 'private', self.root / 'private/assets', 'campaign'),
                                 (self.root / 'private', self.root / 'assets', '../android')):
            with self.subTest(root=root, data=data, slot=slot), self.assertRaises(ValueError):
                Configuration(root, data, slot)

    def test_given_content_symlink_to_private_state_when_inspected_then_rejected(self):
        static, native = self.prepared_data()
        (static / 'mst_decoded').rmdir()
        self.config.root.mkdir()
        (static / 'mst_decoded').symlink_to(self.config.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.config.engine_environment()

    def test_given_weekly_rollover_when_clock_crosses_boundary_then_calendar_advances(self):
        before = datetime(2026, 11, 9, 2, 59, 59, tzinfo=UTC)
        first, second = rotation_week(before), rotation_week(NOW)
        self.assertEqual(second.number, first.number + 1)
        self.assertEqual(second.starts.hour, 22)
        self.assertEqual(second.starts.weekday(), 6)

    def test_given_dst_transition_when_calendar_advances_then_rollover_stays_at_ten_pm(self):
        for start, hours in ((datetime(2026, 3, 2, 4, tzinfo=UTC), 167),
                             (datetime(2026, 10, 26, 3, tzinfo=UTC), 169)):
            with self.subTest(start=start):
                week = rotation_week(start)
                self.assertEqual(week.starts.hour, 22)
                self.assertEqual(week.ends.hour, 22)
                elapsed = week.ends.astimezone(UTC) - week.starts.astimezone(UTC)
                self.assertEqual(elapsed.total_seconds() / 3600, hours)

    def test_given_nv_era_when_history_crosses_it_then_pace_changes_from_three_to_two(self):
        settings = IOS_REVIVAL.replay
        day, index = settings.start, 0
        from datetime import timedelta
        while day < settings.nv_era:
            self.assertEqual(historical_start(index, settings), day)
            day += timedelta(weeks=3)
            index += 1
        self.assertEqual(historical_start(index, settings), day)
        self.assertEqual(historical_start(index + 1, settings), day + timedelta(weeks=2))

    def test_given_saved_anchor_when_server_was_stopped_then_preview_uses_elapsed_calendar(self):
        state = self.player_state()
        initialize_campaign(state, self.config.state_file, now=NOW, profile=IOS_REVIVAL)
        before = self.config.state_file.read_bytes()
        from datetime import timedelta
        preview = rotation(self.config, now=NOW + timedelta(weeks=4))
        self.assertTrue(preview['anchored'])
        self.assertEqual(preview['windows'][0]['index'], 4)
        self.assertEqual(preview['windows'][0]['from'], '2017-03-10')
        self.assertEqual(before, self.config.state_file.read_bytes())

    def player_state(self):
        import player_state
        masters = self.root / 'fixture-masters'
        masters.mkdir(exist_ok=True)
        self.write_masters(masters)
        # Initialization commands also read masters; keep the real synthetic
        # catalogue bound until this scenario finishes.
        self.enterContext(patch.object(player_state, 'MST_DIR', str(masters)))
        self.enterContext(patch.object(player_state, '_TABLES', {}))
        player = player_state.PlayerState.load('', slot='campaign')
        return SimpleNamespace(player=player, state_dirty=False)

    def write_masters(self, masters):
        source = '\n'.join(p.read_text() for p in (SOURCE / 'server').glob('*.py'))
        for name in set(re.findall(r'F_[A-Z0-9_]+\.ndjson', source)):
            (masters / name).write_text('')
        (masters / 'F_UNIT_MST.ndjson').write_text('\n'.join(json.dumps(
            {'3HriTp6B': mid, 'aU3o2D4t': 100,
             'em5hx4FX': '10,100,0,0'}) for mid in ('100000102', '100000202')))
        (masters / 'F_EQUIP_ITEM_MST.ndjson').write_text('\n'.join(json.dumps({'J1YX9kmM': mid})
            for mid in ('302000100', '404000200', '406000100', '409000100', '403046900')))
        (masters / 'F_IMPORTANT_ITEM_MST.ndjson').write_text('\n'.join(json.dumps({'2dfixko3': mid})
            for mid in ('50', '70', '100')))
        (masters / 'F_DEFINE_MST.ndjson').write_text(json.dumps(
            {'AK8Nn7ta': 'CRAFT_RELEASE_SWITCH_ID', 'YjIUDJ97': 'fixture-locked-crafting'}))

    def test_given_initialization_retries_when_campaign_saved_then_anchor_is_written_once(self):
        state = self.player_state()
        self.assertTrue(initialize_campaign(state, self.config.state_file, now=NOW, profile=IOS_REVIVAL))
        first = self.config.state_file.read_bytes()
        saved_player = state.player
        from datetime import timedelta
        self.assertFalse(initialize_campaign(state, self.config.state_file,
                                            now=NOW + timedelta(weeks=5), profile=IOS_REVIVAL))
        self.assertIs(state.player, saved_player)
        self.assertEqual(first, self.config.state_file.read_bytes())
        self.assertEqual(status(self.config)['profile'], 'ios-revival')
        self.assertTrue(status(self.config)['campaign_initialized'])

    def test_given_save_failure_when_initializing_then_original_state_and_save_survive(self):
        state = self.player_state()
        self.config.state_file.parent.mkdir(parents=True)
        self.config.state_file.write_text('previous save bytes')
        original, before = state.player, copy.deepcopy(state.player.data)
        with patch.object(type(original), 'save', return_value=False), self.assertRaises(OSError):
            initialize_campaign(state, self.config.state_file, now=NOW, profile=IOS_REVIVAL)
        self.assertIs(state.player, original)
        self.assertEqual(before, original.data)
        self.assertEqual(self.config.state_file.read_text(), 'previous save bytes')

    def test_given_legacy_profile_when_initializing_then_no_changes(self):
        state = self.player_state()
        before = copy.deepcopy(state.player.data)
        self.assertFalse(initialize_campaign(state, self.config.state_file, now=NOW, profile=LEGACY))
        self.assertEqual(before, state.player.data)
        self.assertFalse(self.config.root.exists())

    def test_given_bad_save_when_queries_run_then_report_error_and_preserve_bytes(self):
        self.config.state_file.parent.mkdir(parents=True)
        for raw in ('{broken', '[]', '{"ios_revival":{"version":1,"replay":{"anchor_week":"bad"}}}'):
            self.config.state_file.write_text(raw)
            with self.subTest(raw=raw):
                self.assertIn('error', status(self.config))
                self.assertFalse(doctor(self.config)['ok'])
                with self.assertRaises(ValueError):
                    rotation(self.config, now=NOW)
                self.assertEqual(self.config.state_file.read_text(), raw)
        self.assertEqual(list(self.config.state_file.parent.iterdir()), [self.config.state_file])

    def test_given_frozen_player_when_initializing_then_no_save_is_created(self):
        state = self.player_state()
        state.player.mode = 'frozen'
        with self.assertRaises(ValueError):
            initialize_campaign(state, self.config.state_file, now=NOW, profile=IOS_REVIVAL)
        self.assertFalse(self.config.root.exists())

    def test_given_unconfigured_cli_when_queries_run_then_no_disk_or_network_effects(self):
        script = '''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
def guard(event, args):
    if event.startswith(('socket.', 'subprocess.')) or event in ('os.mkdir', 'os.rename', 'os.remove'):
        raise AssertionError(event)
    if event == 'open' and len(args) > 2 and isinstance(args[2], int) and args[2] & 0x603:
        raise AssertionError('write: ' + str(args))
sys.addaudithook(guard)
from ios_server.cli import main
for command in ('doctor', 'status', 'rotation'):
    result = main([command, '--root', sys.argv[3], '--data', sys.argv[4]])
    assert result in (0, 1)
assert 'capture_server' not in sys.modules
assert 'player_state' not in sys.modules
assert 'data_paths' not in sys.modules
'''
        result = self.child(script, str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.config.root.exists())

    def child(self, script, *args, env=None):
        clean = {k: v for k, v in os.environ.items() if not k.startswith(
            ('FFBE_', 'EXVIUS_', 'STATE_', 'CDN_', 'OUT_', 'GACHA_', 'EVENT_', 'FRIENDS_'))}
        clean.update(env or {})
        return subprocess.run([sys.executable, '-B', '-c', script, str(SOURCE), str(SOURCE / 'server'),
                               *args], env=clean, capture_output=True, text=True, timeout=30)

    def test_given_profile_bound_when_switching_profiles_then_fail_before_engine_rebinding(self):
        result = self.child('''
import sys, os
sys.path[:0] = sys.argv[1:3]
from engine_profile import select_profile, current_profile
select_profile('ios-revival')
os.environ['EXVIUS_ENGINE_PROFILE'] = 'legacy'
assert current_profile().name == 'ios-revival'
try:
    select_profile('legacy')
except RuntimeError:
    pass
else:
    raise AssertionError('profile switched')
''')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_given_legacy_paths_when_imported_then_original_overrides_still_apply(self):
        result = self.child('''
import sys
sys.path[:0] = sys.argv[1:3]
import data_paths as p
from engine_profile import current_profile
assert current_profile().name == 'legacy'
assert p.STATE_FILE == '/legacy/custom.json'
assert p.REQUESTS_DIR == '/legacy/requests'
''', env={'STATE_FILE': '/legacy/custom.json', 'OUT_REQUESTS': '/legacy/requests'})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_given_ios_paths_when_legacy_write_overrides_escape_then_import_is_rejected(self):
        result = self.child('''
import sys
sys.path[:0] = sys.argv[1:3]
try:
    import data_paths
except ValueError:
    pass
else:
    raise AssertionError('unsafe write path accepted')
''', env={'EXVIUS_ENGINE_PROFILE': 'ios-revival', 'FFBE_IOS_ROOT': str(self.config.root),
          'STATE_FILE': str(self.config.data / 'state/android.json')})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_given_ios_engine_when_encrypted_initialize_retries_then_persisted_anchor_is_stable(self):
        static, _ = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        legacy = self.config.data / 'state/campaign.json'
        legacy.parent.mkdir()
        legacy.write_bytes(b'precious Android campaign')
        result = self.child('''
import sys, json
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
def guard(event, args):
    if event.startswith('socket.'):
        raise AssertionError('Network side effect: ' + event)
sys.addaudithook(guard)
from ios_server.config import Configuration
from ios_server.engine import Engine
from local_game import LocalGame
from engine_profile import current_profile
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config)
try:
    server = engine.initialize()
    assert engine.initialize() is server
    assert current_profile().name == 'ios-revival'
    import data_paths
    assert data_paths.DATA_ROOT == str(config.root)  # auxiliary policies must also be private
    assert data_paths.GAME_FILES == str(config.data / 'client/files')
    assert 'ios_revival' not in server.State.player.data
    import ffbe_config, ffbe_pipeline
    assert not ffbe_config.ANNIVERSARY_TICKET
    assert ffbe_pipeline.validate_pipeline() == []
    import ffbe_crypto as crypto
    endpoint = json.loads((Path(sys.argv[2]) / 'endpoints.json').read_text())['by_class']['InitializeRequest']
    request_id, key = endpoint['request_id'], endpoint['encode_key']
    envelope = {'TEAYk6R1': {'z5hB3P01': request_id, 'ytHoz4E2': '1', '9K0Pzcpd': '1167'},
                't7n6cVWf': {'qrVcDe48': crypto.cbc_encrypt(crypto.key16(key), b'{}', double_pad=True)}}
    for _ in range(2):
        response = LocalGame.request(engine, 'POST', endpoint['url'], json.dumps(envelope))
        assert response.status == 200, response.body
        encrypted = json.loads(response.body)['t7n6cVWf']['qrVcDe48']
        raw = crypto.cbc_decrypt(crypto.key16(key), encrypted)
        if raw and 1 <= raw[-1] <= 16 and raw[-raw[-1]:] == bytes([raw[-1]]) * raw[-1]:
            raw = raw[:-raw[-1]]
        assert isinstance(json.loads(raw), dict)
        saved = json.loads(config.state_file.read_text())
        assert saved['ios_revival'] == server.State.player.data['ios_revival']
        if _ == 0:
            anchor = saved['ios_revival']
        else:
            assert saved['ios_revival'] == anchor
    assert server.State.player.data['meta']['engine_profile'] == 'ios-revival'
    assert not list(config.data.rglob('*.tmp'))
    from unittest.mock import patch
    with patch.object(server, 'load_state', side_effect=AssertionError('unsafe flag loaded a campaign')):
        for flags in (['--state-file', str(config.data / 'android.json')],
                      ['--state', '../escape'], ['--state-save', '../../escape']):
            try:
                server.main(flags, in_process=True)
            except ValueError:
                pass
            else:
                raise AssertionError('unsafe state CLI override accepted')
finally:
    engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        self.assertEqual(legacy.read_bytes(), b'precious Android campaign')
        self.assertTrue(status(self.config)['campaign_initialized'])
        anchor = json.loads(self.config.state_file.read_text())['ios_revival']
        restart = self.child('''
import sys
sys.path[:0] = sys.argv[1:3]
from ios_server.cli import main
raise SystemExit(main(['init-campaign', '--root', sys.argv[3], '--data', sys.argv[4]]))
''', str(self.config.root), str(self.config.data))
        self.assertEqual(restart.returncode, 0, restart.stdout + restart.stderr)
        self.assertFalse(json.loads(restart.stdout)['initialized_now'])
        self.assertEqual(json.loads(self.config.state_file.read_text())['ios_revival'], anchor)

    def test_given_ios_view_when_battle_cache_misses_then_only_explicit_preparation_writes(self):
        script = '''
import sys, os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path[:0] = sys.argv[1:3]
import battle_content as battle
fixture = {'1IfDqR4n': [{'qo3PECw6': 'fixture'}]}
source = SimpleNamespace(area_of=lambda mid: 'fixture-area')
cache = Path(sys.argv[3]) / 'cache/battles'
with patch.object(battle, 'derive_mission', return_value=fixture):
    if os.environ.get('EXVIUS_ENGINE_PROFILE') == 'ios-revival':
        assert Path(battle.CACHE_ROOT) == cache
        with patch.object(battle.os, 'makedirs', side_effect=AssertionError('view wrote cache')):
            assert battle.assemble('fixture', authored={}, source=source, log=lambda msg: None) == fixture
        assert not cache.exists()
        assert battle.assemble('fixture', authored={}, source=source, write_cache=True,
                               log=lambda msg: None) == fixture
    else:
        assert battle.assemble('fixture', authored={}, source=source, cache_root=str(cache),
                               log=lambda msg: None) == fixture
assert (cache / 'fixture-area.json').is_file()
'''
        for profile in ('ios-revival', 'legacy'):
            with self.subTest(profile=profile):
                root = self.root / profile
                result = self.child(script, str(root), env={
                    'EXVIUS_ENGINE_PROFILE': profile, 'FFBE_IOS_ROOT': str(root)})
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_given_occupied_instance_lock_when_initializing_then_no_engine_import_or_save(self):
        import fcntl
        self.prepared_data()
        self.config.root.mkdir()
        with (self.config.root / 'instance.lock').open('a+b') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = self.child('''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
def forbidden(name):
    raise AssertionError('Imported engine while instance is occupied: ' + name)
try:
    Engine(config, import_module=forbidden).initialize()
except RuntimeError as error:
    assert 'Another iOS instance' in str(error), error
else:
    raise AssertionError('Instance lock ignored')
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.config.state_file.exists())

    def test_given_failed_engine_initialization_when_retried_then_instance_lock_was_released(self):
        self.prepared_data()
        result = self.child('''
import sys, fcntl
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
class Broken:
    @staticmethod
    def main(*args, **kwargs):
        return 3
try:
    Engine(config, import_module=lambda name: Broken).initialize()
except RuntimeError as error:
    assert 'failed (3)' in str(error), error
else:
    raise AssertionError('Engine failure ignored')
with (config.root / 'instance.lock').open('a+b') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
assert not config.state_file.exists()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_given_encoded_paths_and_symlink_fallbacks_when_fetched_then_private_files_are_not_served(self):
        static, native = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        self.config.root.mkdir()
        secret = self.config.root / 'private-key.pem'
        secret.write_bytes(b'private key must never reach a phone')
        (native / 'mst/Ver1_fixture.dat').symlink_to(secret)
        (native / 'mst/Ver2_publicfixture.dat').write_bytes(b'public token fixture')
        (native / 'public.dat').write_bytes(b'public fixture')
        art = static / 'cpk_extract/en/banner'
        art.mkdir(parents=True)
        (art / 'public.png').write_bytes(b'public art fixture')
        result = self.child('''
import sys
from pathlib import Path
from unittest.mock import patch
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from local_game import LocalGame
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config)
try:
    server = engine.initialize()
    secret = config.root / 'private-key.pem'
    for path in ('/%2e%2e/private/private-key.pem', '/mst/Ver1_fixture.dat', '/mst/Ver999_fixture.dat',
                 '/%2F' + str(secret)):
        for method in ('GET', 'HEAD'):
            response = LocalGame.request(engine, method, path)
            assert response.status in (400, 404), (path, response.status, response.body)
            assert secret.read_bytes() not in response.body
    response = LocalGame.request(engine, 'GET', '/public.dat')
    assert (response.status, response.body) == (200, b'public fixture')
    response = LocalGame.request(engine, 'GET', '/mst/Ver999_publicfixture.dat')
    assert (response.status, response.body) == (200, b'public token fixture')
    with patch.object(server, 'banner_art_index', return_value={'secret.png': str(secret)}), \
         patch.object(server, 'area_art_index', return_value={}):
        response = LocalGame.request(engine, 'GET', '/banner/en/secret.png')
        assert response.status == 404, response.body
    with patch.object(server, 'banner_art_index', return_value={
            'public.png': str(config.data / 'cpk_extract/en/banner/public.png')}):
        response = LocalGame.request(engine, 'GET', '/banner/en/public.png')
        assert (response.status, response.body) == (200, b'public art fixture')
finally:
    engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_given_bundle_banner_and_tile_when_fetched_then_serve_exact_locale_without_basename_shadowing(self):
        static, native = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        (native / 'common_lang/sd/static_banner/bundle').mkdir(parents=True)
        (native / 'en/sd/static_banner/bundle').mkdir(parents=True)
        (native / 'common_lang/sd/static_banner/bundle/shared.png').write_bytes(b'tile-200x200')
        (native / 'en/sd/static_banner/bundle/shared.png').write_bytes(b'banner-600x120')
        result = self.child('''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from local_game import LocalGame
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config)
try:
    engine.initialize()
    tile = LocalGame.request(engine, 'GET', '/banner/common_lang/sd/static_banner/bundle/shared.png')
    banner = LocalGame.request(engine, 'GET', '/banner/en/sd/static_banner/bundle/shared.png')
    assert (tile.status, tile.body) == (200, b'tile-200x200'), (tile.status, tile.body)
    assert (banner.status, banner.body) == (200, b'banner-600x120'), (banner.status, banner.body)
finally:
    engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_given_literal_and_stripped_banner_paths_when_fetched_then_prefer_literal_banner_path(self):
        static, native = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        (native / 'banner/en/sd/static_banner/bundle').mkdir(parents=True)
        (native / 'en/sd/static_banner/bundle').mkdir(parents=True)
        (native / 'banner/en/sd/static_banner/bundle/shared.png').write_bytes(b'literal-banner')
        (native / 'en/sd/static_banner/bundle/shared.png').write_bytes(b'stripped-banner')
        result = self.child('''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from local_game import LocalGame
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config)
try:
    engine.initialize()
    banner = LocalGame.request(engine, 'GET', '/banner/en/sd/static_banner/bundle/shared.png')
    assert (banner.status, banner.body) == (200, b'literal-banner'), (banner.status, banner.body)
finally:
    engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_given_symlinked_stripped_banner_path_outside_root_when_fetched_then_rejected(self):
        static, native = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        self.config.root.mkdir()
        secret = self.config.root / 'private-banner.png'
        secret.write_bytes(b'private banner must never reach a phone')
        (native / 'en/sd/static_banner/bundle').mkdir(parents=True)
        (native / 'en/sd/static_banner/bundle/escape.png').symlink_to(secret)
        result = self.child('''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from local_game import LocalGame
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config)
try:
    engine.initialize()
    secret = config.root / 'private-banner.png'
    for method in ('GET', 'HEAD'):
        response = LocalGame.request(engine, method, '/banner/en/sd/static_banner/bundle/escape.png')
        assert response.status == 404, (method, response.status, response.body)
        assert secret.read_bytes() not in response.body
finally:
    engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_given_managed_data_when_initializing_campaign_then_use_native_assets_and_private_save(self):
        static, native = self.prepared_data(managed=True)
        self.write_masters(static / 'mst_decoded')
        result = self.child('''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server.cli import main
code = main(['init-campaign', '--root', sys.argv[3], '--data', sys.argv[4]])
assert code == 0
import data_paths
assert data_paths.GAME_FILES == str(Path(sys.argv[4]) / 'native')
assert data_paths.DATA_ROOT == sys.argv[3]
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)['initialized_now'])
        self.assertTrue(self.config.state_file.is_file())
        self.assertFalse((self.config.data / 'state').exists())

    def test_given_corrupt_campaign_when_initializing_then_canonical_loader_preserves_original(self):
        static, _ = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        self.config.state_file.parent.mkdir(parents=True)
        self.config.state_file.write_bytes(b'{corrupt campaign bytes')
        result = self.child('''
import sys
sys.path[:0] = sys.argv[1:3]
from ios_server.cli import main
raise SystemExit(main(['init-campaign', '--root', sys.argv[3], '--data', sys.argv[4]]))
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        backups = list(self.config.state_file.parent.glob('campaign.json.corrupt-*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), b'{corrupt campaign bytes')
        self.assertTrue(status(self.config)['campaign_initialized'])

    def test_given_progressed_campaign_when_untagged_encrypted_request_runs_then_oracle_save_order_and_lock_hold(self):
        static, _ = self.prepared_data()
        masters = static / 'mst_decoded'
        self.write_masters(masters)
        (masters / 'F_TEAM_LV_MST.ndjson').write_text(json.dumps({
            '7wV3QZ80': '1', 'B6kyCQ9M': '41', 'B6H34Mea': '0',
        }))
        (masters / 'F_SWITCH_MST.ndjson').write_text(json.dumps({
            '8vAYn3IX': '82001100', '5opcUT9t': '820', 'QLfe23bu': '1',
        }))
        (masters / 'F_BEAST_STATUS_MST.ndjson').write_text(json.dumps({
            'Iwfx42Wo': '1', 'woghJa61': '1', '9fW0TePj': '1',
            'em5hx4FX': '100,200', 'L0MX7edB': '50,100', 'o7Ynu1XP': '10,200',
            '6tyb58Kc': '10,20', 'Y9H6TWnv': '10,20', 'sa8Ewx3H': '10,20',
        }))
        (masters / 'F_NV_EX_CLASS_UP_MST.ndjson').write_text(json.dumps({
            'JPW8Vs40': '100000102', 'f8vk4JrD': '1', '3X2V5mxS': '10,5,5,5,5,5',
        }))
        (masters / 'F_MEDAL_EXCHANGE_MST.ndjson').write_text(json.dumps({
            'S21FT3L8': '990001', 'ak2dhKm3': '1209001554', 'Qy5EvcK1': '1',
            '7iJpH5zZ': '10:100031007:1:100', 'kR4n5DxP': '1', 'x0NDnEC9': '1',
        }))
        (masters / 'F_STORE_ITEM_MST.ndjson').write_text(json.dumps({'Z20mNDvL': '1'}))
        (masters / 'F_GACHA_STORE_MST.ndjson').write_text(json.dumps({'Z20mNDvL': '1'}))
        (masters / 'F_UNIT_MST.ndjson').write_text('\n'.join(json.dumps({
            '3HriTp6B': mid, 'woghJa61': mid, 'JPW8Vs40': '100000102', 'I3SKJ4q0': '1' if mid == '100000202' else '0',
            'aU3o2D4t': 100, 'em5hx4FX': '10,100,0,0', 'QLfe23bu': str(idx + 1),
        }) for idx, mid in enumerate(('100000102', '100000202'))))

        result = self.child('''
import copy, json, sys, threading, time
from pathlib import Path
from unittest.mock import patch
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from local_game import LocalGame
from engine_profile import current_profile

config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config)
try:
    server = engine.initialize()
    import data_paths
    assert current_profile().name == 'ios-revival'
    assert data_paths.DATA_ROOT == str(config.root)
    import ffbe_crypto as crypto
    import ffbe_pipeline
    import revival_update

    endpoints = json.loads((Path(sys.argv[2]) / 'endpoints.json').read_text())['by_class']
    def post(cls_name, body=None):
        ep = endpoints[cls_name]
        key = crypto.key16(ep['encode_key'])
        env = {'TEAYk6R1': {'z5hB3P01': ep['request_id'], 'ytHoz4E2': '1', '9K0Pzcpd': '1167'},
               't7n6cVWf': {'qrVcDe48': crypto.cbc_encrypt(key, json.dumps(body or {}).encode(), double_pad=True)}}
        resp = LocalGame.request(engine, 'POST', ep['url'], json.dumps(env))
        assert resp.status == 200, (cls_name, resp.status, resp.body)
        outer = json.loads(resp.body)
        assert sorted(outer.keys()) == ['TEAYk6R1', 't7n6cVWf'], outer
        raw = crypto.cbc_decrypt(key, outer['t7n6cVWf']['qrVcDe48'])
        if raw and 1 <= raw[-1] <= 16 and raw[-raw[-1]:] == bytes([raw[-1]]) * raw[-1]:
            raw = raw[:-raw[-1]]
        return resp.body, outer, raw, json.loads(raw)

    # Initialize campaign and seed a progressed state (beasts, map quests, update/Guide, NV EX, Brave Shift, special party).
    post('InitializeRequest')
    player = server.State.player
    player.data['roster'][0]['nv_ex_level'] = 1
    player.data['roster'][1]['shift_equipment'] = {'1': '302000100'}
    player.data['beasts'] = [{'esper_id': 1, 'rarity': 1, 'level': 1, 'exp': 0, 'cp': 0, 'board': '0'}]
    player.data['exvius_map'] = {'quests': {}}
    revival_update.initialize(player.data)
    player.special_party('8')
    player.save(str(config.state_file))

    # Tagged user-state control case warms all conditional caches and returns full groups.
    _, _, _, user_info = post('GetUserInfoRequest')
    for required_tag in ('B71MekS8', '3oU9Ktb7', 'gP9TW2Bf', 'GV7Ej6n0', 'hQKAwj18'):
        assert required_tag in user_info, required_tag

    # Compare fast-path encrypted reply against serial-oracle projection (skip disabled) at fixed time.
    player.data['progress']['switches'].pop('820', None)
    player.data['rank']['nrg'] = 1
    player.data['rank']['nrg_regen_anchor_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 600))
    player.dirty = False
    player.save(str(config.state_file))
    oracle_snapshot = copy.deepcopy(player.data)

    # First run serial oracle by disabling the fast gate.
    with patch.object(player, '_can_skip_player_reply_projection', return_value=False), \
         patch('time.time', return_value=1800000000.0):
        _, oracle_outer, oracle_plain_bytes, oracle_json = post('DmgRankStartRequest')
    oracle_saved = json.loads(config.state_file.read_text())

    # Restore pre-request state and run warm fast path with tracked groups() and save ordering.
    player.data = oracle_snapshot
    player.dirty = False
    player.save(str(config.state_file))
    events = []
    real_groups = player.groups
    real_apply = player.apply_to_reply
    real_save = server.State.player.save.__func__

    def tracked_groups():
        events.append('groups')
        return real_groups()
    def tracked_apply(spec, reply_id=None):
        events.append('apply_to_reply')
        return real_apply(spec, reply_id=reply_id)
    def tracked_save(self_obj, path, force=False):
        events.append('save')
        return real_save(self_obj, path, force=force)

    with patch.object(player, 'groups', side_effect=tracked_groups), \
         patch.object(player, 'apply_to_reply', side_effect=tracked_apply), \
         patch.object(type(player), 'save', tracked_save), \
         patch('time.time', return_value=1800000000.0):
        _, fast_outer, fast_plain_bytes, fast_json = post('DmgRankStartRequest')

    assert 'groups' not in events, events
    assert events == ['apply_to_reply', 'save'], events
    assert fast_plain_bytes == oracle_plain_bytes
    assert fast_json == oracle_json
    assert sorted(fast_outer['TEAYk6R1'].keys()) == sorted(oracle_outer['TEAYk6R1'].keys())
    fast_saved = json.loads(config.state_file.read_text())
    assert fast_saved['rank']['nrg'] == oracle_saved['rank']['nrg']
    assert fast_saved['progress']['switches']['820'] == oracle_saved['progress']['switches']['820']

    # Tagged user-state control case still calls groups().
    events.clear()
    with patch.object(player, 'groups', side_effect=tracked_groups):
        _, _, _, ctrl_json = post('GetUserInfoRequest')
    assert events == ['groups'], events
    assert 'B71MekS8' in ctrl_json

    # Save-failure case preserves previous on-disk save bytes while still returning valid encrypted reply.
    previous_disk = config.state_file.read_bytes()
    player.data['rank']['nrg'] = 1
    player.data['rank']['nrg_regen_anchor_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 600))
    with patch.object(type(player), 'save', return_value=False):
        _, _, _, fail_json = post('DmgRankStartRequest')
    assert fail_json == fast_json
    assert config.state_file.read_bytes() == previous_disk
    assert player.dirty is True

    # Concurrent requests still serialize through capture_server.STATE_LOCK.
    entered = threading.Event()
    release = threading.Event()
    order = []
    def blocked_apply(spec, reply_id=None):
        order.append('first_enter')
        entered.set()
        assert release.wait(timeout=5)
        res = real_apply(spec, reply_id=reply_id)
        order.append('first_exit')
        return res

    results = []
    def second_worker():
        assert entered.wait(timeout=5)
        threading.Timer(0.05, release.set).start()
        results.append(post('DmgRankStartRequest')[3])
        order.append('second_done')

    t = threading.Thread(target=second_worker)
    t.start()
    with patch.object(player, 'apply_to_reply', side_effect=blocked_apply):
        post('DmgRankStartRequest')
    t.join(timeout=5)
    assert not t.is_alive()
    assert order == ['first_enter', 'first_exit', 'second_done'], order
    assert results == [fast_json]
finally:
    engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr)

    def test_given_warm_update_switch_request_when_eligible_then_skip_groups_with_parity_and_lock_safety(self):
        static, _ = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        result = self.child('''
import copy, json, random, sys, threading, time
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = sys.argv[1:3]
import ffbe_crypto as crypto
import revival_update
from ios_server.config import Configuration
from ios_server.engine import Engine
from local_game import LocalGame

config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config, prepared=False)
try:
    server = engine.initialize()
    engine.initialize_campaign()
    endpoints = json.loads((Path(sys.argv[2]) / 'endpoints.json').read_text())['by_class']
    player = server.State.player

    def post(class_name, payload=None):
        ep = endpoints[class_name]
        key = crypto.key16(ep['encode_key'])
        body = payload or {}
        envelope = {
            'TEAYk6R1': {'z5hB3P01': ep['request_id'], 'ytHoz4E2': '1', '9K0Pzcpd': '1167'},
            't7n6cVWf': {'qrVcDe48': crypto.cbc_encrypt(key, json.dumps(body).encode(), double_pad=True)},
        }
        response = LocalGame.request(engine, 'POST', ep['url'], json.dumps(envelope))
        outer = json.loads(response.body)
        raw = crypto.cbc_decrypt(key, outer['t7n6cVWf']['qrVcDe48'])
        if raw and 1 <= raw[-1] <= 16 and raw[-raw[-1]:] == bytes([raw[-1]]) * raw[-1]:
            raw = raw[:-raw[-1]]
        return response.status, outer, raw, json.loads(raw)

    revival_update.initialize(player.data)
    player.data['inventory_favourites'] = {'K8pR0Fvb': {'301000100': '1'}}
    player.data['beasts'] = [{
        'esper_id': '1', 'rarity': 1, 'level': 1, 'exp': 0, 'board_mask': '0', 'acquired': True,
    }]
    player.save(str(config.state_file))

    # Warm master + guide caches.
    import player_state
    player.groups()
    for mst in ('F_BEAST_GROW_MST.ndjson', 'F_BEAST_EXP_PATTERN_MST.ndjson', 'F_BEAST_CP_MST.ndjson'):
        player_state._load_ndjson(mst)
    assert player._can_skip_player_reply_projection({'LhVz6aD2': [{}]}, 'mRPo5n2j')

    player.data['rank']['nrg'] = 1
    player.data['rank']['nrg_regen_anchor_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(1800000000.0 - 600))
    player.data['progress']['switches'].pop('820', None)
    player.dirty = False
    server.State.state_dirty = False
    player.save(str(config.state_file))

    snap_data = copy.deepcopy(player.data)
    snap_save = config.state_file.read_bytes()
    snap_dirty = player.dirty
    snap_state_dirty = server.State.state_dirty
    snap_rng = random.getstate()

    def restore():
        player.data = copy.deepcopy(snap_data)
        player.dirty = snap_dirty
        server.State.state_dirty = snap_state_dirty
        config.state_file.write_bytes(snap_save)
        random.setstate(snap_rng)

    sw_body = {'0jqUZuT1': [{'dIPkNn61': '10000000'}]}
    with patch.object(player, '_can_skip_player_reply_projection', return_value=False), \\
         patch('time.time', return_value=1800000000.0):
        status, _, oracle_raw, oracle_json = post('UpdateSwitchInfoRequest', sw_body)
    assert status == 200
    oracle_data = copy.deepcopy(player.data)
    oracle_save = config.state_file.read_bytes()
    oracle_dirty = player.dirty
    oracle_state_dirty = server.State.state_dirty
    oracle_rng = random.getstate()

    restore()
    events = []
    real_groups = player.groups
    real_apply = player.apply_to_reply
    real_save = type(player).save

    def tracked_groups():
        events.append('groups')
        return real_groups()

    def tracked_apply(spec, reply_id=None):
        events.append('apply_to_reply')
        return real_apply(spec, reply_id=reply_id)

    def tracked_save(self_obj, path, force=False):
        events.append('save')
        return real_save(self_obj, path, force=force)

    with patch.object(player, 'groups', side_effect=tracked_groups), \\
         patch.object(player, 'apply_to_reply', side_effect=tracked_apply), \\
         patch.object(type(player), 'save', tracked_save), \\
         patch('time.time', return_value=1800000000.0):
        status, _, fast_raw, fast_json = post('UpdateSwitchInfoRequest', sw_body)

    assert status == 200
    assert events == ['apply_to_reply', 'save'], events
    assert fast_raw == oracle_raw
    assert fast_json == oracle_json
    assert player.data == oracle_data
    assert config.state_file.read_bytes() == oracle_save
    assert player.dirty == oracle_dirty
    assert server.State.state_dirty == oracle_state_dirty
    assert random.getstate() == oracle_rng

    # Failed save preserves previous on-disk save bytes and dirty flag; retry persists cleanly.
    restore()
    with patch.object(type(player), 'save', return_value=False), \\
         patch('time.time', return_value=1800000000.0):
        status, _, fail_raw, _ = post('UpdateSwitchInfoRequest', sw_body)
    assert status == 200
    assert fail_raw == oracle_raw
    assert config.state_file.read_bytes() == snap_save
    assert player.dirty is True

    with patch('time.time', return_value=1800000000.0):
        status, _, retry_raw, _ = post('UpdateSwitchInfoRequest', sw_body)
    assert status == 200
    assert retry_raw == oracle_raw
    assert config.state_file.read_bytes() == oracle_save
    assert player.dirty is False

    # Concurrent UpdateSwitchInfoRequest calls serialize through capture_server.STATE_LOCK.
    entered = threading.Event()
    release = threading.Event()
    order = []

    def blocked_apply(spec, reply_id=None):
        order.append('first_enter')
        entered.set()
        assert release.wait(timeout=5)
        res = real_apply(spec, reply_id=reply_id)
        order.append('first_exit')
        return res

    results = []
    def second_worker():
        assert entered.wait(timeout=5)
        threading.Timer(0.05, release.set).start()
        with patch('time.time', return_value=1800000000.0):
            results.append(post('UpdateSwitchInfoRequest', sw_body)[2])
        order.append('second_done')

    t = threading.Thread(target=second_worker)
    t.start()
    with patch.object(player, 'apply_to_reply', side_effect=blocked_apply), \\
         patch('time.time', return_value=1800000000.0):
        post('UpdateSwitchInfoRequest', sw_body)
    t.join(timeout=5)
    assert not t.is_alive()
    assert order == ['first_enter', 'first_exit', 'second_done'], order
    assert results == [oracle_raw]
finally:
    engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr)

    def test_given_index_source_when_querying_keyed_rows_then_preserve_order_isolation_concurrency_and_retry(self):
        import dataclasses
        import threading
        import battle_content as battle

        def write_tsv(root, table, fields, rows):
            root.mkdir(parents=True, exist_ok=True)
            header = json.dumps({'table': table, 'fields': fields, 'rows': len(rows)})
            lines = [f'# {header}']
            for row in rows:
                lines.append('\t'.join(battle.escape_cell(str(row[f])) for f in fields))
            (root / f'{table}.tsv').write_text('\n'.join(lines) + '\n', encoding='utf-8')

        root_a = self.root / 'index_a'
        root_b = self.root / 'index_b'
        group_fields = list(battle.GROUP_TOKENS)
        group_rows_a = [
            {'2fY1IomW': 'g1', 'xqartN26': 'p2', 'MxLFKZ13': '1', 'Z0EN6jSh': '2', '3t7pZM5V': '0', 'WJdBp9f0': '0', 'm9BvFk2X': '0'},
            {'2fY1IomW': 'g1', 'xqartN26': 'p1', 'MxLFKZ13': '1', 'Z0EN6jSh': '1', '3t7pZM5V': '0', 'WJdBp9f0': '0', 'm9BvFk2X': '0'},
            {'2fY1IomW': 'g2', 'xqartN26': 'p3', 'MxLFKZ13': '1', 'Z0EN6jSh': '1', '3t7pZM5V': '0', 'WJdBp9f0': '0', 'm9BvFk2X': '0'},
        ]
        group_rows_b = [
            {'2fY1IomW': 'g1', 'xqartN26': 'p9', 'MxLFKZ13': '1', 'Z0EN6jSh': '1', '3t7pZM5V': '0', 'WJdBp9f0': '0', 'm9BvFk2X': '0'},
        ]
        mon_fields = ['xqartN26', 'G4L0YIB2', 'V9j8wJcC']
        mon_rows_a = [{'xqartN26': 'p1', 'G4L0YIB2': 'Slime', 'V9j8wJcC': '1'}]
        write_tsv(root_a, 'F_BATTLE_GROUP_MST', group_fields, group_rows_a)
        write_tsv(root_a, 'F_MONSTER_MST', mon_fields, mon_rows_a)
        write_tsv(root_b, 'F_BATTLE_GROUP_MST', group_fields, group_rows_b)

        src_a = battle.IndexSource(str(root_a))
        src_b = battle.IndexSource(str(root_b))
        self.assertIsInstance(src_a, battle.IndexedRows)
        self.assertTrue(dataclasses.is_dataclass(battle.RowIndex))

        # Preserves original row order and deduplicates repeated keys.
        got_a = battle.rows_for_keys(src_a, 'F_BATTLE_GROUP_MST', '2fY1IomW', ['g1', 'g1'])
        self.assertEqual([r['xqartN26'] for r in got_a], ['p2', 'p1'])
        self.assertIs(got_a[0], src_a.load('F_BATTLE_GROUP_MST')[0])

        # Source-root isolation: src_b has its own root and index.
        got_b = battle.rows_for_keys(src_b, 'F_BATTLE_GROUP_MST', '2fY1IomW', ['g1'])
        self.assertEqual([r['xqartN26'] for r in got_b], ['p9'])

        # Bounded indexes: unindexed table/key falls back to scan without retaining an entry.
        mon_got = battle.rows_for_keys(src_a, 'F_MONSTER_MST', 'xqartN26', ['p1'])
        self.assertEqual(mon_got, mon_rows_a)
        self.assertEqual(list(src_a._indexes.keys()), [('F_BATTLE_GROUP_MST', '2fY1IomW')])

        # Generic Source scan fallback.
        class GenericSource(battle.Source):
            def load(self, table):
                return group_rows_a
        generic = GenericSource()
        self.assertNotIsInstance(generic, battle.IndexedRows)
        self.assertEqual(
            [r['xqartN26'] for r in battle.rows_for_keys(generic, 'F_BATTLE_GROUP_MST', '2fY1IomW', ['g1', 'g1'])],
            ['p2', 'p1'],
        )

        # Concurrent first access builds once and publishes immutable RowIndex.
        concurrent_src = battle.IndexSource(str(root_a))
        load_calls = 0
        orig_load = concurrent_src.load
        barrier = threading.Barrier(4)
        def counted_load(table):
            nonlocal load_calls
            load_calls += 1
            return orig_load(table)
        results = []
        with patch.object(concurrent_src, 'load', side_effect=counted_load):
            def worker():
                barrier.wait(timeout=5)
                results.append(concurrent_src.rows_for_keys('F_BATTLE_GROUP_MST', '2fY1IomW', ['g1']))
            threads = [threading.Thread(target=worker) for _ in range(4)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=5)
        self.assertEqual(load_calls, 1)
        self.assertEqual(len(results), 4)
        for res in results:
            self.assertEqual([r['xqartN26'] for r in res], ['p2', 'p1'])
        with self.assertRaises(TypeError):
            concurrent_src._indexes[('F_BATTLE_GROUP_MST', '2fY1IomW')].rows_by_key['g1'] = ()

        # Failed-build retry leaves no partial index and succeeds on retry.
        retry_src = battle.IndexSource(str(root_a))
        with patch.object(retry_src, 'load', side_effect=RuntimeError('boom')):
            with self.assertRaises(RuntimeError):
                retry_src.rows_for_keys('F_BATTLE_GROUP_MST', '2fY1IomW', ['g1'])
        self.assertEqual(retry_src._indexes, {})
        self.assertEqual(
            [r['xqartN26'] for r in retry_src.rows_for_keys('F_BATTLE_GROUP_MST', '2fY1IomW', ['g1'])],
            ['p2', 'p1'],
        )

    def test_given_legacy_profile_when_assembling_mission_then_derive_and_cache_byte_equivalently(self):
        script = '''
import json, sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
import battle_content as battle
import data_paths

assert data_paths.PROFILE.name == 'legacy'
mid = '1110101'
indexed = battle.IndexSource()

class SerialOnlySource(battle.Source):
    def __init__(self, base):
        self.base = base
    def load(self, table):
        return self.base.load(table)

oracle = SerialOnlySource(indexed)
cache_indexed = Path(sys.argv[3]) / 'cache_indexed'
cache_oracle = Path(sys.argv[3]) / 'cache_oracle'

origin_idx = {}
bundle_idx = battle.assemble(mid, authored={}, source=indexed, cache_root=str(cache_indexed),
                             origin=origin_idx, log=lambda msg: None)
origin_ora = {}
bundle_ora = battle.assemble(mid, authored={}, source=oracle, cache_root=str(cache_oracle),
                             origin=origin_ora, log=lambda msg: None)
assert bundle_idx is not None and bundle_ora is not None
assert origin_idx['where'] == 'index' and origin_ora['where'] == 'index'
assert json.dumps(bundle_idx, sort_keys=True) == json.dumps(bundle_ora, sort_keys=True)
assert Path(origin_idx['path']).read_bytes() == Path(origin_ora['path']).read_bytes()

origin_hit = {}
bundle_hit = battle.assemble(mid, authored={}, source=indexed, cache_root=str(cache_indexed),
                             origin=origin_hit, log=lambda msg: None)
assert origin_hit['where'] == 'cache'
assert json.dumps(bundle_hit, sort_keys=True) == json.dumps(bundle_idx, sort_keys=True)
'''
        root = self.root / 'legacy_assemble'
        result = self.child(script, str(root), env={'EXVIUS_ENGINE_PROFILE': 'legacy'})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class ReplyProjectionBehavior(unittest.TestCase):
    def test_targeted_cloner_isolates_flat_rows_and_falls_back_on_nested_and_subclasses(self):
        import reply_projection as rp

        class CustomRow(dict):
            pass

        spec = {
            'target': [
                {'id': '1', 'flag': True, 'count': 2},
                {'id': '2', 'nested': [1, {'k': 'v'}]},
                CustomRow({'id': '3', 'tag': 'sub'}),
                'non-dict-row',
            ],
            'untouched': [{'id': '9', 'label': 'keep'}],
            'non_list': {'nested_map': [10, 20]},
        }
        targeted = rp.TargetedGroupCloner()
        oracle = rp.DeepCopyGroupCloner()

        out_t = targeted.clone_spec(spec, 'target', 'non_list', 'missing_group')
        out_o = oracle.clone_spec(spec, 'target', 'non_list', 'missing_group')

        self.assertEqual(out_t, out_o)
        self.assertNotIn('missing_group', out_t)
        self.assertNotIn('missing_group', out_o)
        self.assertIsNot(out_t, spec)
        self.assertIs(out_t['untouched'], spec['untouched'])
        self.assertIsInstance(out_t['target'][2], CustomRow)

        out_t['target'][0]['id'] = 'changed'
        out_t['target'][1]['nested'][1]['k'] = 'changed'
        out_t['target'][2]['tag'] = 'changed'
        out_t['non_list']['nested_map'].append(30)

        self.assertEqual(spec['target'][0]['id'], '1')
        self.assertEqual(spec['target'][1]['nested'][1]['k'], 'v')
        self.assertEqual(spec['target'][2]['tag'], 'sub')
        self.assertEqual(spec['non_list']['nested_map'], [10, 20])

    def test_replace_group_owns_cloned_rows_under_both_cloners(self):
        import reply_projection as rp

        base = {'other': [{'a': '1'}]}
        for cloner in (rp.TargetedGroupCloner(), rp.DeepCopyGroupCloner()):
            caller_rows = [{'k': 'v', 'nested': [1]}]
            out = rp.replace_group(base, 'replaced', caller_rows, cloner=cloner)
            caller_rows.append({'k': 'extra'})
            caller_rows[0]['k'] = 'mutated'
            caller_rows[0]['nested'].append(2)
            self.assertEqual(out['replaced'], [{'k': 'v', 'nested': [1]}])
            self.assertNotIn('replaced', base)

    def test_using_cloner_restores_previous_cloner_on_exit_and_exception(self):
        import reply_projection as rp

        oracle = rp.DeepCopyGroupCloner()
        self.assertIs(rp.active_cloner(), rp.TARGETED_CLONER)
        with rp.using_cloner(oracle) as active:
            self.assertIs(active, oracle)
            self.assertIs(rp.active_cloner(), oracle)
        self.assertIs(rp.active_cloner(), rp.TARGETED_CLONER)

        with self.assertRaises(RuntimeError):
            with rp.using_cloner(oracle):
                self.assertIs(rp.active_cloner(), oracle)
                raise RuntimeError('boom')
        self.assertIs(rp.active_cloner(), rp.TARGETED_CLONER)

    def test_importing_reply_projection_pulls_zero_engine_modules(self):
        script = '''
import sys
sys.path[:0] = sys.argv[1:2]
import reply_projection
forbidden = {'data_paths', 'capture_server', 'ffbe_state', 'player_state'}
leaked = sorted(forbidden & set(sys.modules))
assert not leaked, f'leaked engine modules: {leaked}'
'''
        completed = subprocess.run(
            [sys.executable, '-B', '-c', script, str(SOURCE / 'server')],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == '__main__':
    unittest.main()
