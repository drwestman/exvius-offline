"""BDD for iOS arena policy, durable commands, and encrypted native requests."""
import copy
from datetime import datetime, timedelta, timezone
import json
import unittest

import test_ios_summons as harness
import revival_friends
import revival_arena as arena

NOW = harness.NOW

FLOW = '''
import revival_arena as arena
from player_state import PlayerState
def enter():
    return request('RbEntryRequest')
def selection(entry, *, all_orbs=False):
    target = entry['Tr9m32i1'][0]['TI6deE8P'].split(',')[0].split(':')[0]
    node = dict(entry['yT12twnc'][0], Q03VHyjm='1' if all_orbs else '0')
    return {'yT12twnc': [node], 'N7Bd3IuL': [{'fP8Nv0KZ': target}]}
def report(req, *, win=True, retire=False):
    active = player.data['exvius_arena']['active']
    req = copy.deepcopy(req)
    req['g3JFd0y7'] = [{
        'GA1D6XIC': ','.join(mid + ':' + iid + (':1:0' if win else ':0:1') for iid, mid in active['own'].items()),
        'Pch7J9Ty': ','.join(mid + ':' + iid + (':0:1' if win else ':1:0') for iid, mid in active['members'].items()),
        '3S8pMym0': '100', 'bB69ZWQY': '0', 'z8uj9TAU': '1', 'g9t7dBCH': '1' if retire else '0'}]
    return req
'''


class ArenaPolicyBehavior(unittest.TestCase):
    def data(self):
        data = harness.campaign()
        revival_friends.initialize(data, yaml_friends=[])
        return data

    def test_given_history_when_selecting_season_then_use_started_season_and_last_after_history(self):
        rows = [{'6Z9DxQFf': '0', 'VjJQ51uG': '2016-01-01 00:00:00'},
                {'6Z9DxQFf': '1', 'VjJQ51uG': '2016-12-15 04:00:00'},
                {'6Z9DxQFf': '2', 'VjJQ51uG': '2016-12-22 04:00:00'}]
        self.assertEqual(arena.select_season(rows, '2016-12-16'), '1')
        self.assertEqual(arena.select_season(rows, None), '2')

    def test_given_saved_crowd_when_scores_grow_then_keep_rng_and_campaign_unchanged(self):
        import random
        data = self.data()
        before, rng = copy.deepcopy(data), random.getstate()
        first = arena.Ladder(data, NOW)
        second = arena.Ladder(data, NOW + timedelta(days=3))
        for fid in first.directory.ids():
            self.assertGreaterEqual(second.points(fid), first.points(fid))
        self.assertEqual(first.rank_of(0), 201)
        self.assertEqual(second.rank_of(100000), 1)
        self.assertEqual(data, before)
        self.assertEqual(random.getstate(), rng)

    def test_given_dst_when_scores_finish_then_use_actual_elapsed_week_seconds(self):
        data = self.data()
        for moment in (datetime(2027, 3, 8, 4, tzinfo=timezone.utc),
                       datetime(2026, 10, 26, 3, tzinfo=timezone.utc)):
            ladder = arena.Ladder(data, moment)
            end = ladder.week.ends.astimezone(timezone.utc) - timedelta(microseconds=1)
            final = arena.Ladder(data, end)
            self.assertEqual(final.week.number, ladder.week.number)
            self.assertGreater(max(final.points(fid) for fid in final.directory.ids()), 10000)

    def test_given_local_rank_when_mapped_to_global_scale_then_choose_original_brackets(self):
        self.assertEqual(arena.placement(1, 201), 1493)
        self.assertEqual(arena.placement(2, 201), 2986)
        self.assertEqual(arena.placement(201, 201), 300000)

    def test_given_corrupt_week_or_settings_when_read_then_fail_without_repair(self):
        data = self.data()
        data['exvius_arena'] = {'ladder': {'version': 1, 'top_score': 12000, 'rivals': 5}}
        data['exvius_arena'].update(week=44, week_starts='broken', week_ends='2026-11-16T03:00:00+00:00')
        before = copy.deepcopy(data)
        with self.assertRaisesRegex(ValueError, 'Invalid iOS arena week'):
            arena.for_model(data, data['exvius_arena'], NOW)
        self.assertEqual(before, data)
        data['exvius_arena']['ladder']['version'] = 99
        before = copy.deepcopy(data)
        with self.assertRaisesRegex(ValueError, 'Invalid iOS arena ladder'):
            arena.Ladder(data, NOW)
        self.assertEqual(before, data)

    def test_given_ladder_when_reusing_standings_snapshot_then_keep_parity_immutability_and_one_score_bound(self):
        from dataclasses import FrozenInstanceError
        from unittest.mock import patch
        data = self.data()
        ladder = arena.Ladder(data, NOW)
        oracle = arena.Ladder(data, NOW)
        user = {'id': '777', 'name': 'Rain', 'unit': '100000115', 'unit_level': 80, 'rank': 50}
        fake_friend = lambda fid: {'friend_id': fid, 'display_name': f'Friend:{fid}', 'rank': 40,
                                   'emblem_id': '1', 'unit': {'master_id': '100000115', 'level': 80}}
        with patch.object(ladder, 'points', wraps=ladder.points) as points_spy, \
             patch.object(ladder.directory, 'by_id', side_effect=fake_friend), \
             patch.object(oracle.directory, 'by_id', side_effect=fake_friend):
            first_list = ladder.standings(500)
            self.assertIsInstance(first_list, list)
            self.assertEqual(first_list, oracle.standings(500))
            self.assertEqual(points_spy.call_count, 200)
            self.assertIsInstance(ladder._snapshot, arena._StandingsSnapshot)
            self.assertEqual(ladder._snapshot.own_points, 500)
            self.assertIsInstance(ladder._snapshot.rows, tuple)
            first_list.pop()
            self.assertEqual(ladder.rank_of(500), oracle.rank_of(500))
            self.assertEqual(ladder.ranking_entries(500, user), oracle.ranking_entries(500, user))
            self.assertEqual(points_spy.call_count, 200)
            with self.assertRaises(FrozenInstanceError):
                ladder._snapshot.own_points = 999
            neg_list = ladder.standings(-1)
            self.assertEqual(neg_list, oracle.standings(-1))
            self.assertEqual(ladder._snapshot.own_points, -1)
            self.assertEqual(points_spy.call_count, 400)
        for bad in (True, False, '500', 500.0):
            with self.assertRaises(TypeError):
                ladder.standings(bad)
            with self.assertRaises(TypeError):
                ladder.rank_of(bad)


