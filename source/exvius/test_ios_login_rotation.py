"""Unit and synthetic integration tests for iOS 28-day login rotation and holiday gifts."""
import copy
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / 'server'
if str(SERVER) not in sys.path:
    sys.path.insert(0, str(SERVER))

import test_ios_summons as harness
import revival_login_rotation as login_rotation
import revival_mail_rewards as rewards
import revival_summons as summons
from ios_server import queries
from ios_server.config import Configuration

NOW = harness.NOW


class LoginRotationPolicyTests(unittest.TestCase):
    def test_module_does_not_import_engine_state_loader(self):
        probe = (
            'import sys; sys.path.insert(0, %r); '
            'import revival_login_rotation; '
            'assert "player_state" not in sys.modules; '
            'assert "capture_server" not in sys.modules'
        ) % str(SERVER)
        result = subprocess.run([sys.executable, '-c', probe], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_all_twelve_months_partition_days_one_through_twenty_eight(self):
        cal = login_rotation.load_rotation()
        self.assertEqual(len(cal.shared_days), 22)
        self.assertEqual(set(cal.monthly_days), {f'{m:02d}' for m in range(1, 13)})
        shared_keys = set(cal.shared_days)
        all_days = {str(d) for d in range(1, 29)}
        for month_num in range(1, 13):
            month_key = f'{month_num:02d}'
            month_override = cal.monthly_days[month_key]
            self.assertEqual(set(month_override), {'4', '11', '14', '18', '25', '28'})
            self.assertTrue(shared_keys.isdisjoint(month_override))
            self.assertEqual(shared_keys | set(month_override), all_days)
            board = login_rotation.month_days(month_num, rotation=cal)
            self.assertEqual(set(board), all_days)
            for day_key, row in board.items():
                self.assertEqual(set(row), {'type', 'id', 'count'})
                self.assertGreater(row['count'], 0)
            # Month-specific override wins on day 4.
            k4, i4, c4 = month_override['4']
            self.assertEqual(board['4'], {'type': k4, 'id': i4, 'count': c4})
        # Cached calendar maps are immutable MappingProxyType instances.
        with self.assertRaises(TypeError):
            cal.shared_days['1'] = (50, 1, 999)
        with self.assertRaises(TypeError):
            cal.monthly_days['01']['4'] = (50, 1, 999)

    def test_month_days_rejects_invalid_month_number(self):
        for bad in (0, 13, -1, '01', None, True):
            with self.assertRaises(ValueError):
                login_rotation.month_days(bad)

    def test_all_six_holidays_across_multiple_years(self):
        raw_doc = json.loads((SERVER / 'login_calendar.json').read_text(encoding='utf-8'))
        easter_table = raw_doc['rotation']['holidays']['easter']['dates']
        for year in range(2026, 2037):
            self.assertEqual(login_rotation.holiday_date('new_year', year), date(year, 1, 1))
            self.assertEqual(login_rotation.holiday_date('valentine', year), date(year, 2, 14))
            self.assertEqual(login_rotation.holiday_date('halloween', year), date(year, 10, 31))
            self.assertEqual(login_rotation.holiday_date('christmas', year), date(year, 12, 25))
            easter = login_rotation.holiday_date('easter', year)
            self.assertEqual(easter, summons._easter(year))
            self.assertEqual(easter.weekday(), 6)  # Sunday
            if str(year) in easter_table:
                self.assertEqual(easter.strftime('%m-%d'), easter_table[str(year)])
            thanksgiving = login_rotation.holiday_date('thanksgiving', year)
            self.assertEqual(thanksgiving.month, 11)
            self.assertEqual(thanksgiving.weekday(), 3)  # Thursday
            self.assertTrue(22 <= thanksgiving.day <= 28)

        # Spot-check known Thanksgiving dates.
        self.assertEqual(login_rotation.holiday_date('thanksgiving', 2026), date(2026, 11, 26))
        self.assertEqual(login_rotation.holiday_date('thanksgiving', 2027), date(2027, 11, 25))
        self.assertEqual(login_rotation.holiday_date('easter', 2026), date(2026, 4, 5))

    def test_holiday_date_rejects_unknown_key_or_year(self):
        with self.assertRaises(ValueError):
            login_rotation.holiday_date('arbor_day', 2026)
        with self.assertRaises(ValueError):
            login_rotation.holiday_date('christmas', 0)

    def test_daily_receipt_key_and_mail_id_helpers(self):
        self.assertEqual(login_rotation.DAILY_MAIL_ID_BASE, 951000000000)
        self.assertEqual(login_rotation.daily_receipt_key('2026-12'), 'rotation:2026-12')
        self.assertEqual(login_rotation.daily_mail_id_for('2026-12', 1), '951020261201')
        self.assertEqual(login_rotation.daily_mail_id_for('2026-12', 28), '951020261228')
        self.assertNotEqual(
            login_rotation.daily_mail_id_for('2026-12', 1),
            str(900000000000 + 202612 * 100 + 1),
        )
        for bad_period in ('', '2026-13', '2026-00', '202612', '26-12', '2026-1', 202612, None):
            with self.assertRaises(ValueError):
                login_rotation.daily_receipt_key(bad_period)
            with self.assertRaises(ValueError):
                login_rotation.daily_mail_id_for(bad_period, 1)
        for bad_day in (0, 29, -1, '1', True, None):
            with self.assertRaises(ValueError):
                login_rotation.daily_mail_id_for('2026-12', bad_day)

    def test_malformed_rotation_schema_fails_visibly(self):
        base = json.loads((SERVER / 'login_calendar.json').read_text(encoding='utf-8'))
        mutations = []

        # Missing day in monthly_days.
        m1 = copy.deepcopy(base)
        del m1['rotation']['monthly_days']['01']['28']
        mutations.append(m1)

        # Overlapping day between shared_days and monthly_days.
        m2 = copy.deepcopy(base)
        m2['rotation']['monthly_days']['01']['1'] = [50, 1, 100]
        mutations.append(m2)

        # Invalid month key.
        m3 = copy.deepcopy(base)
        m3['rotation']['monthly_days']['13'] = m3['rotation']['monthly_days'].pop('12')
        mutations.append(m3)

        # Malformed triple (non-positive count).
        m4 = copy.deepcopy(base)
        m4['rotation']['shared_days']['1'] = [50, 1, 0]
        mutations.append(m4)

        # Malformed triple (wrong length).
        m5 = copy.deepcopy(base)
        m5['rotation']['shared_days']['1'] = [50, 1]
        mutations.append(m5)

        # Missing holiday key.
        m6 = copy.deepcopy(base)
        del m6['rotation']['holidays']['christmas']
        mutations.append(m6)

        # Fixed date specified on movable holiday.
        m7 = copy.deepcopy(base)
        m7['rotation']['holidays']['easter']['date'] = '04-05'
        mutations.append(m7)

        # Invalid MM-DD on fixed holiday (including leap day 02-29).
        m8 = copy.deepcopy(base)
        m8['rotation']['holidays']['halloween']['date'] = '13-40'
        mutations.append(m8)

        m9 = copy.deepcopy(base)
        m9['rotation']['holidays']['valentine']['date'] = '02-29'
        mutations.append(m9)

        with tempfile.TemporaryDirectory() as tmp:
            for idx, doc in enumerate(mutations):
                path = Path(tmp) / f'bad_{idx}.json'
                path.write_text(json.dumps(doc), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'Invalid login calendar rotation metadata'):
                    login_rotation.load_rotation(path=path)

    def test_malformed_receipts_fail_visibly(self):
        for bad in (
            [],
            'bad',
            {'2026:arbor_day': True},
            {'26:christmas': True},
            {'2026:christmas': 1},
            {'2026:christmas': 'yes'},
        ):
            data = {'exvius_holiday_gifts': bad}
            with self.assertRaisesRegex(ValueError, 'Invalid iOS holiday gift receipts'):
                login_rotation.read_receipts(data)
            with self.assertRaisesRegex(ValueError, 'Invalid iOS holiday gift receipts'):
                login_rotation.plan(data, datetime(2026, 12, 25, 12, tzinfo=timezone.utc))

    def test_v1_omitted_setting_defaults_enabled_without_mutation_and_opt_out_disables(self):
        data = harness.campaign()
        rewards.initialize(data)
        del data['ios_mail_rewards']['settings']['holiday_gifts']
        before = copy.deepcopy(data)
        self.assertTrue(login_rotation.is_enabled(data))
        christmas_utc = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)
        grants = login_rotation.plan(data, christmas_utc)
        self.assertEqual([g.receipt_key for g in grants], ['2026:christmas'])
        self.assertEqual(grants[0].mail_id, '950000202606')
        self.assertEqual(data, before)

        opted_out = harness.campaign()
        with patch.dict(os.environ, {'EXVIUS_HOLIDAY_GIFTS': '0'}):
            rewards.initialize(opted_out)
        self.assertFalse(opted_out['ios_mail_rewards']['settings']['holiday_gifts'])
        self.assertFalse(login_rotation.is_enabled(opted_out))
        self.assertEqual(login_rotation.plan(opted_out, christmas_utc), ())

    def test_timezone_boundary_uses_campaign_saved_timezone(self):
        data = harness.campaign()
        rewards.initialize(data)
        # 2026-12-25 04:59:59 UTC is 2026-12-24 23:59:59 EST in America/New_York.
        before_midnight = datetime(2026, 12, 25, 4, 59, 59, tzinfo=timezone.utc)
        at_midnight = datetime(2026, 12, 25, 5, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(login_rotation.plan(data, before_midnight), ())
        grants = login_rotation.plan(data, at_midnight)
        self.assertEqual([g.receipt_key for g in grants], ['2026:christmas'])

    def test_naive_datetime_rejected(self):
        data = harness.campaign()
        rewards.initialize(data)
        with self.assertRaisesRegex(ValueError, 'timezone'):
            login_rotation.plan(data, datetime(2026, 12, 25, 12, 0, 0))


class HolidayMailIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'runtime'
        self.data_dir = Path(self.tmp.name) / 'data'
        self.root.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.config = Configuration(root=self.root, data=self.data_dir)
        self.state_file = self.config.state_file
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

    def _make_player(self, *, holiday_gifts='1', mode='live'):
        from player_state import PlayerState
        data = harness.campaign()
        with patch.dict(os.environ, {
            'EXVIUS_WEEKLY_GIFT': '',
            'EXVIUS_REPLAY_MAILS': '0',
            'EXVIUS_FREE_EVENT_UNITS': '0',
            'EXVIUS_ADVENTURER_STORY_REWARDS': '0',
            'EXVIUS_HOLIDAY_GIFTS': holiday_gifts,
        }):
            rewards.initialize(data)
        data.setdefault('progress', {'switches': {}, 'cleared_challenges': {}, 'paid_challenges': {}})
        data.setdefault('mailbox', [])
        data.setdefault('items', {})
        data.setdefault('currencies', {'lapis': 0, 'gil': 0})
        data.setdefault('login_bonus', {})
        player = PlayerState(data)
        player.mode = mode
        player._can_credit = lambda reward: reward.get('id') != 999999999
        self.assertTrue(player.save(str(self.state_file), force=True))
        return player

    def _state(self, player):
        return type('S', (), {'player': player})()

    def test_atomic_delivery_claim_delete_reload_and_next_year(self):
        from player_state import PlayerState
        import revival_mail_commands as commands

        player = self._make_player()
        channel = commands.HolidayMailChannel(
            item_serializer=lambda rows: '20:%d:%d' % (rows[0]['item_id'], rows[0]['count'])
        )
        christmas_2026 = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)
        self.assertTrue(commands.synchronize(self._state(player), self.state_file, now=christmas_2026, channels=(channel,)))
        self.assertEqual(player.data['exvius_holiday_gifts'], {'2026:christmas': True})
        mail_2026 = next(m for m in player.mailbox if m['mail_id'] == '950000202606')
        self.assertEqual(mail_2026['title'], 'Merry Christmas!')

        # Repeat sync on the same day is a no-op.
        saved_bytes = self.state_file.read_bytes()
        self.assertFalse(commands.synchronize(self._state(player), self.state_file, now=christmas_2026, channels=(channel,)))
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

        # Claim, delete, and reload from disk.
        player.data['mailbox'] = [m for m in player.mailbox if m['mail_id'] != '950000202606']
        player.save(str(self.state_file))
        reloaded = PlayerState(json.loads(self.state_file.read_text(encoding='utf-8')))
        reloaded._can_credit = lambda reward: True
        self.assertFalse(commands.synchronize(self._state(reloaded), self.state_file, now=christmas_2026, channels=(channel,)))
        self.assertEqual(reloaded.mailbox, [])

        # Next year delivers a new distinct mail_id.
        christmas_2027 = datetime(2027, 12, 25, 12, 0, 0, tzinfo=timezone.utc)
        self.assertTrue(commands.synchronize(self._state(reloaded), self.state_file, now=christmas_2027, channels=(channel,)))
        self.assertEqual(reloaded.data['exvius_holiday_gifts'], {'2026:christmas': True, '2027:christmas': True})
        self.assertEqual([m['mail_id'] for m in reloaded.mailbox], ['950000202706'])

    def test_rollback_on_bad_attachment_collision_or_save_failure(self):
        import revival_mail_commands as commands

        christmas_2026 = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)

        # Unsupported attachment rolls back cleanly.
        player = self._make_player()
        bad_channel = commands.HolidayMailChannel(item_serializer=lambda rows: '')
        before = copy.deepcopy(player.data)
        saved_bytes = self.state_file.read_bytes()
        with self.assertRaisesRegex(ValueError, 'unsupported attachments'):
            commands.synchronize(self._state(player), self.state_file, now=christmas_2026, channels=(bad_channel,))
        self.assertEqual(player.data, before)
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

        # Mail ID collision rolls back cleanly.
        player.data['mailbox'].append({'mail_id': '950000202606', 'title': 'Existing'})
        player.save(str(self.state_file))
        before = copy.deepcopy(player.data)
        saved_bytes = self.state_file.read_bytes()
        ok_channel = commands.HolidayMailChannel(item_serializer=lambda rows: '20:1:1')
        with self.assertRaisesRegex(ValueError, 'collides'):
            commands.synchronize(self._state(player), self.state_file, now=christmas_2026, channels=(ok_channel,))
        self.assertEqual(player.data, before)
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

        # Save failure rolls back cleanly alongside RewardMailChannel (no partial weekly delivery).
        player.data['mailbox'] = []
        player.data['ios_mail_rewards']['settings']['weekly_gift'] = [[23, 50, 10]]
        player.save(str(self.state_file))
        before = copy.deepcopy(player.data)
        saved_bytes = self.state_file.read_bytes()
        with patch.object(type(player), 'save', return_value=False):
            with self.assertRaises(OSError):
                commands.synchronize(
                    self._state(player),
                    self.state_file,
                    now=christmas_2026,
                    channels=(commands.RewardMailChannel(), ok_channel),
                )
        self.assertEqual(player.data, before)
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

        # Invalid holiday attachment rolls back alongside RewardMailChannel (no partial weekly delivery).
        with self.assertRaisesRegex(ValueError, 'unsupported attachments'):
            commands.synchronize(
                self._state(player),
                self.state_file,
                now=christmas_2026,
                channels=(commands.RewardMailChannel(), bad_channel),
            )
        self.assertEqual(player.data, before)
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

    def test_refuses_delivery_when_disabled_frozen_or_ephemeral(self):
        import revival_mail_commands as commands

        christmas_2026 = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)
        ok_channel = commands.HolidayMailChannel(item_serializer=lambda rows: '20:1:1')

        disabled = self._make_player(holiday_gifts='0')
        saved = self.state_file.read_bytes()
        self.assertFalse(commands.synchronize(self._state(disabled), self.state_file, now=christmas_2026, channels=(ok_channel,)))
        self.assertEqual(self.state_file.read_bytes(), saved)

        for mode in ('frozen', 'ephemeral'):
            non_live = self._make_player(mode=mode)
            saved = self.state_file.read_bytes()
            self.assertFalse(commands.synchronize(self._state(non_live), self.state_file, now=christmas_2026, channels=(ok_channel,)))
            self.assertEqual(self.state_file.read_bytes(), saved)

    def test_queries_report_malformed_receipts_and_rotation_read_only(self):
        import engine_profile
        import ffbe_player
        import ffbe_state
        import revival_mail_commands as commands
        from engine_profile import IOS_REVIVAL

        player = self._make_player()
        player.data['exvius_holiday_gifts'] = {'bad': 'nope'}
        player.save(str(self.state_file))
        saved_bytes = self.state_file.read_bytes()
        st = queries.status(self.config)
        self.assertIn('error', st)
        self.assertIn('holiday gift receipts', st['error'])
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

        # queries.rotation() rejects malformed receipts read-only.
        with self.assertRaisesRegex(ValueError, 'holiday gift receipts'):
            queries.rotation(self.config)
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

        # revival_mail_commands.receipt() rejects malformed receipts without mutation.
        prev_player = ffbe_state.State.player
        ffbe_state.State.player = player
        self.addCleanup(setattr, ffbe_state.State, 'player', prev_player)
        before_data = copy.deepcopy(player.data)
        with self.assertRaisesRegex(ValueError, 'holiday gift receipts'):
            commands.receipt({}, '{}')
        self.assertEqual(player.data, before_data)
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

        # Valid save reports holiday_gift_count == 6 in doctor.
        player.data['exvius_holiday_gifts'] = {'2026:christmas': True}
        player.save(str(self.state_file))
        saved_bytes = self.state_file.read_bytes()
        doc = queries.doctor(self.config)
        self.assertEqual(doc['holiday_gift_count'], 6)
        self.assertNotIn('error', doc)
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

        # queries.doctor() reports damaged login_calendar.json['rotation'] metadata read-only.
        with patch.object(login_rotation, 'load_rotation', side_effect=ValueError('Invalid login calendar rotation metadata: bad')):
            bad_doc = queries.doctor(self.config)
        self.assertIn('error', bad_doc)
        self.assertIn('rotation metadata', bad_doc['error'])
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

        # MailListRequest (KQHpi0D7) and queries.rotation() stay read-only on a pending holiday date.
        player.data['exvius_holiday_gifts'] = {}
        player.save(str(self.state_file))
        saved_bytes = self.state_file.read_bytes()
        before_data = copy.deepcopy(player.data)
        christmas_2026 = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)
        with patch.object(engine_profile, 'current_profile', return_value=IOS_REVIVAL):
            reply = ffbe_player.serve_mail({}, 'KQHpi0D7', '{}')
        self.assertEqual(reply['qja26wHb'], [])
        queries.rotation(self.config, now=christmas_2026)
        self.assertEqual(player.data, before_data)
        self.assertEqual(self.state_file.read_bytes(), saved_bytes)

    def test_serve_login_bonus_uses_rotation_on_ios_and_months_on_legacy(self):
        import engine_profile
        import ffbe_player
        import ffbe_state
        from engine_profile import IOS_REVIVAL, LEGACY

        player = self._make_player()
        prev_player = ffbe_state.State.player
        ffbe_state.State.player = player
        self.addCleanup(setattr, ffbe_state.State, 'player', prev_player)

        # On ios-revival during December 2026, day 4 uses monthly_days['12']['4'] = [23, 110003, 200].
        dec_2026 = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
        with patch.object(engine_profile, 'current_profile', return_value=IOS_REVIVAL):
            with patch.object(rewards, 'clock', return_value=dec_2026):
                reply = ffbe_player.serve_login_bonus({}, 'vw9RP3i4')
                ffbe_player.deliver_login_mail(reply, 'vw9RP3i4')
                first_count = len(player.mailbox)
                ffbe_player.deliver_login_mail(reply, 'vw9RP3i4')
        rows = reply['f5bA4wFx']
        self.assertEqual(len(rows), 28)
        row_by_day = {row['ifYhsWM8']: row for row in rows}
        self.assertEqual(row_by_day['1']['LcWVnqNz'], '12')
        self.assertEqual((row_by_day['4']['YWF08vZS'], row_by_day['4']['tL6G9egd'], row_by_day['4']['5GNDIwPX']),
                         ('23', '110003', '200'))
        self.assertEqual(row_by_day['1']['6tSP4s8J'], '1')
        self.assertEqual(row_by_day['2']['6tSP4s8J'], '0')

        # Daily login mail uses the rotation receipt key and disjoint 951000000000 band, idempotent same day.
        daily_mails = [m for m in player.mailbox if m.get('title') == 'SG_DAILY_LOGIN_TITLE']
        self.assertEqual(len(daily_mails), 1)
        self.assertEqual(daily_mails[0]['mail_id'], str(951000000000 + 202612 * 100 + 1))
        self.assertEqual(player.data['login_bonus']['issued_rewards']['rotation:2026-12'], 1)
        self.assertEqual(len(player.mailbox), first_count)

        # Legacy profile still uses login_calendar.json['months'] table (distinct from rotation month 12).
        expected_month, _ = ffbe_player._login_bonus_month()
        expected_month_no = str(ffbe_player._MONTH_NO[expected_month.split('-')[-1]])
        with patch.object(engine_profile, 'current_profile', return_value=LEGACY):
            legacy_reply = ffbe_player.serve_login_bonus({}, 'vw9RP3i4')
        self.assertIn('f5bA4wFx', legacy_reply)
        legacy_rows = {row['ifYhsWM8']: row for row in legacy_reply['f5bA4wFx']}
        self.assertEqual(len(legacy_rows), 28)
        self.assertEqual(legacy_rows['1']['LcWVnqNz'], expected_month_no)
        self.assertNotEqual(legacy_rows['1']['LcWVnqNz'], '12')
        expected_day4 = ffbe_player.login_calendar()[expected_month]['days']['4']
        self.assertEqual(
            (legacy_rows['4']['YWF08vZS'], legacy_rows['4']['tL6G9egd'], legacy_rows['4']['5GNDIwPX']),
            (str(expected_day4['type']), str(expected_day4['id']), str(expected_day4['count'])),
        )

    def test_mid_month_upgrade_delivers_rotation_mail_without_collision_or_legacy_mutation(self):
        import engine_profile
        import ffbe_player
        import ffbe_state
        from engine_profile import IOS_REVIVAL

        player = self._make_player()
        player.data['login_bonus'] = {
            'month': '2019-Jul',
            'day': 5,
            'last_advance': '2026-12-29',
            'issued_rewards': {'2026-12': 5},
        }
        legacy_mail = {
            'mail_id': '900020261201',
            'title': 'SG_DAILY_LOGIN_TITLE',
            'message': '1',
            'icon_type': 0,
            'attach_type': 1,
            'receive_type': 2,
            'daily_login': True,
            'items': [{'item_type': 50, 'item_id': 1, 'count': 100}],
        }
        player.data['mailbox'].append(legacy_mail)
        prev_player = ffbe_state.State.player
        ffbe_state.State.player = player
        self.addCleanup(setattr, ffbe_state.State, 'player', prev_player)

        dec_30 = datetime(2026, 12, 30, 20, 0, 0, tzinfo=timezone.utc)
        with patch.object(engine_profile, 'current_profile', return_value=IOS_REVIVAL):
            with patch.object(rewards, 'clock', return_value=dec_30):
                reply = ffbe_player.serve_login_bonus({}, 'vw9RP3i4')
                ffbe_player.deliver_login_mail(reply, 'vw9RP3i4')

        self.assertEqual(player.data['login_bonus']['month'], '2026-Dec')
        self.assertEqual(player.data['login_bonus']['day'], 1)
        self.assertEqual(player.data['login_bonus']['issued_rewards'], {'2026-12': 5, 'rotation:2026-12': 1})
        by_id = {m['mail_id']: m for m in player.mailbox if m.get('title') == 'SG_DAILY_LOGIN_TITLE'}
        self.assertIn('900020261201', by_id)
        self.assertEqual(by_id['900020261201']['receive_type'], 2)
        self.assertIn('951020261201', by_id)
        self.assertEqual(by_id['951020261201']['receive_type'], 0)
        self.assertEqual(by_id['951020261201']['message'], '1')

    def test_rotation_catches_up_unissued_reached_days_and_stays_idempotent_after_delete(self):
        import engine_profile
        import ffbe_player
        import ffbe_state
        from engine_profile import IOS_REVIVAL

        player = self._make_player()
        player.data['login_bonus'] = {
            'month': '2026-Dec',
            'day': 2,
            'last_advance': '2026-12-30',
            'issued_rewards': {'2026-12': 5},
        }
        prev_player = ffbe_state.State.player
        ffbe_state.State.player = player
        self.addCleanup(setattr, ffbe_state.State, 'player', prev_player)

        dec_30 = datetime(2026, 12, 30, 20, 0, 0, tzinfo=timezone.utc)
        with patch.object(engine_profile, 'current_profile', return_value=IOS_REVIVAL):
            with patch.object(rewards, 'clock', return_value=dec_30):
                reply = ffbe_player.serve_login_bonus({}, 'vw9RP3i4')
                ffbe_player.deliver_login_mail(reply, 'vw9RP3i4')

        daily_mails = [m for m in player.mailbox if m.get('title') == 'SG_DAILY_LOGIN_TITLE']
        self.assertEqual([m['mail_id'] for m in daily_mails], ['951020261201', '951020261202'])
        self.assertEqual([m['message'] for m in daily_mails], ['1', '2'])
        self.assertEqual(player.data['login_bonus']['issued_rewards'], {'2026-12': 5, 'rotation:2026-12': 2})

        # Repeat login same day and after deleting both mails delivers no duplicates.
        with patch.object(engine_profile, 'current_profile', return_value=IOS_REVIVAL):
            with patch.object(rewards, 'clock', return_value=dec_30):
                ffbe_player.deliver_login_mail(reply, 'vw9RP3i4')
        self.assertEqual(
            [m['mail_id'] for m in player.mailbox if m.get('title') == 'SG_DAILY_LOGIN_TITLE'],
            ['951020261201', '951020261202'],
        )
        player.data['mailbox'] = [m for m in player.mailbox if m['mail_id'] not in {'951020261201', '951020261202'}]
        with patch.object(engine_profile, 'current_profile', return_value=IOS_REVIVAL):
            with patch.object(rewards, 'clock', return_value=dec_30):
                ffbe_player.deliver_login_mail(reply, 'vw9RP3i4')
        self.assertEqual(
            [m for m in player.mailbox if m.get('title') == 'SG_DAILY_LOGIN_TITLE'],
            [],
        )

    def test_legacy_profile_keeps_legacy_receipt_key_and_single_active_day_mail_id(self):
        import engine_profile
        import ffbe_player
        import ffbe_state
        from engine_profile import LEGACY

        player = self._make_player()
        expected_month, _ = ffbe_player._login_bonus_month()
        player.data['login_bonus'] = {
            'month': expected_month,
            'day': 2,
            'last_advance': '2026-12-30',
            'issued_rewards': {},
        }
        prev_player = ffbe_state.State.player
        ffbe_state.State.player = player
        self.addCleanup(setattr, ffbe_state.State, 'player', prev_player)

        spec = {
            'f5bA4wFx': [
                {'ifYhsWM8': '1', '6tSP4s8J': '1', 'YWF08vZS': '50', 'tL6G9egd': '1', '5GNDIwPX': '100'},
                {'ifYhsWM8': '2', '6tSP4s8J': '1', 'YWF08vZS': '50', 'tL6G9egd': '1', '5GNDIwPX': '200'},
            ]
        }
        with patch.object(engine_profile, 'current_profile', return_value=LEGACY):
            ffbe_player.deliver_login_mail(spec, 'vw9RP3i4')

        daily_mails = [m for m in player.mailbox if m.get('title') == 'SG_DAILY_LOGIN_TITLE']
        self.assertEqual([m['mail_id'] for m in daily_mails], ['900020261202'])
        self.assertEqual(player.data['login_bonus']['issued_rewards'], {'2026-12': 2})
        self.assertNotIn('rotation:2026-12', player.data['login_bonus']['issued_rewards'])


if __name__ == '__main__':
    unittest.main()
