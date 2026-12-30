# Design

## Context

See `proposal.md` for motivation and `specs/ios-server/spec.md` for behavioral requirements.

Current execution path on `LoginBonusRequest` (`vw9RP3i4`) in `source/server/ffbe_pipeline.py`:
1. `serve_login_bonus(spec, reply_id)` (`source/server/ffbe_player.py`):
   - On `ios-revival`, resolves local date in the campaign's saved timezone (`America/New_York` fallback), sets `month = f"{local_today.year}-{month_abbr}"` (e.g. `"2026-Dec"`), and loads the 28-day board from `revival_login_rotation.month_days(local_today.month)`.
   - Backfills `issued_rewards = {last_advance[:7]: day}` for pre-receipt saves lacking `issued_rewards`.
   - Calls `State.player.advance_login_bonus(month, today, 28)` (`source/server/player_state.py`), which resets `day` to `0` -> `1` whenever `lb["month"] != month` or `previous_day[:7] != today[:7]`.
   - Builds `spec["f5bA4wFx"]` with `6tSP4s8J = "1"` for `1 <= day <= reached` and `"0"` after.
2. `deliver_login_mail(spec, reply_id)` (`source/server/ffbe_player.py`):
   - Currently picks only the highest reached row `(day, it)`, checks `int(issued.get(today[:7], 0)) >= day`, and delivers with `mail_id = str(900000000000 + int(period.replace('-', '')) * 100 + day)`.
   - When an existing `ios-revival` save upgrades mid-month from `"2019-Jul"` to `"2026-Dec"`, `advance_login_bonus` resets `day` to `1` while `issued_rewards["2026-12"]` still holds `N >= 1`, suppressing mail delivery for Days `1..N`. Even without receipt suppression, `900020261201` collides with an undeleted pre-upgrade December Day 1 mail in `mailbox`, causing `PlayerState.deliver_mail()` to return the old mail untouched.

Existing numeric mail ID bands across `source/server/`:
- `900000000000`: legacy daily login + emblems (`900000100000`)
- `910000000000` / `920000000000` / `930000000000`: catch-up / anniversary / JP campaigns (`932...`)
- `939000000000`–`940000000000`: `revival_mail_rewards` (weekly + replay)
- `950000000000`: annual holiday gifts (`950000YYYY01..06`)
- `960000000000`: Adventurer Story milestones
- `980000000000`: free event units

The `951000000000` band is completely unused.

## Goals / Non-Goals

**Goals:**
- Decouple `ios-revival` monthly rotation daily login receipts and mail IDs from legacy `YYYY-MM` receipts and `900000000000` mail IDs so mid-month upgrades never suppress delivery or collide with undeleted legacy mails.
- Recover already-affected saves (e.g. sitting at `month: "2026-Dec"`, `day: 2`, `issued_rewards: {"2026-12": N}`) automatically on the next `LoginBonusRequest` by delivering all unissued reached rotation days (`prev_issued + 1 .. active_day`).
- Preserve exact `legacy` profile behavior (`issued_rewards[YYYY-MM]`, `900000000000` mail IDs, single active day).

**Non-Goals:**
- Modifying `advance_login_bonus()`'s Day-1 reset semantics on month-label changes.
- Rewriting or deleting existing `issued_rewards["YYYY-MM"]` entries or legacy daily mails in `mailbox`.
- Changing `serve_mail()`, `revival_mail_commands.py`, or `MailListRequest` pagination.

## Decisions

### 1. Dedicated rotation receipt key and mail ID helpers in `revival_login_rotation.py`
- **Decision**: Add `DAILY_MAIL_ID_BASE = 951000000000` plus two small pure helpers in `source/server/revival_login_rotation.py`:
  - `daily_receipt_key(period: str) -> str`: returns `f"rotation:{period}"` (e.g. `"rotation:2026-12"`).
  - `daily_mail_id_for(period: str, day: int) -> str`: returns `str(DAILY_MAIL_ID_BASE + int(period.replace('-', '')) * 100 + day)` (e.g. `"951020261201"`).
- **Rationale**: Keeps rotation mail identity constants and formatting in the pure policy module alongside `MAIL_ID_BASE = 950000000000` and `mail_id_for()`, avoiding magic literals in `ffbe_player.py` and maintaining strict zero-engine-import purity in `revival_login_rotation.py`.
- **Alternative considered**: Preserving the legacy `day` count on `"2019-Jul" -> "2026-Dec"` instead of resetting to Day 1 — rejected because it cannot recover saves that already reset to `"2026-Dec"` Day 1/2 under commit `526f360` and contradicts the documented upgrade reset behavior in `2026-12-30-ios-login-rotation/design.md`.

### 2. Catch-up loop over reached rows in `ffbe_player.py:deliver_login_mail()` for `ios-revival`
- **Decision**: In `deliver_login_mail(spec, reply_id)`:
  - Collect all reached rows (`day > 0` and `state not in (0, 2)`) from `spec["f5bA4wFx"]`, ordered by `day`.
  - When `current_profile().replay is not None`:
    - Use `receipt_key = login_rotation.daily_receipt_key(period)` (`"rotation:YYYY-MM"`).
    - Read `last_issued = int(issued.get(receipt_key, 0))`.
    - For every reached `(day, it)` with `day > last_issued` in ascending `day` order, parse `reward`, compute `mail_id = login_rotation.daily_mail_id_for(period, day)`, call `State.player.deliver_mail("SG_DAILY_LOGIN_TITLE", reward, mail_id=mail_id, message=str(day), daily_login=True)`, and advance `issued[receipt_key] = day` + `State.player.dirty = True` whenever `delivered is not None`.
  - When `current_profile().replay is None` (`legacy`):
    - Keep the existing single active-day delivery with `receipt_key = period` (`"YYYY-MM"`) and `mail_id = str(900000000000 + int(period.replace('-', '')) * 100 + day)`.
- **Rationale**:
  - For normal day-to-day play (`last_issued == day - 1`) and fresh upgrades (`last_issued == 0, day == 1`), the loop delivers exactly one day — identical to single-day delivery.
  - For saves already affected by `526f360` (e.g. `day == 2`, `last_issued == 0`), it automatically delivers Day 1 and Day 2 once on the next `LoginBonusRequest` without requiring manual save editing.
  - Because `issued[receipt_key]` updates sequentially per delivered day, a partial failure stops without marking undelivered days as issued.
- **Alternative considered**: Delivering only the single `active` day (`day`) — rejected because saves that already logged in on Day 1 and Day 2 after `526f360` would permanently lose Day 1's reward.

## Risks / Trade-offs

- **[Risk] A brand-new `ios-revival` save created during the brief window after commit `526f360` and before this fix already received Day 1 under `900020261201` with `issued_rewards["2026-12"] = 1` and has no `rotation:2026-12` key yet** -> **Mitigation**: Accepted minimal one-time trade-off (at most one extra Day 1 mail for accounts created within that ~4-hour window) because attempting to infer whether `issued_rewards["2026-12"] == day` came from a fresh post-`526f360` save versus a pre-`526f360` save that happened to be at the same day count is ambiguous and could fail to deliver a genuinely missed reward.
- **[Risk] Existing test `test_serve_login_bonus_uses_rotation_on_ios_and_months_on_legacy` asserts `mail_id == 900020261201`** -> **Mitigation**: Update that assertion to `951020261201` and expand the suite with regression cases for mid-month upgrade, undeleted legacy mail collision, already-affected Day 2 catch-up recovery, post-delete idempotency, and legacy profile isolation.
