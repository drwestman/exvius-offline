"""BDD for the iOS replay catalogue, pool rules and encrypted summon boundary."""
import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE), str(SOURCE / 'server')]

from engine_profile import IOS_REVIVAL
from replay_calendar import new_anchor
import revival_late_summons as late_summons
import revival_summons as summons

NOW = datetime(2026, 11, 9, 3, tzinfo=timezone.utc)


def campaign(now=NOW):
    return {'ios_revival': {'version': 1, 'replay': new_anchor(now, IOS_REVIVAL.replay)}}


def banner(bid, release=None, **fields):
    return dict({'id': str(bid), 'detail_id': str(bid) + '1', 'name': 'Banner ' + str(bid),
                 'release': release, 'art': {'banner': 'art_' + str(bid)},
                 'cost': {'kind': 'lapis', 'amount': 500}, 'draws': 1,
                 'pool': [{'unit_id': '100000102', 'rarity': 2, 'rate': 1}]}, **fields)


class ReplaySummonBehavior(unittest.TestCase):
    def test_given_historical_window_when_listing_then_include_sets_and_hide_future_and_jp_only(self):
        banners = [banner(1, '2016-12-16'), banner(2, '2017-01-06'),
                   banner(3, '2016-12-30', source='translated-jp-calendar'),
                   banner(4, '2016-12-23'), banner(5, name='Rare Summon'),
                   banner(6, name='NV EXVIUS Summon', permanent=True)]
        plan = summons.plan(campaign(), NOW, banners=banners, families={'6'})
        self.assertEqual(set(plan.ids), {'1', '4', '5'})
        self.assertEqual(plan.window['to'], '2017-01-06')
        after = summons.plan(campaign(), NOW + timedelta(weeks=1), banners=banners, families={'6'})
        self.assertIn('2', after.ids)
        self.assertNotIn('1', after.ids)

    def test_given_missing_anchor_when_previewed_then_use_provisional_week_without_mutation(self):
        data = {}
        plan = summons.plan(data, NOW)
        self.assertFalse(plan.anchored)
        self.assertTrue(plan.ids)
        self.assertEqual(data, {})
        future = summons.rotation(data, NOW, 3)
        self.assertFalse(future['anchored'])
        self.assertEqual([w['index'] for w in future['windows']], [0, 1, 2])
        self.assertEqual(future['windows'][1]['from'], '2017-01-06')

    def test_given_corrupt_anchor_when_selecting_then_fail_instead_of_resetting_history(self):
        data = campaign()
        data['ios_revival']['replay']['anchor_week'] = 'broken'
        with self.assertRaisesRegex(ValueError, 'Invalid iOS replay anchor'):
            summons.plan(data, NOW)

    def test_given_calendar_alias_when_selecting_then_publish_replacement_once(self):
        banners = [banner(1, '2016-12-16'), banner(2, '2016-12-16', alias_ids=['1'])]
        plan = summons.plan(campaign(), NOW, banners=banners, families=set())
        self.assertEqual(plan.ids, ('2',))

    def test_given_reloaded_catalogue_when_planned_then_refresh_duplicate_offer_identity(self):
        week = datetime(2016, 12, 20, 12, tzinfo=timezone.utc)
        same_art = {'banner': 'same-banner.png'}
        original = (banner(1, '2016-12-16', art=same_art),
                    banner(2, '2016-12-16', art=same_art))
        changed = (banner(1, '2016-12-16', art=same_art),
                   banner(2, '2016-12-16', art=same_art,
                          cost={'kind': 'lapis', 'amount': 600}))
        with patch.object(summons, 'catalogue', side_effect=(original, changed)):
            first = summons.plan(campaign(week), week)
            second = summons.plan(campaign(week), week)
        self.assertEqual(first.ids, ('1',))
        self.assertEqual(second.ids, ('1', '2'))

    def test_given_concurrent_catalogue_warmup_when_planned_then_keep_each_calendar_selection(self):
        week = datetime(2016, 12, 20, 12, tzinfo=timezone.utc)
        rows = (banner(1, '2016-12-16'),)
        state = campaign(week)
        with patch.object(summons, 'catalogue', return_value=rows):
            with ThreadPoolExecutor(max_workers=8) as workers:
                selected = list(workers.map(lambda now: summons.plan(state, now).ids,
                                            [week, week + timedelta(weeks=1)] * 12))
        self.assertEqual(selected, [('1',) if index % 2 == 0 else () for index in range(24)])

    def test_given_injected_banners_when_planned_then_leave_catalogue_identity_cache_untouched(self):
        week = datetime(2016, 12, 20, 12, tzinfo=timezone.utc)
        sentinel = ((), {})
        with patch.object(summons, '_catalogue_identity_cache', sentinel):
            plan = summons.plan(campaign(week), week, banners=(banner(1, '2016-12-16'),), families=set())
            self.assertIs(summons._catalogue_identity_cache, sentinel)
        self.assertEqual(plan.ids, ('1',))

    def test_given_alternating_catalogues_when_planned_then_each_plan_uses_its_own_identities(self):
        week = datetime(2016, 12, 20, 12, tzinfo=timezone.utc)
        same_art = {'banner': 'same-banner.png'}
        duplicate = (banner(1, '2016-12-16', art=same_art), banner(2, '2016-12-16', art=same_art))
        distinct = (banner(1, '2016-12-16', art=same_art),
                    banner(2, '2016-12-16', art=same_art, cost={'kind': 'lapis', 'amount': 600}))
        with patch.object(summons, 'catalogue', side_effect=(duplicate, distinct, duplicate, distinct)):
            selected = [summons.plan(campaign(week), week).ids for _ in range(4)]
        self.assertEqual(selected, [('1',), ('1', '2'), ('1',), ('1', '2')])

    def test_given_dated_permanent_when_replay_overlaps_then_open_only_its_historical_period(self):
        banners = [banner(1, permanent={'from': '2016-12-20', 'until': '2017-01-02'}),
                   banner(2, permanent={'from': '2020-01-01'})]
        self.assertEqual(summons.plan(campaign(), NOW, banners=banners, families=set()).ids, ('1',))
        self.assertNotIn('1', summons.plan(campaign(), NOW + timedelta(weeks=1),
                                        banners=banners, families=set()).ids)

    def test_given_christmas_ahead_of_history_when_holiday_week_then_keep_featured_units_only(self):
        christmas = datetime(2026, 12, 21, 4, tzinfo=timezone.utc)
        banners = [banner(1, '2016-12-23', name='Christmas summon',
                          community={'unit_ids': ['100000315']})]
        earlier = summons.plan(campaign(christmas), christmas - timedelta(weeks=3),
                               banners=banners, families=set())
        self.assertFalse(earlier.ids)
        selected = summons.plan(campaign(christmas), christmas, banners=banners, families=set())
        self.assertEqual(selected.holiday, 'Christmas')
        self.assertEqual(selected.ids, ('1',))
        configured = selected.configure(banners[0])
        self.assertTrue(summons.unit_allowed(configured, '100000315'))
        self.assertFalse(summons.unit_allowed(configured, '100000337'))

    def test_given_holiday_years_ahead_when_horizon_too_far_then_do_not_skip_to_powerful_units(self):
        christmas = datetime(2026, 12, 21, 4, tzinfo=timezone.utc)
        banners = [banner(1, '2021-12-23', name='Christmas summon')]
        plan = summons.plan(campaign(christmas), christmas, banners=banners, families=set())
        self.assertFalse(plan.ids)

    def test_given_one_off_and_unlimited_tickets_when_filtering_then_apply_ticket_exceptions(self):
        plan = summons.plan(campaign(), NOW)
        one_off = plan.configure(banner('9200107'))
        plain_sp = plan.configure(banner('9200106'))
        unlimited = next(b for b in summons.catalogue() if str(b['id']) == '9200109')
        self.assertTrue(summons.unit_allowed(one_off, '100000337'))
        self.assertFalse(summons.unit_allowed(plain_sp, '100000337'))
        self.assertFalse(summons.unit_allowed(plan.configure(unlimited), '100000337'))

    def test_given_finished_history_when_previewing_then_use_repeatable_normal_rotation(self):
        later = NOW + timedelta(weeks=220)
        banners = [banner(i, f'2017-01-{i:02d}') for i in range(1, 9)]
        banners += [banner(9, '2017-02-01', steps=[{}]), banner(10, name='Rare Summon')]
        first = summons.plan(campaign(), later, banners=banners, families=set())
        second = summons.plan(campaign(), later, banners=banners, families=set())
        self.assertTrue(first.finished)
        self.assertEqual(first.ids, second.ids)
        self.assertEqual(len(first.sets), 3)  # One special and two featured release sets.
        self.assertIn('10', first.ids)
        self.assertTrue(summons.unit_allowed(first.configure(banners[0]), '100000337'))

    def test_given_saved_settings_when_process_defaults_change_then_use_recorded_pace(self):
        data = campaign()
        data['ios_revival']['replay']['settings']['initial_pace'] = 1
        plan = summons.plan(data, NOW)
        self.assertEqual(plan.window['to'], '2016-12-23')

    def test_given_damaged_release_metadata_when_policy_loads_then_fail_without_opening_future_pools(self):
        self.addCleanup(summons.unit_dates.cache_clear)
        for raw in ('{}', '{"units":{}}', '{"units":{"123":"bad-date"}}'):
            summons.unit_dates.cache_clear()
            with self.subTest(raw=raw), patch.object(Path, 'read_text', return_value=raw):
                with self.assertRaisesRegex(ValueError, 'Invalid pinned unit-release metadata'):
                    summons.unit_dates()

    def test_given_sparse_catalogue_when_caching_identities_then_canonicalize_only_colliding_non_aliases(self):
        self.addCleanup(setattr, summons, '_catalogue_identity_cache', summons._catalogue_identity_cache)
        summons._catalogue_identity_cache = None
        same_art = {'banner': 'shared.png'}
        rows = (
            banner(1, '2016-12-16'),
            banner(2, '2016-12-16', art=same_art),
            banner(3, '2016-12-16', art=same_art, cost={'kind': 'lapis', 'amount': 600}),
            banner(4, '2016-12-23', art=same_art),
            banner(5, '2016-12-23', art=same_art, alias_ids=['4']),
        )
        with patch.object(summons, '_offer_identity', wraps=summons._offer_identity) as spy:
            identities = summons._catalogue_offer_identities(rows)
            self.assertIs(summons._catalogue_offer_identities(rows), identities)
        self.assertEqual(set(identities), {'2', '3'})
        self.assertEqual(spy.call_count, 2)

    def test_given_custom_families_when_planned_then_bypass_sparse_cache(self):
        week = datetime(2016, 12, 20, 12, tzinfo=timezone.utc)
        sentinel = ((), {})
        rows = (
            banner(1, '2016-12-16', name='Shared Custom'),
            banner(2, '2016-12-23', name='Shared Custom'),
        )
        with patch.object(summons, '_catalogue_identity_cache', sentinel), \
             patch.object(summons, 'catalogue', return_value=rows):
            plan = summons.plan(campaign(week), week, families={'1', '2'})
            self.assertIs(summons._catalogue_identity_cache, sentinel)
        self.assertEqual(plan.ids, ('1',))

    def test_given_failed_offer_identity_when_caching_then_leave_prior_cache_intact(self):
        week = datetime(2016, 12, 20, 12, tzinfo=timezone.utc)
        sentinel = ((), {'keep': 'yes'})
        same_art = {'banner': 'shared.png'}
        broken = (
            banner(1, '2016-12-16', art=same_art),
            banner(2, '2016-12-16', art=same_art, cost={object()}),
        )
        with patch.object(summons, '_catalogue_identity_cache', sentinel), \
             patch.object(summons, 'catalogue', return_value=broken):
            with self.assertRaises(TypeError):
                summons.plan(campaign(week), week)
            self.assertIs(summons._catalogue_identity_cache, sentinel)

    def test_given_current_and_historical_catalogues_when_planned_then_match_full_identity_oracle(self):
        self.addCleanup(setattr, summons, '_catalogue_identity_cache', summons._catalogue_identity_cache)
        christmas = datetime(2026, 12, 21, 4, tzinfo=timezone.utc)
        finished = NOW + timedelta(weeks=220)
        for updated in (False, True):
            rows = summons.catalogue(updated=updated)
            for moment in (NOW, christmas, finished):
                state = campaign(moment)
                if updated:
                    import revival_update
                    state['ios_revival_update'] = {
                        'version': 1,
                        'revision': revival_update.REVISION,
                        'settings': {**revival_update.DEFAULTS, 'late_banners': True, 'full_runs': True},
                    }
                before = copy.deepcopy(state)
                summons._catalogue_identity_cache = None
                sparse = summons.plan(state, moment)
                oracle = summons.plan(state, moment, banners=rows)
                self.assertEqual(sparse.ids, oracle.ids, (updated, moment))
                self.assertEqual(
                    json.dumps(sparse.banners(), sort_keys=True),
                    json.dumps(oracle.banners(), sort_keys=True),
                    (updated, moment),
                )
                self.assertEqual(state, before)

    def test_given_duplicate_heavy_catalogue_when_planned_concurrently_then_match_oracle_and_preserve_state(self):
        self.addCleanup(setattr, summons, '_catalogue_identity_cache', summons._catalogue_identity_cache)
        same_art = {'banner': 'dup.png'}
        rows = (
            banner(1, '2016-12-16', art=same_art),
            banner(2, '2016-12-16', art=same_art),
            banner(3, '2016-12-16', art=same_art, cost={'kind': 'lapis', 'amount': 600}),
            banner(4, '2016-12-16', art=same_art, alias_ids=['3']),
            banner(5, '2016-12-23'),
            banner(6, '2016-12-23', art=same_art),
            banner(7, '2016-12-23', art=same_art),
            banner(8, name='Rare Summon', permanent=True),
        )
        moments = [NOW, NOW + timedelta(weeks=1)] * 8
        state = campaign(NOW)
        before = copy.deepcopy(state)
        oracle_by_moment = {m: summons.plan(state, m, banners=rows) for m in set(moments)}
        summons._catalogue_identity_cache = None
        with patch.object(summons, 'catalogue', return_value=rows):
            with ThreadPoolExecutor(max_workers=8) as workers:
                results = list(workers.map(lambda m: summons.plan(state, m), moments))
        for moment, actual in zip(moments, results):
            expected = oracle_by_moment[moment]
            self.assertEqual(actual.ids, expected.ids)
            self.assertEqual(json.dumps(actual.banners(), sort_keys=True),
                             json.dumps(expected.banners(), sort_keys=True))
        self.assertEqual(state, before)

    def test_given_late_jp_unit_dates_when_evaluated_then_prevent_pool_and_exchange_leaks_and_keep_end_date(self):
        import revival_economy
        import revival_exchanges
        import revival_friends
        import revival_update
        for updated in (False, True):
            dates = summons.unit_dates(updated)
            for uid, expected in late_summons.LATE_JP_UNIT_DATES.items():
                self.assertEqual(dates[uid], expected)
        self.assertEqual(summons.replay_end_date(False), '2024-08-22')
        self.assertEqual(summons.replay_end_date(True), '2024-10-30')

        state = campaign(NOW)
        revival_update.initialize(state)
        early_banner = summons.plan(state, NOW).configure(banner(999, '2016-12-16'))
        for uid in ('100041507', '204002705', '810000707', '891000000', '891000056',
                    '100043707', '210003107', '339001007',
                    '810004607', '810004707', '810004807', '810004907', '810005007'):
            self.assertFalse(summons.unit_allowed(early_banner, uid), uid)
        early_policy = revival_exchanges.policy(state, NOW)
        for uid in ('100041507', '204002705', '810000707', '891000000', '891000056',
                    '100043707', '210003107', '339001007',
                    '810004607', '810004707', '810004807', '810004907', '810005007'):
            self.assertFalse(early_policy.rewards_allowed([{'kind': 10, 'id': uid}]), uid)

        # Verify revival_economy and revival_friends keep 2024-08-22 as their replay end date.
        before_gl_end = NOW + timedelta(weeks=165)
        after_gl_end = NOW + timedelta(weeks=171)
        self.assertLessEqual(summons.plan(state, before_gl_end).window['from'], '2024-08-22')
        self.assertGreater(summons.plan(state, after_gl_end).window['from'], '2024-08-22')
        self.assertLess(summons.plan(state, after_gl_end).window['from'], '2024-10-30')
        self.assertTrue(revival_economy.bundle_active(state, {'until': '2024-09-01'}, before_gl_end))
        self.assertFalse(revival_economy.bundle_active(state, {'until': '2024-09-01'}, after_gl_end))
        self.assertIsNotNone(revival_friends.Directory(state, before_gl_end).cutoff)
        self.assertIsNone(revival_friends.Directory(state, after_gl_end).cutoff)
        # Simulated friends exclude newly gated additive units before their release date.
        early_friends = revival_friends.Directory(state, NOW)
        with patch('player_state.named_unit_ids', return_value={'100000102', '100043707', '810004607'}), \
             patch('player_state.unit_roots_by_rarity', return_value={'5': ['100000102'], '7': ['100043707', '810004607']}), \
             patch('player_state.unit_mst', return_value={'aU3o2D4t': '99'}), \
             patch('player_state.unit_stats', return_value=(100, 100, 100, 100, 100, 100)):
            pool_ids = {uid for uid, _lvl in early_friends.unit_pool(120)}
        self.assertIn('100000102', pool_ids)
        self.assertNotIn('100043707', pool_ids)
        self.assertNotIn('810004607', pool_ids)

        # Verify units are allowed once their release window arrives.
        so_moment = NOW + timedelta(weeks=163)
        so_banner = summons.plan(state, so_moment).configure(banner(998, '2024-06-20'))
        self.assertTrue(summons.unit_allowed(so_banner, '891000056'))
        self.assertFalse(summons.unit_allowed(so_banner, '810000707'))

    def test_given_late_jp_banners_when_planned_then_preserve_schedule_and_surface_by_release_and_ticket(self):
        import revival_update
        rows = {str(b['id']): b for b in summons.catalogue(True)}
        self.assertTrue(set(late_summons.LATE_JP_BANNER_IDS) <= set(rows))
        self.assertEqual(len({str(b['id']) for b in summons.catalogue(False)}), len(summons.catalogue(False)))

        state = campaign(NOW)
        revival_update.initialize(state)
        # Pre-2024-10-30 non-holiday late JP banners appear in their replay weeks without shifting existing dates.
        week0 = summons.plan(state, NOW)
        self.assertEqual((week0.window['from'], week0.window['to']), ('2016-12-16', '2017-01-06'))
        seen = set()
        for step in range(230):
            planned = summons.plan(state, NOW + timedelta(weeks=step))
            if planned.finished:
                break
            seen.update(planned.ids)
        pre_eos = {bid for bid in late_summons.LATE_JP_BANNER_IDS
                   if (rows[bid].get('release') or '') <= '2024-10-31'}
        post_eos = set(late_summons.LATE_JP_BANNER_IDS) - pre_eos
        self.assertEqual(len(pre_eos), 57)
        self.assertEqual(len(post_eos), 118)
        self.assertEqual(pre_eos - seen, set())
        self.assertEqual(post_eos & seen, set())
        self.assertTrue({'9100376', '9100377', '9100378', '9400773', '9400774', '9400775', '9400900', '9656004', '9656024'} <= seen)
        # Hydrated authored Box Summons carry their real English banner artwork.
        self.assertEqual(rows['9655001']['art']['banner'], 'spd_20241120_bn_list_VoM_01.png')
        self.assertEqual(rows['9656001']['art']['banner'], 'spd_20241130_bn_list_FF8_01.png')

        # Christmas Domino joins 2021 Christmas without altering Christmas holiday years.
        finished = summons.plan(state, NOW + timedelta(weeks=230))
        self.assertTrue(finished.finished)
        xmas = finished.holiday_sets.get('Christmas', [])
        self.assertEqual(sorted({k[:4] for k, _ in xmas}),
                         ['2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023'])
        xmas_2021 = dict(xmas)['2021-12-17']
        self.assertEqual(set(xmas_2021), {'9400194', '9400203'})

        # Post-EOS banners are eligible in post-replay weekly rotation and all-summons mode.
        all_state = copy.deepcopy(state)
        all_state['ios_revival_update']['settings']['summon_mode'] = 'all'
        all_plan = summons.plan(all_state, NOW)
        deduped = {'9400219', '9400220', '9400221', '9400222', '9400223', '9400651', '9400653', '9400657'}
        self.assertTrue((post_eos - deduped) <= set(all_plan.ids))
        self.assertTrue({'9400224', '9400600', '9656005', '9656027'} <= set(all_plan.ids))

        # Held tab=free ticket surfaces its post-EOS ticket banner immediately.
        held_state = copy.deepcopy(state)
        held_state['inventory'] = {'items': [{'item_type': '20', 'item_id': '882000031', 'count': 1}]}
        held_plan = summons.plan(held_state, NOW)
        self.assertIn('9400219', held_plan.permanent)
        self.assertIn('9400219', held_plan.ids)


