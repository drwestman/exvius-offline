"""iOS WebView transport for Clash pages: read-only projections and atomic POST claims."""
import copy
from html import escape
import secrets
from urllib.parse import parse_qs, urlsplit

REWARDS_PATH = '/exvius/clash-rewards.html'
RANKING_PATH = '/exvius/clash-ranking.html'
MAX_FORM = 64 * 1024


def owns(path):
    return urlsplit(path).path in (REWARDS_PATH, RANKING_PATH)


def render_claim_form(token):
    escaped = escape(str(token), quote=True)
    return (
        '<form method="post" action="' + REWARDS_PATH + '">'
        '<input type="hidden" name="claim" value="' + escaped + '">'
        '<button type="submit" class="claim">Collect selected Fortuna rewards</button>'
        '</form>'
    )


def read_claim_token(handler):
    """Read and validate the claim token strictly from the bounded POST body."""
    sizes = handler.headers.get_all('Content-Length', [])
    if (len(sizes) != 1 or not sizes[0].isascii() or not sizes[0].isdigit()
            or handler.headers.get('Transfer-Encoding') is not None):
        raise ValueError('Invalid Clash claim body length')
    length = int(sizes[0])
    if length > MAX_FORM:
        raise OverflowError('Clash claim form too large')
    raw = handler.rfile.read(length)
    if len(raw) != length:
        raise ValueError('Truncated Clash claim form')
    try:
        decoded = raw.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise ValueError('Invalid Clash claim encoding') from exc
    fields = parse_qs(decoded, keep_blank_values=True, max_num_fields=128)
    values = [value for value in fields.get('claim', []) if value]
    if not values:
        return ''
    if len(set(values)) != 1:
        raise ValueError('Conflicting Clash claim tokens')
    return values[0]


def apply_claim(token):
    """Stage and atomically persist a matching claim before publishing State.player."""
    from exvius_fortuna import claim_selected, claim_token
    from ffbe_state import State, STATE_FILE, STATE_PERSIST

    player = State.player
    if player is None or player.mode != 'live' or not token:
        return False
    expected = claim_token(player)
    if not expected or not secrets.compare_digest(expected, str(token)):
        return False
    if not STATE_PERSIST:
        raise OSError('iOS Clash reward claims require state persistence.')
    candidate = copy.deepcopy(player)
    State.player = candidate
    try:
        claimed = claim_selected(candidate, token)
    finally:
        State.player = player
    if not claimed:
        return False
    if not candidate.save(STATE_FILE):
        raise OSError('The iOS Clash reward claim could not be saved; the previous state is preserved.')
    player.data, player.dirty = candidate.data, candidate.dirty
    return True


def _write_html(handler, code, html):
    data = html.encode('utf-8')
    handler.send_response(code)
    handler.send_header('Content-Type', 'text/html; charset=utf-8')
    handler.send_header('Cache-Control', 'no-store')
    handler.send_header('Content-Length', str(len(data)))
    handler.end_headers()
    if handler.command != 'HEAD':
        handler.wfile.write(data)


def serve(handler):
    """Serve Clash reward/ranking pages under the canonical STATE_LOCK."""
    from exvius_fortuna import rewards_page
    from ffbe_state import State

    path = urlsplit(handler.path).path
    ranking = path == RANKING_PATH
    if not ranking and handler.command == 'POST':
        try:
            token = read_claim_token(handler)
        except (ValueError, OverflowError) as exc:
            code = 413 if isinstance(exc, OverflowError) else 400
            return _write_html(
                handler, code,
                '<!doctype html><html><body><p>Clash reward request could not be processed.</p></body></html>')
        if token:
            try:
                apply_claim(token)
            except (OSError, ValueError):
                return _write_html(
                    handler, 500,
                    '<!doctype html><html><body><p>Clash reward claim could not be saved.</p></body></html>')
    html = rewards_page(State.player, ranking=ranking, render_claim=render_claim_form)
    if html is None:
        return _write_html(
            handler, 404,
            '<!doctype html><html><body><p>Local content unavailable.</p></body></html>')
    return _write_html(handler, 200, html)
