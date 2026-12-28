"""Focused unit and parity tests for contained atomic PlayerState saves."""
from __future__ import annotations

import copy
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
SERVER = SOURCE / 'server'
sys.path[:0] = [str(SOURCE), str(SERVER)]

from player_state import PlayerState


def _synthetic_player(mode: str = 'live', lapis: int = 123) -> PlayerState:
    player = object.__new__(PlayerState)
    player.mode = mode
    player.dirty = True
    player.data = {
        'progress': {
            'switches': {},
            'cleared_challenges': {},
            'paid_challenges': {},
        },
        'currencies': {'lapis_free': lapis, 'lapis_paid': 0, 'gil': 0},
        'meta': {'overlay': []},
    }
    player._overlay_undo = {}
    player._overlay_labels = []
    player._volatile_switches = set()
    player._base_overlay_labels = []
    player._stager = None
    return player


class PlayerStateSaveBehavior(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory(prefix='test-ps-save-')
        self.addCleanup(self.work.cleanup)
        self.base = Path(self.work.name)

    def test_stale_legacy_tmp_symlink_is_ignored_and_outside_file_untouched(self):
        outside = self.base / 'outside.txt'
        outside.write_text('sentinel', encoding='utf-8')
        state_dir = self.base / 'private/state'
        state_dir.mkdir(parents=True)
        save_path = state_dir / 'campaign.json'
        legacy_tmp = Path(str(save_path) + '.tmp')
        legacy_tmp.symlink_to(outside)

        player = _synthetic_player(lapis=777)
        saved = player.save(str(save_path))

        self.assertTrue(saved)
        self.assertFalse(player.dirty)
        self.assertEqual(outside.read_text(encoding='utf-8'), 'sentinel')
        self.assertFalse(save_path.is_symlink())
        self.assertTrue(save_path.is_file())
        self.assertEqual(json.loads(save_path.read_text(encoding='utf-8'))['currencies']['lapis_free'], 777)
        self.assertTrue(legacy_tmp.is_symlink())

    def test_symlinked_target_save_path_is_rejected_without_outside_write(self):
        outside = self.base / 'outside.json'
        outside.write_text('{"sentinel": true}', encoding='utf-8')
        state_dir = self.base / 'private/state'
        state_dir.mkdir(parents=True)
        save_path = state_dir / 'campaign.json'
        save_path.symlink_to(outside)

        player = _synthetic_player(lapis=500)
        saved = player.save(str(save_path))

        self.assertFalse(saved)
        self.assertTrue(player.dirty)
        self.assertEqual(outside.read_text(encoding='utf-8'), '{"sentinel": true}')
        self.assertTrue(save_path.is_symlink())

    def test_symlinked_save_parent_is_rejected_without_outside_write(self):
        outside_dir = self.base / 'outside_dir'
        outside_dir.mkdir(parents=True)
        private = self.base / 'private'
        private.mkdir(parents=True)
        state_dir = private / 'state'
        state_dir.symlink_to(outside_dir, target_is_directory=True)
        save_path = state_dir / 'campaign.json'

        player = _synthetic_player(lapis=500)
        saved = player.save(str(save_path))

        self.assertFalse(saved)
        self.assertTrue(player.dirty)
        self.assertFalse((outside_dir / 'campaign.json').exists())
        self.assertEqual(list(outside_dir.iterdir()), [])

    def test_path_escaping_allowed_root_is_rejected(self):
        from save_staging import AtomicSaveStager

        allowed = self.base / 'private/state'
        allowed.mkdir(parents=True)
        outside_target = self.base / 'other/campaign.json'
        outside_target.parent.mkdir(parents=True)
        outside_target.write_text('{"old": true}', encoding='utf-8')

        stager = AtomicSaveStager(allowed_root=allowed)
        player = _synthetic_player(lapis=999)
        player._stager = stager
        saved = player.save(str(outside_target))

        self.assertFalse(saved)
        self.assertTrue(player.dirty)
        self.assertEqual(outside_target.read_text(encoding='utf-8'), '{"old": true}')

    def test_ancestor_symlink_under_allowed_root_is_rejected(self):
        from save_staging import AtomicSaveStager

        allowed = self.base / 'private/state'
        allowed.mkdir(parents=True)
        outside_dir = self.base / 'outside_nested'
        outside_dir.mkdir(parents=True)
        (allowed / 'nested').symlink_to(outside_dir, target_is_directory=True)
        target = allowed / 'nested/deep/campaign.json'

        stager = AtomicSaveStager(allowed_root=allowed)
        player = _synthetic_player(lapis=999)
        player._stager = stager
        saved = player.save(str(target))

        self.assertFalse(saved)
        self.assertTrue(player.dirty)
        self.assertFalse((outside_dir / 'deep').exists())

    def test_pre_replace_failures_preserve_previous_save_and_clean_up_staging(self):
        from save_staging import AtomicSaveStager

        state_dir = self.base / 'state'
        state_dir.mkdir(parents=True)
        save_path = state_dir / 'campaign.json'
        save_path.write_text('{"previous": 1}', encoding='utf-8')

        def fail_fsync(_fd):
            raise OSError(errno.EIO, 'simulated fsync failure')

        def fail_replace(_src, _dst):
            raise OSError(errno.EACCES, 'simulated replace failure')

        for label, kwargs in (
            ('fsync', {'fsync': fail_fsync}),
            ('replace', {'replace': fail_replace}),
        ):
            with self.subTest(failure=label):
                stager = AtomicSaveStager(allowed_root=state_dir, **kwargs)
                player = _synthetic_player(lapis=42)
                saved = player.save(str(save_path), stager=stager)

                self.assertFalse(saved)
                self.assertTrue(player.dirty)
                self.assertEqual(save_path.read_text(encoding='utf-8'), '{"previous": 1}')
                leftovers = [p for p in state_dir.iterdir() if p.name != 'campaign.json']
                self.assertEqual(leftovers, [], f'leftover staging files: {leftovers}')

    def test_post_replace_dir_fsync_error_does_not_split_brain(self):
        from save_staging import AtomicSaveStager

        state_dir = self.base / 'state'
        state_dir.mkdir(parents=True)
        save_path = state_dir / 'campaign.json'
        save_path.write_text('{"previous": 1}', encoding='utf-8')

        for exc in (
            OSError(errno.EINVAL, 'unsupported'),
            OSError(errno.ENOTSUP, 'unsupported'),
            OSError(errno.EIO, 'unexpected post-replace sync error'),
        ):
            with self.subTest(errno=exc.errno):
                def fail_sync_dir(_directory, err=exc):
                    raise err

                stager = AtomicSaveStager(allowed_root=state_dir, sync_dir=fail_sync_dir)
                player = _synthetic_player(lapis=888)
                saved = player.save(str(save_path), stager=stager)

                self.assertTrue(saved)
                self.assertFalse(player.dirty)
                self.assertEqual(
                    json.loads(save_path.read_text(encoding='utf-8'))['currencies']['lapis_free'],
                    888,
                )

    def test_non_live_modes_do_not_create_dirs_or_invoke_stager(self):
        from save_staging import SaveFileStager

        calls = []

        class RecordingStager:
            def write_text_atomic(self, path, content):
                calls.append((path, content))

        self.assertIsInstance(RecordingStager(), SaveFileStager)
        target = self.base / 'missing_dir/campaign.json'
        for mode in ('ephemeral', 'frozen'):
            with self.subTest(mode=mode):
                player = _synthetic_player(mode=mode)
                saved = player.save(str(target), force=False, stager=RecordingStager())
                self.assertFalse(saved)
                self.assertEqual(calls, [])
                self.assertFalse(target.parent.exists())

    def test_bare_relative_filename_and_overlay_force_semantics(self):
        cwd_dir = self.base / 'cwd_save'
        cwd_dir.mkdir(parents=True)
        prev = os.getcwd()
        os.chdir(cwd_dir)
        try:
            player = _synthetic_player(lapis=10)
            player.apply_set('currencies.lapis_free', 999)
            self.assertTrue(player.save('bare.json', force=False))
            self.assertEqual(json.loads((cwd_dir / 'bare.json').read_text(encoding='utf-8'))['currencies']['lapis_free'], 10)
            self.assertEqual(json.loads((cwd_dir / 'bare.json').read_text(encoding='utf-8'))['meta']['overlay'], [])

            self.assertTrue(player.save('bare.json', force=True))
            saved = json.loads((cwd_dir / 'bare.json').read_text(encoding='utf-8'))
            self.assertEqual(saved['currencies']['lapis_free'], 999)
            self.assertEqual(saved['meta']['overlay'], ['currencies.lapis_free=999'])
        finally:
            os.chdir(prev)

    def test_deepcopy_preserves_stager_with_allowed_root(self):
        from save_staging import AtomicSaveStager

        allowed = self.base / 'private/state'
        allowed.mkdir(parents=True)
        stager = AtomicSaveStager(allowed_root=allowed)
        player = _synthetic_player(lapis=55)
        player._stager = stager

        cloned = copy.deepcopy(player)
        self.assertIs(cloned._stager, stager)
        self.assertFalse(cloned.save(str(self.base / 'escape.json')))
        self.assertFalse((self.base / 'escape.json').exists())

    def test_legacy_and_ios_revival_profile_parity_in_subprocesses(self):
        script = '''
import json, os, sys, tempfile
from pathlib import Path

source, server, profile_name = sys.argv[1:4]
sys.path[:0] = [source, server]
os.environ['EXVIUS_ENGINE_PROFILE'] = profile_name
from engine_profile import select_profile
select_profile(profile_name)
import player_state

with tempfile.TemporaryDirectory(prefix=f'ps-parity-{profile_name}-') as td:
    base = Path(td)
    outside = base / 'outside.txt'
    outside.write_text('sentinel', encoding='utf-8')
    state = base / 'private/state/campaign.json'
    state.parent.mkdir(parents=True)
    Path(str(state) + '.tmp').symlink_to(outside)

    player = object.__new__(player_state.PlayerState)
    player.mode = 'live'
    player.dirty = True
    player.data = {
        'progress': {'switches': {}, 'cleared_challenges': {}, 'paid_challenges': {}},
        'meta': {'overlay': []},
    }
    player._overlay_undo = {}
    player._overlay_labels = []
    player._volatile_switches = set()
    player._base_overlay_labels = []

    saved = player.save(str(state))
    assert saved is True, f'{profile_name}: expected saved=True'
    assert not state.is_symlink(), f'{profile_name}: state became symlink'
    assert outside.read_text(encoding='utf-8') == 'sentinel', f'{profile_name}: outside mutated'
    assert json.loads(state.read_text(encoding='utf-8'))['meta']['overlay'] == []
'''
        for profile in ('legacy', 'ios-revival'):
            with self.subTest(profile=profile):
                proc = subprocess.run(
                    [sys.executable, '-B', '-c', script, str(SOURCE), str(SERVER), profile],
                    text=True, capture_output=True, check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class AtomicSaveStagerDirectBehavior(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory(prefix='test-stager-direct-')
        self.addCleanup(self.work.cleanup)
        self.base = Path(self.work.name)

    def test_write_text_atomic_rejects_empty_path(self):
        from save_staging import AtomicSaveStager

        stager = AtomicSaveStager()
        with self.assertRaises(ValueError):
            stager.write_text_atomic('', '{}')

    def test_write_text_atomic_rejects_symlinked_target_parent_and_ancestor(self):
        from save_staging import AtomicSaveStager

        outside_file = self.base / 'outside.json'
        outside_file.write_text('{"sentinel": true}', encoding='utf-8')
        outside_dir = self.base / 'outside_dir'
        outside_dir.mkdir()

        allowed = self.base / 'private/state'
        allowed.mkdir(parents=True)

        # Symlinked target
        sym_target = allowed / 'campaign.json'
        sym_target.symlink_to(outside_file)
        with self.subTest(case='target'):
            stager = AtomicSaveStager(allowed_root=allowed)
            with self.assertRaises(ValueError):
                stager.write_text_atomic(sym_target, '{"new": true}')
            self.assertEqual(outside_file.read_text(encoding='utf-8'), '{"sentinel": true}')

        # Symlinked parent
        sym_parent = self.base / 'private/sym_state'
        sym_parent.symlink_to(outside_dir, target_is_directory=True)
        with self.subTest(case='parent'):
            stager = AtomicSaveStager()
            with self.assertRaises(ValueError):
                stager.write_text_atomic(sym_parent / 'campaign.json', '{"new": true}')
            self.assertEqual(list(outside_dir.iterdir()), [])

        # Symlinked ancestor inside allowed_root
        sym_ancestor = allowed / 'nested'
        sym_ancestor.symlink_to(outside_dir, target_is_directory=True)
        with self.subTest(case='ancestor'):
            stager = AtomicSaveStager(allowed_root=allowed)
            with self.assertRaises(ValueError):
                stager.write_text_atomic(sym_ancestor / 'deep/campaign.json', '{"new": true}')
            self.assertFalse((outside_dir / 'deep').exists())

    def test_write_text_atomic_rejects_path_escaping_allowed_root(self):
        from save_staging import AtomicSaveStager

        allowed = self.base / 'private/state'
        allowed.mkdir(parents=True)
        escaped = self.base / 'other/campaign.json'
        escaped.parent.mkdir(parents=True)
        escaped.write_text('{"old": true}', encoding='utf-8')

        stager = AtomicSaveStager(allowed_root=allowed)
        with self.assertRaises(ValueError):
            stager.write_text_atomic(escaped, '{"new": true}')
        self.assertEqual(escaped.read_text(encoding='utf-8'), '{"old": true}')

    def test_write_text_atomic_propagates_pre_replace_oserror_and_cleans_staging(self):
        from save_staging import AtomicSaveStager

        state_dir = self.base / 'state'
        state_dir.mkdir(parents=True)
        save_path = state_dir / 'campaign.json'
        save_path.write_text('{"previous": 1}', encoding='utf-8')

        def fail_fsync(_fd):
            raise OSError(errno.EIO, 'simulated fsync failure')

        def fail_replace(_src, _dst):
            raise OSError(errno.EACCES, 'simulated replace failure')

        for label, kwargs in (
            ('fsync', {'fsync': fail_fsync}),
            ('replace', {'replace': fail_replace}),
        ):
            with self.subTest(failure=label):
                stager = AtomicSaveStager(allowed_root=state_dir, **kwargs)
                with self.assertRaises(OSError):
                    stager.write_text_atomic(save_path, '{"next": 2}')
                self.assertEqual(save_path.read_text(encoding='utf-8'), '{"previous": 1}')
                leftovers = [p for p in state_dir.iterdir() if p.name != 'campaign.json']
                self.assertEqual(leftovers, [], f'leftover staging files: {leftovers}')

    def test_write_text_atomic_ignores_stale_legacy_tmp_symlink(self):
        from save_staging import AtomicSaveStager

        outside = self.base / 'outside.txt'
        outside.write_text('sentinel', encoding='utf-8')
        state_dir = self.base / 'private/state'
        state_dir.mkdir(parents=True)
        save_path = state_dir / 'campaign.json'
        legacy_tmp = Path(str(save_path) + '.tmp')
        legacy_tmp.symlink_to(outside)

        stager = AtomicSaveStager(allowed_root=state_dir)
        stager.write_text_atomic(save_path, '{"ok": true}')

        self.assertEqual(outside.read_text(encoding='utf-8'), 'sentinel')
        self.assertFalse(save_path.is_symlink())
        self.assertEqual(save_path.read_text(encoding='utf-8'), '{"ok": true}')
        self.assertTrue(legacy_tmp.is_symlink())


if __name__ == '__main__':
    unittest.main()