class ReplaySummonIntegration(unittest.TestCase):
    # Reuse the foundation's synthetic-data and isolated-process harness, without
    # inheriting/re-running its unrelated scenarios.
    from test_ios_server import IosServerBehavior as _Harness
    setUp = _Harness.setUp
    prepared_data = _Harness.prepared_data
    write_masters = _Harness.write_masters
    child = _Harness.child

    def run_engine(self, body):
        static, _ = self.prepared_data()
        self.write_masters(static / 'mst_decoded')
        masters = static / 'mst_decoded'
        units = [('100000102', 2), ('100000202', 2), ('100000302', 3),
                 ('100000315', 5), ('100000337', 5), ('100001005', 5)]
        units += list(getattr(self, 'extra_units', ()))
        (masters / 'F_UNIT_MST.ndjson').write_text('\n'.join(json.dumps({
            '3HriTp6B': uid, 'woghJa61': uid, 'aU3o2D4t': 100, '9fW0TePj': rarity,
            **{stat: '10,100,0,0' for stat in ('em5hx4FX', 'L0MX7edB', 'o7Ynu1XP', '6tyb58Kc', 'Y9H6TWnv', 'sa8Ewx3H')},
            **getattr(self, 'unit_fields', {}).get(uid, {}),
        }) for uid, rarity in units))
        (masters / 'F_ITEM_MST.ndjson').write_text('\n'.join(json.dumps({'tL6G9egd': iid})
            for iid in ('106213050', '106213030', *getattr(self, 'extra_items', ()))))
        if getattr(self, 'extra_equips', ()):
            with (masters / 'F_EQUIP_ITEM_MST.ndjson').open('a', encoding='utf-8') as fh:
                fh.write('\n' + '\n'.join(json.dumps({'J1YX9kmM': iid}) for iid in self.extra_equips))
        if getattr(self, 'extra_important', ()):
            with (masters / 'F_IMPORTANT_ITEM_MST.ndjson').open('a', encoding='utf-8') as fh:
                fh.write('\n' + '\n'.join(json.dumps({'2dfixko3': iid}) for iid in self.extra_important))
        for master_name in getattr(self, 'extra_masters', ()):
            (masters / master_name).write_text('')
        (masters / 'F_GACHA_SELECT_UNIT_MST.ndjson').write_text('\n'.join(json.dumps({
            '3HriTp6B': uid, 'VjJQ51uG': '2016-01-01 00:00:00',
            'm8ivD4NX': '2099-12-31 23:59:59', 'e4mG8jTc': '1',
        }) for uid in ('100000102', '100000315')))
        text = static / 'text_decoded'
        (text / 'F_TEXT_UNITS_NAME.ndjson').write_text('\n'.join(json.dumps({
            'key': 'MST_UNIT_NAME_' + uid, 'v': ['Unit ' + uid],
        }) for uid, _rarity in units))
        for table, rows in getattr(self, 'extra_text_tables', {}).items():
            (text / table).write_text('\n'.join(json.dumps(row) for row in rows))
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
import revival_summons as summons
from test_ios_summons import banner, NOW, campaign
config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config)
server = engine.initialize()
import ffbe_crypto as crypto
from ffbe_config import GACHA_TAG, GACHA_MST_TAG, GACHA_SCHEDULE_TAG
from player_state import expand_pool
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
with patch('revival_campaign.datetime') as dt, patch('revival_mail_rewards.clock', return_value=NOW), patch('revival_daily.clock', return_value=NOW):
    dt.now.return_value = NOW
    request('InitializeRequest')
