"""Unit tests for single-item and multi-item JP/community login campaign mail delivery."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE), str(SOURCE / 'server')]

import ffbe_player  # noqa: E402
import ffbe_state  # noqa: E402
from player_state import PlayerState  # noqa: E402


def _make_player(mode: str = 'live') -> PlayerState:
    player = PlayerState.__new__(PlayerState)
    player.path = ''
    player.data = {'mailbox': []}
    player.mode = mode
    player.dirty = False
    return player


class DeliverCampaignLoginMailTests(unittest.TestCase):
    def test_delivers_single_and_multi_item_entries_idempotently(self):
        player = _make_player()
        with patch.object(player, '_can_credit', return_value=True):
            ffbe_player.deliver_jp_campaign_login_mail(player)

        config = json.loads(
            (SOURCE / 'server' / 'raid_archive.json').read_text(encoding='utf8')
        )['jp_login_campaign_rewards']
        self.assertEqual(len(player.mailbox), len(config))
        self.assertTrue(player.dirty)

        thanksgiving = next(
            m for m in player.mailbox
            if m['mail_id'] == config['thanksgiving_rains_turkey_2026']['mail_id']
        )
        self.assertEqual(len(thanksgiving['items']), 7)
        self.assertEqual(
            [(it['item_type'], it['item_id'], it['count']) for it in thanksgiving['items']],
            [(it['kind'], it['id'], it['count'])
             for it in config['thanksgiving_rains_turkey_2026']['items']],
        )

        discord = next(
            m for m in player.mailbox
            if m['mail_id'] == config['discord_1000_members_2026']['mail_id']
        )
        self.assertEqual(
            [(it['item_type'], it['item_id'], it['count']) for it in discord['items']],
            [(20, 235018200, 5000)],
        )
        self.assertTrue(
            player.data['exvius_jp_login_campaigns']['thanksgiving_rains_turkey_2026']
        )

        # Second call is idempotent and delivers no duplicate mails.
        player.dirty = False
        with patch.object(player, '_can_credit', return_value=True):
            ffbe_player.deliver_jp_campaign_login_mail(player)
        self.assertEqual(len(player.mailbox), len(config))
        self.assertFalse(player.dirty)

    def test_rejects_multi_item_entry_with_uncreditable_item_before_delivery(self):
        player = _make_player()
        archive = {
            'jp_login_campaign_rewards': {
                'multi_bad': {
                    'mail_id': '939999999901',
                    'title': 'Bad Bundle',
                    'message': 'Should fail atomically',
                    'items': [
                        {'kind': 20, 'id': 101099900, 'count': 1},
                        {'kind': 20, 'id': 999999999, 'count': 1},
                    ],
                }
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            fake_module = Path(tmp) / 'ffbe_player.py'
            (Path(tmp) / 'raid_archive.json').write_text(json.dumps(archive), encoding='utf8')
            with patch.object(ffbe_player, '__file__', str(fake_module)), \
                 patch.object(player, '_can_credit', side_effect=[True, False]):
                with self.assertRaisesRegex(ValueError, 'no native unit master'):
                    ffbe_player.deliver_jp_campaign_login_mail(player)
        self.assertEqual(player.mailbox, [])
        self.assertNotIn('exvius_jp_login_campaigns', player.data)

    def test_rejects_empty_items_list(self):
        player = _make_player()
        archive = {
            'jp_login_campaign_rewards': {
                'empty_bundle': {
                    'mail_id': '939999999902',
                    'title': 'Empty Bundle',
                    'message': 'Should reject empty items list',
                    'items': [],
                }
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            fake_module = Path(tmp) / 'ffbe_player.py'
            (Path(tmp) / 'raid_archive.json').write_text(json.dumps(archive), encoding='utf8')
            with patch.object(ffbe_player, '__file__', str(fake_module)):
                with self.assertRaisesRegex(ValueError, 'non-empty list'):
                    ffbe_player.deliver_jp_campaign_login_mail(player)
        self.assertEqual(player.mailbox, [])
        self.assertNotIn('exvius_jp_login_campaigns', player.data)

    def test_deliver_login_mail_handles_vw9rp3i4_without_keyerror(self):
        player = _make_player()
        spec = {'f5bA4wFx': []}
        with patch.object(ffbe_state.State, 'player', player), \
             patch.object(player, '_can_credit', return_value=True):
            result = ffbe_player.deliver_login_mail(spec, 'vw9RP3i4')
        self.assertIs(result, spec)
        self.assertIn('thanksgiving_rains_turkey_2026', player.data['exvius_jp_login_campaigns'])


if __name__ == '__main__':
    unittest.main()
