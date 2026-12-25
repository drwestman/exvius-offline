"""BDD for read-only iOS Clash WebView pages and atomic POST reward collection."""
from pathlib import Path
import json
import sys
import unittest

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE), str(SOURCE / 'server')]

class NativeClashPagesBehavior(unittest.TestCase):
    from test_ios_server import IosServerBehavior as _Harness
    setUp = _Harness.setUp
    prepared_data = _Harness.prepared_data
    write_masters = _Harness.write_masters
    child = _Harness.child

    def run_clash_engine(self, body):
        static, private = self.prepared_data()
        masters = static / 'mst_decoded'
        self.write_masters(masters)
        from exvius_fortuna import policy
        reward = next(row['reward'] for row in policy()['tiers']['1']
                      if row['reward'].startswith('20:'))
        _kind, iid, _count = reward.split(':')
        (masters / 'F_MISSION_MST.ndjson').write_text(json.dumps({
            'qo3PECw6': '71000101', 'U9iHsau3': '710001',
            'gQR24kST': '50', 'Z0EN6jSh': '1', 'uv60hgDW': '7100',
        }) + '\n', encoding='utf-8')
        (masters / 'F_TFA_GAMBIT_EVENT_MST.ndjson').write_text(json.dumps({
            'pvS5A4kE': '7100000', 'd4d924eb': '2', 'i1kVPwjL': '1000',
        }) + '\n', encoding='utf-8')
        (masters / 'F_EMBLEM_ITEM_MST.ndjson').write_text(json.dumps({
            '0w6XzofV': '90045', 'G4L0YIB2': 'Clash Emblem',
        }) + '\n', encoding='utf-8')
        (masters / 'F_ITEM_MST.ndjson').write_text(json.dumps({
            'tL6G9egd': iid, 'G4L0YIB2': 'Fortuna Reward Item',
        }) + '\n', encoding='utf-8')
        text = static / 'text_decoded'
        for name in ('F_TEXT_ITEM_NAME.ndjson', 'F_TEXT_IMPORTANT_ITEM_NAME.ndjson', 'F_TEXT_UNITS_NAME.ndjson'):
            (text / name).write_text('', encoding='utf-8')
        script = '''
import copy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path[:0] = sys.argv[1:3]
sys.path.insert(0, str(Path(sys.argv[1]) / 'exvius'))

from ios_server.config import Configuration
from ios_server.engine import Engine
from ios_server.game_http import handler as ios_handler
from local_game import LocalGame

config = Configuration(Path(sys.argv[3]), Path(sys.argv[4]))
engine = Engine(config)
try:
    server = engine.initialize()
    engine.initialize_campaign()
    import exvius_fortuna as fortuna
    from player_state import PlayerState
    player = server.State.player
    reward = next(row['reward'] for row in fortuna.policy()['tiers']['1']
                  if row['reward'].startswith('20:'))
    kind, iid, count = map(int, reward.split(':'))
    feature = {'slots': reward + '-0', 'selection': True,
               'pending': False, 'claimed': False}
    fortuna.ensure(feature, '710001')
    player.data['exvius_tfa'] = feature
    assert player.save(str(config.state_file))
    token = fortuna.claim_token(player)
    assert token
    native = SimpleNamespace(server=SimpleNamespace(
        Handler=ios_handler(server.Handler), STATE_LOCK=server.STATE_LOCK))
    before_count = player.item_count(kind, iid)
    before_data = copy.deepcopy(player.data)
    before_save = config.state_file.read_bytes()
    FORM_HEADERS = {'Content-Type': 'application/x-www-form-urlencoded'}
''' + body + '''
finally:
    engine.close()
'''
        result = self.child(script, str(self.config.root), str(self.config.data),
                            env={'EXVIUS_ENGINE_PROFILE': 'ios-revival'})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_given_claimable_ios_rewards_when_get_with_token_then_render_post_form_without_mutation(self):
        self.run_clash_engine('''
    reply = LocalGame.request(native, 'GET', '/exvius/clash-rewards.html?claim=' + token)
    assert reply.status == 200, (reply.status, reply.body)
    assert b'<form method="post" action="/exvius/clash-rewards.html">' in reply.body, reply.body
    assert (b'<input type="hidden" name="claim" value="' + token.encode('ascii') + b'">') in reply.body, reply.body
    assert b'href="/exvius/clash-rewards.html?claim=' not in reply.body, reply.body
    assert b'Collect selected Fortuna rewards' in reply.body, reply.body
    assert player.item_count(kind, iid) == before_count
    assert player.data == before_data
    assert config.state_file.read_bytes() == before_save
''')

    def test_given_claimable_ios_rewards_when_ranking_page_requested_across_methods_then_stay_read_only(self):
        self.run_clash_engine('''
    for method, path, payload, headers in [
        ('GET', '/exvius/clash-ranking.html?claim=' + token, b'', {}),
        ('HEAD', '/exvius/clash-ranking.html?claim=' + token, b'', {}),
        ('POST', '/exvius/clash-ranking.html?claim=' + token, b'claim=' + token.encode('ascii'), FORM_HEADERS),
    ]:
        reply = LocalGame.request(native, method, path, payload, headers)
        assert reply.status == 200, (method, reply.status, reply.body)
        if method == 'HEAD':
            assert not reply.body
            assert int(reply.headers['Content-Length']) > 0
        else:
            assert b'Ranking Rewards' in reply.body
            assert b'Xenostone Shard' in reply.body
        assert player.item_count(kind, iid) == before_count, method
        assert player.data == before_data, method
        assert config.state_file.read_bytes() == before_save, method
''')

    def test_given_claimable_ios_rewards_when_head_with_token_then_match_get_length_without_body_or_mutation(self):
        self.run_clash_engine('''
    get_reply = LocalGame.request(native, 'GET', '/exvius/clash-rewards.html')
    head_reply = LocalGame.request(native, 'HEAD', '/exvius/clash-rewards.html?claim=' + token)
    assert get_reply.status == 200
    assert head_reply.status == 200
    assert not head_reply.body
    assert int(head_reply.headers['Content-Length']) == len(get_reply.body)
    assert player.item_count(kind, iid) == before_count
    assert player.data == before_data
    assert config.state_file.read_bytes() == before_save
''')

    def test_given_claimable_ios_rewards_when_post_form_submitted_then_collect_once_and_ignore_repeat(self):
        self.run_clash_engine('''
    first = LocalGame.request(
        native, 'POST', '/exvius/clash-rewards.html',
        'claim=' + token, FORM_HEADERS)
    assert first.status == 200, (first.status, first.body)
    assert b'Selected Fortuna rewards collected.' in first.body, first.body
    assert player.item_count(kind, iid) == before_count + count
    assert player.data['exvius_tfa'].get('claimed') is True
    claimed_save = config.state_file.read_bytes()
    assert claimed_save != before_save
    reloaded = PlayerState.load(str(config.state_file), slot=config.slot)
    assert reloaded.item_count(kind, iid) == before_count + count

    repeat = LocalGame.request(
        native, 'POST', '/exvius/clash-rewards.html',
        'claim=' + token, FORM_HEADERS)
    assert repeat.status == 200, (repeat.status, repeat.body)
    assert b'Selected Fortuna rewards collected.' in repeat.body, repeat.body
    assert player.item_count(kind, iid) == before_count + count
    assert config.state_file.read_bytes() == claimed_save
''')

    def test_given_invalid_or_malformed_ios_post_then_reject_without_mutation(self):
        self.run_clash_engine('''
    # Query-only, missing, and invalid tokens must not mutate campaign state.
    for path, payload in [
        ('/exvius/clash-rewards.html?claim=' + token, ''),
        ('/exvius/clash-rewards.html', ''),
        ('/exvius/clash-rewards.html', 'claim=not-the-token'),
    ]:
        reply = LocalGame.request(native, 'POST', path, payload, FORM_HEADERS)
        assert reply.status == 200, (path, payload, reply.status, reply.body)
        assert b'Selected Fortuna rewards collected.' not in reply.body
        assert player.item_count(kind, iid) == before_count
        assert player.data == before_data
        assert config.state_file.read_bytes() == before_save

    # Conflicting tokens and oversized/non-UTF-8 bodies return 400/413 without mutation.
    for payload, expected in [
        ('claim=' + token + '&claim=bad', 400),
        (b'claim=\\xff', 400),
        ('claim=' + token + '&padding=' + 'x' * 65536, 413),
    ]:
        reply = LocalGame.request(native, 'POST', '/exvius/clash-rewards.html', payload, FORM_HEADERS)
        assert reply.status == expected, (expected, reply.status, reply.body)
        assert player.item_count(kind, iid) == before_count
        assert player.data == before_data
        assert config.state_file.read_bytes() == before_save

    # Extreme decimal Content-Length headers (>4,300 digits) classify cleanly without ValueError.
    from email.message import Message
    import io
    from types import SimpleNamespace as _NS
    from ios_server import clash_delivery
    for cl in ('9' * 5000, str(clash_delivery.MAX_FORM + 1)):
        headers = Message(); headers['Content-Length'] = cl
        try:
            clash_delivery.read_claim_token(_NS(headers=headers, rfile=io.BytesIO(b'')))
        except OverflowError:
            pass
        else:
            raise AssertionError(f'expected OverflowError for Content-Length len={len(cl)}')
    body = ('claim=' + token).encode('ascii')
    headers = Message(); headers['Content-Length'] = '0' * 5000 + str(len(body))
    assert clash_delivery.read_claim_token(_NS(headers=headers, rfile=io.BytesIO(body))) == token
    # Exact MAX_FORM boundary succeeds while MAX_FORM + 1 raises OverflowError.
    exact = (b'claim=' + token.encode('ascii') + b'&p=').ljust(clash_delivery.MAX_FORM, b'x')
    headers = Message(); headers['Content-Length'] = str(clash_delivery.MAX_FORM)
    assert clash_delivery.read_claim_token(_NS(headers=headers, rfile=io.BytesIO(exact))) == token
    # serve() maps >4,300-digit Content-Length to HTTP 413 without mutating campaign state.
    statuses = []
    headers = Message(); headers['Content-Length'] = '9' * 5000
    fake_handler = _NS(
        path='/exvius/clash-rewards.html', command='POST',
        headers=headers, rfile=io.BytesIO(b''), wfile=io.BytesIO(),
        send_response=statuses.append, send_header=lambda *_: None, end_headers=lambda: None,
    )
    clash_delivery.serve(fake_handler)
    assert statuses == [413], statuses
    assert player.item_count(kind, iid) == before_count
    assert player.data == before_data
    assert config.state_file.read_bytes() == before_save
''')

    def test_given_failing_save_when_valid_ios_post_claim_then_return_500_and_preserve_prior_state(self):
        self.run_clash_engine('''
    with patch.object(PlayerState, 'save', return_value=False):
        reply = LocalGame.request(
            native, 'POST', '/exvius/clash-rewards.html',
            'claim=' + token, FORM_HEADERS)
    assert reply.status == 500, (reply.status, reply.body)
    assert b'Selected Fortuna rewards collected.' not in reply.body
    assert player.item_count(kind, iid) == before_count
    assert player.data == before_data
    assert config.state_file.read_bytes() == before_save
''')

    def test_given_direct_rewards_page_and_claim_helpers_then_honor_callback_and_server_errors(self):
        self.run_clash_engine('''
    import ffbe_state
    from ios_server import clash_delivery
    default_html = fortuna.rewards_page(player)
    assert ('href="/exvius/clash-rewards.html?claim=' + token + '"') in default_html
    custom_html = fortuna.rewards_page(player, render_claim=clash_delivery.render_claim_form)
    assert '<form method="post" action="/exvius/clash-rewards.html">' in custom_html
    assert ('<input type="hidden" name="claim" value="' + token + '">') in custom_html
    assert 'href="/exvius/clash-rewards.html?claim=' not in custom_html

    # Disabled persistence fails explicitly in apply_claim without mutating state.
    with patch.object(ffbe_state, 'STATE_PERSIST', False):
        try:
            clash_delivery.apply_claim(token)
        except OSError:
            pass
        else:
            raise AssertionError('apply_claim succeeded with STATE_PERSIST=False')
    assert player.data == before_data
    assert config.state_file.read_bytes() == before_save

    # Internal ValueError from apply_claim maps to 500 (not client 400).
    with patch.object(clash_delivery, 'apply_claim', side_effect=ValueError('internal claim failure')):
        reply = LocalGame.request(
            native, 'POST', '/exvius/clash-rewards.html',
            'claim=' + token, FORM_HEADERS)
    assert reply.status == 500, (reply.status, reply.body)
    assert player.data == before_data
    assert config.state_file.read_bytes() == before_save
''')


if __name__ == '__main__':
    unittest.main()
