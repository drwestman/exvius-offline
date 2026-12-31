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

    def test_given_malformed_canonical_metadata_when_queries_run_then_report_error_without_engine_imports(self):
        malformed_cases = (
            json.dumps({'version': 2, 'meta': {'overlay': 42}}),
            json.dumps({'version': 2, 'meta': {'overlay': 'foo'}}),
            json.dumps({'version': 2, 'meta': {'overlay': None}}),
            json.dumps({'version': 2, 'meta': {'overlay': [1]}}),
            json.dumps({'version': 2, 'meta': None}),
            json.dumps({'version': 2, 'meta': 42}),
            'null',
        )
        script = '''
from datetime import datetime, timezone
import json, sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.queries import doctor, rotation, status
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
now = datetime(2026, 11, 9, 3, 0, tzinfo=timezone.utc)
raw = sys.argv[5]
config.state_file.parent.mkdir(parents=True, exist_ok=True)
config.state_file.write_text(raw, encoding='utf-8')
before = config.state_file.read_bytes()
before_files = sorted(p.name for p in config.state_file.parent.iterdir())
stat = status(config)
doc = doctor(config)
assert stat.get('error'), f'status missed error for {raw}: {stat}'
assert not stat.get('has_save'), f'status falsely reported has_save for {raw}: {stat}'
assert doc.get('error'), f'doctor missed error for {raw}: {doc}'
assert not doc['ok'], f'doctor falsely ok for {raw}: {doc}'
try:
    rotation(config, now=now)
except ValueError:
    pass
else:
    raise AssertionError(f'rotation did not raise ValueError for {raw}')
assert config.state_file.read_bytes() == before, f'save mutated for {raw}'
assert sorted(p.name for p in config.state_file.parent.iterdir()) == before_files, f'files created for {raw}'
assert 'player_state' not in sys.modules, 'player_state imported during read-only query'
assert 'capture_server' not in sys.modules, 'capture_server imported during read-only query'
'''
        for raw in malformed_cases:
            with self.subTest(raw=raw):
                result = self.child(script, str(self.config.root), str(self.config.data), raw)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_given_malformed_canonical_metadata_when_ios_engine_initializes_then_reject_with_value_error_and_preserve_save(self):
        static, _ = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        malformed_cases = (
            json.dumps({'version': 2, 'meta': {'overlay': 42}}),
            json.dumps({'version': 2, 'meta': {'overlay': 'foo'}}),
            json.dumps({'version': 2, 'meta': {'overlay': None}}),
            json.dumps({'version': 2, 'meta': {'overlay': [1]}}),
            json.dumps({'version': 2, 'meta': None}),
            json.dumps({'version': 2, 'meta': 42}),
            json.dumps({'version': 1, 'meta': {'overlay': 42}}),
            'null',
        )
        script = '''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
raw = sys.argv[5]
config.state_file.parent.mkdir(parents=True, exist_ok=True)
config.state_file.write_text(raw, encoding='utf-8')
before = config.state_file.read_bytes()
engine = Engine(config)
try:
    engine.initialize()
except ValueError:
    pass
except Exception as exc:
    raise AssertionError(f'expected ValueError for {raw}, got {type(exc).__name__}: {exc}')
else:
    raise AssertionError(f'Engine.initialize() accepted malformed metadata: {raw}')
finally:
    engine.close()
assert config.state_file.read_bytes() == before, f'save mutated for {raw}'
assert sorted(p.name for p in config.state_file.parent.iterdir()) == ['campaign.json'], (
    f'unexpected files created for {raw}: {sorted(p.name for p in config.state_file.parent.iterdir())}'
)
import ffbe_state
assert ffbe_state.State.player is None, f'State.player published for {raw}'
'''
        for raw in malformed_cases:
            with self.subTest(raw=raw):
                result = self.child(script, str(self.config.root), str(self.config.data), raw)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_given_malformed_canonical_metadata_when_legacy_loader_runs_then_reject_with_value_error_and_preserve_save(self):
        static, _ = self.prepared_data()
        masters = static / 'mst_decoded'
        self.write_masters(masters)
        malformed_cases = (
            json.dumps({'version': 2, 'meta': {'overlay': 42}}),
            json.dumps({'version': 2, 'meta': {'overlay': 'foo'}}),
            json.dumps({'version': 2, 'meta': {'overlay': None}}),
            json.dumps({'version': 2, 'meta': {'overlay': [1]}}),
            json.dumps({'version': 2, 'meta': None}),
            json.dumps({'version': 2, 'meta': 42}),
            json.dumps({'version': 1, 'meta': {'overlay': 42}}),
            'null',
        )
        script = '''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from engine_profile import select_profile
select_profile('legacy')
import player_state
player_state.MST_DIR = sys.argv[3]
player_state._TABLES = {}
save = Path(sys.argv[4])
raw = sys.argv[5]
save.parent.mkdir(parents=True, exist_ok=True)
save.write_text(raw, encoding='utf-8')
before = save.read_bytes()
before_files = sorted(p.name for p in save.parent.iterdir())
try:
    player_state.PlayerState.load(str(save))
except ValueError:
    pass
except Exception as exc:
    raise AssertionError(f'expected ValueError for {raw}, got {type(exc).__name__}: {exc}')
else:
    raise AssertionError(f'legacy PlayerState.load() accepted malformed metadata: {raw}')
assert save.read_bytes() == before, f'save mutated for {raw}'
assert sorted(p.name for p in save.parent.iterdir()) == before_files, f'unexpected files for {raw}'
'''
        for raw in malformed_cases:
            with self.subTest(raw=raw):
                result = self.child(script, str(masters), str(self.config.state_file), raw)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_state_validation_dto_protocol_and_rules(self):
        from state_validation import (
            CanonicalSaveMetadataValidator,
            DEFAULT_METADATA_VALIDATOR,
            SaveMetadataResult,
            SaveMetadataValidator,
            require_valid_metadata,
        )
        self.assertIsInstance(DEFAULT_METADATA_VALIDATOR, SaveMetadataValidator)
        self.assertIsInstance(CanonicalSaveMetadataValidator(), SaveMetadataValidator)

        with self.assertRaises(ValueError):
            SaveMetadataResult(True, 'unexpected')
        with self.assertRaises(ValueError):
            SaveMetadataResult(False, None)
        with self.assertRaises(ValueError):
            SaveMetadataResult(False, '   ')

        from types import MappingProxyType
        for valid in (
            {},
            {'version': 2},
            {'version': 2, 'meta': {}},
            {'version': 2, 'meta': {'overlay': []}},
            {'version': 2, 'meta': {'overlay': ['rank.level=80']}},
            MappingProxyType({'version': 2, 'meta': MappingProxyType({'overlay': ['rank.level=80']})}),
        ):
            with self.subTest(valid=valid):
                result = DEFAULT_METADATA_VALIDATOR.validate(valid)
                self.assertEqual(result, SaveMetadataResult(True, None))
                require_valid_metadata(valid)

        for invalid in (
            [],
            'not-an-object',
            {'meta': None},
            {'meta': 42},
            {'meta': []},
            {'meta': {'overlay': None}},
            {'meta': {'overlay': 42}},
            {'meta': {'overlay': 'foo'}},
            {'meta': {'overlay': {'a': 1}}},
            {'meta': {'overlay': [1]}},
            {'meta': {'overlay': ['ok', 2]}},
            {'meta': {'overlay': [{}]}},
        ):
            with self.subTest(invalid=invalid):
                result = DEFAULT_METADATA_VALIDATOR.validate(invalid)
                self.assertFalse(result.valid)
                self.assertTrue(result.error)
                with self.assertRaises(ValueError) as ctx:
                    require_valid_metadata(invalid)
                self.assertEqual(str(ctx.exception), result.error)

        class StubValidator:
            def __init__(self):
                self.seen = []

            def validate(self, data: object) -> SaveMetadataResult:
                self.seen.append(data)
                return SaveMetadataResult(False, 'stub rejected metadata')

        stub = StubValidator()
        self.assertIsInstance(stub, SaveMetadataValidator)
        with self.assertRaisesRegex(ValueError, 'stub rejected metadata'):
            require_valid_metadata({'version': 2}, validator=stub)
        self.assertEqual(stub.seen, [{'version': 2}])

    def test_player_state_init_validates_metadata_and_honors_injected_validator(self):
        script = '''
import sys
sys.path[:0] = sys.argv[1:3]
from player_state import PlayerState
from state_validation import SaveMetadataResult

for bad in (
    {'version': 2, 'meta': None},
    {'version': 2, 'meta': 42},
    {'version': 2, 'meta': {'overlay': 42}},
    {'version': 2, 'meta': {'overlay': 'foo'}},
    {'version': 2, 'meta': {'overlay': [1]}},
):
    try:
        PlayerState(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f'PlayerState.__init__ accepted malformed metadata: {bad!r}')

class StubValidator:
    def __init__(self):
        self.seen = []

    def validate(self, data):
        self.seen.append(data)
        return SaveMetadataResult(False, 'custom init rejection')

stub = StubValidator()
sample = {'version': 2}
try:
    PlayerState(sample, metadata_validator=stub)
except ValueError as exc:
    assert str(exc) == 'custom init rejection', exc
else:
    raise AssertionError('PlayerState.__init__ ignored injected metadata_validator')
assert stub.seen == [sample]
'''
        result = self.child(script)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_queries_preflight_and_loader_honor_injected_metadata_validator(self):
        static, _ = self.prepared_data()
        masters = static / 'mst_decoded'
        self.write_masters(masters)
        query_script = '''
from datetime import datetime, timezone
import json, sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server import campaign_upgrade
from ios_server.config import Configuration
from ios_server.hosting import Gameplay
from ios_server.queries import _saved, doctor, rotation, status
from state_validation import SaveMetadataResult

config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
now = datetime(2026, 11, 9, 3, 0, tzinfo=timezone.utc)
config.state_file.parent.mkdir(parents=True, exist_ok=True)
config.state_file.write_text(json.dumps({'version': 2, 'meta': {'overlay': []}}), encoding='utf-8')
before = config.state_file.read_bytes()

class RejectingValidator:
    def __init__(self):
        self.calls = 0

    def validate(self, data):
        self.calls += 1
        return SaveMetadataResult(False, 'injected validator rejected save')

validator = RejectingValidator()
try:
    _saved(config, metadata_validator=validator)
except ValueError as exc:
    assert str(exc) == 'injected validator rejected save', exc
else:
    raise AssertionError('_saved ignored injected metadata_validator')

stat = status(config, metadata_validator=validator)
assert stat.get('error') == 'injected validator rejected save', stat
assert not stat.get('has_save'), stat

doc = doctor(config, metadata_validator=validator)
assert doc.get('error') == 'injected validator rejected save', doc
assert not doc['ok'], doc

try:
    rotation(config, now=now, metadata_validator=validator)
except ValueError as exc:
    assert str(exc) == 'injected validator rejected save', exc
else:
    raise AssertionError('rotation ignored injected metadata_validator')

try:
    Gameplay(config).preflight(metadata_validator=validator)
except ValueError as exc:
    assert str(exc) == 'injected validator rejected save', exc
else:
    raise AssertionError('Gameplay.preflight ignored injected metadata_validator')

try:
    campaign_upgrade.plan(config, metadata_validator=validator)
except ValueError as exc:
    assert str(exc) == 'injected validator rejected save', exc
else:
    raise AssertionError('campaign_upgrade.plan ignored injected metadata_validator')

assert validator.calls == 6, validator.calls
assert config.state_file.read_bytes() == before
assert 'player_state' not in sys.modules
assert 'capture_server' not in sys.modules

# Default Gameplay.preflight() and campaign_upgrade.plan() also reject malformed metadata and JSON null read-only.
for bad in (json.dumps({'version': 2, 'meta': {'overlay': 42}}), 'null'):
    config.state_file.write_text(bad, encoding='utf-8')
    raw_before = config.state_file.read_bytes()
    for fn_name, fn in (('Gameplay.preflight', Gameplay(config).preflight),
                        ('campaign_upgrade.plan', lambda: campaign_upgrade.plan(config))):
        try:
            fn()
        except ValueError:
            pass
        else:
            raise AssertionError(f'{fn_name} accepted {bad}')
    assert config.state_file.read_bytes() == raw_before
assert 'player_state' not in sys.modules
assert 'capture_server' not in sys.modules
'''
        query_result = self.child(query_script, str(self.config.root), str(self.config.data))
        self.assertEqual(query_result.returncode, 0, query_result.stdout + query_result.stderr)

        loader_script = '''
import json, sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from engine_profile import select_profile
select_profile('legacy')
import player_state
from state_validation import SaveMetadataResult
player_state.MST_DIR = sys.argv[3]
player_state._TABLES = {}
save = Path(sys.argv[4])
save.parent.mkdir(parents=True, exist_ok=True)
save.write_text(json.dumps({'version': 2, 'meta': {'overlay': []}}), encoding='utf-8')
before = save.read_bytes()
before_files = sorted(p.name for p in save.parent.iterdir())

class RejectingValidator:
    def __init__(self):
        self.seen = []

    def validate(self, data):
        self.seen.append(data)
        return SaveMetadataResult(False, 'custom load rejection')

validator = RejectingValidator()
try:
    player_state.PlayerState.load(str(save), metadata_validator=validator)
except ValueError as exc:
    assert str(exc) == 'custom load rejection', exc
else:
    raise AssertionError('PlayerState.load ignored injected metadata_validator')
assert len(validator.seen) == 1, validator.seen
assert save.read_bytes() == before
assert sorted(p.name for p in save.parent.iterdir()) == before_files

# Verify state_coherence_issues() forwards metadata_validator to its frozen PlayerState wrapper,
# and PlayerState.load() forwards it into the post-sets coherence check.
class CoherenceValidator:
    def __init__(self):
        self.calls = 0

    def validate(self, data):
        self.calls += 1
        meta = data.get('meta') if isinstance(data, dict) else None
        if isinstance(meta, dict) and meta.get('reject_coherence'):
            return SaveMetadataResult(False, 'custom coherence rejection')
        return SaveMetadataResult(True)

coherence_validator = CoherenceValidator()
fresh_data = player_state._normalise(player_state.default_state())
fresh_data.setdefault('meta', {})['reject_coherence'] = True
issues = player_state.state_coherence_issues(fresh_data, metadata_validator=coherence_validator)
assert coherence_validator.calls == 1, coherence_validator.calls
assert any('custom coherence rejection' in issue for issue in issues), issues

load_coherence_validator = CoherenceValidator()
try:
    player_state.PlayerState.load('', sets=[('meta.reject_coherence', True)],
                                  metadata_validator=load_coherence_validator)
except ValueError as exc:
    assert 'coherence issue' in str(exc), exc
else:
    raise AssertionError('PlayerState.load did not forward metadata_validator to state_coherence_issues')
assert load_coherence_validator.calls == 2, load_coherence_validator.calls
'''
        loader_result = self.child(loader_script, str(masters), str(self.config.state_file))
        self.assertEqual(loader_result.returncode, 0, loader_result.stdout + loader_result.stderr)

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
import os
os.environ['EXVIUS_FREE_EVENT_UNITS'] = '0'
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
    import os
    os.environ['EXVIUS_FREE_EVENT_UNITS'] = '0'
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

        # Phase and lottery bounded indexes: stable order, duplicates, missing keys, and row references.
        phase_fields = list(battle.PHASE_TOKENS)
        phase_rows = [
            {'qo3PECw6': 'm2', '6v7y3QcJ': '1', 'gou39JeI': '2', '6uIYE15X': 'l2'},
            {'qo3PECw6': 'm1', '6v7y3QcJ': '2', 'gou39JeI': '2', '6uIYE15X': 'l1b'},
            {'qo3PECw6': None, '6v7y3QcJ': '9', 'gou39JeI': '1', '6uIYE15X': ''},
            {'qo3PECw6': 'm1', '6v7y3QcJ': '1', 'gou39JeI': '2', '6uIYE15X': 'l1a'},
            {'qo3PECw6': 'm2', '6v7y3QcJ': '2', 'gou39JeI': '1', '6uIYE15X': ''},
        ]
        lottery_fields = ['c2gnh6Jd', 'ixDq7yJ8', '2fY1IomW']
        lottery_rows = [
            {'c2gnh6Jd': 'l2', 'ixDq7yJ8': '50', '2fY1IomW': 'g2'},
            {'c2gnh6Jd': 'l1', 'ixDq7yJ8': '10', '2fY1IomW': 'g1b'},
            {'c2gnh6Jd': 'l1', 'ixDq7yJ8': '10', '2fY1IomW': 'g1a'},
            {'c2gnh6Jd': 'l1', 'ixDq7yJ8': '10', '2fY1IomW': 'g1a'},
        ]
        write_tsv(root_a, 'F_MISSION_PHASE_MST', phase_fields, [
            {f: ('' if r.get(f) is None else r[f]) for f in phase_fields} for r in phase_rows
        ])
        write_tsv(root_a, 'F_BATTLE_LOTTERY_MST', lottery_fields, lottery_rows)

        # Generic Source scan fallback: multi-key grouped order and None-key exclusion.
        class GenericSource(battle.Source):
            def load(self, table):
                if table == 'F_MISSION_PHASE_MST':
                    return phase_rows
                if table == 'F_BATTLE_LOTTERY_MST':
                    return lottery_rows
                return group_rows_a
        generic = GenericSource()
        self.assertNotIsInstance(generic, battle.IndexedRows)
        self.assertEqual(
            [r['xqartN26'] for r in battle.rows_for_keys(generic, 'F_BATTLE_GROUP_MST', '2fY1IomW', ['g1', 'g1'])],
            ['p2', 'p1'],
        )
        # Interleaved multi-key rows return grouped by requested key order, excluding None keys.
        phase_multi_generic = battle.rows_for_keys(
            generic, 'F_MISSION_PHASE_MST', 'qo3PECw6', ['m1', 'missing', 'm2', 'None', 'm1']
        )
        self.assertEqual(
            [(r['qo3PECw6'], r['6v7y3QcJ']) for r in phase_multi_generic],
            [('m1', '2'), ('m1', '1'), ('m2', '1'), ('m2', '2')],
        )
        # IndexSource unindexed fallback matches the same None-key exclusion and grouping contract.
        mon_interleaved = [
            {'xqartN26': 'p2', 'G4L0YIB2': 'B'},
            {'xqartN26': None, 'G4L0YIB2': 'Skip'},
            {'xqartN26': 'p1', 'G4L0YIB2': 'A1'},
            {'xqartN26': 'p2', 'G4L0YIB2': 'B2'},
            {'xqartN26': 'p1', 'G4L0YIB2': 'A2'},
        ]
        with patch.object(src_a, 'load', return_value=mon_interleaved):
            self.assertEqual(
                [r['G4L0YIB2'] for r in src_a.rows_for_keys('F_MONSTER_MST', 'xqartN26', ['p1', 'None', 'p2'])],
                ['A1', 'A2', 'B', 'B2'],
            )
        # Indexed phase and lottery lookups match serial scan, preserve duplicates & row identity.
        self.assertEqual(
            [r['2fY1IomW'] for r in battle.rows_for_keys(src_a, 'F_BATTLE_LOTTERY_MST', 'c2gnh6Jd', ['l1', 'missing', 'l2'])],
            [r['2fY1IomW'] for r in battle.rows_for_keys(generic, 'F_BATTLE_LOTTERY_MST', 'c2gnh6Jd', ['l1', 'missing', 'l2'])],
        )
        lot_got = battle.rows_for_keys(src_a, 'F_BATTLE_LOTTERY_MST', 'c2gnh6Jd', ['l1'])
        self.assertEqual(len(lot_got), 3)
        self.assertIs(lot_got[0], src_a.load('F_BATTLE_LOTTERY_MST')[1])
        self.assertEqual(battle.rows_for_keys(src_a, 'F_MISSION_PHASE_MST', 'qo3PECw6', ['missing']), [])
        self.assertIn(('F_MISSION_PHASE_MST', 'qo3PECw6'), src_a._indexes)
        self.assertIn(('F_BATTLE_LOTTERY_MST', 'c2gnh6Jd'), src_a._indexes)
        self.assertEqual(
            set(src_a._indexes.keys()),
            {('F_BATTLE_GROUP_MST', '2fY1IomW'), ('F_MISSION_PHASE_MST', 'qo3PECw6'), ('F_BATTLE_LOTTERY_MST', 'c2gnh6Jd')},
        )
        src_phase_none = battle.IndexSource(str(root_a))
        with patch.object(src_phase_none, 'load', return_value=phase_rows):
            self.assertEqual(
                [(r['qo3PECw6'], r['6v7y3QcJ']) for r in src_phase_none.rows_for_keys(
                    'F_MISSION_PHASE_MST', 'qo3PECw6', ['m1', 'missing', 'm2', 'None'])],
                [(r['qo3PECw6'], r['6v7y3QcJ']) for r in phase_multi_generic],
            )

        # Concurrent first access builds once and publishes immutable RowIndex (for group, phase, lottery).
        for table, key, qkey, expected_count in (
            ('F_BATTLE_GROUP_MST', '2fY1IomW', 'g1', 2),
            ('F_MISSION_PHASE_MST', 'qo3PECw6', 'm1', 2),
            ('F_BATTLE_LOTTERY_MST', 'c2gnh6Jd', 'l1', 3),
        ):
            concurrent_src = battle.IndexSource(str(root_a))
            load_calls = 0
            orig_load = concurrent_src.load
            barrier = threading.Barrier(4)
            def counted_load(tbl):
                nonlocal load_calls
                load_calls += 1
                return orig_load(tbl)
            results = []
            with patch.object(concurrent_src, 'load', side_effect=counted_load):
                def worker():
                    barrier.wait(timeout=5)
                    results.append(concurrent_src.rows_for_keys(table, key, [qkey]))
                threads = [threading.Thread(target=worker) for _ in range(4)]
                for t in threads:
                    t.start()
                for t in threads:
                    t.join(timeout=5)
            self.assertEqual(load_calls, 1)
            self.assertEqual(len(results), 4)
            for res in results:
                self.assertEqual(len(res), expected_count)
            with self.assertRaises(TypeError):
                concurrent_src._indexes[(table, key)].rows_by_key[qkey] = ()

        # Failed-build retry leaves no partial index and succeeds on retry.
        for table, key, qkey, expected_count in (
            ('F_BATTLE_GROUP_MST', '2fY1IomW', 'g1', 2),
            ('F_MISSION_PHASE_MST', 'qo3PECw6', 'm1', 2),
            ('F_BATTLE_LOTTERY_MST', 'c2gnh6Jd', 'l1', 3),
        ):
            retry_src = battle.IndexSource(str(root_a))
            with patch.object(retry_src, 'load', side_effect=RuntimeError('boom')):
                with self.assertRaises(RuntimeError):
                    retry_src.rows_for_keys(table, key, [qkey])
            self.assertEqual(retry_src._indexes, {})
            self.assertEqual(len(retry_src.rows_for_keys(table, key, [qkey])), expected_count)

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

    def test_given_regular_mission_when_deriving_with_index_then_match_serial_oracle_and_stay_read_only(self):
        script = '''
import copy, hashlib, json, random, sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from engine_profile import select_profile
select_profile('ios-revival')
import battle_content as battle

class SerialOnlySource(battle.Source):
    def __init__(self, base):
        self.base = base
    def load(self, table):
        return self.base.load(table)

indexed = battle.IndexSource()
oracle = SerialOnlySource(indexed)

# 1. Tracked mission parity across Indexed vs SerialOnly, including exact JSON bytes and read-only audit.
mid = '1110100'
runtime = Path(sys.argv[3]) / 'runtime'
runtime.mkdir(parents=True, exist_ok=True)
save = runtime / 'state.json'
save.write_text('{"save": 1}', encoding='utf-8')
save_before = hashlib.sha256(save.read_bytes()).hexdigest()
cache = runtime / 'cache' / 'battles'

# Snapshot source rows before derivation to verify no mutation.
for tbl in ('F_MISSION_PHASE_MST', 'F_BATTLE_LOTTERY_MST', 'F_BATTLE_GROUP_MST', 'F_MONSTER_PARTS_MST'):
    indexed.load(tbl)
snap_phases = copy.deepcopy(indexed._tables['F_MISSION_PHASE_MST'][0])
snap_parts = copy.deepcopy(indexed._tables['F_MONSTER_PARTS_MST'][0])

rng_before = random.getstate()
def audit(event, args):
    if (event == 'open' and len(args) > 2 and isinstance(args[1], str)
            and any(flag in args[1] for flag in 'wax+')):
        raise AssertionError(('write', args[:2]))
    if event in ('socket.bind', 'socket.connect'):
        raise AssertionError((event, args))
sys.addaudithook(audit)

out_idx = battle.assemble(mid, authored={}, source=indexed, cache_root=str(cache),
                          mode='cache', write_cache=False, log=lambda msg: None)
out_ora = battle.assemble(mid, authored={}, source=oracle, cache_root=str(cache),
                          mode='cache', write_cache=False, log=lambda msg: None)
assert out_idx is not None and out_ora is not None
expected_json = json.dumps(out_ora, sort_keys=True)
assert json.dumps(out_idx, sort_keys=True) == expected_json
for _ in range(3):
    again = battle.assemble(mid, authored={}, source=indexed, cache_root=str(cache),
                            mode='cache', write_cache=False, log=lambda msg: None)
    assert json.dumps(again, sort_keys=True) == expected_json

assert not cache.exists()
assert hashlib.sha256(save.read_bytes()).hexdigest() == save_before
assert random.getstate() == rng_before
assert indexed._tables['F_MISSION_PHASE_MST'][0] == snap_phases
assert indexed._tables['F_MONSTER_PARTS_MST'][0] == snap_parts
assert set(indexed._indexes.keys()) == {
    ('F_MISSION_PHASE_MST', 'qo3PECw6'),
    ('F_BATTLE_LOTTERY_MST', 'c2gnh6Jd'),
    ('F_BATTLE_GROUP_MST', '2fY1IomW'),
    ('F_MONSTER_PARTS_MST', 'xqartN26'),
}

# 2. Synthetic mission: verifies phase-order group_ids (g_b before g_a) & multi-part drop aggregation.
syn_tables = {
    'F_MISSION_PHASE_MST': [
        {'qo3PECw6': '999', '6v7y3QcJ': '2', 'gou39JeI': '2', '6uIYE15X': 'lot_a'},
        {'qo3PECw6': '999', '6v7y3QcJ': '1', 'gou39JeI': '2', '6uIYE15X': 'lot_b'},
    ],
    'F_BATTLE_LOTTERY_MST': [
        {'c2gnh6Jd': 'lot_a', 'ixDq7yJ8': '10', '2fY1IomW': 'g_a'},
        {'c2gnh6Jd': 'lot_b', 'ixDq7yJ8': '10', '2fY1IomW': 'g_b'},
    ],
    'F_BATTLE_GROUP_MST': [
        {'2fY1IomW': 'g_a', 'xqartN26': 'p1', 'MxLFKZ13': '1', 'Z0EN6jSh': '1', '3t7pZM5V': '0', 'WJdBp9f0': '0', 'm9BvFk2X': '0'},
        {'2fY1IomW': 'g_b', 'xqartN26': 'p1', 'MxLFKZ13': '1', 'Z0EN6jSh': '1', '3t7pZM5V': '0', 'WJdBp9f0': '0', 'm9BvFk2X': '0'},
    ],
    'F_MONSTER_MST': [
        {'xqartN26': 'p1', 'G4L0YIB2': 'Chimera', 'V9j8wJcC': '1'},
    ],
    'F_MONSTER_PARTS_MST': [
        {'xqartN26': 'p1', '6Yc4RkdM': '2', 'A5x02C6a': '0', '9BetM2Ds': '20:200:1:100', 'MZn8LC6H': '', 'g4voc2Aw': '', 'Vf5DGw07': ''},
        {'xqartN26': 'p1', '6Yc4RkdM': '1', 'A5x02C6a': '0', '9BetM2Ds': '20:100:1:100', 'MZn8LC6H': '', 'g4voc2Aw': '', 'Vf5DGw07': ''},
    ],
    'F_MONSTER_SKILL_SET_MST': [],
    'F_MONSTER_SKILL_MST': [],
}
class SyntheticIndexed(battle.Source):
    def load(self, table):
        return syn_tables[table]
    def rows_for_keys(self, table, key, keys):
        return battle._scan_rows_for_keys(syn_tables[table], key, list(dict.fromkeys(str(k) for k in keys)))

class SyntheticSerial(battle.Source):
    def load(self, table):
        return syn_tables[table]

syn_idx = battle.derive_mission(999, SyntheticIndexed(), break_status={})
syn_ora = battle.derive_mission(999, SyntheticSerial(), break_status={})
assert syn_idx == syn_ora
# Phase 1 resolves to g_b, phase 2 to g_a: Bi6hVv34 preserves phase order, not sorted group IDs.
assert [r['2fY1IomW'] for r in syn_idx['Bi6hVv34']] == ['g_b', 'g_a']
# Multi-part drops sorted by 6Yc4RkdM (part 1 then part 2).
assert syn_idx['y35YvQjZ'][0]['9BetM2Ds'] == '20:100:1:100,20:200:1:100'

# 3. EventSource remains non-indexed so overridden tables are never bypassed.
ev_src = battle.EventSource(indexed, '999', {'source': '1110100', 'waves': 1})
assert not isinstance(ev_src, battle.IndexedRows)
from unittest.mock import patch
with patch.object(battle, 'original_party_turn_targets', return_value=set()):
    ev_bundle = battle.derive_mission(999, ev_src, break_status={})
assert len(ev_bundle['an6TB4WS']) == 1
assert ev_bundle['an6TB4WS'][0]['qo3PECw6'] == '999'
'''
        root = self.root / 'regular_derive_parity'
        result = self.child(script, str(root), env={'EXVIUS_ENGINE_PROFILE': 'ios-revival'})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


    def test_given_ios_engine_when_saving_then_stager_contains_state_dir_and_survives_deepcopy(self):
        static, _ = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        result = self.child('''
import copy, json, sys
from pathlib import Path

sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
from save_staging import AtomicSaveStager

config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config, prepared=False)
try:
    server = engine.initialize()
    player = server.State.player
    assert isinstance(player._stager, AtomicSaveStager), type(player._stager)
    assert player._stager.allowed_root == (config.root / 'state').resolve(), player._stager.allowed_root

    # Stale legacy .tmp symlink cannot hijack campaign save.
    outside = config.root / 'outside-sentinel.txt'
    outside.write_text('sentinel', encoding='utf-8')
    legacy_tmp = Path(str(config.state_file) + '.tmp')
    legacy_tmp.symlink_to(outside)

    assert engine.initialize_campaign() is True
    assert outside.read_text(encoding='utf-8') == 'sentinel'
    assert not config.state_file.is_symlink()
    assert config.state_file.is_file()

    # Candidate clone preserves containment root and rejects escaping target.
    candidate = copy.deepcopy(server.State.player)
    assert candidate._stager is server.State.player._stager
    escape = config.root / 'escaped.json'
    assert candidate.save(str(escape)) is False
    assert not escape.exists()
finally:
    engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr)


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

    def test_importing_ios_queries_pulls_neither_save_staging_nor_player_state(self):
        script = '''
import sys
sys.path[:0] = sys.argv[1:3]
import ios_server.queries
forbidden = {'save_staging', 'player_state', 'capture_server', 'ffbe_state'}
leaked = sorted(forbidden & set(sys.modules))
assert not leaked, f'leaked persistence modules: {leaked}'
'''
        completed = subprocess.run(
            [sys.executable, '-B', '-c', script, str(SOURCE), str(SOURCE / 'server')],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_given_legacy_profile_when_shop_use_executes_then_keep_existing_behavior(self):
        script = '''
import json, os, re, sys, tempfile
from pathlib import Path
from unittest.mock import patch

source, server = sys.argv[1:3]
sys.path[:0] = [source, server]
os.environ['EXVIUS_ENGINE_PROFILE'] = 'legacy'
with tempfile.TemporaryDirectory(prefix='legacy-shop-use-') as td:
    root = Path(td)
    mst = root / 'mst_decoded'
    mst.mkdir(parents=True)
    server_src = '\\n'.join(p.read_text(errors='ignore') for p in Path(server).glob('*.py'))
    for name in set(re.findall(r'F_[A-Z0-9_]+\\.ndjson', server_src)):
        (mst / name).write_text('')
    (mst / 'F_UNIT_MST.ndjson').write_text('\\n'.join(json.dumps({'3HriTp6B': mid, 'aU3o2D4t': 100}) for mid in ('100000102', '100000202')))
    (mst / 'F_EQUIP_ITEM_MST.ndjson').write_text('\\n'.join(json.dumps({'J1YX9kmM': mid}) for mid in ('302000100', '404000200', '406000100', '409000100', '403046900')))
    os.environ['FFBE_DATA'] = str(root)
    os.environ['STATE_FILE'] = str(root / 'state' / 'legacy.json')
    os.environ['STATE'] = '1'
    import ffbe_pipeline as pipeline
    import ffbe_state as st
    import player_state
    from engine_profile import current_profile
    assert current_profile().replay is None

    player = player_state.PlayerState.load('')
    player.data.setdefault('orbs', {})['clsm'] = {'point': 0, 'anchor_utc': '2026-01-01T00:00:00Z'}
    player.currencies['lapis_free'] = 500
    player.dirty = True
    state_file = root / 'state' / 'legacy.json'
    assert player.save(str(state_file))
    st.State.player = player
    st.STATE_FILE = str(state_file)
    st.STATE_PERSIST = True
    st.NOTES.clear()

    row = {'8f7mxN3j': '7', 'G4L0YIB2': 'Synthetic legacy recharge'}
    point_tag, cap = player_state.ORB_FAMILIES['clsm']['tokens'][0], player_state.ORB_FAMILIES['clsm']['cap']
    body = json.dumps({'L5Nj3cKE': [{'gdR2tJI9': '21'}]})

    # Existing legacy behavior on save failure: mutates in memory, returns updated projection, no iOS note.
    saved_before = state_file.read_bytes()
    with patch.object(player_state, 'shop_mst', return_value=row), \
         patch.object(type(player), 'save', return_value=False):
        reply = pipeline.reply_pipeline({}, player_state.SHOP_USE_REQUEST, body, None, player_state.SHOP_USE_REQUEST)
    assert player.currencies['lapis_free'] == 493
    assert player.data['orbs']['clsm']['point'] == cap
    assert state_file.read_bytes() == saved_before
    assert reply['J3pAG0I5'][0]['T7sah9rc'] == '493', reply
    assert reply['3oU9Ktb7'][0][point_tag] == str(cap), reply
    assert not any('ShopUse' in n for n in st.NOTES), st.NOTES

    # Existing legacy behavior on save success: persists change cleanly.
    player.data['orbs']['clsm'] = {'point': 0, 'anchor_utc': '2026-01-01T00:00:00Z'}
    player.currencies['lapis_free'] = 500
    player.dirty = True
    assert player.save(str(state_file))
    with patch.object(player_state, 'shop_mst', return_value=row):
        reply = pipeline.reply_pipeline({}, player_state.SHOP_USE_REQUEST, body, None, player_state.SHOP_USE_REQUEST)
    assert reply['J3pAG0I5'][0]['T7sah9rc'] == '493'
    assert reply['3oU9Ktb7'][0][point_tag] == str(cap)
    reloaded = player_state.PlayerState.load(str(state_file))
    assert reloaded.currencies['lapis_free'] == 493
    assert reloaded.data['orbs']['clsm']['point'] == cap
'''
        completed = subprocess.run(
            [sys.executable, '-B', '-c', script, str(SOURCE), str(SOURCE / 'server')],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == '__main__':
    unittest.main()
