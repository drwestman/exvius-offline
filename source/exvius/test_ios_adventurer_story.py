"""BDD for iOS Adventurer Story milestone material rewards."""
from collections import Counter
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE), str(SOURCE / 'server')]

import test_ios_summons as harness
import revival_adventurer_story as adventurer_story
import revival_mail_rewards as rewards

NOW = harness.NOW


class AdventurerStoryPolicyBehavior(unittest.TestCase):
    def data(self, *, cleared=()):
        data = harness.campaign()
        rewards.initialize(data)
        data['progress'] = {'switches': {}, 'cleared_missions': list(cleared),
                            'cleared_challenges': {}, 'paid_challenges': {}}
        return data

    def test_given_production_catalogue_when_loaded_then_validate_all_40_milestones_across_seasons(self):
        entries = adventurer_story.catalogue()
        self.assertEqual(len(entries), 40)
        self.assertEqual(Counter(entry.season_id for entry in entries), {1: 29, 2: 4, 3: 3, 4: 4})
        self.assertEqual(len({entry.mission for entry in entries}), 40)
        self.assertEqual(len({entry.mail_id for entry in entries}), 40)
        for entry in entries:
            self.assertIsInstance(entry, adventurer_story.StoryMilestoneEntry)
            self.assertEqual(entry.mail_id, str(adventurer_story.MAIL_ID_BASE + int(entry.mission)))
            self.assertTrue(entry.quest)
            self.assertTrue(entry.materials)
            for kind, item_id, count in entry.materials:
                self.assertGreater(kind, 0)
                self.assertGreaterEqual(item_id, 0)
                self.assertGreater(count, 0)
        first = entries[0]
        self.assertEqual(first.mission, '1110103')
        self.assertEqual(first.quest, 'Earth Shrine - Exit')
        self.assertEqual(first.mail_id, '960001110103')
        self.assertEqual(first.materials, ((20, 290010000, 56),))
        with self.assertRaises(AttributeError):
            first.quest = 'mutated'

    def test_given_policy_module_when_imported_then_avoid_engine_state_loaders(self):
        source = (SOURCE / 'server' / 'revival_adventurer_story.py').read_text(encoding='utf-8')
        self.assertNotIn('player_state', source.replace('`player_state`', ''))
        self.assertNotIn('capture_server', source.replace('`capture_server`', ''))

    def test_given_cleared_and_uncleared_missions_when_planned_then_return_only_undelivered_cleared(self):
        entries = (
            adventurer_story.StoryMilestoneEntry('1110103', 'Earth Shrine - Exit', 1, 'Lapis', '960001110103',
                                                 ((20, 290010000, 56),)),
            adventurer_story.StoryMilestoneEntry('1110201', 'Latius Woods - North', 1, 'Lapis', '960001110201',
                                                 ((20, 290060000, 30),)),
            adventurer_story.StoryMilestoneEntry('1110202', 'Latius Woods - Central', 1, 'Lapis', '960001110202',
                                                 ((20, 290020000, 52),)),
        )
        data = self.data(cleared=('1110103', '1110201', '9999999'))
        data[adventurer_story.RECEIPTS_KEY] = {'1110103': True}
        before = copy.deepcopy(data)
        planned = adventurer_story.plan(data, entries=entries)
        self.assertEqual([entry.mission for entry in planned], ['1110201'])
        self.assertEqual(data, before)
        empty = self.data(cleared=())
        self.assertEqual(adventurer_story.plan(empty, entries=entries), ())
        uninit = harness.campaign()
        uninit['progress'] = {'cleared_missions': ['1110103']}
        self.assertEqual(adventurer_story.plan(uninit, entries=entries), ())

    def test_given_malformed_or_duplicate_catalogue_when_loaded_then_fail_visibly(self):
        valid_milestone = {
            'mission': '1110103',
            'quest': 'Earth Shrine - Exit',
            'materials': [{'kind': 20, 'id': '290010000', 'count': 56}],
        }
        bad_docs = (
            '[]',
            '{}',
            '{"seasons":[]}',
            '{"seasons":["bad"]}',
            json.dumps({'seasons': [{'id': 0, 'name': 'Lapis', 'milestones': [valid_milestone]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': '', 'milestones': [valid_milestone]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis', 'milestones': []}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis', 'milestones': [{'mission': '1110103', 'quest': 'A'}]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [dict(valid_milestone, mission='01110103')]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [dict(valid_milestone, mission=1110103)]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [dict(valid_milestone, quest='   ')]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [dict(valid_milestone, materials='bad')]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [dict(valid_milestone, materials=[{'kind': 0, 'id': '290010000', 'count': 1}])]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [dict(valid_milestone, materials=[{'kind': 20, 'id': '0', 'count': 1}])]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [dict(valid_milestone, materials=[{'kind': 20, 'id': '0290010000', 'count': 1}])]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [dict(valid_milestone, materials=[{'kind': 20, 'id': '290010000', 'count': 0}])]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [dict(valid_milestone, materials=[{'kind': True, 'id': '290010000', 'count': 1}])]}]}),
            json.dumps({'seasons': [{'id': 1, 'name': 'Lapis',
                                     'milestones': [valid_milestone, dict(valid_milestone, quest='Duplicate')]}]}),
        )
        with tempfile.TemporaryDirectory() as folder:
            for idx, text in enumerate(bad_docs):
                path = Path(folder) / f'bad_{idx}.json'
                path.write_text(text, encoding='utf-8')
                with self.subTest(text=text), self.assertRaisesRegex(ValueError, 'Adventurer Story metadata'):
                    adventurer_story.catalogue(path=path)

    def test_given_malformed_receipts_when_read_or_planned_then_reject_without_mutation(self):
        for bad in ([], 'bad', {'': True}, {'01110103': True}, {'0': True}, {'1110103': 1}, {'1110103': 'true'}):
            uninit = harness.campaign()
            uninit[adventurer_story.RECEIPTS_KEY] = bad
            before = copy.deepcopy(uninit)
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'Adventurer Story receipts'):
                adventurer_story.plan(uninit)
            self.assertEqual(uninit, before)

    def test_given_adventurer_story_setting_when_initialized_then_default_enabled_and_accept_v1_omitted_key(self):
        data = self.data(cleared=('1110103',))
        self.assertTrue(data['ios_mail_rewards']['settings']['adventurer_story_rewards'])
        self.assertTrue(adventurer_story.is_enabled(data))
        self.assertEqual([e.mission for e in adventurer_story.plan(data)], ['1110103'])

        disabled = harness.campaign()
        rewards.initialize(disabled, environ={'EXVIUS_ADVENTURER_STORY_REWARDS': '0'})
        disabled['progress'] = {'cleared_missions': ['1110103']}
        self.assertFalse(disabled['ios_mail_rewards']['settings']['adventurer_story_rewards'])
        self.assertFalse(adventurer_story.is_enabled(disabled))
        self.assertEqual(adventurer_story.plan(disabled), ())

        legacy_v1 = self.data(cleared=('1110103',))
        legacy_v1['ios_mail_rewards']['settings'].pop('adventurer_story_rewards')
        before = copy.deepcopy(legacy_v1)
        with patch.dict(os.environ, {'EXVIUS_ADVENTURER_STORY_REWARDS': '0'}):
            self.assertIsNotNone(rewards.read_state(legacy_v1))
            self.assertTrue(adventurer_story.is_enabled(legacy_v1))
            self.assertEqual([e.mission for e in adventurer_story.plan(legacy_v1)], ['1110103'])
        self.assertEqual(legacy_v1, before)

        bad = self.data()
        bad['ios_mail_rewards']['settings']['adventurer_story_rewards'] = 'yes'
        with self.assertRaisesRegex(ValueError, 'Invalid iOS mail'):
            rewards.read_state(bad)

    def test_given_injected_channel_when_staged_then_validate_without_globals_or_io(self):
        from revival_mail_commands import AdventurerStoryChannel
        entry = adventurer_story.StoryMilestoneEntry(
            '1110103', 'Earth Shrine - Exit', 1, 'Lapis', '960001110103', ((20, 290010000, 56),)
        )

        class _FakeCandidate:
            def __init__(self):
                self.data = {}
                self.delivered = []
                self.dirty = False

            def _can_credit(self, row):
                return row == {'kind': 20, 'id': 290010000, 'count': 56}

            def deliver_mail(self, title, items, **kwargs):
                rec = {'title': title, 'items': items, **kwargs}
                self.delivered.append(rec)
                return rec

        channel = AdventurerStoryChannel(
            catalogue_loader=lambda: (entry,),
            item_serializer=lambda items: '20:290010000:56',
        )
        candidate = _FakeCandidate()
        occupied = set()
        channel.stage(candidate, (entry,), occupied, NOW)
        self.assertEqual(len(candidate.delivered), 1)
        self.assertEqual(candidate.delivered[0]['title'], 'Adventurer Story: Earth Shrine - Exit')
        self.assertEqual(candidate.delivered[0]['mail_id'], '960001110103')
        self.assertEqual(candidate.delivered[0]['send_date'], NOW.strftime('%Y-%m-%d %H:%M:%S'))
        self.assertNotIn('ios_reward_key', candidate.delivered[0])
        self.assertTrue(candidate.data[adventurer_story.RECEIPTS_KEY]['1110103'])
        self.assertIn('960001110103', occupied)
        self.assertTrue(candidate.dirty)

        guarded = AdventurerStoryChannel(
            catalogue_loader=lambda: (_ for _ in ()).throw(AssertionError('should not load')),
            item_serializer=lambda items: (_ for _ in ()).throw(AssertionError('should not serialize')),
        )
        guarded.stage(candidate, (), occupied, NOW)


class AdventurerStoryIntegration(unittest.TestCase):
    setUp = harness.ReplaySummonIntegration.setUp
    prepared_data = harness.ReplaySummonIntegration.prepared_data
    child = harness.ReplaySummonIntegration.child

    def _write_story_masters(self, masters):
        harness.ReplaySummonIntegration.write_masters(self, masters)
        item_ids = sorted({
            str(item_id)
            for entry in adventurer_story.catalogue()
            for kind, item_id, _count in entry.materials
            if kind == 20
        })
        item_path = masters / 'F_ITEM_MST.ndjson'
        existing = item_path.read_text(encoding='utf-8').splitlines() if item_path.exists() else []
        existing_ids = {json.loads(line)['tL6G9egd'] for line in existing if line.strip()}
        with item_path.open('a', encoding='utf-8') as fh:
            for item_id in item_ids:
                if item_id not in existing_ids:
                    fh.write('\n' + json.dumps({'tL6G9egd': item_id, '5Y5mJ6vN': f'Mat {item_id}'}))
        (masters / 'F_MISSION_MST.ndjson').write_text(
            '\n'.join(json.dumps({'qo3PECw6': mid, 'gQR24kST': '1', 'B6H34Mea': '0', '8xi6Xvyk': '1'})
                      for mid in ('1110103', '1110201', '1110301')),
            encoding='utf-8',
        )

    def _run_story_engine(self, body, *, env=None):
        static, _ = self.prepared_data()
        self._write_story_masters(static / 'mst_decoded')
        merged_env = {'EXVIUS_FREE_EVENT_UNITS': '0'}
        if env:
            merged_env.update(env)
        script = '''
import sys, copy, json
from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
sys.path[:0] = sys.argv[1:3]
sys.path.insert(0, str(Path(sys.argv[1]) / 'exvius'))
from ios_server.config import Configuration
from ios_server.engine import Engine
from local_game import LocalGame
import ffbe_crypto as crypto
import revival_adventurer_story as adventurer_story
import revival_mail_rewards as rewards
from test_ios_summons import NOW
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config)
server = engine.initialize()
endpoints = json.loads((Path(sys.argv[2]) / 'endpoints.json').read_text())['by_class']
def request(name, payload=None, *, allow_empty=False):
    endpoint = endpoints[name]
    key = crypto.key16(endpoint['encode_key'])
    envelope = {'TEAYk6R1': {'z5hB3P01': endpoint['request_id'], 'ytHoz4E2': '1', '9K0Pzcpd': '1167'},
                't7n6cVWf': {'qrVcDe48': crypto.cbc_encrypt(key, json.dumps(payload or {}).encode(), double_pad=True)}}
    response = LocalGame.request(engine, 'POST', endpoint['url'], json.dumps(envelope))
    assert response.status == 200, (response.status, response.body)
    encoded = json.loads(response.body)['t7n6cVWf']['qrVcDe48']
    if not encoded:
        assert allow_empty, response.body
        return None
    raw = crypto.cbc_decrypt(key, encoded)
    if raw and 1 <= raw[-1] <= 16 and raw[-raw[-1]:] == bytes([raw[-1]]) * raw[-1]:
        raw = raw[:-raw[-1]]
    return json.loads(raw)
try:
    with patch('revival_campaign.datetime') as dt, patch('revival_mail_rewards.clock', return_value=NOW), patch('revival_daily.clock', return_value=NOW):
        dt.now.return_value = NOW
        request('InitializeRequest')
    player = server.State.player
''' + '\n'.join('    ' + line for line in body.splitlines()) + '''
finally:
    engine.close()
'''
        result = self.child(script, str(self.config.root), str(self.config.data), env=merged_env)
        self.assertEqual(result.returncode, 0, result.stdout[-7000:] + result.stderr)

    def test_given_newly_cleared_story_milestone_when_mission_settled_then_deliver_atomically_to_mailbox(self):
        self._run_story_engine('''
from exvius_repeat import observe_load
from ffbe_config import RESULT_TAG
from player_state import PlayerState
assert 'exvius_adventurer_story_rewards' not in player.data
observe_load({'wbet57nF': []}, '1110103', True)
player.save(str(config.state_file))
victory = {'jQsE54Iz': [{'qo3PECw6': '1110103'}],
           RESULT_TAG: [{'S4U09svH': '0', 'Wdi3MAs2': '0'}],
           '2urzfX6d': [{'69ieJGhD': '1:111010307:2'}]}
with patch('revival_mail_rewards.clock', return_value=NOW):
    request('MissionEndRequest', victory)
assert '1110103' in player.data['progress']['cleared_missions']
assert player.data['exvius_adventurer_story_rewards'] == {'1110103': True}
mail = next(m for m in player.mailbox if m['mail_id'] == '960001110103')
assert mail['title'] == 'Adventurer Story: Earth Shrine - Exit'
assert mail['send_date'] == NOW.strftime('%Y-%m-%d %H:%M:%S')
assert 'ios_reward_key' not in mail
box = request('MailListRequest')
row = next(r for r in box['qja26wHb'] if r['ynP26rjD'] == '960001110103')
assert row['fbcj5Aq9'] == 'Adventurer Story: Earth Shrine - Exit'
assert row['7iJpH5zZ'] == '20:290010000:56'
# Saved atomically to disk.
reloaded = PlayerState.load(str(config.state_file))
assert reloaded.data['exvius_adventurer_story_rewards'] == {'1110103': True}
assert any(m['mail_id'] == '960001110103' for m in reloaded.mailbox)
# Defeat on another milestone must not deliver.
observe_load({'wbet57nF': []}, '1110201', True)
player.save(str(config.state_file))
defeat = {'jQsE54Iz': [{'qo3PECw6': '1110201'}],
          RESULT_TAG: [{'S4U09svH': '1', 'Wdi3MAs2': '0'}]}
request('MissionEndRequest', defeat)
assert '1110201' not in player.data['exvius_adventurer_story_rewards']
assert not any(m['mail_id'] == '960001110201' for m in player.mailbox)
''')

    def test_given_existing_v1_save_with_cleared_missions_when_synced_then_deliver_retroactively_and_idempotently(self):
        self._run_story_engine('''
from player_state import PlayerState
player.data['ios_mail_rewards']['settings'].pop('adventurer_story_rewards')
prior_issued = copy.deepcopy(player.data['ios_mail_rewards']['issued'])
cleared = ['1110103', '1110201', '1110301', '11610605']
player.data['progress']['cleared_missions'] = list(cleared)
player.dirty = True
player.save(str(config.state_file))
with patch.object(rewards, 'clock', return_value=NOW):
    request('RoutineHomeUpdateRequest')
assert 'adventurer_story_rewards' not in player.data['ios_mail_rewards']['settings']
assert player.data['ios_mail_rewards']['issued'] == prior_issued
assert player.data['exvius_adventurer_story_rewards'] == {m: True for m in cleared}
expected_ids = {str(adventurer_story.MAIL_ID_BASE + int(m)) for m in cleared}
story_mails = [m for m in player.mailbox if m['mail_id'] in expected_ids]
assert len(story_mails) == len(cleared)
# Uncleared milestones were not delivered.
assert not any(m['mail_id'] == '960001110202' for m in player.mailbox)
# Repeated sync is byte-identical.
before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
with patch.object(rewards, 'clock', return_value=NOW):
    request('RoutineHomeUpdateRequest')
assert player.data == before and config.state_file.read_bytes() == saved
# Claim 1110103 (materials) and 1110301 (Gil), leaving 1110201 & 11610605 unclaimed.
gil_before = player.currencies['gil']
request('MailReceiptRequest', {'rStH7od8': [{'gSEN0jb7': '1', 'Qe02W7rX': '960001110103:2,960001110301:2'}]})
assert player.item_count(20, 290010000) == 56
assert player.currencies['gil'] == gil_before + 17500
# Delete received mails, reload from disk, advance clock 1 week, and re-sync.
request('MailReceiptRequest', {'rStH7od8': [{'gSEN0jb7': '3'}]})
assert '960001110103' not in {m['mail_id'] for m in player.mailbox}
assert '960001110301' not in {m['mail_id'] for m in player.mailbox}
assert '960001110201' in {m['mail_id'] for m in player.mailbox}
player.data = PlayerState.load(str(config.state_file)).data
with patch.object(rewards, 'clock', return_value=NOW + timedelta(weeks=1)):
    request('RoutineHomeUpdateRequest')
# Neither claimed milestone reissues, and unclaimed 960001110201 does not block weekly sync.
assert '960001110103' not in {m['mail_id'] for m in player.mailbox}
assert '960001110301' not in {m['mail_id'] for m in player.mailbox}
assert '960001110201' in {m['mail_id'] for m in player.mailbox}
assert len([m for m in player.mailbox if m['title'] == 'Weekly Summon Gift']) == 2
assert player.item_count(20, 290010000) == 56
assert player.currencies['gil'] == gil_before + 17500
# Retroactive delivery also triggers on InitializeRequest for additional cleared missions.
player.data['progress']['cleared_missions'].append('1110202')
player.dirty = True
player.save(str(config.state_file))
with patch.object(rewards, 'clock', return_value=NOW + timedelta(weeks=1)):
    request('InitializeRequest')
assert player.data['exvius_adventurer_story_rewards'].get('1110202') is True
assert any(m['mail_id'] == '960001110202' for m in player.mailbox)
''')

    def test_given_invalid_attachment_collision_or_save_failure_when_syncing_then_rollback_atomically(self):
        self._run_story_engine('''
from revival_mail_commands import AdventurerStoryChannel, RewardMailChannel, synchronize
player.data['progress']['cleared_missions'] = ['1110103']
player.dirty = True
player.save(str(config.state_file))
before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
# Invalid / unsupported attachments fail atomically before publishing weekly or story mail.
for bad_materials in (((20, 999999999, 1),), ((51, 1, 1),)):
    bad_entry = adventurer_story.StoryMilestoneEntry(
        '1110103', 'Earth Shrine - Exit', 1, 'Lapis', '960001110103', bad_materials
    )
    ch = AdventurerStoryChannel(catalogue_loader=lambda e=bad_entry: (e,))
    try:
        synchronize(server.State, config.state_file, now=NOW + timedelta(weeks=1),
                    channels=(RewardMailChannel(), ch))
    except ValueError:
        pass
    else:
        raise AssertionError('unsupported Adventurer Story attachment accepted')
    assert player.data == before and config.state_file.read_bytes() == saved
# Save failure rolls back both weekly and Adventurer Story channels.
with patch.object(type(player), 'save', return_value=False):
    try:
        synchronize(server.State, config.state_file, now=NOW + timedelta(weeks=1))
    except OSError:
        pass
    else:
        raise AssertionError('save failure hidden')
assert player.data == before and config.state_file.read_bytes() == saved
# Undelivered mail_id colliding with an existing inbox entry fails and rolls back atomically.
player.deliver_mail('Blocker', [], mail_id='960001110103')
player.dirty = True
player.save(str(config.state_file))
before_col, saved_col = copy.deepcopy(player.data), config.state_file.read_bytes()
try:
    synchronize(server.State, config.state_file, now=NOW + timedelta(weeks=1))
except ValueError:
    pass
else:
    raise AssertionError('colliding Adventurer Story mail_id accepted')
assert player.data == before_col and config.state_file.read_bytes() == saved_col
''')

    def test_given_disabled_or_non_live_campaign_when_syncing_or_clearing_then_grant_no_story_rewards(self):
        self._run_story_engine('''
from exvius_repeat import observe_load
from ffbe_config import RESULT_TAG
from revival_mail_commands import synchronize, synchronize_story_for_reply
assert not player.data['ios_mail_rewards']['settings']['adventurer_story_rewards']
assert 'exvius_adventurer_story_rewards' not in player.data
observe_load({'wbet57nF': []}, '1110103', True)
player.save(str(config.state_file))
victory = {'jQsE54Iz': [{'qo3PECw6': '1110103'}],
           RESULT_TAG: [{'S4U09svH': '0', 'Wdi3MAs2': '0'}],
           '2urzfX6d': [{'69ieJGhD': '1:111010307:2'}]}
request('MissionEndRequest', victory)
assert '1110103' in player.data['progress']['cleared_missions']
assert 'exvius_adventurer_story_rewards' not in player.data
assert not any(m['mail_id'] == '960001110103' for m in player.mailbox)
with patch.object(rewards, 'clock', return_value=NOW):
    request('RoutineHomeUpdateRequest')
assert 'exvius_adventurer_story_rewards' not in player.data
assert not any(m['mail_id'] == '960001110103' for m in player.mailbox)
# Frozen and ephemeral modes also refuse delivery even when enabled.
player.data['ios_mail_rewards']['settings']['adventurer_story_rewards'] = True
player.dirty = True
player.save(str(config.state_file))
before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
for mode in ('frozen', 'ephemeral'):
    player.mode = mode
    assert not synchronize(server.State, config.state_file, now=NOW + timedelta(weeks=1))
    synchronize_story_for_reply({RESULT_TAG: [{}]}, 'x5Unqg2d', server.State, config.state_file, mid='1110103')
    assert player.data == before and config.state_file.read_bytes() == saved
player.mode = 'live'
''', env={'EXVIUS_ADVENTURER_STORY_REWARDS': '0'})

    def test_given_pending_or_corrupt_story_state_when_listing_or_diagnosing_then_stay_read_only(self):
        self._run_story_engine('''
from ios_server.queries import status, doctor, rotation
# Pending cleared milestone: MailListRequest and diagnostics must remain strictly read-only.
player.data['progress']['cleared_missions'] = ['1110103']
player.dirty = True
player.save(str(config.state_file))
before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
box = request('MailListRequest')
assert not any(r['ynP26rjD'] == '960001110103' for r in box['qja26wHb'])
assert player.data == before and config.state_file.read_bytes() == saved
assert not status(config).get('error')
report = doctor(config)
assert report['adventurer_story_milestone_count'] == 40
assert not report.get('error')
rotation(config, now=NOW)
assert player.data == before and config.state_file.read_bytes() == saved
# Corrupt receipts on initialized save.
player.data['exvius_adventurer_story_rewards'] = {'01110103': True}
player.dirty = True
player.save(str(config.state_file))
saved_bad = config.state_file.read_bytes()
assert 'error' in status(config)
assert not doctor(config)['ok']
try:
    rotation(config, now=NOW)
except ValueError:
    pass
else:
    raise AssertionError('corrupt Adventurer Story receipts accepted')
from revival_mail_commands import receipt
try:
    receipt({}, json.dumps({'rStH7od8': [{'gSEN0jb7': '3'}]}))
except ValueError:
    pass
else:
    raise AssertionError('corrupt Adventurer Story receipts accepted in receipt()')
assert config.state_file.read_bytes() == saved_bad
# Corrupt receipts on uninitialized save.
player.data.pop('ios_mail_rewards', None)
player.data.pop('ios_revival', None)
player.save(str(config.state_file))
saved_uninit = config.state_file.read_bytes()
assert 'error' in status(config)
assert not doctor(config)['ok']
assert config.state_file.read_bytes() == saved_uninit
# Corrupt catalogue reported read-only without masking save errors.
with patch.object(adventurer_story, 'catalogue', side_effect=ValueError('Invalid pinned Adventurer Story metadata: bad')):
    report = doctor(config)
    assert not report['ok'] and 'Invalid iOS' in report['error'], report
player.data.pop('exvius_adventurer_story_rewards', None)
player.data['mailbox'] = [m for m in player.mailbox if 'ios_reward_key' not in m]
player.save(str(config.state_file))
saved_clean = config.state_file.read_bytes()
with patch.object(adventurer_story, 'catalogue', side_effect=ValueError('Invalid pinned Adventurer Story metadata: bad')):
    report = doctor(config)
    assert not report['ok'] and 'Adventurer Story metadata' in report['error'], report
assert config.state_file.read_bytes() == saved_clean
''')

    def test_given_diagnostics_process_when_running_status_and_doctor_then_never_import_engine_loaders(self):
        static, _ = self.prepared_data()
        self._write_story_masters(static / 'mst_decoded')
        result = self.child('''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.queries import status, doctor
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
status(config)
report = doctor(config)
assert report['adventurer_story_milestone_count'] == 40
assert 'player_state' not in sys.modules
assert 'capture_server' not in sys.modules
''', str(self.config.root), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout[-7000:] + result.stderr)


if __name__ == '__main__':
    unittest.main()
