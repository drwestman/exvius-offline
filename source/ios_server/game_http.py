"""Compose public setup routes with the canonical encrypted game handler."""
from urllib.parse import unquote, urlsplit

from ios_server.http import PublicHandler

PUBLIC = frozenset(('/', '/__exvius/hello', '/ca.mobileconfig', '/__exvius/ca.mobileconfig',
                    '/ca.crt', '/__exvius/ca.crt'))
MAX_BODY = 4 * 1024 * 1024


def parse_content_length(headers, max_bytes):
    """Parse one nonnegative ASCII decimal Content-Length within max_bytes."""
    if type(max_bytes) is not int or max_bytes < 0:
        raise ValueError('Body limit must be a nonnegative integer.')
    values = headers.get_all('Content-Length', [])
    if len(values) != 1 or headers.get('Transfer-Encoding') is not None:
        raise ValueError('Expected one Content-Length.')
    raw = values[0]
    if not raw or not raw.isascii() or not raw.isdigit():
        raise ValueError('Expected one Content-Length.')
    canonical = raw.lstrip('0') or '0'
    limit_text = str(max_bytes)
    if len(canonical) > len(limit_text) or (len(canonical) == len(limit_text) and canonical > limit_text):
        raise OverflowError('Request body too large.')
    return int(canonical)


def handler(base, *, reports=None):
    class GameHandler(base, PublicHandler):
        def end_headers(self):
            self.send_header('Connection', 'close')
            self.close_connection = True
            super().end_headers()

        def route(self):
            try:
                return unquote(urlsplit(self.path).path)
            except ValueError:
                return ''

        def do_GET(self):
            route = self.route()
            if route in PUBLIC:
                return PublicHandler.do_GET(self)
            if not route.startswith('/') or route.startswith('/__exvius/'):
                return self.send_body(404, b'Not found.', 'text/plain')
            return base.do_HEAD(self) if self.command == 'HEAD' else base.do_GET(self)

        do_HEAD = do_GET

        def body_length(self):
            limit = reports.max_body if reports is not None and reports.owns(self.route()) else MAX_BODY
            try:
                length = parse_content_length(self.headers, limit)
            except OverflowError:
                self.send_body(413, b'Request body too large.', 'text/plain')
                return False
            except ValueError:
                self.send_body(400, b'Expected one Content-Length.', 'text/plain')
                return False
            canonical = str(length)
            if self.headers.get('Content-Length') != canonical:
                self.headers.replace_header('Content-Length', canonical)
            return True

        def handle_expect_100(self):
            return super().handle_expect_100() if self.body_length() else False

        def do_POST(self):
            route = self.route()
            if route in PUBLIC or not route.startswith('/') or route.startswith('/__exvius/'):
                return self.send_body(404, b'Not found.', 'text/plain')
            if not self.body_length():
                return
            return base.do_POST(self)

    return GameHandler
