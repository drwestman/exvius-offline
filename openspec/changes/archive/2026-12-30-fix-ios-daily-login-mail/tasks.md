# Tasks

## 1. Rotation Daily Mail Identity Helpers

- [x] 1.1 Add `DAILY_MAIL_ID_BASE = 951000000000`, `daily_receipt_key(period: str) -> str` (`"rotation:YYYY-MM"`), and `daily_mail_id_for(period: str, day: int) -> str` (`str(DAILY_MAIL_ID_BASE + int(period.replace('-', '')) * 100 + day)`) to `source/server/revival_login_rotation.py`, keeping the module free of engine imports; verify with unit tests in `source/exvius/test_ios_login_rotation.py` covering helper outputs, input validation, and no `player_state`/`capture_server` import (`python3 -m unittest source/exvius/test_ios_login_rotation.py`).

## 2. iOS Daily Login Mail Delivery & Recovery

- [x] 2.1 Update `deliver_login_mail()` in `source/server/ffbe_player.py` so that when `current_profile().replay is not None`, it tracks receipts under `login_rotation.daily_receipt_key(period)`, allocates mail IDs via `login_rotation.daily_mail_id_for(period, day)`, and iterates ascending over all reached `f5bA4wFx` rows (`day > last_issued`), delivering each unissued day once and advancing `issued[receipt_key]` sequentially while leaving `legacy` profile behavior (`YYYY-MM` receipts, `900000000000` band, single active day) unchanged; verify by updating `test_serve_login_bonus_uses_rotation_on_ios_and_months_on_legacy` and adding synthetic tests in `source/exvius/test_ios_login_rotation.py` covering mid-month `2019-Jul -> 2026-Dec` migration, undeleted `900020261201` non-collision, catch-up delivery for saves already at `day: 2` with `issued_rewards: {"2026-12": 5}`, post-delete idempotency, and synthetic `legacy` profile regression checks (`python3 -m unittest source/exvius/test_ios_login_rotation.py source/exvius/test_login_campaign_mail.py`).

## 3. End-to-End Verification

- [x] 3.1 Run the relevant synthetic iOS mail and login test suites (`python3 -m unittest source/exvius/test_ios_login_rotation.py source/exvius/test_login_campaign_mail.py source/exvius/test_ios_mail_rewards.py source/exvius/test_ios_server.py`) and confirm `openspec validate fix-ios-daily-login-mail --strict` passes with zero errors or warnings.
