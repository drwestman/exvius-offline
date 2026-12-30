# Design

## Context

See `proposal.md` for motivation and `specs/ios-server/spec.md` for behavioral requirements. Key verified constraints:
- `source/server/login_calendar.json` now contains a `rotation` object with:
  - `shared_days`: 22 day keys (`1, 2, 3, 5..10, 12, 13, 15..17, 19..24, 26, 27`) mapped to `[kind, id, count]` triples.
  - `monthly_days`: 12 month keys (`"01"`–`"12"`), each mapping the remaining 6 days (`4, 11, 14, 18, 25, 28`) to `[kind, id, count]` triples.
  - `holidays`: 6 annual entries (`new_year` `01-01`, `valentine` `02-14`, `easter` `null`, `halloween` `10-31`, `thanksgiving` `null`, `christmas` `12-25`), each carrying `title`, `message`, `gifts` (list of `[kind, id, count]` triples), and optional `summon`.
- On `ios-revival`, `ffbe_player.py:serve_login_bonus()` currently reads only `login_calendar.json['months']` (`2017-Jan`..`2022-Jan`, falling back to a single `LOGIN_MONTH`), and `deliver_login_mail()` reads the marked row straight out of `spec['f5bA4wFx']` and delivers it with `mail_id = 900000000000 + YYYYMM * 100 + day`.
- `revival_mail_commands.py` already defines an Open/Closed `MailChannel` protocol (`DEFAULT_CHANNELS = (RewardMailChannel(), FreeEventUnitChannel())`) executed atomically inside a single `copy.deepcopy(player)` transaction on `InitializeRequest` (`75fYdNxq`) and `RoutineHomeUpdateRequest` (`Daud71Hn`).
- Existing numeric mail ID bands: `900...` (daily login/emblems), `910...`/`920...`/`930...` (catch-up), `939...`–`940...` (`revival_mail_rewards`), `9800...` (`free_event_units`). The `950000000000` band is unused.

## Goals / Non-Goals

**Goals:**
- Serve the 28-day monthly login rotation from `login_calendar.json['rotation']` on `ios-revival` (`serve_login_bonus` + existing `deliver_login_mail`) without changing `legacy` profile behavior.
- Deliver the 6 annual holiday gifts atomically via a new `HolidayMailChannel` in `revival_mail_commands.py`, supporting both fixed dates and movable holidays (Easter Sunday, US Thanksgiving) in the campaign's saved timezone.
- Preserve full v1 backwards compatibility (existing saves lacking `holiday_gifts` in `ios_mail_rewards.settings` default to enabled without migration writes) and strict CQRS/SOLID separation (pure stdlib policy module, read-only diagnostics).

**Non-Goals:**
- Modifying `legacy` profile `serve_login_bonus()` or mutating `source/server/login_calendar.json`.
- Auto-opening or force-enabling referenced holiday raid summons (`800320`, `9609920`) beyond existing event/summon schedules; holiday gifts deliver their `gifts` items into the Mailbox.
- Delivering missed holidays retroactively for days the player did not log in (a holiday gift fires when synchronizing on that holiday's local calendar date in the campaign's saved timezone).

## Decisions

### 1. Dedicated pure policy module `source/server/revival_login_rotation.py`
- **Decision**:
  - Create a pure stdlib-only module `source/server/revival_login_rotation.py` (no `player_state` or `capture_server` imports) owning:
    - Immutable value objects: `HolidayEntry(key, index, fixed_date, title, message, gifts)` and `RotationCalendar(shared_days, monthly_days, holidays)`.
    - `HOLIDAY_ORDER = ('new_year', 'valentine', 'easter', 'halloween', 'thanksgiving', 'christmas')` (1-based `index` `1..6` for deterministic mail IDs).
    - `RECEIPTS_KEY = 'exvius_holiday_gifts'` and `MAIL_ID_BASE = 950000000000`, computing `mail_id = str(MAIL_ID_BASE + year * 100 + entry.index)` (e.g. `950000202606` for 2026 Christmas — strictly disjoint from `900..940`, `960`, and `9800...`).
    - `load_rotation(*, path: Path | None = None) -> RotationCalendar`: validates that `shared_days` + each `monthly_days['01'..'12']` form exact disjoint partitions of days `1..28`, every reward is a valid `[kind, id, count]` triple with positive `count`, and every holiday in `HOLIDAY_ORDER` has non-empty `title`, string `message`, valid `gifts`, and either `MM-DD` `date` or `None` (for `easter` / `thanksgiving`).
    - `month_days(month_num: int, *, rotation=None) -> dict[str, dict]`: merges `shared_days` + `monthly_days[f'{month_num:02d}']` into the `{'type': kind, 'id': item_id, 'count': count}` shape expected by `serve_login_bonus()`.
    - `holiday_date(key: str, year: int) -> date`: resolves fixed `MM-DD` dates, Gregorian Easter Sunday (anonymous Meeus/Jones/Butcher algorithm, shared or matching `revival_summons._easter`), and US Thanksgiving (4th Thursday of November: `date(year, 11, 1) + timedelta(days=(3 - date(year, 11, 1).weekday()) % 7 + 21)`).
    - `read_receipts(data) -> dict[str, bool]`: validates `data.get('exvius_holiday_gifts')` independently of `ios_mail_rewards`; keys must match `r'^\d{4}:(new_year|valentine|easter|halloween|thanksgiving|christmas)$'` and values must be strict `bool` (`type(v) is bool`).
    - `is_enabled(data) -> bool`: reads `revival_mail_rewards.read_state(data)`; returns `False` when uninitialized, else `state['settings'].get('holiday_gifts', True)`.
    - `plan(data, now, *, rotation=None) -> tuple[HolidayGrant, ...]`: validates `read_receipts(data)` first, checks `read_anchor(data)` and `is_enabled(data)`, converts `now` into `ZoneInfo(saved_settings.timezone)` to get the local `today: date`, and returns any holiday whose `holiday_date(entry.key, today.year) == today` and whose receipt `f'{today.year}:{entry.key}'` is not yet truthy.
