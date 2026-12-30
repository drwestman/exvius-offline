# Proposal

## Why

After switching `ios-revival` from the legacy `LOGIN_MONTH` (`2019-Jul`) calendar to the live monthly rotation (`YYYY-Mon`) in commit `526f360`, existing saves that had already logged in during the current calendar month silently fail to receive daily login reward mails when claiming the daily calendar (`LoginBonusRequest` / `vw9RP3i4`). `advance_login_bonus()` resets `login_bonus.day` back to `1` when `login_bonus.month` changes, but `deliver_login_mail()` still checks `issued_rewards[YYYY-MM] >= day` (which holds the higher pre-upgrade day count) and generates `mail_id` values in the same `900000000000` band as pre-upgrade December mails.

## What Changes

- Scope `ios-revival` daily login mail receipts in `login_bonus.issued_rewards` under a dedicated rotation key (`rotation:YYYY-MM`) while leaving existing legacy `YYYY-MM` receipts untouched.
- Allocate `ios-revival` daily login rotation mail IDs in a disjoint numeric band (`951000000000 + YYYYMM * 100 + day`) so migrated saves never collide with undeleted legacy daily login mails in `mailbox`.
- On `ios-revival`, deliver every unissued reached day (`prev_issued + 1 .. active_day`) from the served `f5bA4wFx` calendar rows so saves that already transitioned and missed earlier days (e.g. sitting at day `2/28` with zero rotation mails delivered) automatically recover those missing daily mails once and remain idempotent thereafter.
- Keep `legacy` profile receipt keys (`YYYY-MM`), mail IDs (`900000000000 + YYYYMM * 100 + day`), and single-day delivery behavior unchanged.
- Add synthetic unit and integration regression tests covering mid-month pre-rotation save upgrades, undeleted legacy mail ID non-collision, recovery of saves already past day 1 with missing rotation mails, repeat/delete idempotency, and legacy profile isolation.

## Capabilities

### New Capabilities

### Modified Capabilities
- `ios-server`: Refine `ServeIosMonthlyLoginRotation` so `ios-revival` monthly rotation daily login mail delivery uses rotation-scoped receipts (`rotation:YYYY-MM`), a disjoint `951000000000` numeric mail ID band, and catch-up delivery of unissued reached rotation days (`prev_issued + 1 .. active_day`) without breaking legacy daily login behavior.

## Impact

- `source/server/revival_login_rotation.py`: Define the rotation daily login mail ID base constant (`DAILY_MAIL_ID_BASE = 951000000000`) and receipt/mail-id helpers for the rotation schedule.
- `source/server/ffbe_player.py`: Update `deliver_login_mail()` to branch cleanly on `current_profile().replay is not None` for rotation receipt scoping, disjoint mail IDs, and unissued reached-day delivery.
- `source/exvius/test_ios_login_rotation.py`: Update expected `ios-revival` daily login `mail_id` assertions and add synthetic regression tests for upgrade migration, collision avoidance, catch-up recovery, and idempotency.