player = server.State.player
player.add_currency('lapis_free', 20000)
player.save(str(config.state_file))
try:
    with patch('revival_daily.clock', return_value=NOW):
''' + '\n'.join('        ' + line for line in body.splitlines()) + '''
finally:
    engine.close()
'''
        result = self.child(script, str(self.config.root), str(self.config.data),
                            env={'EXVIUS_FREE_EVENT_UNITS': '0'})
        self.assertEqual(result.returncode, 0, result.stdout[-7000:] + result.stderr)

    def test_given_encrypted_catalogue_when_rollover_then_new_list_and_stale_purchase_preserves_save(self):
        self.run_engine('''
first, future = banner(9800001, '2016-12-16'), banner(9800002, '2017-01-06')
with patch.object(summons, 'catalogue', return_value=(first, future)), patch.object(summons, 'clock', return_value=NOW):
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    catalog = request('GachaEntryRequest')
    assert player.data == before
    assert config.state_file.read_bytes() == saved
    assert {b['X1IuZnj2'] for b in catalog[GACHA_MST_TAG]} == {'9800001'}, catalog
    schedule = catalog[GACHA_SCHEDULE_TAG][0]
    assert schedule['VjJQ51uG'] == '2026-11-09 03:00:00', schedule
    assert schedule['m8ivD4NX'] == '2026-11-16 02:59:59', schedule
    before = copy.deepcopy(player.data)
    from ios_server.queries import rotation
    projection = rotation(config, now=NOW)
    assert projection['anchored']
    assert projection['windows'][0]['sets'][0]['banners'][0]['id'] == '9800001'
    payload = {'5yLD4dYI': [{'X1IuZnj2': first['id'], 'nqzG3b2v': first['detail_id'], '2RtVPS3b': '1'}]}
    result = request('GachaExeRequest', payload)
    assert result[GACHA_TAG][0]['UJz5QED2'].startswith('10:100000102:'), result
    assert len(player.data['roster']) == len(before['roster']) + 1
    assert player.currencies['lapis_free'] == before['currencies']['lapis_free'] - 500
    cached = summons.plan(player.data, NOW).banners()[0]
