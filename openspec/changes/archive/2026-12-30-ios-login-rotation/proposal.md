# Proposal

## Why

Upstream `Elvlin/exvius-offline` added a `rotation` schedule to `source/server/login_calendar.json` containing 22 shared daily login rewards, 12 month-specific 6-day overrides (`01`–`12`), and 6 annual holiday gift drops (`new_year`, `valentine`, `easter`, `halloween`, `thanksgiving`, `christmas`). On `ios-revival`, `serve_login_bonus()` still reads only the historical `months` table (`2017-Jan`–`2022-Jan`, falling back to a single static `LOGIN_MONTH`), and none of the 6 annual holiday gifts are delivered to stock iOS players.

## What Changes

- **Serve the 28-day monthly login rotation on `ios-revival` (`source/server/revival_login_rotation.py`, `source/server/ffbe_player.py`)**:
  - Add a pure stdlib-only policy module `source/server/revival_login_rotation.py` that loads and validates `login_calendar.json['rotation']` (`shared_days`, `monthly_days` for months `01`–`12`, and the 6 `holidays` entries).
  - On `ios-revival` (`current_profile().replay is not None`), have `serve_login_bonus()` (`vw9RP3i4`) build the 28-day daily login calendar for the current calendar month (`MM`) in the campaign's saved timezone (default `America/New_York`) by merging `shared_days` (22 days) with `monthly_days[MM]` (days `4`, `11`, `14`, `18`, `25`, `28`), letting `deliver_login_mail()` continue issuing the daily login mail idempotently.
  - Keep `legacy` profile `serve_login_bonus()` behavior (`months` + `LOGIN_MONTH` fallback) unchanged.
- **Deliver the 6 annual holiday gifts via explicit iOS mail synchronization (`source/server/revival_mail_commands.py`, `source/server/revival_login_rotation.py`)**:
  - Resolve fixed holiday dates (`01-01` New Year, `02-14` Valentine's Day, `10-31` Halloween, `12-25` Christmas) and movable holiday dates (Gregorian Easter Sunday, US Thanksgiving — 4th Thursday of November) in the campaign's saved timezone.
  - Add a `HolidayMailChannel` implementing `MailChannel` in `revival_mail_commands.py` that delivers due holiday gift mails atomically on `InitializeRequest` (`75fYdNxq`) and `RoutineHomeUpdateRequest` (`Daud71Hn`) using deterministic non-colliding numeric `mail_id`s in the `950000000000` band (`950000000000 + year * 100 + holiday_index`) and durable per-year receipts (`exvius_holiday_gifts`), keeping `MailListRequest` (`KQHpi0D7`), `status`, `doctor`, and `rotation` strictly read-only.
  - Support explicit opt-out via saved campaign policy (`EXVIUS_HOLIDAY_GIFTS=0` at campaign initialization, defaulting to enabled and treating omitted key on existing v1 saves as enabled without mutating `ios_mail_rewards`).
  - Wire read-only receipt and catalogue validation into `source/ios_server/queries.py` (`_saved()` and `doctor()`).

## Capabilities

### New Capabilities

<!-- None: extends existing `ios-server` daily login and explicit mail synchronization capabilities. -->

### Modified Capabilities

- `ios-server`: Add `ServeIosMonthlyLoginRotation` for the 28-day monthly `login_calendar.json['rotation']` board on `ios-revival`, and update `DeliverIosRewardMailExplicitly` and `PreserveRewardMailIdentity` to cover the 6 annual holiday gift deliveries, durable per-year receipts, atomic rollback, and read-only diagnostics.

## Impact

- **`main`-owned server modules**: `source/server/revival_login_rotation.py` (new), `source/server/revival_mail_rewards.py`, `source/server/revival_mail_commands.py`, `source/server/ffbe_player.py`.
- **`main`-owned iOS diagnostics**: `source/ios_server/queries.py`.
- **Upstream files untouched**: `source/server/login_calendar.json`.
- **Verification surface**: Synthetic unit and integration tests in `source/exvius/test_ios_daily_economy.py`, `source/exvius/test_ios_mail_rewards.py`, and new `source/exvius/test_ios_login_rotation.py`.
