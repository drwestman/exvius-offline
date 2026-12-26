"""Synthetic unit tests for Twinkling Treant clear_drops and present_opening Mailbox delivery."""
import copy
import json
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE), str(SOURCE / 'server')]

import exvius_raid_progress as raid


class _FakePlayer:
    def __init__(self, *, can_credit=True, allow_mail=True):
        self.mode = 'normal'
        self.data = {'exvius_repeat': {'attempt': {
            'mid': '69980104',
            'status': 'completed',
            'cleared': True,
            'sequence': 7,
            'raid_boss_hp': 1000,
        }}}
        self.dirty = False
        self.mail = []
        self._can_credit_result = can_credit
        self._allow_mail = allow_mail

    def _can_credit(self, _reward):
        return self._can_credit_result

    def _grant_items(self, items):
        return list(items)

    def deliver_mail(self, title, items, *, mail_id=None, message=''):
        if not self._allow_mail:
            return None
        entry = {'title': title, 'items': list(items), 'message': message}
        self.mail.append(entry)
        self.data.setdefault('mail', []).append(entry)
        return entry


class RaidPresentDropsTest(unittest.TestCase):
    def setUp(self):
        archive = json.loads((SOURCE / 'server' / 'raid_archive.json').read_text(encoding='utf-8'))
        self.treant = next(e for e in archive['events'] if str(e.get('event_id')) == '6998')
        self.present_opening = archive['present_opening']
        self.plaintext = json.dumps({'nSG9Jb1s': [{'NYb0Cri6': 'TOTAL_DAMAGE', '6gAX1BpC': '1000'}]})

    def test_present_opening_covers_all_expected_reward_kinds(self):
        kinds = {
            r['kind']
            for present in self.present_opening.values()
            for outcome in present['outcomes']
            for r in outcome['rewards']
        }
        self.assertEqual(kinds, {10, 20, 21, 22, 50})

    def test_given_cleared_twinkling_treant_when_settled_then_deliver_present_mail_idempotently(self):
        player = _FakePlayer()
        rng = random.Random(42)
        with patch.object(raid, 'personal_event', return_value=self.treant), \
                patch.object(raid, 'random', rng):
            reply = raid.apply_personal_raid_result(player, {'09HRWXDf': [{}]}, '69980104', self.plaintext)
            self.assertIn('dg5ZV3kQ', reply)
            present_mail = [m for m in player.mail if 'Present' in m['title']]
            self.assertTrue(present_mail)
            for msg in present_mail:
                self.assertTrue(msg['title'].startswith('Twinkling Treant: '))
                self.assertTrue(msg['message'])
                self.assertTrue(msg['items'])
            first_mail_count = len(player.mail)
            receipt = player.data['exvius_raid_progress']['personal_events']['6998']['receipts']['7']
            self.assertEqual(len(receipt['clear_drops']), len(present_mail))
            # Retrying the same receipt must not re-roll or duplicate mail.
            raid.apply_personal_raid_result(player, {'09HRWXDf': [{}]}, '69980104', self.plaintext)
            self.assertEqual(len(player.mail), first_mail_count)

    def test_given_multi_item_forticite_bundle_when_opened_then_deliver_all_six_attachments(self):
        player = _FakePlayer()
        small = self.present_opening['106990401']
        forticite = next(o for o in small['outcomes'] if len(o['rewards']) == 6)
        event = dict(self.treant, clear_drops={'69980104': [{'weight': 100, 'kind': 20, 'id': 106990401, 'count': 1}]})
        synthetic_present = {'106990401': {'name': 'Small Present', 'outcomes': [forticite]}}
        with patch.object(raid, 'personal_event', return_value=event), \
                patch.object(raid, '_present_opening', return_value=synthetic_present):
            raid.apply_personal_raid_result(player, {'09HRWXDf': [{}]}, '69980104', self.plaintext)
        present_mail = [m for m in player.mail if 'Present' in m['title']]
        self.assertEqual(len(present_mail), 1)
        self.assertEqual(present_mail[0]['title'], 'Twinkling Treant: Small Present')
        self.assertEqual(present_mail[0]['message'], forticite['label'])
        self.assertEqual(len(present_mail[0]['items']), 6)

    def test_given_failed_credit_or_mail_delivery_when_settling_then_roll_back_atomically(self):
        for kwargs in ({'can_credit': False}, {'allow_mail': False}):
            with self.subTest(**kwargs):
                player = _FakePlayer(**kwargs)
                before = copy.deepcopy(player.data)
                with patch.object(raid, 'personal_event', return_value=self.treant):
                    with self.assertRaises(ValueError):
                        raid.apply_personal_raid_result(player, {'09HRWXDf': [{}]}, '69980104', self.plaintext)
                self.assertEqual(player.data, before)
                self.assertFalse(player.dirty)
                present_mail = [m for m in player.mail if 'Present' in m['title']]
                self.assertEqual(present_mail, [])

    def test_given_uncleared_attempt_when_settling_then_skip_present_drops(self):
        player = _FakePlayer()
        player.data['exvius_repeat']['attempt']['cleared'] = False
        with patch.object(raid, 'personal_event', return_value=self.treant):
            raid.apply_personal_raid_result(player, {'09HRWXDf': [{}]}, '69980104', self.plaintext)
        present_mail = [m for m in player.mail if 'Present' in m['title']]
        self.assertEqual(present_mail, [])


if __name__ == '__main__':
    unittest.main()