with patch.object(summons, 'catalogue', return_value=(first, future)), \\
     patch.object(summons, 'clock', return_value=NOW + timedelta(weeks=1)):
    assert {b['X1IuZnj2'] for b in request('GachaInfoRequest')[GACHA_MST_TAG]} == {'9800002'}
    before, dirty = copy.deepcopy(player.data), player.dirty
    saved = config.state_file.read_bytes()
    result = request('GachaExeRequest', payload)
    assert result[GACHA_TAG][0]['UJz5QED2'] == '', result
    assert player.data == before
    assert config.state_file.read_bytes() == saved
    assert player.roll_gacha(cached) is None
    assert player.data == before and player.dirty == dirty
    from gacha_rates import page
    assert page(first['id']) is None
''')

    def test_given_future_units_when_drawing_then_filter_every_pool_and_decline_unfulfillable_guarantees(self):
        self.run_engine('''
old = {'unit_id': '100000102', 'rarity': 2, 'rate': 1}
future = {'unit_id': '100000315', 'rarity': 5, 'rate': 1}
base = banner(9800001, '2016-12-16', pool=[old, future])
with patch.object(summons, 'catalogue', return_value=(base,)), patch.object(summons, 'clock', return_value=NOW):
    configured = summons.plan(player.data, NOW).banners()[0]
    assert expand_pool(configured) == [old]
    tiers = dict(configured, pool={'tiers': [{'rarity': 5, 'rate': 30,
          'units': ['100000315', '100001005']}, {'rarity': 2, 'rate': 70}]})
    pool = expand_pool(tiers)
    assert '100000315' not in {r['unit_id'] for r in pool}
    assert abs(sum(r['rate'] for r in pool if r['rarity'] == 5) - 30) < 0.0001, pool
    assert abs(sum(r['rate'] for r in pool if r['rarity'] == 2) - 70) < 0.0001, pool
    cases = [dict(base, guarantee={'unit_id': '100000315'}),
             dict(base, guarantee={'any_of': ['100000315']}),
             dict(base, guarantee={'rarity': 5, 'count': 1, 'pool': [future]}),
             dict(base, guarantee_slots=[{'count': 1, 'pool': [future]}]),
             dict(base, bonus_rewards=[{'kind': 10, 'id': '100000315', 'count': 1}]),
             dict(base, reward_pool=[{'kind': 10, 'id': '100000315', 'count': 1, 'rate': 1}]),
             dict(base, steps=[{'cost': base['cost'], 'draws': 1, 'pool': [future]}])]
    for candidate in cases:
        before, dirty = copy.deepcopy(player.data), player.dirty
        assert player.roll_gacha(candidate) is None, candidate
        assert player.data == before and player.dirty == dirty, candidate
    for candidate, offer in [(base, None), (base, {'cost': base['cost'], 'draws': 1, 'pool': [old, future]}),
                             (dict(base, guarantee={'any_of': ['100000102', '100000315']}), None)]:
        result = player.roll_gacha(candidate, offer=offer)
        assert result and all(a['unit_id'] == '100000102' for a in result['awards']), result
    from gacha_rates import page
    html = page(base['id'])
    assert 'Unit 100000102' in html and 'Unit 100000315' not in html, html
    from ffbe_player import _global_bundles
    bundles = {row['id']: row for row in _global_bundles()}
    assert '990000107' not in bundles
    assert bundles['990000108']['limit'] == bundles['990000109']['limit'] == 'once'
