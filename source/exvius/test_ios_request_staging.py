"""BDD tests for request-gated campaign staging in field treasures and deck edits."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

SOURCE = Path(__file__).resolve().parents[1]
BROWSER_DATA = SOURCE / 'out/browser-data'
sys.path[:0] = [str(SOURCE), str(SOURCE / 'server')]

import exvius_field_treasures as ft
import ffbe_state
import revival_party_commands as rpc


def _run_child(script: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, '-B', '-c', script, str(SOURCE), str(SOURCE / 'server'), str(BROWSER_DATA)],
        capture_output=True,
        text=True,
    )


class FieldTreasureRequestStagingBehavior(unittest.TestCase):
    def test_given_ios_revival_when_treasure_requests_vary_then_gate_matches_always_stage_oracle(self):
        proc = _run_child('''
import copy, json, sys, tempfile, threading
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = sys.argv[1:3]
data_dir = Path(sys.argv[3])
from ios_server.config import Configuration
from ios_server.engine import Engine

with tempfile.TemporaryDirectory(prefix='test-treasure-gate-') as tmp:
    cfg = Configuration(root=Path(tmp) / 'rt', data=data_dir, slot='treasure-gate')
    eng = Engine(cfg, prepared=False)
    srv = eng.initialize()
    eng.initialize_campaign()
    try:
        import ffbe_state
        import exvius_field_treasures as ft

        State = srv.State
        base_player = State.player
        base_player.dirty = False

        mission_body = json.dumps({
            'jQsE54Iz': [{'qo3PECw6': '9001101', 'dIPkNn61': '90001199,90001204'}],
            '09HRWXDf': [{'S4U09svH': '0', 'Wdi3MAs2': '0', 'Z7G0yxXe': '60:1000000020:1:90001204'}],
        })
        town_body = json.dumps({'JcxS6A8N': [{'Gh92V3Tx': '1101', 'NiG2wL3A': '1101008'}]})
        unknown_town_body = json.dumps({'JcxS6A8N': [{'Gh92V3Tx': '999', 'NiG2wL3A': '999'}]})

        cases = [
            ('absent', None, {}, False, False),
            ('empty', '', {}, False, False),
            ('malformed', '{not-json', {}, False, False),
            ('json_list', '[]', {}, False, False),
            ('no_groups', json.dumps({'T1jQ8vNx': [{'mK2pL9sD': '1'}]}), {}, False, False),
            ('town_not_list', json.dumps({'JcxS6A8N': 'bad'}), {}, False, False),
            ('mission_not_list', json.dumps({'jQsE54Iz': {}, '09HRWXDf': [{}]}), {'09HRWXDf': [{}]}, False, False),
            ('non_object_rows', json.dumps({'JcxS6A8N': ['x', 1]}), {}, False, False),
            ('unknown_town', unknown_town_body, {}, True, False),
            ('mission_without_result_spec', mission_body, {}, False, True),
            ('valid_town', town_body, {}, True, False),
            ('valid_mission', mission_body, {'09HRWXDf': [{}]}, True, True),
        ]

        # (a) Shape table parity against always-stage oracle (pending forced True).
        for label, body, spec, expected_snap, with_attempt in cases:
            gated_player = copy.deepcopy(base_player)
            oracle_player = copy.deepcopy(base_player)
            if with_attempt:
                attempt = {
                    'mid': '9001101', 'sequence': 1, 'status': 'completed',
                    'cleared': False, 'normal_rewards_recorded': True,
                }
                gated_player.data['exvius_repeat'] = {'attempt': copy.deepcopy(attempt)}
                oracle_player.data['exvius_repeat'] = {'attempt': copy.deepcopy(attempt)}

            gated_snaps = []
            def gated_spy(d):
                gated_snaps.append(1)
                return copy.deepcopy(d)

            oracle_snaps = []
            def oracle_spy(d):
                oracle_snaps.append(1)
                return copy.deepcopy(d)

            State.player = gated_player
            ffbe_state.NOTES.clear()
            out_gated = ft.serve(copy.deepcopy(spec), body, snapshot=gated_spy)
            notes_gated = list(ffbe_state.NOTES)

            State.player = oracle_player
            ffbe_state.NOTES.clear()
            with patch.object(ft.TreasureIntent, 'pending', return_value=True):
                out_oracle = ft.serve(copy.deepcopy(spec), body, snapshot=oracle_spy)
            notes_oracle = list(ffbe_state.NOTES)

            assert out_gated == out_oracle, (label, out_gated, out_oracle)
            assert gated_player.data == oracle_player.data, label
            assert gated_player.dirty == oracle_player.dirty, label
            assert notes_gated == notes_oracle, (label, notes_gated, notes_oracle)
            assert len(gated_snaps) == (1 if expected_snap else 0), (label, len(gated_snaps))
            assert len(oracle_snaps) <= 1

        # (b) Grant failing midway restores data and dirty flag, propagates error, and retry credits once.
        State.player = copy.deepcopy(base_player)
        State.player.dirty = False
        before_data = copy.deepcopy(State.player.data)
        two_town = json.dumps({'JcxS6A8N': [{'Gh92V3Tx': '1101', 'NiG2wL3A': '1101001,1101002'}]})
        real_grant = State.player._grant_items
        calls = []
        def fail_second(rewards):
            calls.append(rewards)
            if len(calls) == 2:
                return []
            return real_grant(rewards)

        mid_snaps = []
        with patch.object(State.player, '_grant_items', side_effect=fail_second):
            try:
                ft.serve({}, two_town, snapshot=lambda d: (mid_snaps.append(1), copy.deepcopy(d))[1])
            except RuntimeError:
                pass
            else:
                raise AssertionError('expected RuntimeError from partial grant')
        assert len(mid_snaps) == 1
        assert State.player.data == before_data
        assert State.player.dirty is False

        # Retry after clearing fault credits each chest once.
        ft.serve({}, two_town)
        assert '1101001' in State.player.data['exvius_field_treasures']
        assert '1101002' in State.player.data['exvius_field_treasures']
        assert State.player.dirty is True
        after_first = copy.deepcopy(State.player.data)
        ft.serve({}, two_town)
        assert State.player.data == after_first

        # Also verify mission exploration chest midway rollback and retry.
        State.player = copy.deepcopy(base_player)
        State.player.dirty = False
        rows = [row for row in ft.catalogue().values() if row.get('mission') == 1110104][:2]
        assert len(rows) == 2
        State.player.data['exvius_repeat'] = {'attempt': {
            'mid': '1110104', 'sequence': 1, 'status': 'completed',
            'cleared': False, 'normal_rewards_recorded': True,
        }}
        before_mission = copy.deepcopy(State.player.data)
        mission_two = json.dumps({
            'jQsE54Iz': [{'qo3PECw6': '1110104', 'dIPkNn61': ','.join(str(r['switch']) for r in rows)}],
            '09HRWXDf': [{'R1kg3EBA': ','.join(r['rewards'] + ':' + str(r['switch']) for r in rows)}],
        })
        m_calls = []
        m_real = State.player._grant_items
        def fail_mission_second(rewards):
            m_calls.append(rewards)
            if len(m_calls) == 2:
                return []
            return m_real(rewards)
        with patch.object(State.player, '_grant_items', side_effect=fail_mission_second):
            try:
                ft.serve({'09HRWXDf': [{}]}, mission_two)
            except RuntimeError:
                pass
            else:
                raise AssertionError('expected RuntimeError from partial mission grant')
        assert State.player.data == before_mission
        assert State.player.dirty is False
        ft.serve({'09HRWXDf': [{}]}, mission_two)
        assert set(State.player.data['exvius_field_treasures']) == {str(r['id']) for r in rows}

        # (c) Frozen player never snapshots.
        frozen_player = copy.deepcopy(base_player)
        frozen_player.mode = 'frozen'
        frozen_player.dirty = False
        State.player = frozen_player
        frozen_before = copy.deepcopy(frozen_player.data)
        frozen_snaps = []
        ft.serve({}, town_body, snapshot=lambda d: (frozen_snaps.append(1), copy.deepcopy(d))[1])
        ft.serve({'09HRWXDf': [{}]}, mission_body, snapshot=lambda d: (frozen_snaps.append(1), copy.deepcopy(d))[1])
        assert frozen_snaps == []
        assert frozen_player.data == frozen_before
        assert frozen_player.dirty is False

        # (e) Request-local isolation: back-to-back and concurrent under STATE_LOCK.
        State.player = copy.deepcopy(base_player)
        State.player.dirty = False
        plain_body = json.dumps({'T1jQ8vNx': [{'mK2pL9sD': '1'}]})
        seq_snaps = []
        def seq_spy(d):
            seq_snaps.append(1)
            return copy.deepcopy(d)
        ft.serve({}, town_body, snapshot=seq_spy)
        snap_after_town = copy.deepcopy(State.player.data)
        State.player.dirty = False
        ft.serve({}, plain_body, snapshot=seq_spy)
        assert State.player.data == snap_after_town
        assert State.player.dirty is False
        assert len(seq_snaps) == 1
        ft.serve({}, plain_body, snapshot=seq_spy)
        ft.serve({}, town_body, snapshot=seq_spy)
        assert len(seq_snaps) == 2

        lock_snaps = []
        errors = []
        def worker(use_town):
            try:
                for _ in range(10):
                    with srv.STATE_LOCK:
                        b = town_body if use_town else plain_body
                        ft.serve({}, b, snapshot=lambda d: (lock_snaps.append(use_town), copy.deepcopy(d))[1])
            except BaseException as exc:
                errors.append(exc)
        t1 = threading.Thread(target=worker, args=(True,))
        t2 = threading.Thread(target=worker, args=(False,))
        t1.start(); t2.start(); t1.join(); t2.join()
        assert not errors, errors
        assert lock_snaps == [True] * 10
    finally:
        eng.close()
''')
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_given_legacy_profile_when_treasure_requests_vary_then_gate_preserves_legacy_behavior(self):
        proc = _run_child('''
import copy, json, os, sys
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = sys.argv[1:3]
os.environ['FFBE_DATA'] = sys.argv[3]
os.environ['EXVIUS_ENGINE_PROFILE'] = 'legacy'

from engine_profile import current_profile
assert current_profile().name == 'legacy'
import ffbe_state
from ffbe_state import State
from player_state import PlayerState
import exvius_field_treasures as ft

base_player = PlayerState.load('/nonexistent', slot='legacy-treasure-gate')
base_player.dirty = False

town_body = json.dumps({'JcxS6A8N': [{'Gh92V3Tx': '1101', 'NiG2wL3A': '1101008'}]})
plain_body = json.dumps({'T1jQ8vNx': [{'mK2pL9sD': '1'}]})
mission_body = json.dumps({
    'jQsE54Iz': [{'qo3PECw6': '9001101', 'dIPkNn61': '90001199,90001204'}],
    '09HRWXDf': [{'Z7G0yxXe': '60:1000000020:1:90001204'}],
})

for label, body, spec, expected_snap in [
    ('plain', plain_body, {}, False),
    ('mission_no_result', mission_body, {}, False),
    ('town', town_body, {}, True),
]:
    gp = copy.deepcopy(base_player)
    op = copy.deepcopy(base_player)
    snaps = []
    State.player = gp
    ffbe_state.NOTES.clear()
    out_g = ft.serve(copy.deepcopy(spec), body, snapshot=lambda d: (snaps.append(1), copy.deepcopy(d))[1])
    notes_g = list(ffbe_state.NOTES)

    State.player = op
    ffbe_state.NOTES.clear()
    with patch.object(ft.TreasureIntent, 'pending', return_value=True):
        out_o = ft.serve(copy.deepcopy(spec), body)
    notes_o = list(ffbe_state.NOTES)

    assert out_g == out_o, label
    assert gp.data == op.data, label
    assert gp.dirty == op.dirty, label
    assert notes_g == notes_o, label
    assert len(snaps) == (1 if expected_snap else 0), label
''')
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class PartyDeckEditRequestStagingBehavior(unittest.TestCase):
    def test_given_ios_revival_when_deck_edit_requests_vary_then_gate_matches_always_stage_oracle(self):
        proc = _run_child('''
import copy, json, sys, tempfile
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = sys.argv[1:3]
data_dir = Path(sys.argv[3])
from ios_server.config import Configuration
from ios_server.engine import Engine

with tempfile.TemporaryDirectory(prefix='test-deck-gate-') as tmp:
    cfg = Configuration(root=Path(tmp) / 'rt', data=data_dir, slot='deck-gate')
    eng = Engine(cfg, prepared=False)
    srv = eng.initialize()
    eng.initialize_campaign()
    try:
        import ffbe_state
        import revival_party_commands as rpc
        import revival_battle_commands as rbc

        State = srv.State
        base_player = State.player
        base_player.dirty = False
        u0 = str(base_player.data['roster'][0]['instance_id'])

        # Direct helper assertions.
        assert rpc.deck_edit_rows(None) is None
        assert rpc.deck_edit_rows([]) is None
        assert rpc.deck_edit_rows({'5Eb0Rig6': 'bad'}) is None
        assert rpc.deck_edit_rows({'5Eb0Rig6': []}) == []

        valid_edit = json.dumps({
            'CN92arJK': [{'r21y0YzS': '1', 'xBi3L6yR': '1'}],
            '5Eb0Rig6': [{'r21y0YzS': '1', 'G4L0YIB2': 'Gated Party', '2A6fYiEC': f'0:0:{u0}'}],
        })
        unknown_deck = json.dumps({'5Eb0Rig6': [{'r21y0YzS': '999'}]})
        empty_list = json.dumps({'5Eb0Rig6': []})
        active_only_with_empty_list = json.dumps({
            'CN92arJK': [{'r21y0YzS': '1', 'xBi3L6yR': '1'}],
            '5Eb0Rig6': [],
        })
        cases = [
            ('absent', None, 'live', False),
            ('empty', '', 'live', False),
            ('malformed', '{not-json', 'live', True),
            ('non_object_json', '[]', 'live', False),
            ('without_group', json.dumps({'T1jQ8vNx': [{'mK2pL9sD': '1'}]}), 'live', False),
            ('group_not_list', json.dumps({'5Eb0Rig6': 'bad'}), 'live', False),
            ('empty_list', empty_list, 'live', True),
            ('empty_list_active_deck', active_only_with_empty_list, 'live', True),
            ('unknown_deck', unknown_deck, 'live', True),
            ('valid_edit', valid_edit, 'live', True),
            ('frozen_valid_edit', valid_edit, 'frozen', True),
            ('frozen_plain', json.dumps({'T1jQ8vNx': []}), 'frozen', True),
        ]

        # (a) Shape table parity against always-stage oracle (needs_deck_edit_stage forced True).
        for label, body, mode, expected_stage in cases:
            gated_player = copy.deepcopy(base_player)
            gated_player.mode = mode
            oracle_player = copy.deepcopy(base_player)
            oracle_player.mode = mode

            gated_stages = []
            def gated_spy(fn):
                gated_stages.append(1)
                rpc._run_staged_command(fn)

            oracle_stages = []
            def oracle_spy(fn):
                oracle_stages.append(1)
                rpc._run_staged_command(fn)

            State.player = gated_player
            ffbe_state.NOTES.clear()
            rpc.handle_party_deck_edit(body, stage=gated_spy)
            assert State.player is gated_player, label
            notes_gated = list(ffbe_state.NOTES)

            State.player = oracle_player
            ffbe_state.NOTES.clear()
            with patch.object(rpc, 'needs_deck_edit_stage', return_value=True):
                rpc.handle_party_deck_edit(body, stage=oracle_spy)
            assert State.player is oracle_player, label
            notes_oracle = list(ffbe_state.NOTES)

            assert gated_player.data == oracle_player.data, label
            assert gated_player.dirty == oracle_player.dirty, label
            assert notes_gated == notes_oracle, (label, notes_gated, notes_oracle)
            assert len(gated_stages) == (1 if expected_stage else 0), (label, len(gated_stages))
            assert len(oracle_stages) == 1, label

        # State.player is None does not crash or stage.
        State.player = None
        none_stages = []
        rpc.handle_party_deck_edit(valid_edit, stage=lambda fn: none_stages.append(1))
        assert none_stages == []

        # (b) Valid edit persists through staged candidate and save/reload.
        State.player = copy.deepcopy(base_player)
        State.player.dirty = False
        State.player.save(str(cfg.state_file))
        saved_before = cfg.state_file.read_bytes()
        from ffbe_pipeline import reply_pipeline
        reply_pipeline(State.replies['TS5Dx9aZ'], 'TS5Dx9aZ', valid_edit, None, 'TS5Dx9aZ')
        assert State.player.data['party']['active_deck'] == 1
        deck1 = next(d for d in State.player.data['party']['decks'] if str(d['id']) == '1')
        assert deck1['name'] == 'Gated Party'
        assert cfg.state_file.read_bytes() != saved_before

        # (c) No-input request through reply_pipeline leaves save, data, dirty, and identity untouched
        # and never calls copy.deepcopy(player) from either gated step.
        State.player.dirty = False
        State.player.save(str(cfg.state_file))
        saved_bytes = cfg.state_file.read_bytes()
        player_ref = State.player
        data_before = copy.deepcopy(player_ref.data)
        plain_body = json.dumps({'T1jQ8vNx': [{'mK2pL9sD': '1'}]})

        import exvius_field_treasures as ft
        with patch.object(ft, 'deepcopy', side_effect=AssertionError('treasure deepcopy called')), \
             patch.object(rpc.copy, 'deepcopy', side_effect=AssertionError('party deepcopy called')):
            reply_pipeline(State.replies['aQm3zP2c'], 'aQm3zP2c', plain_body, None, 'aQm3zP2c')

        assert State.player is player_ref
        assert State.player.data == data_before
        assert State.player.dirty is False
        assert cfg.state_file.read_bytes() == saved_bytes

        # (d) Active revival_battle_commands.settle() transaction behaves as before.
        State.player.dirty = False
        State.player.save(str(cfg.state_file))
        tx_body = json.dumps({
            'CN92arJK': [{'r21y0YzS': '0', 'xBi3L6yR': '1'}],
            '5Eb0Rig6': [{'r21y0YzS': '0', 'G4L0YIB2': 'Tx Party', '2A6fYiEC': f'0:0:{u0}'}],
        })
        tx_deepcopies = []
        real_copy = copy.deepcopy
        def spy_rpc_copy(obj):
            tx_deepcopies.append(type(obj).__name__)
            return real_copy(obj)
        def run_tx():
            with patch.object(rpc.copy, 'deepcopy', side_effect=spy_rpc_copy):
                # No-input inside tx skips stage; valid edit inside tx runs directly on candidate without second deepcopy.
                rpc.handle_party_deck_edit(plain_body)
                rpc.handle_party_deck_edit(tx_body)
            return {'ok': True}
        res = rbc.settle(State, cfg.state_file, run_tx)
        assert res == {'ok': True}
        assert State.player.data['party']['active_deck'] == 0
        deck0 = next(d for d in State.player.data['party']['decks'] if str(d['id']) == '0')
        assert deck0['name'] == 'Tx Party'
        # _run_staged_command skipped copy.deepcopy(player) inside in_transaction().
        assert 'PlayerState' not in tx_deepcopies, tx_deepcopies

        # Rollback inside settle() preserves prior state when transaction fails after deck edit.
        before_fail = copy.deepcopy(State.player.data)
        fail_body = json.dumps({
            'CN92arJK': [{'r21y0YzS': '1', 'xBi3L6yR': '1'}],
            '5Eb0Rig6': [{'r21y0YzS': '1', 'G4L0YIB2': 'Should Rollback', '2A6fYiEC': f'0:0:{u0}'}],
        })
        try:
            def run_fail():
                rpc.handle_party_deck_edit(fail_body)
                raise RuntimeError('tx abort')
            rbc.settle(State, cfg.state_file, run_fail)
        except RuntimeError:
            pass
        else:
            raise AssertionError('expected tx abort')
        assert State.player.data == before_fail
    finally:
        eng.close()
''')
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class _FakeDeckPlayer:
    """Minimal player double for in-process deck-edit gate and command assertions."""

    def __init__(self, mode: str = 'live'):
        self.mode = mode
        self.dirty = False
        self.data = {
            'roster': [{'instance_id': '1001', 'master_id': '100000102'}],
            'party': {
                'active_deck': 0,
                'decks': [
                    {'id': 0, 'name': 'Party 1', 'members': [{'member_type': 0, 'disp_order': 0, 'instance_id': '1001'}]},
                    {'id': 1, 'name': 'Party 2', 'members': []},
                ],
            },
            'beast_decks': {},
        }

    def set_active_deck(self, deck_id):
        if self._mutate():
            self.data['party']['active_deck'] = int(deck_id)

    def _mutate(self):
        if self.mode == 'frozen':
            return False
        self.dirty = True
        return True


class TreasureIntentUnitBehavior(unittest.TestCase):
    def test_given_decoded_requests_when_reading_intent_then_pending_reflects_town_and_result_rows(self):
        self.assertEqual(ft.read_intent({}), ft.TreasureIntent((), (), ()))
        self.assertFalse(ft.read_intent({}).pending({ft.RESULT: [{}]}))
        self.assertFalse(ft.read_intent({'JcxS6A8N': 'bad', 'jQsE54Iz': [1]}).pending({ft.RESULT: [{}]}))

        town_intent = ft.read_intent({'JcxS6A8N': [{'Gh92V3Tx': '1101', 'NiG2wL3A': '1101008'}]})
        self.assertTrue(town_intent.pending({}))

        mission_intent = ft.read_intent({'jQsE54Iz': [{'qo3PECw6': '9001101'}], ft.RESULT: [{}]})
        self.assertFalse(mission_intent.pending({}))
        self.assertTrue(mission_intent.pending({ft.RESULT: [{}]}))

    def test_given_in_process_player_when_serving_treasure_requests_then_snapshot_is_gated(self):
        old_player = ffbe_state.State.player
        player = _FakeDeckPlayer()
        ffbe_state.State.player = player
        self.addCleanup(setattr, ffbe_state.State, 'player', old_player)

        snaps = []
        spy = lambda data: (snaps.append(1), copy.deepcopy(data))[1]
        mission_body = json.dumps({'jQsE54Iz': [{'qo3PECw6': '9001101'}], ft.RESULT: [{}]})

        self.assertEqual(ft.serve({}, None, reply_id='aQm3zP2c', snapshot=spy), {})
        self.assertEqual(ft.serve({}, '{bad', reply_id='aQm3zP2c', snapshot=spy), {})
        self.assertEqual(ft.serve({}, '[]', reply_id='aQm3zP2c', snapshot=spy), {})
        self.assertEqual(ft.serve({}, mission_body, reply_id='aQm3zP2c', snapshot=spy), {})
        self.assertEqual(snaps, [])

        out = ft.serve({ft.RESULT: [{}]}, mission_body, reply_id='aQm3zP2c', snapshot=spy)
        self.assertEqual(out, {ft.RESULT: [{}]})
        self.assertEqual(len(snaps), 1)
        self.assertFalse(player.dirty)

        player.mode = 'frozen'
        ft.serve({ft.RESULT: [{}]}, mission_body, reply_id='aQm3zP2c', snapshot=spy)
        self.assertEqual(len(snaps), 1)


class PartyDeckEditGateUnitBehavior(unittest.TestCase):
    def test_given_request_shapes_when_checking_deck_edit_gate_then_rows_and_stage_need_match_contract(self):
        self.assertIsNone(rpc.deck_edit_rows(None))
        self.assertIsNone(rpc.deck_edit_rows([]))
        self.assertIsNone(rpc.deck_edit_rows({'5Eb0Rig6': 'bad'}))
        self.assertEqual(rpc.deck_edit_rows({'5Eb0Rig6': []}), [])

        self.assertFalse(rpc.needs_deck_edit_stage(None, 'live'))
        self.assertFalse(rpc.needs_deck_edit_stage('', 'live'))
        self.assertFalse(rpc.needs_deck_edit_stage('[]', 'live'))
        self.assertFalse(rpc.needs_deck_edit_stage('{"T1jQ8vNx": []}', 'live'))
        self.assertFalse(rpc.needs_deck_edit_stage('{"5Eb0Rig6": "bad"}', 'live'))
        self.assertTrue(rpc.needs_deck_edit_stage('{bad', 'live'))
        self.assertTrue(rpc.needs_deck_edit_stage('{"5Eb0Rig6": []}', 'live'))
        self.assertTrue(rpc.needs_deck_edit_stage('{"T1jQ8vNx": []}', 'frozen'))

    def test_given_injected_collaborators_when_handling_deck_edit_then_gate_and_command_apply_cleanly(self):
        player = _FakeDeckPlayer()
        notes = []
        stages = []
        valid_edit = json.dumps({
            'CN92arJK': [{'r21y0YzS': '1', 'xBi3L6yR': '1'}],
            '5Eb0Rig6': [{'r21y0YzS': '1', 'G4L0YIB2': 'Unit Test Party', '2A6fYiEC': '0:0:1001'}],
        })

        def fake_stage(fn):
            stages.append(1)
            candidate = copy.deepcopy(player)
            if fn(candidate):
                player.data, player.dirty = candidate.data, candidate.dirty

        rpc.handle_party_deck_edit(
            valid_edit,
            stage=fake_stage,
            player_mode=lambda: None,
            note_fn=notes.append,
            on_beast_linked=lambda: None,
        )
        rpc.handle_party_deck_edit(
            json.dumps({'T1jQ8vNx': [{'mK2pL9sD': '1'}]}),
            stage=fake_stage,
            player_mode=lambda: player.mode,
            note_fn=notes.append,
            on_beast_linked=lambda: None,
        )
        self.assertEqual(stages, [])
        self.assertFalse(player.dirty)

        rpc.handle_party_deck_edit(
            '{bad',
            stage=fake_stage,
            player_mode=lambda: player.mode,
            note_fn=notes.append,
            on_beast_linked=lambda: None,
        )
        self.assertEqual(len(stages), 1)
        self.assertIn('apply_party_edit: request body did not parse as JSON; deck edit dropped', notes)

        rpc.handle_party_deck_edit(
            valid_edit,
            stage=fake_stage,
            player_mode=lambda: player.mode,
            note_fn=notes.append,
            on_beast_linked=lambda: None,
        )
        self.assertEqual(len(stages), 2)
        self.assertTrue(player.dirty)
        self.assertEqual(player.data['party']['active_deck'], 1)
        self.assertEqual(player.data['party']['decks'][1]['name'], 'Unit Test Party')

        direct_notes = []
        direct_player = _FakeDeckPlayer()
        self.assertTrue(rpc.apply_party_deck_edit(direct_player, valid_edit, note_fn=direct_notes.append))
        self.assertEqual(direct_notes, [])
        self.assertTrue(direct_player.dirty)


if __name__ == '__main__':
    unittest.main()