- **Rationale**: Mirrors `revival_free_event_units.py` (SRP, ISP, DIP, immutable CQRS read models), keeps `revival_mail_rewards.read_state()` focused on `ios_mail_rewards`, and lets unit tests inject custom paths/calendars without monkeypatching globals.
- **Alternative considered**: Storing holiday receipts inside `ios_mail_rewards['issued']` — rejected because `revival_mail_rewards.read_state()` strictly constrains `issued` keys to `weekly:`/`replay:` and separating `exvius_holiday_gifts` preserves zero-migration v1 save compatibility.

### 2. Persist optional `holiday_gifts` setting in `ios_mail_rewards.settings`
- **Decision**: Add `'holiday_gifts'` to `OPTIONAL_SETTINGS` in `source/server/revival_mail_rewards.py`, record `'holiday_gifts': env.get('EXVIUS_HOLIDAY_GIFTS', '1') == '1'` during `initialize()`, and validate `type(settings['holiday_gifts']) is bool` whenever present. Do not backfill existing v1 saves; treat an omitted key as enabled (`True`).
- **Rationale**: Exact parity with `free_event_units`, keeps campaign policy immutable once initialized, and lets synthetic test suites opt out cleanly via `EXVIUS_HOLIDAY_GIFTS=0` when needed.

### 3. Monthly 28-day board integration in `ffbe_player.py:serve_login_bonus()`
- **Decision**: When `current_profile().replay is not None`, resolve the current local date in the campaign's saved timezone (via `read_anchor(State.player.data)` defaulting to `IOS_REVIVAL.replay.timezone` `'America/New_York'`), format the month key as `f'{local_today.year}-{MONTH_ABBR[local_today.month]}'` (e.g. `'2026-Dec'`), and populate the 28 rows from `revival_login_rotation.month_days(local_today.month)`. Keep `advance_login_bonus(month_key, local_today.isoformat(), 28)` and `deliver_login_mail()` unchanged so month rollovers reset to day 1 naturally and daily login mails remain idempotent per `YYYY-MM` + day.
- **Rationale**: Reuses the battle-tested `f5bA4wFx` / `DM63p52N` wire builder and `deliver_login_mail()` receipt tracking with minimal branching, while keeping `legacy` profile untouched.

### 4. `HolidayMailChannel` in `revival_mail_commands.py` and diagnostics in `ios_server/queries.py`
- **Decision**:
  - Add `HolidayMailChannel` to `DEFAULT_CHANNELS` in `source/server/revival_mail_commands.py`, validating every attachment via `candidate._can_credit()` and `_mail_item_string()`, checking `grant.mail_id not in occupied`, delivering via `candidate.deliver_mail(..., icon_type=2, attach_type=1, send_date=...)`, and recording `candidate.data.setdefault('exvius_holiday_gifts', {})[grant.receipt_key] = True`.
  - Also validate `revival_login_rotation.read_receipts(player.data)` in `revival_mail_commands.receipt()` and `ios_server/queries.py:_saved()`, and validate `revival_login_rotation.load_rotation()` in `ios_server/queries.py:doctor()`.
- **Rationale**: Plugs directly into the existing single-transaction atomic rollback pipeline without altering `synchronize()` orchestration (OCP).

## Risks / Trade-offs

- **[Risk] Existing synthetic iOS tests that run on a fixed wall-clock date matching one of the 6 holidays (e.g. Dec 25, Jan 1) could unexpectedly receive a holiday mail** -> **Mitigation**: Audit tests in `test_ios_mail_rewards.py` and `test_ios_daily_economy.py` for hardcoded holiday timestamps; allow `EXVIUS_HOLIDAY_GIFTS=0` in tests asserting exact weekly/replay-only mail counts, and add dedicated tests covering all 6 holidays (including Easter and Thanksgiving across multiple years).
- **[Risk] Switching `serve_login_bonus()` month key from `LOGIN_MONTH` (`2019-Jul`) to live calendar month (`2026-Dec`) on an existing iOS save resets `login_bonus.day` to `1` once on the first login after upgrading** -> **Mitigation**: This is the expected month-change transition `advance_login_bonus()` already performs whenever the active month changes, and `issued_rewards` is keyed by `YYYY-MM` so no prior month's rewards are re-issued or corrupted.