''')

    def test_given_one_off_ticket_bundle_when_purchase_retries_after_reload_then_no_second_charge(self):
        self.run_engine('''
from ffbe_player import serve_lapis_shop
from player_state import PlayerState
for bid, iid in [('990000108', 106213050), ('990000109', 106213030)]:
    held = player.item_count(20, iid)
    plaintext = json.dumps({'blmGz1EI': [{'EzXXHtTY': bid}]})
    serve_lapis_shop({}, 'w6Z9a6tD', plaintext)
    assert player.item_count(20, iid) == held + 1
    player.save(str(config.state_file))
    player = server.State.player = PlayerState.load(str(config.state_file), slot=config.slot)
    before, dirty = copy.deepcopy(player.data), player.dirty
    saved = config.state_file.read_bytes()
    try:
        serve_lapis_shop({}, 'w6Z9a6tD', plaintext)
    except ValueError:
        pass
    else:
        raise AssertionError('one-off bundle was sold twice')
    assert player.data == before and player.dirty == dirty
    assert config.state_file.read_bytes() == saved
''')

    def test_given_weekly_limit_when_monday_passes_then_wait_until_eastern_sunday_to_reset(self):
        self.run_engine('''
base = banner(9800001, name='Weekly fixture', permanent=True, weekly_limit=1)
with patch.object(summons, 'catalogue', return_value=(base,)):
    with patch.object(summons, 'clock', return_value=NOW):
        assert player.roll_gacha(base)
    for moment in (NOW + timedelta(hours=15), NOW + timedelta(days=6, hours=23)):
        with patch.object(summons, 'clock', return_value=moment):
            before, dirty = copy.deepcopy(player.data), player.dirty
            assert player.roll_gacha(base) is None
            assert player.data == before and player.dirty == dirty
    with patch.object(summons, 'clock', return_value=NOW + timedelta(weeks=1)):
        assert player.roll_gacha(base)
        configured = summons.plan(player.data).banners()
        before = copy.deepcopy(player.data)
        row = player.gacha_user_rows(configured)[0]
        assert row['Lqenh7d2'] == '2026-11-16 03:00:00', row
        assert row['08MuyfqD'] == '1', row
        assert player.data == before
