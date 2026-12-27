# Proposal

## Why

On the `legacy` profile, `source/server/ffbe_player.py` delivers one claimable copy of each verified free event unit from `source/server/content/free_event_units.json` (88 units) during `MailListRequest` (`KQHpi0D7`). On the `ios-revival` profile, `DeliverIosRewardMailExplicitly` requires `MailListRequest` to remain strictly read-only, so `fix-ios-test-failures` excludes `deliver_free_event_units()` from `KQHpi0D7` under `ios-revival` — leaving iOS campaigns without an explicit, atomic way to receive those verified free event units.

## What Changes

- **Deliver verified free event units during explicit iOS login/home synchronization**:
  - Introduce a dedicated pure free-event-unit policy module (`source/server/revival_free_event_units.py`) and channel-based staging inside `revival_mail_commands.synchronize()` (triggered only by `InitializeRequest` `75fYdNxq` and `RoutineHomeUpdateRequest` `Daud71Hn`) to stage and atomically persist undelivered free event units from `source/server/content/free_event_units.json` alongside weekly and replay reward mails.
  - Keep `MailListRequest` (`KQHpi0D7`), diagnostics (`status`, `doctor`), and previews (`rotation`) strictly read-only.
- **Persist campaign setting and validate receipt state without breaking existing saves**:
  - Record an explicit `free_event_units` boolean setting in `ios_mail_rewards.settings` (configured at campaign initialization via `EXVIUS_FREE_EVENT_UNITS`, defaulting to enabled, while treating existing v1 saves that omit the key as immutably enabled without backfilling, resetting, or reissuing prior mail).
  - Preserve durable per-root issuance receipts in `exvius_free_event_units` validated via a segregated `read_receipts()` check (including on uninitialized saves and read-only diagnostics), so claiming, deleting, reloading, or repeated synchronization never reissues a delivered unit, and refuse delivery on `frozen` or `ephemeral` campaigns.
- **Keep fail-closed validation and atomic rollback**:
  - Validate `free_event_units.json` schema (canonical positive numeric string `unit`/`root`/`mail_id`, unique roots/IDs, non-empty names) purely and read-only (including in `doctor`), and validate against `F_UNIT_MST.ndjson`, attachment creditability, wire serializability, and undelivered inbox ID distinctness whenever undelivered free event units are staged; if validation, delivery, or save persistence fails, preserve the previous inbox, receipt ledgers, and save bytes unchanged.
- **Keep legacy mail behavior unchanged**:
  - Do not alter `legacy` profile `_serve_mail()` or `player_state.deliver_free_event_units()` semantics.

## Capabilities

### New Capabilities

<!-- None: extends the existing `ios-server` reward-mail capability rather than introducing a separate capability. -->

### Modified Capabilities

- `ios-server`: Extend `DeliverIosRewardMailExplicitly` and `PreserveRewardMailIdentity` to cover explicit atomic delivery, durable per-root receipts, fail-closed catalogue validation, and read-only diagnostics for verified free event units on `ios-revival` during `InitializeRequest` and `RoutineHomeUpdateRequest` while keeping `MailListRequest` read-only.

## Impact

- `source/server/revival_free_event_units.py`: new pure stdlib-only module owning the immutable `FreeEventUnitEntry` read model, `catalogue()` loader/validator, segregated `read_receipts()` validator, `is_enabled()`, and read-only `plan()`.
- `source/server/revival_mail_rewards.py`: campaign setting support (`free_event_units` via `EXVIUS_FREE_EVENT_UNITS` with injectable `environ`), backwards-compatible `read_state()` validation accepting optional `settings['free_event_units']`.
- `source/server/revival_mail_commands.py`: channel-based staging (`MailChannel` protocol with `RewardMailChannel` and `FreeEventUnitChannel`) inside `synchronize()` on the same atomic candidate transaction, plus `read_receipts()` validation in `receipt()`.
- `source/ios_server/queries.py`: explicit read-only `read_receipts()` validation in `_saved()` and `catalogue()` health check in `doctor()` without engine imports or repair.
- `source/exvius/test_ios_mail_rewards.py` (and shared starter-only synthetic harnesses such as `test_ios_summons.py`, `test_ios_server.py`, and standalone `test_ios_*.py` suites): unit and integration tests covering policy/channel contracts, atomic delivery, subsequent syncs with unclaimed free-event mail present, idempotency across claim/delete/reload, save-failure rollback, `frozen`/`ephemeral` refusal, corrupt-catalogue/receipt diagnostics, and `MailListRequest` read-only invariants.
- `openspec/specs/ios-server/spec.md`: delta spec for `DeliverIosRewardMailExplicitly` and `PreserveRewardMailIdentity`.
