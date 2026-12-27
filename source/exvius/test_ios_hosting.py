"""BDD for prepared native gameplay transport and its shared runtime lease."""
import http.client
import io
import json
import os
from pathlib import Path
import socket
import ssl
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE), str(SOURCE / 'server')]

from ios_server.certificates import CertificateStore
from ios_server.config import Configuration
from ios_server.game_http import handler, MAX_BODY
from ios_server.hosting import Gameplay
from ios_server.http import PublicHandler
from ios_server.network import Network
from ios_server.request_retention import prune
from ios_server.runtime import InstanceLock, instance_busy, read_service
from ios_server.service import Service


class Application:
    def __init__(self, config):
        self.config = config
        self.started = self.closed = False
        self.closed_event = threading.Event()
        self.calls = []
        self.entered = threading.Event()
        self.release = threading.Event(); self.release.set()
        owner = self
        class Base(PublicHandler):
            def do_GET(self):
                owner.calls.append(self.path)
                owner.entered.set(); owner.release.wait(5)
                self.send_body(200, b'canonical content', 'application/octet-stream')
            do_HEAD = do_GET
            def do_POST(self):
                owner.calls.append(self.rfile.read(int(self.headers['Content-Length'])))
                self.send_body(200, b'canonical reply', 'application/json')
        self.handler = handler(Base)

    def configuration(self):
        return {'data': str(self.config.data), 'content': str(self.config.content_root), 'slot': self.config.slot}

    def start(self, lease):
        assert lease.root == self.config.root and instance_busy(self.config.root)
        self.started = True
        return self.handler

    def describe(self): return {'slot': self.config.slot}
    def maintain(self): pass
    def close(self):
        self.closed = True
        self.closed_event.set()


class GameplayLifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.certificates = tempfile.TemporaryDirectory(prefix='ios-game-certs-')
        cls.addClassCleanup(cls.certificates.cleanup)
        CertificateStore(Path(cls.certificates.name)).prepare()

    def setUp(self):
        import shutil
        temp = tempfile.TemporaryDirectory(prefix='ios-game-wire-'); self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.config = Configuration(self.base / 'private', self.base / 'content')
        shutil.copytree(Path(self.certificates.name) / 'certs', self.config.root / 'certs')
        self.network = Network('192.168.86.40', '192.168.86.0/24', '192.168.86.1',
                               bind='127.0.0.1', dns_port=0, http_port=0, https_port=0)
        self.application = Application(self.config)
        self.service = Service(self.config.root, self.network, application=self.application)
        self.addCleanup(self.service.close)

    def request(self, path, method='GET', body=None):
        peer = http.client.HTTPConnection('127.0.0.1', self.service.ports['http'], timeout=3)
        try:
            peer.request(method, path, body)
            reply = peer.getresponse()
            return reply.status, reply.read(), dict(reply.getheaders())
        finally:
            peer.close()

    def test_given_prepared_application_when_started_then_serve_public_and_canonical_routes_with_one_lease(self):
        self.service.start()
        report = read_service(self.config.root)
        self.assertTrue(report['ready']); self.assertEqual(report['mode'], 'gameplay')
        self.assertEqual(report['configuration']['gameplay']['slot'], self.config.slot)
        self.assertTrue(self.application.started)
        with self.assertRaises(RuntimeError), InstanceLock(self.config.root): pass
        self.assertEqual(self.request('/native/resource')[1], b'canonical content')
        self.assertEqual(self.request('/native/resource', 'HEAD')[1], b'')
        self.assertEqual(self.request('/actionSymbol/test.php', 'POST', b'fixture')[1], b'canonical reply')
        self.assertEqual(self.application.calls[-1], b'fixture')
        for path in ('/', '/ca.mobileconfig', '/__exvius/hello'):
            self.assertEqual(self.request(path)[0], 200)
        before = list(self.application.calls)
        for path in ('/__exvius/status', '/__exvius/new-game', '/%5f_exvius/status'):
            self.assertEqual(self.request(path)[0], 404)
            self.assertEqual(self.request(path, 'POST', b'{}')[0], 404)
        self.assertEqual(self.application.calls, before)

    def test_given_uninitialized_campaign_when_started_then_refuse_without_engine_imports_and_unlock(self):
        self.service.application = Gameplay(self.config)
        before = set(sys.modules)
        with self.assertRaisesRegex(ValueError, 'init-campaign'):
            self.service.start()
        self.assertFalse(self.service.snapshot()['ready'])
        self.assertFalse(self.config.state_file.exists())
        self.assertIsNone(read_service(self.config.root))
        self.assertFalse({'capture_server', 'data_paths', 'player_state'} & (set(sys.modules) - before))
        with InstanceLock(self.config.root): pass

    def test_given_occupied_port_when_started_then_never_initialize_application(self):
        from dataclasses import replace
        with socket.socket() as occupied:
            occupied.bind(('127.0.0.1', 0)); occupied.listen()
            self.service.network = replace(self.network, https_port=occupied.getsockname()[1])
            with self.assertRaisesRegex(OSError, 'HTTPS'): self.service.start()
        self.assertFalse(self.application.started)
        self.assertFalse(instance_busy(self.config.root))

    def test_given_application_failure_when_started_then_close_all_listeners_and_application(self):
        with patch.object(self.application, 'start', side_effect=ValueError('fixture failed')):
            with self.assertRaisesRegex(ValueError, 'fixture failed'): self.service.start()
        self.assertTrue(self.application.closed)
        self.assertFalse(self.service.listeners); self.assertFalse(instance_busy(self.config.root))
        self.assertIsNone(read_service(self.config.root))

    def test_given_bound_control_while_engine_starts_when_status_runs_then_report_not_ready_without_timeout_error(self):
        entered, release = threading.Event(), threading.Event()
        original = self.application.start
        def delayed(lease):
            entered.set(); release.wait(8)
            return original(lease)
        results = []
        with patch.object(self.application, 'start', side_effect=delayed):
            starting = threading.Thread(target=lambda: results.append(self.service.start()))
            starting.start()
            try:
                self.assertTrue(entered.wait(2))
                self.assertIsNone(read_service(self.config.root))
                self.assertTrue(instance_busy(self.config.root)); self.assertFalse(self.service.ready)
                self.assertIsNone(read_service(self.config.root, stop=True))
            finally:
                release.set(); starting.join(5)
        self.assertFalse(starting.is_alive()); self.assertTrue(results[0]['ready'])
        self.assertTrue(self.service.stop_event.wait(2))

    def test_given_active_request_when_stopping_then_drain_before_application_close_and_lease_release(self):
        self.service.start(); self.application.release.clear()
        results = []
        request = threading.Thread(target=lambda: results.append(self.request('/slow')))
        request.start(); self.assertTrue(self.application.entered.wait(2))
        closing = threading.Thread(target=self.service.close); closing.start()
        try:
            self.assertTrue(instance_busy(self.config.root))
            self.assertFalse(self.application.closed_event.wait(.2))
            self.application.release.set()
            request.join(3); closing.join(3)
            self.assertFalse(request.is_alive()); self.assertFalse(closing.is_alive())
            self.assertEqual(results[0][1], b'canonical content')
            self.assertTrue(self.application.closed); self.assertFalse(instance_busy(self.config.root))
        finally:
            self.application.release.set(); request.join(5); closing.join(5)

    def test_given_first_listener_drain_blocks_when_stopping_then_stop_all_accepts_first(self):
        self.service.start()
        listeners = list(self.service.listeners)
        https = next(row.server for row in listeners if row.name == 'HTTPS')
        entered, release = threading.Event(), threading.Event()
        original = https.server_close
        def draining():
            entered.set(); release.wait(5); original()
        with patch.object(https, 'server_close', side_effect=draining):
            closing = threading.Thread(target=self.service.close); closing.start()
            try:
                self.assertTrue(entered.wait(2))
                self.assertTrue(all(not row.thread.is_alive() for row in listeners))
                self.assertTrue(instance_busy(self.config.root)); self.assertFalse(self.application.closed)
            finally:
                release.set(); closing.join(5)
        self.assertFalse(closing.is_alive())

    def test_given_same_or_different_mode_data_or_slot_when_repeated_then_reuse_only_matching_gameplay(self):
        from contextlib import redirect_stdout
        from ios_server.cli import main
        self.service.start()
        options = ['--root', str(self.config.root), '--data', str(self.config.data)]
        for args, code in ((['start', *options], 0), (['serve', *options], 1),
                           (['start', *options, '--slot', 'other'], 1),
                           (['start', *options, '--data', str(self.base / 'other')], 1)):
            with self.subTest(args=args), patch('ios_server.network.discover', return_value=self.network), redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(args), code)
                self.assertEqual('error' in json.loads(output.getvalue()), bool(code))

    def test_given_invalid_body_framing_when_posted_then_reject_before_canonical_dispatch(self):
        self.service.start()
        cases = [('Content-Length: -1', 400), ('Content-Length: 1\r\nContent-Length: 1', 400),
                 ('Transfer-Encoding: chunked', 400), ('', 400),
                 ('Content-Length: +1', 400),
                 ('Content-Length: \u0661', 400),
                 (f'Content-Length: {MAX_BODY + 1}', 413),
                 (f'Content-Length: {MAX_BODY + 1}\r\nExpect: 100-continue', 413),
                 ('Content-Length: ' + '9' * 5000, 413)]
        for headers, expected in cases:
            with self.subTest(headers=headers[:60]), socket.create_connection(('127.0.0.1', self.service.ports['http']), timeout=3) as peer:
                peer.sendall(('POST /actionSymbol/test.php HTTP/1.1\r\nHost: fixture\r\n' + headers + '\r\n\r\n').encode())
                response = http.client.HTTPResponse(peer); response.begin()
                self.assertEqual(response.status, expected); response.read()
        self.assertFalse(self.application.calls)
        # Healthy follow-up request still succeeds after rejected extreme framing.
        status, body, _ = self.request('/actionSymbol/test.php', 'POST', b'healthy')
        self.assertEqual((status, body), (200, b'canonical reply'))

    def test_given_leading_zero_or_http11_expect_framing_when_posted_then_handle_bounded(self):
        from http.server import HTTPServer
        calls = []

        class Base11(PublicHandler):
            protocol_version = 'HTTP/1.1'

            def do_POST(self):
                length = int(self.headers['Content-Length'])
                calls.append(self.rfile.read(length))
                self.send_body(200, b'canonical reply', 'application/json')

        server = HTTPServer(('127.0.0.1', 0), handler(Base11))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            def send_raw(raw):
                with socket.create_connection(('127.0.0.1', server.server_port), timeout=3) as peer:
                    peer.sendall(raw)
                    chunks = []
                    while True:
                        block = peer.recv(4096)
                        if not block:
                            break
                        chunks.append(block)
                    return b''.join(chunks)

            # Leading zeroes exceeding Python's 4,300-digit int() limit must canonicalize safely.
            padded = send_raw(
                ('POST /actionSymbol/test.php HTTP/1.1\r\nHost: fixture\r\nContent-Length: '
                 + '0' * 5000 + '7\r\n\r\npayload').encode())
            self.assertTrue(padded.startswith(b'HTTP/1.1 200 '), padded[:120])
            self.assertEqual(calls, [b'payload'])
            calls.clear()

            # HTTP/1.1 Expect: 100-continue must reject with 400/413 without emitting 100 Continue.
            for hdr, expected in (
                (f'Content-Length: {MAX_BODY + 1}', b'HTTP/1.1 413 '),
                ('Content-Length: ' + '9' * 5000, b'HTTP/1.1 413 '),
                ('Content-Length: -1', b'HTTP/1.1 400 '),
                ('Transfer-Encoding: chunked', b'HTTP/1.1 400 '),
            ):
                with self.subTest(hdr=hdr[:40]):
                    reply = send_raw(
                        (f'POST /actionSymbol/test.php HTTP/1.1\r\nHost: fixture\r\n'
                         f'Expect: 100-continue\r\n{hdr}\r\n\r\n').encode())
                    self.assertNotIn(b'100 Continue', reply)
                    self.assertTrue(reply.startswith(expected), reply[:120])
            self.assertFalse(calls)

            # Healthy HTTP/1.1 Expect: 100-continue with >4,300 leading zeroes canonicalizes safely.
            reply = send_raw(
                ('POST /actionSymbol/test.php HTTP/1.1\r\nHost: fixture\r\n'
                 'Expect: 100-continue\r\nContent-Length: '
                 + '0' * 5000 + '7\r\n\r\npayload').encode())
            self.assertTrue(reply.startswith(b'HTTP/1.1 100 Continue\r\n'), reply[:120])
            self.assertIn(b'\r\n\r\nHTTP/1.1 200 OK\r\n', reply)
            self.assertEqual(calls, [b'payload'])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_given_route_limits_when_parse_content_length_called_then_enforce_exact_boundaries(self):
        from email.message import Message
        from ios_server.client_reports import ClientReports
        from ios_server.game_http import parse_content_length

        def headers_for(value):
            msg = Message()
            msg['Content-Length'] = value
            return msg

        for limit in (MAX_BODY, ClientReports.max_body):
            self.assertEqual(parse_content_length(headers_for(str(limit)), limit), limit)
            self.assertEqual(parse_content_length(headers_for('0' * 5000 + str(limit)), limit), limit)
            with self.assertRaises(OverflowError):
                parse_content_length(headers_for(str(limit + 1)), limit)
            with self.assertRaises(OverflowError):
                parse_content_length(headers_for('9' * 5000), limit)

        self.assertEqual(parse_content_length(headers_for('0' * 5000), MAX_BODY), 0)
        for bad in ('', '-1', '+1', '12a', ' 12', '12 ', '\u0661'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_content_length(headers_for(bad), MAX_BODY)
        with self.assertRaises(ValueError):
            parse_content_length(headers_for('1'), -1)
        with self.assertRaises(ValueError):
            parse_content_length(headers_for('1'), True)

        # Injected reports collaborator drives route-limit selection without concrete imports.
        seen = []

        class CustomReports:
            max_body = 64 * 1024 * 1024

            @staticmethod
            def owns(route):
                seen.append(route)
                return route == '/actionSymbol/custom.php'

        class Base(PublicHandler):
            def do_POST(self):
                self.send_body(200, self.headers['Content-Length'].encode('ascii'), 'text/plain')

        cls = handler(Base, reports=CustomReports())
        for path, cl, expected in (
            ('/actionSymbol/custom.php', str(CustomReports.max_body), 200),
            ('/actionSymbol/custom.php', str(CustomReports.max_body + 1), 413),
            ('/actionSymbol/other.php', str(MAX_BODY + 1), 413),
        ):
            msg = Message()
            msg['Content-Length'] = cl
            sent = []
            inst = object.__new__(cls)
            inst.path = path
            inst.headers = msg
            inst.send_body = lambda code, body, ctype, _s=sent: _s.append((code, body))
            ok = inst.body_length()
            if expected == 200:
                self.assertTrue(ok)
                self.assertEqual(sent, [])
            else:
                self.assertFalse(ok)
                self.assertEqual(sent[0][0], expected)
        self.assertIn('/actionSymbol/custom.php', seen)

    def test_given_start_from_system_python_when_dispatched_then_use_isolated_runtime_and_emit_json(self):
        import subprocess
        before = {p: p.read_bytes() for p in self.config.root.rglob('*') if p.is_file()}
        result = subprocess.run(['/usr/bin/python3', '-B', str(SOURCE / 'exvius/macos_ios_server.py'),
                                 'start', '--root', str(self.config.root), '--data', str(self.config.data),
                                 '--dns-port', '0'], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertIn('Choose listener ports', json.loads(result.stdout)['error'])
        self.assertEqual(before, {p: p.read_bytes() for p in before})


class RequestRetention(unittest.TestCase):
    def test_given_old_and_oversize_records_when_maintained_then_bound_only_owned_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); folder = root / 'requests'; folder.mkdir()
            for i, modified in enumerate((10, 20, 30), 1):
                file = folder / f'20261111T120000_{i:04d}.json'; file.write_bytes(b'x' * 10)
                os.utime(file, (modified, modified))
            (folder / 'keep.json').write_bytes(b'keep')
            outside = root / 'outside'; outside.write_bytes(b'private')
            (folder / '20261111T120000_0004.json').symlink_to(outside)
            result = prune(root, now=40, max_age=25, max_bytes=10)
            self.assertEqual(result, {'removed': 2, 'bytes': 10})
            self.assertTrue((folder / '20261111T120000_0003.json').exists())
            self.assertEqual(outside.read_bytes(), b'private'); self.assertEqual((folder / 'keep.json').read_bytes(), b'keep')

    def test_given_missing_directory_when_maintained_then_create_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.assertEqual(prune(root), {'removed': 0, 'bytes': 0})
            self.assertFalse(list(root.iterdir()))


import test_ios_preparation as native_fixture
import test_ios_server as engine_fixture
import test_ios_sound_delivery as sound_fixture
import test_ios_vortex_art as art_fixture
from ios_server import preparation, native_tables, sound_snapshots, banner_snapshots, home_banners, banner_inputs


class NativeGameplayWire(unittest.TestCase):
    setUp = native_fixture.NativePreparation.setUp
    fixture = native_fixture.NativePreparation.fixture
    source = native_fixture.NativePreparation.source
    artwork = art_fixture.VortexPreparation.artwork
    install = sound_fixture.SoundTableDelivery.install
    child = engine_fixture.IosServerBehavior.child

    def test_given_public_cli_data_argument_when_engine_imports_then_keep_private_policy_root(self):
        self.fixture()
        for relative in ('mst_decoded', 'text_decoded', 'cpk_extract', 'client/files/common_lang'):
            (self.config.data / relative).mkdir(parents=True, exist_ok=True)
        engine_fixture.IosServerBehavior.write_masters(self, self.config.data / 'mst_decoded')
        done = self.child('''
import sys
from pathlib import Path
sys.path[:0]=sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
config=Configuration(Path(sys.argv[3]),Path(sys.argv[4]))
sys.argv=['macos_ios_server.py','init-campaign','--root',str(config.root),'--data',str(config.data)]
engine=Engine(config)
try:
    engine.initialize()
    import data_paths
    assert data_paths.DATA_ROOT==str(config.root),(data_paths.DATA_ROOT,config.root)
finally:engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(done.returncode, 0, done.stdout[-1000:] + done.stderr)

    def prepare(self, managed=False):
        self.artwork(managed); self.install()
        static = self.config.data / 'static' if managed else self.config.data
        for relative in ('mst_decoded', 'text_decoded', 'cpk_extract'):
            (static / relative).mkdir(parents=True, exist_ok=True)
        engine_fixture.IosServerBehavior.write_masters(self, static / 'mst_decoded')
        done = self.child('''
import os, sys
from pathlib import Path
os.environ['EXVIUS_FREE_EVENT_UNITS'] = '0'
sys.path[:0]=sys.argv[1:3]
from ios_server.config import Configuration
from ios_server.engine import Engine
engine=Engine(Configuration(Path(sys.argv[3]),Path(sys.argv[4])))
try:engine.initialize_campaign()
finally:engine.close()
''', str(self.config.root), str(self.config.data))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        documents = json.loads((home_banners.HERE / 'event_art.json').read_bytes())
        self.area_id, row = next(iter(documents['events'].items()))
        (self.area / row['filename']).write_bytes(art_fixture.png())
        art = static / 'cpk_extract/en/banner'; art.mkdir(parents=True)
        (art / banner_inputs.DEFAULT).write_bytes(art_fixture.png())
        sound_snapshots.prepare(self.config)
        banner_snapshots.prepare(self.config); home_banners.prepare(self.config)
        preparation.prepare_data(self.config, vortex_art=True, sounds=True)
        self.pack = preparation.load_prepared(self.config)
        CertificateStore(self.config.root).prepare()
        self.process = None
        self.addCleanup(self.stop)

    def start(self):
        import subprocess
        script = '''
import sys
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=sys.argv[1:3]
from ios_server import vortex_art
vortex_art.HERE=Path(sys.argv[5])
from ios_server.cli import main
from ios_server.network import Network
network=Network('192.168.86.40','192.168.86.0/24','192.168.86.1',bind='127.0.0.1',dns_port=0,http_port=0,https_port=0)
with patch('ios_server.network.discover',return_value=network):
    raise SystemExit(main(['start','--root',sys.argv[3],'--data',sys.argv[4]]))
'''
        self.errors = self.root / 'gameplay-stderr.log'
        with self.errors.open('wb') as error:
            self.process = subprocess.Popen([sys.executable, '-B', '-c', script, str(SOURCE), str(SOURCE / 'server'),
                                             str(self.config.root), str(self.config.data), str(self.docs)],
                                            stdout=subprocess.PIPE, stderr=error, text=True)
        deadline = time.monotonic() + 15
        while True:
            report = read_service(self.config.root)
            if report is not None and report['ready']:
                self.assertTrue(report['ready']); self.assertEqual(report['mode'], 'gameplay')
                self.report = report
                return
            if self.process.poll() is not None or time.monotonic() >= deadline:
                self.fail('Gameplay did not become ready: ' + self.errors.read_text()[-5000:])
            time.sleep(.025)

    def test_given_current_prepared_campaign_when_engine_initializes_then_bind_assets_without_save_changes(self):
        self.prepare()
        before = self.config.state_file.read_bytes()
        result = self.child('''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server import vortex_art
vortex_art.HERE = Path(sys.argv[4])
from ios_server.config import Configuration
from ios_server.engine import Engine
config = Configuration(Path(sys.argv[3]), Path(sys.argv[5]))
saved = config.state_file.read_bytes()
engine = Engine(config, prepared=True)
try:
    server = engine.initialize()
    assert engine.tables.manifest['version'] == 6
    assert engine.tables.sounds is not None
    assert engine.banners is not None and engine.banners.home is not None
    assert server.State.native_tables is engine.tables
    assert config.state_file.read_bytes() == saved
finally:
    engine.close()
''', str(self.config.root), str(self.docs), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(before, self.config.state_file.read_bytes())

    def stop(self):
        if self.process is None: return
        try:
            if self.process.poll() is None:
                read_service(self.config.root, stop=True)
            output, _ = self.process.communicate(timeout=8)
            self.assertEqual(self.process.returncode, 0, self.errors.read_text()[-5000:])
            self.assertTrue(json.loads(output)['ready'])  # exactly one document despite request diagnostics
            self.assertFalse(instance_busy(self.config.root)); self.assertIsNone(read_service(self.config.root))
        finally:
            if self.process.poll() is None:
                self.process.kill(); self.process.communicate(timeout=3)
            self.process = None

    def request(self, path, method='GET', body=b'', *, secure=False):
        from ios_server.certificates import HELLO_HOST
        raw = socket.create_connection(('127.0.0.1', self.report['ports']['https' if secure else 'http']), timeout=5)
        context = ssl.create_default_context(cafile=str(self.config.root / 'certs/ca.pem'))
        peer = context.wrap_socket(raw, server_hostname=HELLO_HOST) if secure else raw
        try:
            request = f'{method} {path} HTTP/1.1\r\nHost: {HELLO_HOST}\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n'
            peer.sendall(request.encode() + body)
            response = http.client.HTTPResponse(peer, method=method); response.begin()
            return response.status, response.read(), dict(response.getheaders())
        finally:
            peer.close()

    def initialize(self):
        import ffbe_crypto as crypto
        endpoint = json.loads((SOURCE / 'server/endpoints.json').read_bytes())['by_class']['InitializeRequest']
        key = crypto.key16(endpoint['encode_key'])
        envelope = {'TEAYk6R1': {'z5hB3P01': endpoint['request_id'], 'ytHoz4E2': '1', '9K0Pzcpd': '1167'},
                    't7n6cVWf': {'qrVcDe48': crypto.cbc_encrypt(key, b'{}', double_pad=True)}}
        code, raw, _ = self.request(endpoint['url'], 'POST', json.dumps(envelope).encode(), secure=True)
        self.assertEqual(code, 200, raw[:200])
        return json.JSONDecoder().raw_decode(crypto.cbc_decrypt(key, json.loads(raw)['t7n6cVWf']['qrVcDe48']).decode())[0]

    def test_given_real_prepared_engine_when_tls_initializes_then_deliver_every_advertised_table_and_bound_asset(self):
        self.prepare(); self.start()
        initialized = self.initialize()
        versions = {row['a4hXTIm0']: int(row['wM9AfX6I']) for row in initialized['c1qYg84Q']}
        self.assertEqual(len(versions), len(initialized['c1qYg84Q']))
        self.assertEqual(len(versions), 366)
        self.assertEqual({name: value for name, value in versions.items() if name not in native_tables.BY_NAME},
                         {'F_MST_VERSION': 1, 'F_RSC_VERSION': 1})
        saved = self.config.state_file.read_bytes()
        shared = {p: p.read_bytes() for p in self.config.data.rglob('*') if p.is_file()}
        expected = {entry['path']: self.pack.lookup(entry['path']) for entry in self.pack.manifest['tables'].values()}
        expected.update({entry['path']: self.pack.lookup(entry['path']) for entry in self.pack.manifest['packs'].values()})
        expected.update({entry['path']: sound_fixture.sound_bytes(self.pack.sounds, entry['path']) for entry in self.pack.manifest['sounds']['banks'].values()})
        for name, version in versions.items():
            if name in native_tables.BY_NAME:
                self.assertIn(native_tables.BY_NAME[name].path(version), expected)
        home = home_banners.current(self.config)
        home_path = home.image(self.area_id)['url']
        expected[home_path] = home.lookup(home_path)
        banners = banner_snapshots.current(self.config)
        for row in banners.manifest['images'].values():
            path = banner_inputs.DETAIL_URL + '/' + Path(row['path']).name
            expected[path] = banners.lookup(path)
        for path, raw in expected.items():
            self.assertIsNotNone(raw, path)
            for method in ('GET', 'HEAD'):
                code, body, headers = self.request('/' + path, method)
                self.assertEqual(code, 200, path)
                self.assertEqual(body, raw if method == 'GET' else b'', path)
                self.assertEqual(int(headers['Content-Length']), len(raw), path)
        self.assertIn(b'You can open the game', self.request('/__exvius/hello', secure=True)[1])
        for path in ('/certs/identity.json', '/%2e%2e/state/campaign.json', '/__exvius/status',
                     '/mst/Ver1_unknown0.dat', '/common_lang/sound/se/ios/Ver1_System.acb'):
            self.assertIn(self.request(path)[0], (400, 404), path)
        sound_path, source = next(iter(self.pack.sounds.files.items()))
        bank = self.pack.sounds.snapshot.directory / self.pack.sounds.snapshot.manifest['banks'][source]['path']
        original = bank.read_bytes()
        try:
            bank.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
            for method in ('GET', 'HEAD'):
                code, body, headers = self.request('/' + sound_path, method, secure=True)
                self.assertEqual((code, body, headers['Content-Length']), (500, b'', '0'))
        finally:
            bank.write_bytes(original)
        self.assertEqual(self.config.state_file.read_bytes(), saved)
        self.assertEqual(shared, {p: p.read_bytes() for p in shared})
        self.stop()

    def test_given_initialized_campaign_when_host_restarts_then_preserve_replay_and_private_save(self):
        self.prepare()
        before = json.loads(self.config.state_file.read_bytes())['ios_revival']
        for _ in range(2):
            self.start(); self.initialize(); self.stop()
            self.assertEqual(json.loads(self.config.state_file.read_bytes())['ios_revival'], before)

    def test_given_managed_layout_when_hosted_then_serve_native_tables_and_sound_through_tls(self):
        self.prepare(managed=True); self.start()
        self.assertEqual(len(self.initialize()['c1qYg84Q']), 366)
        row = next(iter(self.pack.manifest['tables'].values()))
        self.assertEqual(self.request('/' + row['path'], secure=True)[1], self.pack.lookup(row['path']))
        row = next(iter(self.pack.manifest['sounds']['banks'].values()))
        self.assertEqual(self.request('/' + row['path'], secure=True)[1], sound_fixture.sound_bytes(self.pack.sounds, row['path']))
        self.stop()

    def test_given_missing_home_snapshot_when_startup_runs_then_fail_read_only_before_game_import(self):
        self.prepare()
        pointer = self.config.root / home_banners.POINTER
        pointer.unlink()
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        modules = set(sys.modules)
        Gameplay(self.config).preflight()
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertFalse({'capture_server', 'data_paths', 'player_state'} & (set(sys.modules) - modules))
        result = self.child('''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server import vortex_art
vortex_art.HERE = Path(sys.argv[4])
from ios_server.config import Configuration
from ios_server.engine import Engine
config = Configuration(Path(sys.argv[3]), Path(sys.argv[5]))
saved = config.state_file.read_bytes()
engine = Engine(config, prepared=True)
try:
    try:
        engine.initialize()
    except ValueError as exc:
        assert 'prepare-banners and prepare-home-banners' in str(exc), str(exc)
    else:
        raise AssertionError('startup accepted a missing home snapshot')
    assert config.state_file.read_bytes() == saved
    assert 'capture_server' not in sys.modules
finally:
    engine.close()
''', str(self.config.root), str(self.docs), str(self.config.data))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_given_prepared_engine_when_initialized_then_bind_same_home_generation_without_source_pixel_decode(self):
        self.prepare()
        expected_home = home_banners.load(self.config)
        expected_image = expected_home.image(self.area_id)
        before_save = self.config.state_file.read_bytes()
        result = self.child('''
import json, sys
from pathlib import Path
from unittest.mock import patch
sys.path[:0] = sys.argv[1:3]
from ios_server import banner_fit, vortex_art
vortex_art.HERE = Path(sys.argv[4])
from ios_server.config import Configuration
from ios_server.engine import Engine
config = Configuration(Path(sys.argv[3]), Path(sys.argv[5]))
saved = config.state_file.read_bytes()
dim_calls = 0
real_dims = banner_fit.inspect_dimensions
def counted_dims(raw):
    global dim_calls
    dim_calls += 1
    return real_dims(raw)
engine = Engine(config, prepared=True)
try:
    with patch.object(banner_fit, 'inspect', side_effect=AssertionError('decoded unchanged home PNG')), \\
            patch.object(banner_fit, 'inspect_dimensions', side_effect=counted_dims):
        engine.initialize()
    assert dim_calls > 0, dim_calls
    assert engine.banners.home.manifest['generation'] == int(sys.argv[6])
    assert engine.banners.home.manifest['fingerprint'] == sys.argv[7]
    assert engine.banners.home.image(sys.argv[8]) == json.loads(sys.argv[9])
    assert config.state_file.read_bytes() == saved
finally:
    engine.close()
assert engine.banners is None
''', str(self.config.root), str(self.docs), str(self.config.data),
            str(expected_home.manifest['generation']), expected_home.manifest['fingerprint'],
            self.area_id, json.dumps(expected_image))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.config.state_file.read_bytes(), before_save)

        # Mutate the source PNG and confirm stale-source startup fails cleanly before engine import.
        source_path = self.config.data / expected_home.manifest['sources']['images'][expected_image['source']]['path']
        original_png = source_path.read_bytes()
        try:
            source_path.write_bytes(art_fixture.png(2))
            stale = self.child('''
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from ios_server import vortex_art
vortex_art.HERE = Path(sys.argv[4])
from ios_server.config import Configuration
from ios_server.engine import Engine
config = Configuration(Path(sys.argv[3]), Path(sys.argv[5]))
saved = config.state_file.read_bytes()
engine = Engine(config, prepared=True)
try:
    try:
        engine.initialize()
    except ValueError as exc:
        assert 'stale' in str(exc), str(exc)
    else:
        raise AssertionError('startup accepted a stale home source')
    assert engine.banners is None
    assert 'capture_server' not in sys.modules
    assert config.state_file.read_bytes() == saved
finally:
    engine.close()
''', str(self.config.root), str(self.docs), str(self.config.data))
            self.assertEqual(stale.returncode, 0, stale.stdout + stale.stderr)
        finally:
            source_path.write_bytes(original_png)
        self.assertEqual(self.config.state_file.read_bytes(), before_save)

    def test_given_malformed_canonical_metadata_when_preflight_runs_then_fail_read_only_before_game_import(self):
        self.config.state_file.parent.mkdir(parents=True, exist_ok=True)
        for raw in (json.dumps({'version': 2, 'meta': {'overlay': 42}}), 'null'):
            self.config.state_file.write_text(raw, encoding='utf-8')
            before = self.config.state_file.read_bytes()
            before_files = sorted(p.name for p in self.config.state_file.parent.iterdir())
            modules = set(sys.modules)
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    Gameplay(self.config).preflight()
                self.assertEqual(self.config.state_file.read_bytes(), before)
                self.assertEqual(sorted(p.name for p in self.config.state_file.parent.iterdir()), before_files)
                self.assertFalse({'capture_server', 'data_paths', 'player_state'} & (set(sys.modules) - modules))


if __name__ == '__main__': unittest.main()
