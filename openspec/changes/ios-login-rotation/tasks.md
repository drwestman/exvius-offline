# Tasks

## 1. Pure Login Rotation & Holiday Policy (`source/server/`)

- [ ] 1.1 Create `source/server/revival_login_rotation.py` (pure stdlib-only, no `player_state`/`capture_server` imports) implementing `RotationCalendar`, `HolidayEntry`, `HolidayGrant`, `load_rotation(*, path=None)`, `month_days(month_num)`, `holiday_date(key, year)` (fixed dates + Gregorian Easter Sunday + US Thanksgiving 4th Thursday of November), `read_receipts(data)`, `is_enabled(data)`, and `plan(data, now)` using `RECEIPTS_KEY = 'exvius_holiday_gifts'` and `MAIL_ID_BASE = 950000000000`; add unit tests in `source/exvius/test_ios_login_rotation.py` verifying all 12 months (`shared_days` + `monthly_days` partition days `1..28`), all 6 holidays across multiple years (including Easter/Thanksgiving), malformed schema/receipt rejection, and timezone boundary behavior
- [ ] 1.2 Add `'holiday_gifts'` to `OPTIONAL_SETTINGS` in `source/server/revival_mail_rewards.py` (initialized from `EXVIUS_HOLIDAY_GIFTS`, defaulting to `True`, treating omitted key on existing v1 saves as enabled without backfill writes), and verify v1 backwards compatibility and opt-out behavior in `source/exvius/test_ios_login_rotation.py` and `source/exvius/test_ios_mail_rewards.py`

## 2. Monthly 28-Day Board & Explicit Holiday Mail Channel (`source/server/`, `source/ios_server/`)

- [ ] 2.1 Update `source/server/ffbe_player.py` (`serve_login_bonus()`) so `ios-revival` (`current_profile().replay is not None`) builds the 28-day board from `revival_login_rotation.month_days()` for the current calendar month in the campaign's saved timezone while keeping `deliver_login_mail()` idempotent and leaving `legacy` profile `months` lookup untouched; add synthetic tests in `source/exvius/test_ios_login_rotation.py` and verify `source/exvius/test_ios_daily_economy.py` passes
- [ ] 2.2 Add `HolidayMailChannel` to `DEFAULT_CHANNELS` in `source/server/revival_mail_commands.py` (validating attachments via `_can_credit()` / `_mail_item_string()`, checking `mail_id not in occupied`, recording `exvius_holiday_gifts["<year>:<holiday>"] = True` inside the single atomic transaction, and validating receipts in `receipt()`), and wire `read_receipts()` into `source/ios_server/queries.py:_saved()` and `load_rotation()` into `doctor()`; add synthetic integration tests in `source/exvius/test_ios_login_rotation.py` covering atomic delivery, claim/delete/reload idempotency, next-year re-delivery with a distinct ID, rollback on failure/collision, disabled/frozen/ephemeral refusal, and read-only `MailListRequest`/`status`/`doctor`/`rotation`

## 3. Cross-Suite Integration Verification

- [ ] 3.1 Run the synthetic iOS mail, daily-economy, login-rotation, and query test suites (`test_ios_login_rotation.py`, `test_ios_mail_rewards.py`, `test_ios_daily_economy.py`, `test_ios_server.py`, `test_ios_hosting.py`) and confirm zero regressions and zero edits to `source/server/login_calendar.json`
- [ ] 3.2 Run `openspec validate ios-login-rotation` and verify all planning and spec checks pass