class ArenaIntegration(unittest.TestCase):
    setUp = harness.ReplaySummonIntegration.setUp
    prepared_data = harness.ReplaySummonIntegration.prepared_data
    child = harness.ReplaySummonIntegration.child
    run_engine = harness.ReplaySummonIntegration.run_engine
    extra_units = [('100000115', 5), ('100000215', 5), ('203000205', 5),
                   ('204000115', 5), ('206000905', 5)]

    def write_masters(self, masters):
        harness.ReplaySummonIntegration.write_masters(self, masters)
        def table(name, rows):
            (masters / (name + '.ndjson')).write_text('\n'.join(json.dumps(row) for row in rows))
        table('F_RB_SS_MST', [{'6Z9DxQFf': str(sid), 'VjJQ51uG': start, 'uo0xmn8b': '',
                              'dJ1g6p8h': '50:1:20,50:1:20,50:1:20,50:1:20,50:1:20'}
                             for sid, start in ((1, '2016-12-15 04:00:00'), (2, '2017-01-05 04:00:00'))])
        table('F_RB_SS_REWARD_MST', [{'6Z9DxQFf': str(sid), 'vs48LZrt': '0', 'ip94Nqb7': low,
                                     'XM4Ca3PF': high, 'dX6cor8j': '50:1:' + count}
                                    for sid in (1, 2) for low, high, count in
                                    (('1', '3000', '100'), ('3001', '300000', '10'))])
        table('F_RB_AI_PATTERN_MST', [{'UE3vKA5y': '1', 'ixDq7yJ8': '100'}])
        table('F_RB_TRADE_BOARD_MST', [{'6m4Rn5jd': '1', 'dX6cor8j': '50:1:20'}])
        table('F_RB_TRADE_BOARD_PIECE_MST', [
            {'AyCR5h7s': '11', '6m4Rn5jd': '1', 'pgS67dFz': '0', '1XRtI2d9': '0:0',
             '3h9XCMqj': '12', 'mRY52Tib': '1', 'i9w6ZCFM': '50:1:20'},
            {'AyCR5h7s': '12', '6m4Rn5jd': '1', 'pgS67dFz': '1', '1XRtI2d9': '1:0',
             '3h9XCMqj': '11', 'mRY52Tib': '2', 'i9w6ZCFM': '50:1:5'}])

    def test_given_native_entry_when_retried_then_initialize_once_and_rank_without_writes(self):
        self.run_engine('''
import revival_arena as arena
with patch.object(arena, 'clock', return_value=NOW):
    entered = request('RbEntryRequest')
    assert entered['yT12twnc'][0]['S3rek7hC'] == '1'
    candidates = entered['Tr9m32i1'][0]['TI6deE8P'].split(',')
    assert len(candidates) == 5, candidates
    assert all(50 <= int(row.split(':')[7]) <= 150 for row in candidates)
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    request('RbEntryRequest')
    payload = {'yT12twnc': entered['yT12twnc'], 'e7n2P5IJ': [{'3HbFrqo5': '1'}]}
    ranking = request('RbRankingRequest', payload)['YQN6zx3R'][0]['CLg9j1sh'].split(',')
    assert len(ranking) == 101
    request('RbReStartRequest', payload)
    assert player.data == before and config.state_file.read_bytes() == saved
with patch.object(arena, 'clock', return_value=NOW + timedelta(seconds=599)):
    same = request('RbEntryRequest')['Tr9m32i1'][0]['TI6deE8P'].split(',')
    assert [r.split(':')[0] for r in same] == [r.split(':')[0] for r in candidates]
with patch.object(arena, 'clock', return_value=NOW + timedelta(seconds=600)):
    changed = request('RbEntryRequest')['Tr9m32i1'][0]['TI6deE8P'].split(',')
    assert [r.split(':')[0] for r in changed] != [r.split(':')[0] for r in candidates]
    assert config.state_file.read_bytes() == saved
''')

    def test_given_full_rival_when_matching_starting_and_finishing_then_charge_and_credit_once(self):
        self.run_engine(FLOW + '''
with patch.object(arena, 'clock', return_value=NOW):
    entered = enter()
    req = selection(entered)
    before = player.orb_view('clsm')[0]
    match = request('RbMatchingRequest', req)
    packed = match['DW0rgk3C'][0]['Jc4udh7x']
    assert len(packed.split(';')) == 5, packed
    assert all(len(row.split(':')) == 18 for row in packed.split(';'))
    saved = config.state_file.read_bytes()
    again = request('RbMatchingRequest', req)
    assert again['DW0rgk3C'] == match['DW0rgk3C']
    assert config.state_file.read_bytes() == saved
    request('RbStartRequest', req)
    assert player.orb_view('clsm')[0] == before - 1
    active = copy.deepcopy(player.data['exvius_arena']['active'])
    request('RbStartRequest', req)
    assert player.orb_view('clsm')[0] == before - 1
    assert player.data['exvius_arena']['active'] == active
    result_req = report(req)
    done = request('RbEndRequest', result_req)['g3JFd0y7'][0]
    assert done['2q7sZreS'] == '1'
    assert int(done['42GLsTok'].split(',')[1]) == active['rate']
    assert int(done['PDi5wos8'].split(',')[1]) > 0
    assert player.archive_value('ARENA_WIN_CNT') == 1
    player.data = PlayerState.load(str(config.state_file)).data
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    assert request('RbEndRequest', result_req)['g3JFd0y7'][0] == done
    assert player.data == before and config.state_file.read_bytes() == saved
''')

    def test_given_all_orbs_when_winning_or_losing_then_keep_original_reservation_rules(self):
        self.run_engine(FLOW + '''
with patch.object(arena, 'clock', return_value=NOW):
    fresh = copy.deepcopy(player.data)
    for win in (True, False):
        player.data = copy.deepcopy(fresh)
        entered = enter()
        req = selection(entered, all_orbs=True)
        request('RbMatchingRequest', req)
        before = player.orb_view('clsm')[0]
        request('RbStartRequest', req)
        rate = player.data['exvius_arena']['active']['rate']
        assert player.orb_view('clsm')[0] == 0
        done = request('RbEndRequest', report(req, win=win))['g3JFd0y7'][0]
        used = before if win else 1
        assert player.orb_view('clsm')[0] == before - used
        assert int(done['42GLsTok'].split(',')[1]) == (rate * used if win else 10)
        assert player.data['exvius_arena']['daily'] == {'2026-11-09': used}
        assert player.data['exvius_arena']['user']['5svT7qLR'] == ('1' if win else '0')
''')

    def test_given_pending_battle_when_week_changes_then_resume_snapshot_and_roll_only_after_settlement(self):
        self.run_engine(FLOW + '''
with patch.object(arena, 'clock', return_value=NOW):
    entered = enter()
    req = selection(entered)
    request('RbMatchingRequest', req)
    request('RbStartRequest', req)
    active = copy.deepcopy(player.data['exvius_arena']['active'])
    old_week = player.data['exvius_arena']['week']
    result_req = report(req)
    orbs = player.orb_view('clsm')[0]
player.data = PlayerState.load(str(config.state_file)).data
with patch.object(arena, 'clock', return_value=NOW + timedelta(weeks=3)):
    old = enter()
    assert old['yT12twnc'][0]['S3rek7hC'] == '1'
    assert player.data['exvius_arena']['week'] == old_week
    assert player.data['exvius_arena']['active'] == active
    resumed = request('RbReStartRequest', req)
    assert resumed['DW0rgk3C'][0]['Jc4udh7x'] == active['rival']
    assert player.orb_view('clsm')[0] == orbs
    request('RbEndRequest', result_req)
    points = int(player.data['exvius_arena']['user']['UbQ26oH4'])
    rolled = enter()
    assert rolled['yT12twnc'][0]['S3rek7hC'] == '2'
    assert player.data['exvius_arena']['week'] == old_week + 3
    assert player.data['exvius_arena']['user']['UbQ26oH4'] == '0'
    assert player.data['exvius_arena']['last_week_result']['points'] == points
''')

    def test_given_played_week_when_away_for_weeks_then_pay_original_placement_once_on_entry(self):
        self.run_engine(FLOW + '''
with patch.object(arena, 'clock', return_value=NOW):
    entered = enter()
    player.data['exvius_arena']['user']['UbQ26oH4'] = '20000'
    player.dirty = True
    player.save(str(config.state_file))
    old = copy.deepcopy(player.data['exvius_arena'])
baseline = player.currencies['lapis_free']
with patch.object(arena, 'clock', return_value=NOW + timedelta(weeks=4)):
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    ranking_req = {'yT12twnc': entered['yT12twnc'], 'e7n2P5IJ': [{'3HbFrqo5': '1'}]}
    request('RbRankingRequest', ranking_req)
    request('RbReStartRequest', ranking_req)
    assert player.data == before and config.state_file.read_bytes() == saved
    enter()
    assert player.currencies['lapis_free'] == baseline + 500
    rolled = player.data['exvius_arena']
    assert rolled['ladder_last_paid'] == old['week']
    assert rolled['last_week_result']['rank'] == 1
    assert rolled['lifetime_points'] == 20000
    assert rolled['user']['UbQ26oH4'] == '0'
    assert len([m for m in player.mailbox if m['title'] == 'Arena Weekly Ranking']) == 1
    player.data = PlayerState.load(str(config.state_file)).data
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    enter()
    assert player.data == before and config.state_file.read_bytes() == saved
with patch.object(arena, 'clock', return_value=NOW + timedelta(weeks=20)):
    enter()
    assert player.currencies['lapis_free'] == baseline + 500
''')

    def test_given_save_failure_when_entering_starting_or_finishing_then_publish_no_partial_campaign(self):
        self.run_engine(FLOW + '''
from exvius_actions_arena import rb_entry
from exvius_arena import start, end
def fails(callback, req):
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    with patch.object(type(player), 'save', return_value=False):
        try:
            callback({}, req)
        except OSError:
            pass
        else:
            raise AssertionError('save failure hidden')
    assert server.State.player is player
    assert player.data == before and config.state_file.read_bytes() == saved
with patch.object(arena, 'clock', return_value=NOW):
    fails(rb_entry, {})
    entered = enter()
    req = selection(entered)
    request('RbMatchingRequest', req)
    fails(start, req)
    request('RbStartRequest', req)
    done = report(req)
    fails(end, done)
    request('RbEndRequest', done)
with patch.object(arena, 'clock', return_value=NOW + timedelta(weeks=1)):
    fails(rb_entry, {})
    enter()
''')

    def test_given_invalid_enemy_or_frozen_player_when_mutating_then_preserve_save_and_orbs(self):
        self.run_engine(FLOW + '''
with patch.object(arena, 'clock', return_value=NOW):
    entered = enter()
    req = selection(entered)
    request('RbMatchingRequest', req)
    request('RbStartRequest', req)
    good = report(req)
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    bad = copy.deepcopy(good)
    bad['g3JFd0y7'][0]['Pch7J9Ty'] = bad['g3JFd0y7'][0]['Pch7J9Ty'].split(',')[0]
    request('RbEndRequest', bad, allow_empty=True)
    assert player.data == before and config.state_file.read_bytes() == saved
    player.mode = 'frozen'
    request('RbEndRequest', good, allow_empty=True)
    request('RbEntryRequest', allow_empty=True)
    request('RbReStartRequest', req)
    assert player.data == before and config.state_file.read_bytes() == saved
    player.mode = 'live'
    request('RbEndRequest', good)
''')

    def test_given_snapshot_when_retiring_then_account_for_every_enemy_and_consume_one_orb(self):
        self.run_engine(FLOW + '''
with patch.object(arena, 'clock', return_value=NOW):
    req = selection(enter(), all_orbs=True)
    request('RbMatchingRequest', req)
    before = player.orb_view('clsm')[0]
    request('RbStartRequest', req)
    done = request('RbEndRequest', report(req, retire=True))['g3JFd0y7'][0]
    assert done['2q7sZreS'] == '2'
    assert len(done['Pch7J9Ty'].split(',')) == 5
    assert player.orb_view('clsm')[0] == before - 1
''')

    def test_given_medals_when_opening_board_then_save_grants_and_retry_without_double_payment(self):
        self.run_engine(FLOW + '''
from exvius_actions_arena import rb_board_open
with patch.object(arena, 'clock', return_value=NOW):
    enter()
    player.data['exvius_arena']['user']['mRY52Tib'] = '100'
    player.dirty = True
    player.save(str(config.state_file))
    payload = {'7GUQtmb3': [{'CIE1rky2': '1', '6m4Rn5jd': '1', 'mvc31xSV': '11'}]}
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    with patch.object(type(player), 'save', return_value=False):
        try:
            rb_board_open({}, payload)
        except OSError:
            pass
        else:
            raise AssertionError('board save failure hidden')
    assert player.data == before and config.state_file.read_bytes() == saved
    request('RbBoardPieceOpenRequest', payload)
    assert player.data['exvius_arena']['user']['mRY52Tib'] == '99'
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    request('RbBoardPieceOpenRequest', payload)
    assert player.data == before and config.state_file.read_bytes() == saved
''')

    def test_given_missing_reward_when_rollover_runs_then_keep_the_unpaid_week_for_retry(self):
        self.run_engine(FLOW + '''
with patch.object(arena, 'clock', return_value=NOW):
    enter()
    player.data['exvius_arena']['user']['UbQ26oH4'] = '20000'
    player.dirty = True
    player.save(str(config.state_file))
with patch.object(arena, 'clock', return_value=NOW + timedelta(weeks=1)):
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    with patch.object(arena, 'reward_row', return_value=None):
        request('RbEntryRequest', allow_empty=True)
    assert player.data == before and config.state_file.read_bytes() == saved
    enter()
    assert player.data['exvius_arena']['last_week_result']['points'] == 20000
''')

    def test_given_saved_settings_or_stale_selection_when_environment_or_week_changes_then_preserve_contract(self):
        self.run_engine(FLOW + '''
import os
with patch.object(arena, 'clock', return_value=NOW):
    first = enter()
    req = selection(first)
    request('RbMatchingRequest', req)
    config_before = copy.deepcopy(player.data['exvius_arena']['ladder'])
    with patch.dict(os.environ, {'EXVIUS_ARENA_TOP': '10', 'EXVIUS_ARENA_RIVALS': '1'}):
        assert len(enter()['Tr9m32i1'][0]['TI6deE8P'].split(',')) == 5
        assert player.data['exvius_arena']['ladder'] == config_before
with patch.object(arena, 'clock', return_value=NOW + timedelta(weeks=1)):
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    request('RbStartRequest', req, allow_empty=True)
    assert player.data == before and config.state_file.read_bytes() == saved
    new = enter()
    assert new['yT12twnc'][0]['S3rek7hC'] == '2'
    assert player.data['exvius_arena']['matched'] is None
with patch.object(arena, 'clock', return_value=NOW):
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    request('RbEntryRequest', allow_empty=True)
    assert player.data == before and config.state_file.read_bytes() == saved
''')

    def test_given_disabled_crowd_when_entering_then_keep_curated_single_unit_opponents(self):
        self.run_engine(FLOW + '''
import ffbe_friends
player.data['exvius_friends']['simulation']['count'] = 0
player.data['exvius_friends']['relations'] = {}
yaml = config.root / 'arena-test-friends.yaml'
yaml.write_text('friends:\\n  - display_name: Kupo\\n    friend_id: 900000003\\n    unit:\\n      master_id: 100000315\\n      level: 80\\n')
with patch.object(ffbe_friends, 'FRIENDS_FILE', str(yaml)), patch.object(ffbe_friends, '_cache', {'mtime': None, 'friends': []}), patch.object(arena, 'clock', return_value=NOW):
    entered = enter()
    assert entered['yT12twnc'][0]['S3rek7hC'] == '2'
    rows = entered['Tr9m32i1'][0]['TI6deE8P'].split(',')
    assert len(rows) == 1 and rows[0].split(':')[7] == '100'
    assert rows[0].split(':')[2:4] == ['100000315', '80']
    # The same identity lends an owned, level-capped replacement outside Arena.
    from revival_friends import catalogue
    companion = catalogue(player.data, NOW)['900000003']['unit']
    assert companion['master_id'] in (100000102, 100000202) and companion['level'] == 1
    req = selection(entered)
    matched = request('RbMatchingRequest', req)
    assert len(matched['DW0rgk3C'][0]['Jc4udh7x'].split(';')) == 1
    request('RbStartRequest', req)
    assert set(player.data['exvius_arena']['active']['members'].values()) == {'100000315'}
    done = request('RbEndRequest', report(req))['g3JFd0y7'][0]
    assert done['42GLsTok'] == '0,100,0,0'
''')

    def test_given_roster_changes_when_arena_projects_then_keep_original_generated_rivals(self):
        self.run_engine('''
import revival_arena as arena
from revival_friends import catalogue
data = copy.deepcopy(player.data)
first = arena.Ladder(data, NOW)
original = [(first.directory.by_id(fid), first.team(first.directory.by_id(fid)))
            for fid in first.directory.ids()]
assert catalogue(data, NOW)
data['roster'] = []
assert catalogue(data, NOW) == {}
later = arena.Ladder(data, NOW)
assert [(later.directory.by_id(fid), later.team(later.directory.by_id(fid)))
        for fid in later.directory.ids()] == original
assert first.standings(0) == later.standings(0)
''')

    def test_given_pre_ladder_pending_battle_when_restarted_then_finish_snapshot_before_migrating_points(self):
        self.run_engine(FLOW + '''
with patch.object(arena, 'clock', return_value=NOW):
    req = selection(enter())
    request('RbMatchingRequest', req)
    request('RbStartRequest', req)
    model = player.data['exvius_arena']
    # The canonical pre-port save contained one neutral-ratio rival and no ladder metadata.
    for key in ('ladder', 'week', 'week_starts', 'week_ends'):
        model.pop(key, None)
    active = model['active']
    active['rival'] = active['rival'].split(';')[0]
    first = next(iter(active['members'].items()))
    active['members'] = {first[0]: first[1]}
    done_req = report(req)
    active.pop('members')
    active.pop('rate')
    model['matched'] = None
    player.dirty = True
    player.save(str(config.state_file))
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    request('RbReStartRequest', req)
    assert player.data == before and config.state_file.read_bytes() == saved
    done = request('RbEndRequest', done_req)['g3JFd0y7'][0]
    assert done['42GLsTok'] == '0,100,0,0'
    enter()
    assert player.data['exvius_arena']['lifetime_points'] == 100
    assert player.data['exvius_arena']['user']['UbQ26oH4'] == '0'
''')

    def test_given_native_ranking_when_projected_then_reuse_single_lazy_ladder_and_match_serial_oracle(self):
        self.run_engine('''
import random
import revival_arena as arena
import exvius_actions_arena as arena_actions
with patch.object(arena, 'clock', return_value=NOW):
    request('InitializeRequest')
    entered = request('RbEntryRequest')
    payload = {'yT12twnc': entered['yT12twnc'], 'e7n2P5IJ': [{'3HbFrqo5': '1'}]}
    before = copy.deepcopy(player.data)
    saved = config.state_file.read_bytes()
    dirty_before = player.dirty
    rng_before = random.getstate()
    with patch.object(arena, 'for_model', wraps=arena.for_model) as for_model_spy, \
         patch.object(arena.Ladder, '_standings_snapshot', wraps=arena.Ladder._standings_snapshot, autospec=True) as snap_spy:
        reused = request('RbRankingRequest', payload)
        assert for_model_spy.call_count == 1
        assert snap_spy.call_count == 2  # called twice (rank_of + ranking_entries) on one Ladder
    assert player.data == before and player.dirty == dirty_before
    assert config.state_file.read_bytes() == saved and random.getstate() == rng_before
    # Serial oracle: force two fresh uncached Ladder instances by disabling snapshot reuse
    def uncached_snapshot(self, own_points):
        self._snapshot = None
        return orig_snapshot(self, own_points)
    orig_snapshot = arena.Ladder._standings_snapshot
    with patch.object(arena.Ladder, '_standings_snapshot', uncached_snapshot):
        oracle = request('RbRankingRequest', payload)
    assert reused == oracle
    assert len(reused['YQN6zx3R'][0]['CLg9j1sh'].split(',')) == 101
    # Default _arena_rows(model) without factory still works for existing callers
    default_rows = arena_actions._arena_rows(player.data['exvius_arena'])
    assert default_rows['g4Pu8oUt'][0]['52ibRBqw'] == reused['g4Pu8oUt'][0]['52ibRBqw']
    # Missing-season laziness: zero Ladder constructions when season is absent
    with patch.object(arena_actions, '_mst', return_value={}), \
         patch.object(arena, 'for_model', wraps=arena.for_model) as missing_spy:
        assert arena_actions._arena_rows(player.data['exvius_arena'], ladder_factory=arena) is None
        refused = request('RbRankingRequest', payload, allow_empty=True)
        assert missing_spy.call_count == 0
        assert refused is None
''')

    def test_given_ranking_isolation_refusals_and_concurrency_when_queried_then_isolate_state_and_serialize_lock(self):
        self.run_engine('''
import threading
import revival_arena as arena
with patch.object(arena, 'clock', return_value=NOW):
    entered = request('RbEntryRequest')
    payload = {'yT12twnc': entered['yT12twnc'], 'e7n2P5IJ': [{'3HbFrqo5': '1'}]}
    base_reply = request('RbRankingRequest', payload)
    # Invalid season and term refuse without mutating state
    bad_season = copy.deepcopy(payload)
    bad_season['yT12twnc'][0]['S3rek7hC'] = '999999'
    bad_term = copy.deepcopy(payload)
    bad_term['e7n2P5IJ'][0]['3HbFrqo5'] = '2'
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    assert request('RbRankingRequest', bad_season, allow_empty=True) is None
    assert request('RbRankingRequest', bad_term, allow_empty=True) is None
    assert player.data == before and config.state_file.read_bytes() == saved
    # Corrupt week state refuses without repair
    player.data['exvius_arena']['week_starts'] = 'broken'
    corrupt_before = copy.deepcopy(player.data)
    assert request('RbRankingRequest', payload, allow_empty=True) is None
    assert player.data == corrupt_before
    player.data['exvius_arena'] = copy.deepcopy(before['exvius_arena'])
    # Request isolation across changed own score
    player.data['exvius_arena']['user']['UbQ26oH4'] = '50000'
    high_score_reply = request('RbRankingRequest', payload)
    assert high_score_reply['g4Pu8oUt'][0]['52ibRBqw'] == '1'
    assert high_score_reply != base_reply
    player.data['exvius_arena']['user']['UbQ26oH4'] = before['exvius_arena']['user']['UbQ26oH4']
    assert request('RbRankingRequest', payload) == base_reply
# Request isolation across replay time
with patch.object(arena, 'clock', return_value=NOW + timedelta(days=3)):
    later_reply = request('RbRankingRequest', payload)
    assert later_reply != base_reply
# Concurrent RbRankingRequest calls serialize under STATE_LOCK with exact oracle parity
with patch.object(arena, 'clock', return_value=NOW):
    barrier = threading.Barrier(4)
    results, errors = [None] * 4, []
    def worker(idx):
        try:
            barrier.wait(timeout=5)
            results[idx] = request('RbRankingRequest', payload)
        except BaseException as exc:
            errors.append(exc)
    threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert not errors, errors
    assert all(r == base_reply for r in results)
''')

    def test_given_arena_party_2_selected_when_matching_starting_and_ending_then_fights_with_party_2(self):
        self.run_engine(FLOW + '''
import revival_arena as arena
u1 = str(player.data['roster'][0]['instance_id'])
u2 = str(player.data['roster'][1]['instance_id'])
with patch.object(arena, 'clock', return_value=NOW):
    request('PartyDeckEditRequest', {
        'CN92arJK': [{'r21y0YzS': '0', 'Isc1ga3G': '-1', 'igrz05CY': '1', 'xBi3L6yR': '2'}],
        '5Eb0Rig6': [
            {'r21y0YzS': '0', 'G4L0YIB2': 'Party 1', '2A6fYiEC': f'0:0:{u1}'},
            {'r21y0YzS': '1', 'G4L0YIB2': 'Party 2', '2A6fYiEC': f'0:0:{u2}'},
        ],
    })
    entered = enter()
    assert entered['8PEB5o7G'][0]['igrz05CY'] == '1'
    assert entered['8PEB5o7G'][0]['r21y0YzS'] == '0'
    sel = selection(entered)
    matched = request('RbMatchingRequest', sel)
    assert matched['8PEB5o7G'][0]['igrz05CY'] == '1'
    request('RbStartRequest', sel)
    assert set(player.data['exvius_arena']['active']['own']) == {u2}
    ended = request('RbEndRequest', report(sel, win=True))
    assert '42GLsTok' in ended['g3JFd0y7'][0]
    assert player.data['exvius_arena']['active'] is None
    assert str(player.data['party']['active_deck']) == '0'
    assert str(player.data['party']['arena_active_deck']) == '1'
''')

    def test_given_orb_recharge_when_persisting_then_commit_or_rollback_atomically(self):
        self.run_engine('''
from datetime import datetime, timezone
import ffbe_state as st
import player_state
from player_state import PlayerState

price = '7'
row = {'8f7mxN3j': price, 'G4L0YIB2': 'Synthetic orb recharge'}
point_tag, cap = player_state.ORB_FAMILIES['clsm']['tokens'][0], player_state.ORB_FAMILIES['clsm']['cap']
now_iso = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
player.data.setdefault('orbs', {})['clsm'] = {'point': 0, 'anchor_utc': now_iso}
player.dirty = True
assert player.save(str(config.state_file))
before = copy.deepcopy(player.data)
saved_before = config.state_file.read_bytes()
free_before = player.currencies['lapis_free']

# (b) Forced save failure leaves live campaign, State.player identity, save bytes, and reply unchanged.
with patch.object(player_state, 'shop_mst', return_value=row), \
     patch.object(type(player), 'save', return_value=False), \
     patch.object(st, '_note', wraps=st._note) as note_spy:
    reply = request('ShopUseRequest', {'L5Nj3cKE': [{'gdR2tJI9': '21'}]})
assert server.State.player is player
assert player.data == before
assert config.state_file.read_bytes() == saved_before
assert reply['J3pAG0I5'][0]['T7sah9rc'] == str(free_before)
assert reply['3oU9Ktb7'][0][point_tag] == '0', reply['3oU9Ktb7'][0]
assert any('ShopUseRequest save failed' in str(c.args[0]) for c in note_spy.call_args_list), note_spy.call_args_list

# (a) Successful persistence commits charge and orb refill across reload.
with patch.object(player_state, 'shop_mst', return_value=row):
    reply = request('ShopUseRequest', {'L5Nj3cKE': [{'gdR2tJI9': '21'}]})
assert server.State.player is player
assert player.currencies['lapis_free'] == free_before - int(price)
assert player.data['orbs']['clsm']['point'] == cap
assert reply['J3pAG0I5'][0]['T7sah9rc'] == str(free_before - int(price))
assert reply['3oU9Ktb7'][0][point_tag] == str(cap)
reloaded = PlayerState.load(str(config.state_file))
assert reloaded.currencies['lapis_free'] == free_before - int(price)
assert reloaded.data['orbs']['clsm']['point'] == cap
''')

    def test_given_esper_board_reset_when_save_fails_then_preserve_campaign_and_report_diagnostic(self):
        self.run_engine('''
import ffbe_state as st
import player_state

player.data['beasts'] = [{
    'esper_id': '1',
    'rarity': 1,
    'level': 1,
    'exp': 0,
    'cp': 5,
    'board': '8',
    'board_unlocked': '0',
    'reset_count': 1,
}]
player.dirty = True
assert player.save(str(config.state_file))
before = copy.deepcopy(player.data)
saved_before = config.state_file.read_bytes()
free_before = player.currencies['lapis_free']
piece = {
    player_state.BEAST_PIECE_ID: '101',
    player_state.BEAST_ID: '1',
    player_state.BEAST_PIECE_BIT: '0',
    player_state.BEAST_PIECE_CP_COST: '10',
}
shop_row = {'8f7mxN3j': '100', 'G4L0YIB2': 'Synthetic board reset'}
with patch.object(player_state, 'board_piece_rows', return_value={'101': piece}), \
     patch.object(player_state, 'beast_status', return_value={player_state.BEAST_CP_KEY: ''}), \
     patch.object(player_state, 'shop_mst', return_value=shop_row), \
     patch.object(type(player), 'save', return_value=False), \
     patch.object(st, '_note', wraps=st._note) as note_spy:
    reply = request('ShopUseRequest', {'L5Nj3cKE': [{'gdR2tJI9': '60', 'Vt2I4RjX': '1', 'Qy5EvcK1': '100'}]})
assert server.State.player is player
assert player.data == before
assert config.state_file.read_bytes() == saved_before
assert reply['J3pAG0I5'][0]['T7sah9rc'] == str(free_before)
assert any('ShopUseRequest save failed' in str(c.args[0]) for c in note_spy.call_args_list), note_spy.call_args_list
''')

    def test_given_non_live_unpersisted_uninitialized_or_refused_shop_use_then_skip_writes_without_spurious_notes(self):
        self.run_engine('''
from datetime import datetime, timezone
import ffbe_state as st
import player_state

price = '7'
row = {'8f7mxN3j': price, 'G4L0YIB2': 'Synthetic orb recharge'}
point_tag = player_state.ORB_FAMILIES['clsm']['tokens'][0]
now_iso = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
player.data.setdefault('orbs', {})['clsm'] = {'point': 0, 'anchor_utc': now_iso}
player.dirty = True
assert player.save(str(config.state_file))
saved_before = config.state_file.read_bytes()
free_before = player.currencies['lapis_free']

# ephemeral / frozen
for mode in ('ephemeral', 'frozen'):
    player.mode = mode
    before = copy.deepcopy(player.data)
    with patch.object(player_state, 'shop_mst', return_value=row), \
         patch.object(type(player), 'save', side_effect=AssertionError(f'save called in {mode}')), \
         patch.object(st, '_note', wraps=st._note) as note_spy:
        reply = request('ShopUseRequest', {'L5Nj3cKE': [{'gdR2tJI9': '21'}]})
    assert player.data == before
    assert config.state_file.read_bytes() == saved_before
    assert reply['J3pAG0I5'][0]['T7sah9rc'] == str(free_before)
    assert reply['3oU9Ktb7'][0][point_tag] == '0', reply['3oU9Ktb7'][0]
    assert not any('ShopUse' in str(c.args[0]) for c in note_spy.call_args_list), note_spy.call_args_list
player.mode = 'live'

# STATE_PERSIST=False
orig_persist = st.STATE_PERSIST
st.STATE_PERSIST = False
try:
    before = copy.deepcopy(player.data)
    with patch.object(player_state, 'shop_mst', return_value=row), \
         patch.object(type(player), 'save', side_effect=AssertionError('save called with persist=False')), \
         patch.object(st, '_note', wraps=st._note) as note_spy:
        reply = request('ShopUseRequest', {'L5Nj3cKE': [{'gdR2tJI9': '21'}]})
    assert player.data == before
    assert config.state_file.read_bytes() == saved_before
    assert reply['J3pAG0I5'][0]['T7sah9rc'] == str(free_before)
    assert not any('ShopUse' in str(c.args[0]) for c in note_spy.call_args_list), note_spy.call_args_list
finally:
    st.STATE_PERSIST = orig_persist

# Uninitialized iOS anchor
saved_revival = player.data.pop('ios_revival', None)
try:
    before = copy.deepcopy(player.data)
    with patch.object(player_state, 'shop_mst', return_value=row), \
         patch.object(type(player), 'save', side_effect=AssertionError('save called without anchor')), \
         patch.object(st, '_note', wraps=st._note) as note_spy:
        reply = request('ShopUseRequest', {'L5Nj3cKE': [{'gdR2tJI9': '21'}]})
    assert player.data == before
    assert config.state_file.read_bytes() == saved_before
    assert reply['J3pAG0I5'][0]['T7sah9rc'] == str(free_before)
    assert not any('ShopUse' in str(c.args[0]) for c in note_spy.call_args_list), note_spy.call_args_list
finally:
    if saved_revival is not None:
        player.data['ios_revival'] = saved_revival

# Refused / no-op shop request
before = copy.deepcopy(player.data)
with patch.object(player_state, 'shop_mst', return_value=None), \
     patch.object(type(player), 'save', side_effect=AssertionError('save called on refused request')), \
     patch.object(st, '_note', wraps=st._note) as note_spy:
    reply = request('ShopUseRequest', {'L5Nj3cKE': [{'gdR2tJI9': '9999'}]})
assert player.data == before
assert config.state_file.read_bytes() == saved_before
assert reply['J3pAG0I5'][0]['T7sah9rc'] == str(free_before)
assert not any('ShopUse' in str(c.args[0]) for c in note_spy.call_args_list), note_spy.call_args_list
''')


