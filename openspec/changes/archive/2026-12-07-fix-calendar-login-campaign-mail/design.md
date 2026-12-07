# Design

## Context

See `proposal.md` for motivation. This change spans two modules:
- `source/server/ffbe_player.py` (`deliver_jp_campaign_login_mail`), called from `deliver_login_mail` on `LoginBonusRequest` (`vw9RP3i4`).
- `source/ios_server/http.py` (`Server.handle_error`), used by both the HTTP and HTTPS listeners in `source/ios_server/service.py`.

## Goals / Non-Goals

**Goals:**
- Support both single-item and multi-item entries in `raid_archive.json["jp_login_campaign_rewards"]` atomically (validate all items before delivering mail).
- Surface uncaught Python handler exceptions clearly in `connectivity.log` while preserving the existing privacy constraint (no request bodies, host headers, or browsing history in logs).

**Non-Goals:**
- Changing the schema of `raid_archive.json` or gating `jp_login_campaign_rewards` by engine profile.
- Catching and suppressing exceptions in `capture_server.Handler._handle` to return synthetic 200 replies on failure.

## Decisions

### 1. Normalize campaign reward rows to a list of `{kind, id, count}` items
In `deliver_jp_campaign_login_mail(player)`:
- If `"items"` is present in `row`, extract `[{k: item[k] for k in ('kind', 'id', 'count')} for item in row['items']]` (requiring a non-empty list).
- Otherwise fall back to `[{k: row[k] for k in ('kind', 'id', 'count')}]`.
- Validate every item with `player._can_credit(reward)` before calling `player.deliver_mail(...)`.
- Pass `[(r['kind'], r['id'], r['count']) for r in rewards]` to `player.deliver_mail(...)`, which already accepts multi-item attachment lists.

*Alternative considered*: Silently skipping malformed entries. Rejected because `deliver_jp_campaign_login_mail` intentionally fails loudly on uncreditable masters; supporting the valid `"items"` schema fixes the root cause without hiding broken data.

### 2. Inspect `sys.exc_info()` in `ios_server.http.Server.handle_error`
- When the active exception is `ssl.SSLError` or `OSError` (including `TimeoutError` / `ConnectionResetError` / `BrokenPipeError`), keep the existing `'HTTP/TLS client connection failed; check certificate trust and the requested hostname.'` log message.
- For any other exception (e.g., `KeyError`, `ValueError`, `RuntimeError`), extract the exception type, message, and deepest traceback frame (`filename:lineno` + function name via `traceback.extract_tb`) and log a concise single-line message via `self.log(...)`, e.g.:
  `Request handler failed (KeyError: 'kind' at ffbe_player.py:1130 in deliver_jp_campaign_login_mail).`
- Keep `PublicHandler.log_message` silenced and never log request headers, paths, or bodies.

*Alternative considered*: Logging full multi-line tracebacks or stderr output. A compact single-line entry with exception type, message, and innermost frame keeps `connectivity.log` readable under `RotatingFileHandler` while immediately pinpointing the bug.

## Risks / Trade-offs

- [Exception message contains unexpected user data] -> Keep logging limited to `type(exc).__name__`, truncated `str(exc)`, and `os.path.basename(frame.filename):frame.lineno` in `connectivity.log` (which is already stored with `0o700` directory permissions under the private runtime root).
- [Existing tests assert the exact `Server.handle_error` message] -> Preserving the exact existing message for `ssl.SSLError` / `OSError` keeps existing TLS/connection error tests passing while adding new tests for application exceptions.
