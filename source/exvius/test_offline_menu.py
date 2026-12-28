"""Verify New Game preserves the previous local save and uses fresh game state."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / 'source/server'))
from player_state import PlayerState
from offline_menu import new_game, status


class OfflineMenuTests(unittest.TestCase):
    def test_new_game_keeps_recovery_and_resets_progress(self):
        with tempfile.TemporaryDirectory(dir=PROJECT / 'source/build/android') as folder:
            path = Path(folder) / 'campaign.json'
            old = PlayerState.load('', slot='campaign')
            old.data['currencies']['lapis_free'] = 99
            self.assertTrue(old.save(str(path), force=True))
            state = SimpleNamespace(player=old, state_dirty=True)
            result = new_game(state, str(path), 'campaign')
            self.assertTrue(result['has_save'])
            self.assertEqual(state.player.data['currencies']['lapis_free'], 0)
            self.assertEqual(state.player.data['rank']['level'], 1)
            self.assertEqual(state.player.data['inventory']['items'], [])
            self.assertEqual(state.player.item_count(23, 180), 0)
            backups = list((path.parent / 'backups').glob('*.json'))
            self.assertEqual(len(backups), 1)
            self.assertEqual(json.loads(backups[0].read_text())['currencies']['lapis_free'], 99)
            self.assertEqual(PlayerState.load(str(path)).data['currencies']['lapis_free'], 0)
            self.assertEqual(PlayerState.load(str(path)).data['inventory']['items'], [])

    def test_failed_new_save_keeps_current_player_and_file(self):
        with tempfile.TemporaryDirectory(dir=PROJECT / 'source/build/android') as folder:
            path = Path(folder) / 'campaign.json'
            old = PlayerState.load('', slot='campaign')
            self.assertTrue(old.save(str(path), force=True))
            before = path.read_bytes()
            state = SimpleNamespace(player=old, state_dirty=True)
            with patch.object(PlayerState, 'save', return_value=False):
                with self.assertRaises(OSError):
                    new_game(state, str(path), 'campaign')
            self.assertIs(state.player, old)
            self.assertEqual(path.read_bytes(), before)

    def test_missing_save_disables_continue(self):
        self.assertFalse(status(SimpleNamespace(player=None), PROJECT / 'source/build/android/missing-save.json')['has_save'])

    def test_new_game_preserves_existing_stager(self):
        from save_staging import AtomicSaveStager

        def make_player(stager=None):
            player = object.__new__(PlayerState)
            player.mode = 'live'
            player.dirty = True
            player.data = {
                'identity': {'handle_name': 'Rain'},
                'rank': {'level': 1},
                'inventory': {'items': []},
                'progress': {'switches': {}, 'cleared_challenges': {}, 'paid_challenges': {}},
                'meta': {'overlay': []},
            }
            player._overlay_undo = {}
            player._overlay_labels = []
            player._volatile_switches = set()
            player._base_overlay_labels = []
            player._stager = stager
            return player

        with tempfile.TemporaryDirectory(prefix='test-offline-menu-') as folder:
            allowed = Path(folder) / 'allowed'
            allowed.mkdir()
            path = allowed / 'campaign.json'
            stager = AtomicSaveStager(allowed_root=allowed)
            old = make_player(stager=stager)
            state = SimpleNamespace(player=old, state_dirty=True)
            seen = {}

            def fake_load(_path, slot='default', mode='live', **kwargs):
                seen['stager'] = kwargs.get('stager')
                return make_player(stager=kwargs.get('stager'))

            with patch.object(PlayerState, 'load', side_effect=fake_load):
                new_game(state, str(path), 'campaign')
                self.assertIs(seen['stager'], stager)
                self.assertIs(state.player._stager, stager)

                # Target escaping allowed_root must fail closed and preserve current player.
                outside = Path(folder) / 'outside.json'
                outside.write_text('{"sentinel": true}', encoding='utf-8')
                with self.assertRaises(OSError):
                    new_game(state, str(outside), 'campaign')
                self.assertIs(state.player._stager, stager)
                self.assertEqual(outside.read_text(encoding='utf-8'), '{"sentinel": true}')


if __name__ == '__main__':
    unittest.main()