''')

    def test_given_uninitialized_campaign_when_summon_is_attempted_then_do_not_create_anchor_or_spend(self):
        self.run_engine('''
base = banner(9800001, '2016-12-16')
del player.data['ios_revival']
with patch.object(summons, 'catalogue', return_value=(base,)), patch.object(summons, 'clock', return_value=NOW):
    before, dirty = copy.deepcopy(player.data), player.dirty
    assert player.roll_gacha(base) is None
    assert player.data == before and player.dirty == dirty
    try:
        expand_pool(base)
    except ValueError:
        pass
    else:
        raise AssertionError('unscoped iOS pool silently bypassed the cutoff')
''')

    def test_given_future_box_reward_when_drawing_then_preserve_currency_and_box_inventory(self):
        self.run_engine('''
import gacha_box
base = banner(9800001, '2016-12-16', box_base_id=9800100,
              boxes=[[{'reward': {'kind': 10, 'id': '100000315', 'count': 1}, 'copies': 1}]])
with patch.object(summons, 'catalogue', return_value=(base,)), patch.object(summons, 'clock', return_value=NOW):
    before, dirty = copy.deepcopy(player.data), player.dirty
    assert gacha_box.roll(player, base, gacha_box.detail_id(player, base)) is None
    assert player.data == before and player.dirty == dirty
''')

    def test_given_select_summon_when_reward_is_in_future_then_decline_before_spending_select_tickets(self):
        self.run_engine('''
