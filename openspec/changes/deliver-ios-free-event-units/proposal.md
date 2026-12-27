# Proposal

## Why

On the `legacy` profile, `source/server/ffbe_player.py` delivers one claimable copy of each verified free event unit from `source/server/content/free_event_units.json` (88 units) during `MailListRequest` (`KQHpi0D7`). On the `ios-revival` profile, `DeliverIosRewardMailExplicitly` requires `MailListRequest` to remain strictly read-only, so `fix-ios-test-failures` excludes `deliver_free_event_units()` from `KQHpi0D7` under `ios-revival` — leaving iOS campaigns without an explicit, atomic way to receive those verified free event units.

## What Changes

- **Deliver verified free event units during explicit iOS login/home synchronization**:
  - Extend `revival_mail_commands.synchronize()` (triggered only by `InitializeRequest` `75fYdNxq` and `RoutineHomeUpdateRequest` `Daud71Hn`) to stage and atomically persist undelivered free event units from `source/server/content/free_event_units.json` alongside weekly and replay reward mails.
  - Keep `MailListRequest` (`KQHpi0D7`), diagnostics (`status`, `doctor`), and previews (`rotation`) strictly read-only.
- **Persist campaign setting and validate receipt state without breaking existing saves**:
  - Record an explicit `free_event_units` boolean setting in `ios_mail_rewards.settings` (configured at campaign initialization via `EXVIUS_FREE_EVENT_UNITS`, defaulting to enabled, while accepting existing v1 saves that omit the key without resetting or reissuing prior mail).
  - Preserve durable per-root issuance receipts in `exvius_free_event_units` so claiming, deleting, reloading, or repeated synchronization never reissues a delivered unit, and refuse delivery on `frozen` or `ephemeral` campaigns.
- **Keep fail-closed validation and atomic rollback**:
  - Validate every entry of `free_event_units.json` against `F_UNIT_MST.ndjson`, attachment creditability, and inbox ID distinctness before publishing any mail; if validation, delivery, or save persistence fails, preserve the previous inbox, receipt ledgers, and save bytes unchanged.
- **Keep legacy mail behavior unchanged**:
  - Do not alter `legacy` profile `_serve_mail()` or `player_state.deliver_free_event_units()` semantics.

## Capabilities

### New Capabilities

<!-- None: extends the existing `ios-server` reward-mail capability rather than introducing a separate capability. -->

### Modified Capabilities

- `ios-server`: Extend `DeliverIosRewardMailExplicitly` and `PreserveRewardMailIdentity` to cover explicit atomic delivery, durable per-root receipts, fail-closed catalogue validation, and read-only diagnostics for verified free event units on `ios-revival` during `InitializeRequest` and `RoutineHomeUpdateRequest` while keeping `MailListRequest` read-only.

## Impact

- `source/server/revival_mail_rewards.py`: campaign setting support (`free_event_units` via `EXVIUS_FREE_EVENT_UNITS`), backwards-compatible `read_state()` validation of `settings['free_event_units']` and `exvius_free_event_units`, and read-only catalogue loader/validator for `content/free_event_units.json`.
- `source/server/revival_mail_commands.py`: stage undelivered free event units in `synchronize()` on the same atomic candidate transaction as weekly/replay rewards.
- `source/exvius/test_ios_mail_rewards.py` (and shared synthetic `test_ios_*.py` harnesses where starter-only `F_UNIT_MST.ndjson` fixtures are intentional): unit and integration tests covering iOS free event unit delivery, idempotency across claim/delete/reload, save-failure rollback, `frozen`/`ephemeral` refusal, corrupt-catalogue/receipt diagnostics, and `MailListRequest` read-only invariants.
- `openspec/specs/ios-server/spec.md`: delta spec for `DeliverIosRewardMailExplicitly` and `PreserveRewardMailIdentity`.