class ShopCommandBehavior(unittest.TestCase):
    """Direct in-process unit tests for revival_shop_commands.apply_shop_use."""

    def _player(self, *, mode='live', anchored=True, lapis=100, point=0, save_ok=True):
        import types
        import player_state
        import revival_shop_commands

        class _FakePlayer:
            def __init__(self):
                self.mode = mode
                self.dirty = False
                self.save_calls = []
                self.data = {
                    'currencies': {'lapis_free': lapis, 'lapis_paid': 0},
                    'orbs': {'clsm': {'point': point}},
                }
                if anchored:
                    self.data['ios_revival'] = harness.campaign()['ios_revival']

            def _team_row(self):
                return {'point': str(self.data['orbs']['clsm']['point']),
                        'lapis': str(self.data['currencies']['lapis_free'])}

            def apply_shop_use(self, spec, reply_id=None, plaintext=None):
                if plaintext == 'refuse':
                    return {'3oU9Ktb7': [self._team_row()]}
                self.data['currencies']['lapis_free'] -= 7
                self.data['orbs']['clsm']['point'] = 10
                self.dirty = True
                return {'3oU9Ktb7': [self._team_row()], 'committed': True}

            def save(self, path):
                self.save_calls.append(path)
                if save_ok:
                    self.dirty = False
                    return True
                return False

        player = _FakePlayer()
        state = types.SimpleNamespace(player=player)
        return revival_shop_commands, player_state.SHOP_USE_REQUEST, state, player

    def test_ignores_unrelated_reply_id_and_missing_player(self):
        mod, req_id, state, player = self._player()
        notes = []
        sentinel = {'keep': True}
        self.assertIs(
            mod.apply_shop_use(sentinel, 'OTHER', '', state=state, state_file='s.json',
                               persist=True, note_fn=notes.append),
            sentinel,
        )
        state.player = None
        self.assertIs(
            mod.apply_shop_use(sentinel, req_id, '', state=state, state_file='s.json',
                               persist=True, note_fn=notes.append),
            sentinel,
        )
        self.assertEqual(player.save_calls, [])
        self.assertEqual(notes, [])

    def test_precondition_guards_and_noop_skip_writes_without_notes(self):
        for kwargs, plaintext in (
            ({'mode': 'ephemeral'}, ''),
            ({'mode': 'frozen'}, ''),
            ({'anchored': False}, ''),
            ({'mode': 'live'}, 'refuse'),
        ):
            with self.subTest(kwargs=kwargs, plaintext=plaintext):
                mod, req_id, state, player = self._player(**kwargs)
                before = copy.deepcopy(player.data)
                notes = []
                out = mod.apply_shop_use({'base': 1}, req_id, plaintext, state=state,
                                         state_file='s.json', persist=True, note_fn=notes.append)
                self.assertEqual(player.data, before)
                self.assertEqual(player.save_calls, [])
                self.assertEqual(notes, [])
                self.assertEqual(out, {'base': 1, '3oU9Ktb7': [{'point': '0', 'lapis': '100'}]})

        mod, req_id, state, player = self._player()
        notes = []
        out = mod.apply_shop_use({}, req_id, '', state=state, state_file='s.json',
                                 persist=False, note_fn=notes.append)
        self.assertEqual(player.save_calls, [])
        self.assertEqual(notes, [])
        self.assertEqual(out, {'3oU9Ktb7': [{'point': '0', 'lapis': '100'}]})

    def test_save_failure_preserves_player_identity_and_emits_note(self):
        mod, req_id, state, player = self._player(save_ok=False)
        before = copy.deepcopy(player.data)
        notes = []
        out = mod.apply_shop_use({}, req_id, '', state=state, state_file='campaign.json',
                                 persist=True, note_fn=notes.append)
        self.assertIs(state.player, player)
        self.assertEqual(player.data, before)
        self.assertFalse(player.dirty)
        self.assertEqual(out, {'3oU9Ktb7': [{'point': '0', 'lapis': '100'}]})
        self.assertEqual(len(notes), 1)
        self.assertIn('ShopUseRequest save failed', notes[0])

    def test_save_success_publishes_in_place_and_returns_candidate_reply(self):
        mod, req_id, state, player = self._player(save_ok=True)
        notes = []
        out = mod.apply_shop_use({}, req_id, '', state=state, state_file='campaign.json',
                                 persist=True, note_fn=notes.append)
        self.assertIs(state.player, player)
        self.assertEqual(player.currencies['lapis_free'] if hasattr(player, 'currencies')
                         else player.data['currencies']['lapis_free'], 93)
        self.assertEqual(player.data['orbs']['clsm']['point'], 10)
        self.assertFalse(player.dirty)
        self.assertTrue(out['committed'])
        self.assertEqual(out['3oU9Ktb7'], [{'point': '10', 'lapis': '93'}])
        self.assertEqual(notes, [])


if __name__ == '__main__':
    unittest.main()