from exvius_gacha_select import select_unit
base = banner(9800001, '2016-12-16', selection=True)
player.grant_item(23, 260, 2)
with patch.object(summons, 'catalogue', return_value=(base,)), patch.object(summons, 'clock', return_value=NOW):
    before, dirty = copy.deepcopy(player.data), player.dirty
    node = {'X1IuZnj2': base['id'], 'nqzG3b2v': base['detail_id'], '3HriTp6B': '100000315'}
    out = select_unit({}, {'u9jY6hQJ': [node]})
    assert out['u9jY6hQJ'][0]['UJz5QED2'] == ''
    assert player.data == before and player.dirty == dirty
    node['3HriTp6B'] = '100000102'
    out = select_unit({}, {'u9jY6hQJ': [node]})
    assert out['u9jY6hQJ'][0]['UJz5QED2'].startswith('10:100000102:')
    assert player.item_count(23, 260) == 1
''')

    def test_given_select_summon_when_serialized_then_emit_ticket_group_10040_and_preserve_explicit_override(self):
        self.run_engine('''
import ffbe_gacha
select_banner = banner(9200030, '2016-12-16', type='select', selection=True,
                       cost={'kind': 'important', 'item_id': 260, 'amount': 10})
explicit_select = banner(9200099, '2016-12-16', type='select', selection=True,
                         cost={'kind': 'important', 'item_id': 260, 'amount': 10},
                         ticket_group_id=10010)
ticket_banner = banner(9200022, '2016-12-16', type='normal',
                       cost={'kind': 'important', 'item_id': 110260, 'amount': 10})
groups = ffbe_gacha.gacha_groups([
    ffbe_gacha.with_global_buttons(select_banner),
    ffbe_gacha.with_global_buttons(explicit_select),
    ffbe_gacha.with_global_buttons(ticket_banner),
])
mst_by_id = {row['X1IuZnj2']: row for row in groups['PcUrGH13']}
det_by_id = {row['X1IuZnj2']: row for row in groups['IC0ueV5s']}
assert mst_by_id['9200030']['sx4kyW0i'] == '6'
assert mst_by_id['9200030']['7xBNR2MH'] == '1', mst_by_id['9200030']
assert det_by_id['9200030']['RZ6z12Dt'] == '10040', det_by_id['9200030']
assert det_by_id['9200030']['0GgK6ytT'] == '23:260:10:1'
assert det_by_id['9200030']['XFLm4Mx6'] == 'gacha_btn_r_ticket'
assert det_by_id['9200099']['RZ6z12Dt'] == '10010', det_by_id['9200099']
assert mst_by_id['9200022']['7xBNR2MH'] == '1'
assert 'RZ6z12Dt' not in det_by_id['9200022'], det_by_id['9200022']
''')

    def test_given_encrypted_gacha_entry_when_queried_then_preserve_bytes_state_and_errors(self):
        self.run_engine('''
same_art = {'banner': 'same-art.png'}
rows = (
    banner(9800001, '2016-12-16', art=same_art),
    banner(9800002, '2016-12-16', art=same_art),
    banner(9800003, '2016-12-16', art=same_art, cost={'kind': 'lapis', 'amount': 600}),
    banner(9800004, '2016-12-23'),
)
orig_plan = summons.plan
def oracle_plan(data, now=None, *, banners=None, families=None):
    return orig_plan(data, now, banners=rows if banners is None else banners, families=families)
endpoint = endpoints['GachaEntryRequest']
key = crypto.key16(endpoint['encode_key'])
envelope = json.dumps({'TEAYk6R1': {'z5hB3P01': endpoint['request_id'], 'ytHoz4E2': '1', '9K0Pzcpd': '1167'},
                       't7n6cVWf': {'qrVcDe48': crypto.cbc_encrypt(key, b'{}', double_pad=True)}})
with patch.object(summons, 'catalogue', return_value=rows), patch.object(summons, 'clock', return_value=NOW):
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    summons._catalogue_identity_cache = None
    sparse_resp = LocalGame.request(engine, 'POST', endpoint['url'], envelope)
    assert player.data == before and config.state_file.read_bytes() == saved
    with patch.object(summons, 'plan', side_effect=oracle_plan):
        oracle_resp = LocalGame.request(engine, 'POST', endpoint['url'], envelope)
    assert sparse_resp.status == oracle_resp.status == 200
    assert sparse_resp.body == oracle_resp.body
    parsed = request('GachaEntryRequest')
    assert {b['X1IuZnj2'] for b in parsed[GACHA_MST_TAG]} == {'9800001', '9800003', '9800004'}
    player.data['ios_revival']['replay']['anchor_week'] = 'broken'
    try:
        LocalGame.request(engine, 'POST', endpoint['url'], envelope)
    except ValueError as exc:
        assert 'Invalid iOS replay anchor' in str(exc)
    else:
        raise AssertionError('corrupt anchor did not fail as expected')
''')

    def test_given_late_jp_banners_when_rendered_boxed_and_exchanged_then_ignore_extra_keys_and_transact(self):
        self.extra_units = [
            ('204002705', 5), ('204002805', 5), ('891000056', 7), ('904000105', 5), ('905000104', 4),
            ('900000301', 1), ('900001301', 1), ('900002301', 1), ('900003301', 1), ('900004301', 1),
            ('900005301', 1), ('900010401', 1), ('900010501', 1),
        ]
        self.extra_items = [
            '106211340', '106211640', '106211650', '106211660', '1209002071', '1209002074',
            '1209002090', '1209002108', '882000430', '882000431', '882000432',
            '271000100', '271000200', '271000400', '271000500', '271000700', '271000800',
            '271001000', '271001100', '271001300', '271001400', '271001600', '271001700',
            '290050400', '290050500', '290060000', '290060100', '290060200', '290060300', '290060400',
        ]
        self.extra_equips = ['409042500']
        self.extra_important = ['110160', '110180', '260']
        self.extra_masters = ('F_MEDAL_EXCHANGE_MST.ndjson',)
        self.extra_text_tables = {
            table: [{'key': prefix + iid, 'v': ['Item ' + iid]} for iid in ids]
            for table, prefix, ids in (
                ('F_TEXT_ITEM_NAME.ndjson', 'MST_ITEM_NAME_', self.extra_items),
                ('F_TEXT_ITEM_EQUIP_NAME.ndjson', 'MST_EQUIP_NAME_', self.extra_equips),
                ('F_TEXT_IMPORTANT_ITEM_NAME.ndjson', 'MST_IMPORTANT_ITEM_NAME_', self.extra_important),
            )
        }
        self.run_engine('''
