"""BDD for the stock iPhone's read-only Drop Rates WebView request."""
import unittest

import test_ios_summons as harness


class NativeRatesRequests(unittest.TestCase):
    setUp = harness.ReplaySummonIntegration.setUp
    prepared_data = harness.ReplaySummonIntegration.prepared_data
    write_masters = harness.ReplaySummonIntegration.write_masters
    child = harness.ReplaySummonIntegration.child
    run_engine = harness.ReplaySummonIntegration.run_engine

    def test_given_native_banner_form_when_opened_then_match_existing_rates_without_gameplay(self):
        self.run_engine('''
import random
first = banner(9800001, '2016-12-16', name='First <Banner>', pool=[
    {'unit_id': '100000102', 'rarity': 2, 'rate': 1},
    {'unit_id': '100000202', 'rarity': 2, 'rate': 3}])
second = banner(9800002, '2016-12-16', name='Second Banner')
native = '/lapisProd/app/php/web/statics/probability/sg_summons_list.php'
with patch.object(summons, 'catalogue', return_value=(first, second)), patch.object(summons, 'clock', return_value=NOW):
    before, saved, rng = copy.deepcopy(player.data), config.state_file.read_bytes(), random.getstate()
    records = set(config.root.rglob('requests/*.json'))
    with patch.object(server.Handler, '_handle', side_effect=AssertionError('page entered game pipeline')), \\
         patch.object(type(player), 'save', side_effect=AssertionError('page saved campaign')):
        expected = LocalGame.request(engine, 'GET', '/exvius/gacha-rates/9800001.html')
        assert expected.status == 200
        reply = LocalGame.request(engine, 'POST', native, 'gacha_id=9800001&localization=en',
                                  {'Content-Type': 'application/x-www-form-urlencoded'})
        assert reply.status == 200, (reply.status, reply.body)
        assert reply.body == expected.body
        assert reply.headers['Content-Type'] == 'text/html; charset=utf-8'
        assert b'First &lt;Banner&gt;' in reply.body and b'Unit 100000102' in reply.body
        assert b'25.000000%' in reply.body and b'75.000000%' in reply.body
        # The native/reference parser reads URL-encoded fields regardless of MIME label.
        for media in ('application/octet-stream', 'text/plain'):
            alternate = LocalGame.request(engine, 'POST', native, 'gacha_id=9800001',
                                          {'Content-Type': media})
            assert alternate.status == 200 and alternate.body == expected.body
        following = LocalGame.request(engine, 'POST', native, 'gacha_id=9800002&localization=en',
                                      {'Content-Type': 'application/x-www-form-urlencoded'})
        assert b'Second Banner' in following.body and b'First &lt;Banner&gt;' not in following.body
        query = LocalGame.request(engine, 'GET', native + '?gacha_id=9800001')
        head = LocalGame.request(engine, 'HEAD', native + '?gacha_id=9800001')
        assert query.body == expected.body
        assert head.status == 200 and not head.body
        assert int(head.headers['Content-Length']) == len(expected.body)
    assert player.data == before and config.state_file.read_bytes() == saved
    assert random.getstate() == rng and set(config.root.rglob('requests/*.json')) == records
''')

    def test_given_missing_banner_when_opened_then_list_only_replay_eligible_summons(self):
        self.run_engine('''
first = banner(9800001, '2016-12-16', name='First <Banner>')
future = banner(9800002, '2017-01-06', name='Future Banner')
native = '/lapisProd/app/php/web/statics/probability/sg_summons_list.php'
with patch.object(summons, 'catalogue', return_value=(first, future)), patch.object(summons, 'clock', return_value=NOW):
    before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
    for method in ('GET', 'POST', 'HEAD'):
        reply = LocalGame.request(engine, method, native, '', {'Content-Type': 'application/x-www-form-urlencoded'})
        assert reply.status == 200, (reply.status, reply.body)
        if method != 'HEAD':
            assert b'First &lt;Banner&gt;' in reply.body
            assert b'/exvius/gacha-rates/9800001.html' in reply.body
            assert b'Future Banner' not in reply.body
        else:
            assert not reply.body and int(reply.headers['Content-Length']) > 0
    assert player.data == before and config.state_file.read_bytes() == saved
''')

    def test_given_invalid_native_form_when_opened_then_return_error_without_gameplay(self):
        self.run_engine('''
native = '/lapisProd/app/php/web/statics/probability/sg_summons_list.php'
before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
with patch.object(server.Handler, '_handle', side_effect=AssertionError('invalid form entered game pipeline')):
    for payload, code in [('gacha_id=invalid', 400), ('gacha_id=1&gacha_id=2', 400),
                          ('gacha_id=1&padding=' + 'x' * 65536, 413)]:
        reply = LocalGame.request(engine, 'POST', native, payload,
                                  {'Content-Type': 'application/x-www-form-urlencoded'})
        assert reply.status == code, (reply.status, reply.body)
        assert reply.body
    unknown = LocalGame.request(engine, 'GET', native + '?gacha_id=999999999999')
    assert unknown.status == 404 and unknown.body
assert player.data == before and config.state_file.read_bytes() == saved
''')

    def test_given_legacy_profile_when_native_url_requested_then_keep_existing_resource_routing(self):
        self.run_engine('''
from engine_profile import LEGACY
before, saved = copy.deepcopy(player.data), config.state_file.read_bytes()
with patch.object(server.data_paths, 'PROFILE', LEGACY):
    reply = LocalGame.request(engine, 'GET', '/lapisProd/app/php/web/statics/probability/sg_summons_list.php')
    assert reply.status == 404
assert player.data == before and config.state_file.read_bytes() == saved
''')

    def test_given_ios_rates_page_when_targeted_lookup_runs_then_match_serial_oracle_and_configure_once(self):
        self.run_engine('''
import ffbe_gacha
import gacha_rates
first = banner(9800001, '2016-12-16', name='First <Banner>', pool=[
    {'unit_id': '100000102', 'rarity': 2, 'rate': 1},
    {'unit_id': '100000202', 'rarity': 2, 'rate': 3}])
second = banner(9800002, '2016-12-16', name='Second Banner')
third = banner(9800003, '2016-12-16', name='Third Banner')
with patch.object(summons, 'catalogue', return_value=(first, second, third)), \
     patch.object(summons, 'clock', return_value=NOW):
    oracle_banners = {str(b['id']): b for b in ffbe_gacha.all_banners()}
    assert set(oracle_banners) == {'9800001', '9800002', '9800003'}
    oracle_lookup = lambda bid: oracle_banners.get(str(bid))
    configure_calls = []
    original_configure = summons.SummonPlan.configure_readonly
    def counting_configure(self, item):
        configure_calls.append(str(item['id']))
        return original_configure(self, item)
    snapshot = copy.deepcopy((first, second, third))
    with patch.object(summons.SummonPlan, 'configure', side_effect=AssertionError('deep configure used for rates')), \
         patch.object(summons.SummonPlan, 'configure_readonly', counting_configure):
        for bid, expected_banner in oracle_banners.items():
            configure_calls.clear()
            resolved = ffbe_gacha.selected_banner(bid)
            assert resolved == expected_banner, (bid, resolved, expected_banner)
            assert configure_calls == [bid], configure_calls
            configure_calls.clear()
            assert gacha_rates.page(bid) == gacha_rates.page(bid, lookup=oracle_lookup)
            assert configure_calls == [bid], configure_calls
        configure_calls.clear()
        assert ffbe_gacha.selected_banner('9999999') is None
        assert gacha_rates.page('9999999') is None
        assert configure_calls == [], configure_calls
    assert (first, second, third) == snapshot
''')

    def test_given_replay_variants_and_clock_rollover_when_lookup_runs_then_match_oracle_without_reuse(self):
        self.run_engine('''
import random
from datetime import datetime, timedelta, timezone
import ffbe_gacha
import gacha_rates
import revival_update

pool_rows = [
    {'unit_id': '100000102', 'rarity': 2, 'rate': 1},
    {'unit_id': '100000202', 'rarity': 2, 'rate': 3},
]
permanent_b = banner(9800010, permanent=True, name='Permanent Banner', pool=pool_rows)
multi_step = banner(9800011, '2016-12-16', name='Step Banner', steps=[
    {'cost': {'kind': 'lapis', 'amount': 500}, 'draws': 1, 'pool': pool_rows},
    {'cost': {'kind': 'lapis', 'amount': 5000}, 'draws': 11, 'pool': pool_rows,
     'guarantee': {'rarity': 2, 'count': 1}},
])
secondary_b = banner(9800012, '2016-12-16', name='Secondary Banner', pool=pool_rows,
                     secondary_offer={'cost': {'kind': 'lapis', 'amount': 5000}, 'draws': 11, 'pool': pool_rows})
selection_b = banner(9800013, '2016-12-16', name='Selection Banner', selection=True)
alias_old = banner(9800014, '2016-12-16', name='Aliased Old Banner', pool=pool_rows)
alias_canonical = banner(9800015, '2016-12-16', name='Canonical Alias Banner',
                         alias_ids=['9800014'], pool=pool_rows)
holiday_b = banner(9800016, '2016-12-25', name='Christmas Special Banner', pool=pool_rows)
next_week_b = banner(9800017, '2017-01-06', name='Next Week Banner', pool=pool_rows)
far_future_b = banner(9800018, '2018-06-01', name='Far Future Banner', pool=pool_rows)
catalogue_rows = (
    permanent_b, multi_step, secondary_b, selection_b,
    alias_old, alias_canonical, holiday_b, next_week_b, far_future_b,
)

def assert_oracle_parity(expected_present, expected_absent):
    oracle = {str(b['id']): b for b in ffbe_gacha.all_banners()}
    oracle_lookup = lambda bid: oracle.get(str(bid))
    for bid in expected_present:
        assert bid in oracle, (bid, sorted(oracle))
        first_res = ffbe_gacha.selected_banner(bid)
        second_res = ffbe_gacha.selected_banner(bid)
        assert first_res == oracle[bid], (bid, first_res, oracle[bid])
        assert first_res is not second_res, f'reused configured banner object for {bid}'
        assert gacha_rates.page(bid) == gacha_rates.page(bid, lookup=oracle_lookup)
    for bid in expected_absent:
        assert bid not in oracle, (bid, sorted(oracle))
        assert ffbe_gacha.selected_banner(bid) is None
        assert gacha_rates.page(bid) is None

before = copy.deepcopy(player.data)
saved = config.state_file.read_bytes()
rng = random.getstate()
records = set(config.root.rglob('requests/*.json'))
catalogue_snapshot = copy.deepcopy(catalogue_rows)

with patch.object(summons, 'catalogue', return_value=catalogue_rows):
    with patch.object(summons, 'clock', return_value=NOW):
        assert_oracle_parity(
            ['9800010', '9800011', '9800012', '9800013', '9800015'],
            ['9800014', '9800016', '9800017', '9800018', '9999999'],
        )
    # Roll the replay clock forward by one week: week-1 featured drops out, future banner arrives.
    with patch.object(summons, 'clock', return_value=NOW + timedelta(weeks=1)):
        assert_oracle_parity(
            ['9800010', '9800017'],
            ['9800011', '9800012', '9800013', '9800014', '9800015', '9800018'],
        )
    # Holiday week (Christmas) selects the holiday banner alongside permanent banners.
    christmas_week = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)
    with patch.object(summons, 'clock', return_value=christmas_week):
        assert_oracle_parity(
            ['9800010', '9800016'],
            ['9800014', '9999999'],
        )
    # Update policy with summon_mode='all' exposes far-future banners while keeping alias exclusion.
    player.data['ios_revival_update'] = {
        'version': 1,
        'revision': revival_update.REVISION,
        'settings': dict(revival_update.DEFAULTS, summon_mode='all'),
    }
    try:
        with patch.object(summons, 'clock', return_value=NOW):
            assert_oracle_parity(
                ['9800010', '9800011', '9800012', '9800013', '9800015', '9800017', '9800018'],
                ['9800014', '9999999'],
            )
    finally:
        player.data.pop('ios_revival_update', None)

assert catalogue_rows == catalogue_snapshot
assert player.data == before
assert config.state_file.read_bytes() == saved
assert random.getstate() == rng
assert set(config.root.rglob('requests/*.json')) == records
''')

    def test_given_concurrent_native_rates_reads_when_served_then_serialize_under_state_lock_without_sharing_objects(self):
        self.run_engine('''
import concurrent.futures
import random
import threading
import time
import ffbe_gacha
import gacha_rates

pool_a = [{'unit_id': '100000102', 'rarity': 2, 'rate': 1}]
pool_b = [{'unit_id': '100000202', 'rarity': 2, 'rate': 1}]
first = banner(9800021, '2016-12-16', name='Concurrent First', pool=pool_a)
second = banner(9800022, '2016-12-16', name='Concurrent Second', pool=pool_b)
native = '/lapisProd/app/php/web/statics/probability/sg_summons_list.php'

with patch.object(summons, 'catalogue', return_value=(first, second)), \
     patch.object(summons, 'clock', return_value=NOW):
    before = copy.deepcopy(player.data)
    saved = config.state_file.read_bytes()
    rng = random.getstate()
    oracle_banners = {str(b['id']): b for b in ffbe_gacha.all_banners()}
    oracle_html = {
        bid: gacha_rates.page(bid, lookup=lambda target: oracle_banners.get(str(target))).encode('utf-8')
        for bid in oracle_banners
    }
    state = {'active': 0, 'max_active': 0}
    configured_objects = []
    original_selected = ffbe_gacha.selected_banner

    def observed_selected(banner_id):
        assert server.STATE_LOCK._is_owned(), 'selected_banner ran without STATE_LOCK'
        state['active'] += 1
        state['max_active'] = max(state['max_active'], state['active'])
        try:
            time.sleep(0.01)
            result = original_selected(banner_id)
            configured_objects.append(result)
            return result
        finally:
            state['active'] -= 1

    request_ids = ['9800021', '9800022'] * 4
    barrier = threading.Barrier(len(request_ids))

    def worker(bid):
        barrier.wait()
        return bid, LocalGame.request(engine, 'GET', f'{native}?gacha_id={bid}')

    with patch.object(ffbe_gacha, 'selected_banner', observed_selected):
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(request_ids)) as pool:
            results = list(pool.map(worker, request_ids))

    assert state['max_active'] == 1, f"concurrent rates lookups overlapped: max_active={state['max_active']}"
    assert len({id(obj) for obj in configured_objects}) == len(request_ids)
    for bid, response in results:
        assert response.status == 200
        assert response.body == oracle_html[bid]
        assert int(response.headers['Content-Length']) == len(oracle_html[bid])
    assert player.data == before
    assert config.state_file.read_bytes() == saved
    assert random.getstate() == rng
''')

    def test_given_native_route_methods_when_compared_to_serial_oracle_then_match_contract_and_keep_state_immutable(self):
        self.run_engine('''
import random
import ffbe_gacha
import gacha_rates

pool_rows = [
    {'unit_id': '100000102', 'rarity': 2, 'rate': 1},
    {'unit_id': '100000202', 'rarity': 2, 'rate': 3},
]
eligible = banner(9800031, '2016-12-16', name='Oracle Eligible', pool=pool_rows)
future = banner(9800032, '2017-01-06', name='Oracle Future', pool=pool_rows)
native = '/lapisProd/app/php/web/statics/probability/sg_summons_list.php'

with patch.object(summons, 'catalogue', return_value=(eligible, future)), \
     patch.object(summons, 'clock', return_value=NOW):
    before = copy.deepcopy(player.data)
    saved = config.state_file.read_bytes()
    rng = random.getstate()
    records = set(config.root.rglob('requests/*.json'))

    oracle_banners = {str(b['id']): b for b in ffbe_gacha.all_banners()}
    oracle_detail = gacha_rates.page('9800031', lookup=lambda bid: oracle_banners.get(str(bid))).encode('utf-8')
    oracle_index = gacha_rates.index_page().encode('utf-8')
    oracle_404 = b'<!doctype html><html><body><p>This summon is unavailable.</p></body></html>'

    lock_checks = []
    original_page = gacha_rates.page
    def checked_page(bid, *, lookup=None):
        lock_checks.append(server.STATE_LOCK._is_owned())
        return original_page(bid, lookup=lookup)

    with patch.object(gacha_rates, 'page', checked_page):
        for method, path, body, headers in [
            ('GET', native + '?gacha_id=9800031', '', {}),
            ('HEAD', native + '?gacha_id=9800031', '', {}),
            ('POST', native, 'gacha_id=9800031&localization=en',
             {'Content-Type': 'application/x-www-form-urlencoded'}),
        ]:
            reply = LocalGame.request(engine, method, path, body, headers)
            assert reply.status == 200, (method, reply.status)
            assert reply.headers['Content-Type'] == 'text/html; charset=utf-8'
            assert reply.headers['Cache-Control'] == 'no-store'
            assert int(reply.headers['Content-Length']) == len(oracle_detail)
            assert reply.body == (b'' if method == 'HEAD' else oracle_detail)

        for bad_id in ('9800032', '9999999'):
            for method, path, body, headers in [
                ('GET', f'{native}?gacha_id={bad_id}', '', {}),
                ('HEAD', f'{native}?gacha_id={bad_id}', '', {}),
                ('POST', native, f'gacha_id={bad_id}',
                 {'Content-Type': 'application/x-www-form-urlencoded'}),
            ]:
                reply = LocalGame.request(engine, method, path, body, headers)
                assert reply.status == 404, (method, bad_id, reply.status)
                assert reply.headers['Content-Type'] == 'text/html; charset=utf-8'
                assert reply.headers['Cache-Control'] == 'no-store'
                assert int(reply.headers['Content-Length']) == len(oracle_404)
                assert reply.body == (b'' if method == 'HEAD' else oracle_404)

        for method in ('GET', 'HEAD', 'POST'):
            reply = LocalGame.request(engine, method, native, '',
                                      {'Content-Type': 'application/x-www-form-urlencoded'})
            assert reply.status == 200
            assert int(reply.headers['Content-Length']) == len(oracle_index)
            assert reply.body == (b'' if method == 'HEAD' else oracle_index)

    assert lock_checks and all(lock_checks), lock_checks
    assert player.data == before
    assert config.state_file.read_bytes() == saved
    assert random.getstate() == rng
    assert set(config.root.rglob('requests/*.json')) == records
''')

    def test_given_extreme_content_length_when_rates_banner_id_parsed_then_bound_without_value_error(self):
        from email.message import Message
        import io
        from types import SimpleNamespace
        from ios_server import rates_delivery

        for cl in ('9' * 5000, str(rates_delivery.MAX_FORM + 1)):
            headers = Message()
            headers['Content-Length'] = cl
            with self.subTest(length=len(cl)), self.assertRaises(OverflowError):
                rates_delivery.banner_id(SimpleNamespace(
                    command='POST', path=rates_delivery.PATH,
                    headers=headers, rfile=io.BytesIO(b'')))

        body = b'gacha_id=9800031'
        headers = Message()
        headers['Content-Length'] = '0' * 5000 + str(len(body))
        parsed = rates_delivery.banner_id(SimpleNamespace(
            command='POST', path=rates_delivery.PATH,
            headers=headers, rfile=io.BytesIO(body)))
        self.assertEqual(parsed, '9800031')

        # Exact MAX_FORM boundary succeeds while MAX_FORM + 1 (with query length) raises OverflowError.
        exact = body + b'&p=' + b'x' * (rates_delivery.MAX_FORM - len(body) - 3)
        headers = Message()
        headers['Content-Length'] = str(len(exact))
        self.assertEqual(rates_delivery.banner_id(SimpleNamespace(
            command='POST', path=rates_delivery.PATH,
            headers=headers, rfile=io.BytesIO(exact))), '9800031')
        headers = Message()
        headers['Content-Length'] = str(rates_delivery.MAX_FORM)
        with self.assertRaises(OverflowError):
            rates_delivery.banner_id(SimpleNamespace(
                command='POST', path=rates_delivery.PATH + '?a=1',
                headers=headers, rfile=io.BytesIO(b'')))


if __name__ == '__main__':
    unittest.main()
