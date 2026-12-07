# Tasks

## 1. Multi-Item Login Campaign Mail Delivery

- [x] 1.1 Update `deliver_jp_campaign_login_mail` in `source/server/ffbe_player.py` to normalize both single-item (`kind`, `id`, `count`) and multi-item (`items`) entries from `source/server/raid_archive.json`, validate every item with `player._can_credit`, and deliver one inbox mail carrying all attachments; verify with unit tests covering single-item, multi-item (`thanksgiving_rains_turkey_2026`), idempotent repeat calls, and uncreditable-item rejection.

## 2. iOS Server Handler Error Logging

- [x] 2.1 Update `Server.handle_error` in `source/ios_server/http.py` to inspect `sys.exc_info()`, keeping the existing TLS/connection failure message for `ssl.SSLError`/`OSError` while logging the exception type, truncated message, and failing frame location (without request bodies or headers) for uncaught application exceptions; verify with unit tests covering both TLS/socket errors and non-transport Python exceptions.

## 3. Verification

- [x] 3.1 Run the server and iOS connectivity test suites (`.venv-ios/bin/python -m unittest` on the affected test modules) and verify all tests pass with no regressions.