import ffbe_gacha, gacha_box, gacha_rates, revival_late_summons, revival_update, exvius_shop_catalogue, revival_exchanges
revival_update.initialize(player.data)
cat = {str(b['id']): b for b in summons.catalogue(True)}
late = [cat[bid] for bid in revival_late_summons.LATE_JP_BANNER_IDS]
groups = ffbe_gacha.gacha_groups(late)
assert len(groups['PcUrGH13']) == len(revival_late_summons.LATE_JP_BANNER_IDS)

# Drop rates render cleanly across historical/all weeks (extra Android keys ignored).
player.data['ios_revival_update']['settings']['summon_mode'] = 'all'
for bid in revival_late_summons.LATE_JP_BANNER_IDS:
    if bid in ('9400194', '9400203'):
        continue
    page = gacha_rates.page(bid)
    if bid in revival_late_summons.PRIOR_LATE_JP_BANNER_IDS:
        assert page, bid

# Box summons 9400177, 9400178, 9400206, and newly added 9656004 transact under ios-revival.
for bid, iid, cost in (('9400177', 1209002071, 100), ('9400178', 1209002108, 100), ('9400206', 106211640, 1), ('9656004', 882000234, 400)):
    player.grant_item(20, iid, cost)
    res = gacha_box.roll(player, cat[bid], bid + '1', 1)
    assert res and (res['awards'] or res['reward_awards']), bid

# Daily Free 10 banner 9400224 advertises daily_limit=1 and refuses a second pull on the same day.
free_10 = summons.plan(player.data, NOW + timedelta(weeks=230)).configure(cat['9400224'])
assert free_10.get('daily_limit') == 1
first_free = player._roll_gacha(free_10, repeats=1)
assert first_free is not None
second_free = player._roll_gacha(free_10, repeats=1)
assert second_free is None

# Special exchange ticket (882000430 Star Ocean) opens its shop, rejects before 2024-06-20, and transacts after.
player.grant_item(20, 882000430, 12)
player.data['ios_revival_update']['settings']['summon_mode'] = 'replay'
shop_cat = exvius_shop_catalogue.catalogue()
assert any('882000430' in str(row) for row in shop_cat[0])
claude_pid = next(pid for pid, off in exvius_shop_catalogue._catalogue()[2].items()
                  if off['cost'] == (20, '882000430') and any(r['kind'] == 10 and str(r['id']) == '891000056' for r in off['rewards']))
req = {'4mrD6JuA': [{'jPV7Xc4N': claude_pid, 'Qy5EvcK1': '1'}]}
with patch('revival_summons.clock', return_value=NOW):
    refused = exvius_shop_catalogue.purchase({'4owH1uT2': [{'stale': '1'}]}, req)
    assert '4owH1uT2' not in refused and player.item_count(20, 882000430) == 12
with patch('revival_summons.clock', return_value=NOW + timedelta(weeks=163)):
    bought = exvius_shop_catalogue.purchase({}, req)
    assert bought.get('4owH1uT2') and player.item_count(20, 882000430) == 0
    assert any(str(u['master_id']) == '891000056' for u in player.data['roster'])
''')


class PromoUnitsSummonDayOne(unittest.TestCase):
    def test_given_promo_units_summon_when_evaluated_on_day_one_then_only_duran_and_angela_bypass_cutoff(self):
        authored = json.loads((SOURCE / 'server' / 'gacha_authored.json').read_text(encoding='utf-8'))
        promo = next(b for b in authored['banners'] if str(b['id']) == '9700001')
        banner_copy = dict(promo, _replay_pool={'cutoff': '2016-12-16', 'featured': set()})
        dates = summons.unit_dates()
        allowed = [str(r['unit_id']) for r in promo['pool'] if summons.unit_allowed(banner_copy, r['unit_id'])]
        gated = [str(r['unit_id']) for r in promo['pool'] if not summons.unit_allowed(banner_copy, r['unit_id'])]
        self.assertEqual(set(allowed), {'312000505', '312000605'})
        self.assertEqual(len(gated), 10)
        for uid in ('312000505', '312000605'):
            self.assertIsNone(dates.get(uid))
        for uid in gated:
            self.assertIsNotNone(dates.get(uid))
            self.assertGreater(dates[uid], '2016-12-16')

    def test_given_updated_catalogue_when_loading_then_keep_both_late_9700001_and_promo_units_summon(self):
        base_by_id = {str(b['id']): b for b in summons.catalogue(updated=False)}
        upd_by_id = {str(b['id']): b for b in summons.catalogue(updated=True)}
        self.assertEqual(base_by_id['9700001'].get('campaign_identity'), 'offline:promo-units')
        self.assertEqual(upd_by_id['9700001'].get('campaign_identity'), 'late:2022-12-15:9700001')
        self.assertEqual(upd_by_id['9700999'].get('campaign_identity'), 'offline:promo-units')
        self.assertEqual(upd_by_id['9700999'].get('detail_id'), '97009991')


if __name__ == '__main__':
    unittest.main()
