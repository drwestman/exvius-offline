# Design

## Context

See `proposal.md` for motivation and `specs/ios-server/spec.md` for behavioral requirements.

- `fix-ios-test-failures` enforces read-only `MailListRequest` (`KQHpi0D7`) on `ios-revival` by routing `KQHpi0D7` directly to `_mail_list_response()` in `ffbe_player.serve_mail()` under `current_profile().replay is not None`.
- On `ios-revival`, explicit inbox delivery runs inside `revival_mail_commands.synchronize(state, state_file, *, now=None)` during `InitializeRequest` (`75fYdNxq`) and `RoutineHomeUpdateRequest` (`Daud71Hn`) via `synchronize_for_reply()` in `ffbe_pipeline.py`.
- `source/server/content/free_event_units.json` contains 88 verified free event units with canonical positive numeric string fields for `unit`, `root`, and 13-digit `mail_id` (`"9800100008804"`..`"9800810005107"`), strictly disjoint from `revival_mail_rewards`'s downward range (`939000000000..940000000000`), catch-up/ladder IDs (`910000000000`/`920000000000`/`930000000000`), and replay mail IDs (`930000000001`).
- `player_state.PlayerState.deliver_free_event_units()` only guards `self.mode == 'frozen'` (not `ephemeral`), mutates `self.data` directly without saving atomically, uses wall-clock `_mail_time()`, and validates every entry in `free_event_units.json` against `F_UNIT_MST.ndjson`.
- Existing synthetic iOS test suites (`test_ios_summons.ReplaySummonIntegration.run_engine()` plus standalone harnesses in `test_ios_server.py`, `test_ios_hosting.py`, `test_ios_client_reports.py`, `test_ios_home_banners.py`, `test_ios_full_tables.py`, `test_ios_sound_delivery.py`, `test_ios_vortex_art.py`, `test_ios_banner_fitting.py`) execute `InitializeRequest` / `RoutineHomeUpdateRequest` against minimal starter-only `F_UNIT_MST.ndjson` fixtures.

## Goals / Non-Goals

**Goals:**
- Deliver verified free event units on `ios-revival` exclusively through explicit `InitializeRequest` and `RoutineHomeUpdateRequest` synchronization (`revival_mail_commands.synchronize()`), keeping `MailListRequest` (`KQHpi0D7`), `status`, `doctor`, and `rotation` strictly read-only.
- Stage free event unit deliveries on the same atomic deep-copied candidate transaction as weekly and replay reward mails so any validation error, delivery error, or save failure leaves `player.data`, `player.dirty`, and the save file unchanged.
- Maintain SOLID boundaries (dedicated pure policy/receipt module, segregated receipt validation, open/closed channel staging, and injected catalogue/master/env dependencies for testing) and strict CQRS separation (immutable read models, zero query writes, zero engine imports in diagnostics).
- Maintain full backwards compatibility with existing v1 iOS saves (which lack a `free_event_units` key in `ios_mail_rewards.settings` and may already have `exvius_free_event_units` receipts from legacy or prior sessions).
- Allow explicit opt-out via saved campaign policy (`EXVIUS_FREE_EVENT_UNITS=0` at campaign initialization), matching `EXVIUS_REPLAY_MAILS`, so starter-only synthetic test harnesses and operators who want pure replay-only campaigns can disable it cleanly without weakening production validation.

**Non-Goals:**
- Modifying `legacy` profile `_serve_mail()` or `player_state.deliver_free_event_units()`.
- Gating `free_event_units.json` entries by replay calendar dates (most entries in `free_event_units.json` do not carry release dates; all enabled units are delivered once per root, matching upstream Elvlin's semantics).
- Editing `source/server/content/free_event_units.json` or adding new unit definitions.
- Backfilling `settings['free_event_units']` onto existing v1 saves during `initialize_campaign()`.

## Decisions

### 1. Persist `free_event_units` in `ios_mail_rewards.settings` with immutable v1 backwards compatibility
- **Decision**:
  - In `revival_mail_rewards.py`, define `REQUIRED_SETTINGS = frozenset({'weekly_gift', 'replay_mails'})` and `OPTIONAL_SETTINGS = frozenset({'free_event_units'})`.
  - In `revival_mail_rewards.initialize(data, *, environ=None)`, record `'free_event_units': (os.environ if environ is None else environ).get('EXVIUS_FREE_EVENT_UNITS', '1') == '1'` alongside `'weekly_gift'` and `'replay_mails'` in `data['ios_mail_rewards']['settings']`.
  - In `revival_mail_rewards.read_state(data)`, accept `REQUIRED_SETTINGS <= set(settings) <= (REQUIRED_SETTINGS | OPTIONAL_SETTINGS)` and require `type(settings['free_event_units']) is bool` whenever the key is present.
  - Existing v1 saves omitting `'free_event_units'` are **not** backfilled by `revival_campaign.initialize_campaign()` and are **not** mutated by read-only queries (`status`, `doctor`, `rotation`); `revival_free_event_units.is_enabled(data)` interprets an omitted `'free_event_units'` key as immutably enabled (`True`), regardless of later `EXVIUS_FREE_EVENT_UNITS` environment changes.
- **Rationale**: Mirrors `EXVIUS_REPLAY_MAILS` / `settings['replay_mails']`, keeps campaign policy immutable once initialized, upgrades existing player saves with zero migration writes, and keeps `read_state()` focused strictly on `ios_mail_rewards` (SRP / ISP) so callers such as `revival_notices` and `revival_campaign` do not take on unrelated receipt validation.
- **Alternatives considered**:
  - *Bumping `ios_mail_rewards.version` to 2*: Unnecessary breaking schema change for existing saves and diagnostics.
  - *Adding a separate top-level `ios_free_event_units` policy block*: Duplicates lifecycle plumbing in `revival_campaign.py` for a single boolean mail-channel switch.
  - *Folding `exvius_free_event_units` receipt validation into `revival_mail_rewards.read_state()`*: Violates ISP (forces `revival_notices` and `revival_campaign` to depend on receipt validation) and misses corrupt `exvius_free_event_units` on uninitialized saves when `read_state()` returns `None` early.

### 2. Dedicated pure policy & read-model module `source/server/revival_free_event_units.py`
- **Decision**:
  - Create a pure stdlib-only module `source/server/revival_free_event_units.py` (no `player_state` or `capture_server` imports) owning:
    - `@dataclass(frozen=True) class FreeEventUnitEntry`: immutable value object with `unit: str`, `root: str`, `name: str`, `mail_id: str`, `acquisition: str`, `source: str` — ensuring cached catalogue data is an immutable CQRS read model.
    - Wire presentation constants matching canonical free-event-unit mail identity: `TITLE_PREFIX = 'Free event unit: '`, `MESSAGE = 'A free event unit from the original game. Claim this gift to add the unit to your roster.'`, `ICON_TYPE = 0`, `ATTACH_TYPE = 1`.
    - `catalogue(*, path: Path | None = None) -> tuple[FreeEventUnitEntry, ...]`: reads `DEFAULT_CATALOGUE_PATH` (`content/free_event_units.json`, `@lru_cache(maxsize=1)` for the default path; direct read when custom `path` is injected for DIP testing). Validates top-level JSON object, non-empty `units` list, each row is a `dict` with non-empty string `name`, non-empty canonical positive numeric strings (`isinstance(v, str) and v.isascii() and v.isdigit() and str(int(v)) == v and int(v) > 0`) for `unit`, `root`, and `mail_id`, and unique `root` and `mail_id` across all entries; raises `ValueError` on malformed metadata.
    - `read_receipts(data) -> dict[str, bool]`: validates `data.get('exvius_free_event_units')` independently of `ios_mail_rewards`. Returns `{}` when absent; when present, requires a `dict` mapping non-empty canonical positive numeric root strings to `bool` (`type(v) is bool`), raising `ValueError` without mutating `data`.
    - `is_enabled(data) -> bool`: calls `revival_mail_rewards.read_state(data)`; returns `False` when `None`, else `state['settings'].get('free_event_units', True)`.
    - `plan(data, *, entries: tuple[FreeEventUnitEntry, ...] | None = None) -> tuple[FreeEventUnitEntry, ...]`: validates `read_receipts(data)` first, then checks `read_anchor(data)` and `is_enabled(data)`; returns `()` when disabled, uninitialized, or unanchored, otherwise returns all entries from `catalogue() if entries is None else entries` whose `root` is not truthy in `receipts`.
  - Wire `revival_free_event_units.read_receipts(data)` explicitly into `ios_server/queries.py:_saved()` (matching `revival_notices.ledger(data)` and `revival_loot.fixed_receipt(data)`) so corrupt `exvius_free_event_units` fails visibly on `status`, `doctor`, and `rotation` for both initialized and uninitialized saves without repair.
  - Wire `revival_free_event_units.catalogue()` into `ios_server/queries.py:doctor()` (matching `revival_exploration.coverage()`) so damaged catalogue metadata is reported read-only by `doctor` without engine imports.
- **Rationale**: Preserves SRP, ISP, DIP, and CQRS read-model immutability; prevents `mail_id` string-vs-int validation bugs against the actual `free_event_units.json` schema; catches corrupt receipts even before campaign initialization; and enables pure unit tests without monkeypatching `Path.read_text`.

### 3. Open/Closed channel-based atomic staging in `revival_mail_commands.py`
- **Decision**:
  - Introduce a narrow `MailChannel` Protocol in `source/server/revival_mail_commands.py` with `plan(data, now) -> tuple` and `stage(candidate, grants, occupied, now) -> None`, implemented by two focused adapters:
    - `RewardMailChannel`: encapsulates existing weekly/replay planning (`revival_mail_rewards.plan`) and downward dynamic ID allocation (`ID_TOP..ID_BOTTOM`, `ios_reward_key`, `ledger['issued']`, `weekly_last`).
    - `FreeEventUnitChannel`: encapsulates `revival_free_event_units.plan` and free-event-unit validation/staging, accepting injectable `catalogue_loader`, `unit_lookup` (defaulting to `player_state.unit_mst`), and `item_serializer` (defaulting to `player_state._mail_item_string`) for DIP unit testability.
      - **Gated master validation**: `FreeEventUnitChannel.stage()` runs **only when `grants` (undelivered free event units) is non-empty**. When `free_event_units` is disabled (`EXVIUS_FREE_EVENT_UNITS='0'`) or all units are already recorded in `exvius_free_event_units`, `grants` is empty and no `F_UNIT_MST.ndjson` lookup occurs.
      - **Fail-closed catalogue checks + undelivered-only collision checks**: When `grants` is non-empty, validate **every entry in the catalogue** against `unit_lookup(entry.unit)` (exists, `str(master.get('I3SKJ4q0')) != '1'`, `str(master.get('woghJa61')) == entry.root`), `candidate._can_credit({'kind': 10, 'id': int(entry.unit), 'count': 1})`, and `item_serializer([{'item_type': 10, 'item_id': int(entry.unit), 'count': 1}])`. Validate `entry.mail_id not in occupied` **only for undelivered entries in `grants`** (so already-delivered unclaimed free event unit mails sitting in `candidate.mailbox` do not trigger false collisions on subsequent syncs).
      - **Deterministic delivery without `ios_reward_key`**: Deliver each entry in `grants` via `candidate.deliver_mail(TITLE_PREFIX + entry.name, [(10, int(entry.unit), 1)], mail_id=entry.mail_id, message=MESSAGE, icon_type=ICON_TYPE, attach_type=ATTACH_TYPE, send_date=now.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S'))` (raising `ValueError` if `delivered is None`), without setting `ios_reward_key`, record `candidate.data.setdefault('exvius_free_event_units', {})[entry.root] = True`, and add `entry.mail_id` to `occupied`.
  - In `revival_mail_commands.synchronize(state, state_file, *, now=None, channels=None)`:
    - Refuse when `player is None or player.mode != 'live'` (covering `frozen` and `ephemeral`).
    - Plan across all `channels` (`DEFAULT_CHANNELS = (RewardMailChannel(), FreeEventUnitChannel())`). If every channel returns empty grants, return `False` without copying or saving.
    - Deep-copy `candidate = copy.deepcopy(player)` once, build `occupied = {str(row['mail_id']) for row in candidate.mailbox} | set(candidate.data[policy.STATE_KEY]['issued'].values())`, stage each channel with non-empty grants onto `candidate`, persist once via `candidate.save(str(state_file))`, and publish `player.data, player.dirty = candidate.data, candidate.dirty` only after save succeeds.
  - In `revival_mail_commands.receipt(spec, plaintext)`, also validate `revival_free_event_units.read_receipts(player.data)` alongside `policy.read_state(player.data)` so corrupt receipts fail visibly on claim/delete as well.
- **Rationale**: Keeps `synchronize()` closed for modification when future explicit mail channels are added (OCP), separates transaction orchestration from channel-specific validation/delivery rules (SRP), avoids false ID collisions with unclaimed already-delivered free event mails, avoids breaking disabled/starter-only syncs, and maintains single-transaction atomicity across all iOS mail channels.
- **Alternatives considered**:
  - *Calling `candidate.deliver_free_event_units()` inside `synchronize()`*: Re-reads the file itself, uses wall-clock `_mail_time()`, skips `occupied` collision and `_mail_item_string` checks, and mixes legacy/iOS error contracts.
  - *Validating `occupied` against the full catalogue instead of undelivered `grants`*: Would fail every subsequent sync whenever any previously delivered free event unit remains unclaimed in the mailbox.

### 4. Synthetic iOS test harness integration
- **Decision**:
  - In shared starter-only synthetic harnesses (`test_ios_summons.ReplaySummonIntegration.run_engine()`, which covers ~12 derived `test_ios_*.py` integration suites, plus standalone starter-only harnesses in `test_ios_server.py`, `test_ios_hosting.py`, `test_ios_client_reports.py`, `test_ios_home_banners.py`, `test_ios_full_tables.py`, `test_ios_sound_delivery.py`, `test_ios_vortex_art.py`, `test_ios_banner_fitting.py`), pass `EXVIUS_FREE_EVENT_UNITS='0'` where starter-only `F_UNIT_MST.ndjson` fixtures are intentional.
  - Add dedicated unit tests (testing `revival_free_event_units` and `FreeEventUnitChannel` directly via injected paths/lookups without monkeypatching `Path.read_text`) and full end-to-end integration tests in `source/exvius/test_ios_mail_rewards.py` using synthetic `F_UNIT_MST.ndjson` rows matching `free_event_units.json` with `EXVIUS_FREE_EVENT_UNITS='1'` (default).
- **Rationale**: Production campaigns receive free event units by default with full strict validation against `F_UNIT_MST.ndjson`, while unrelated starter-only synthetic test suites remain fast, minimal, and decoupled from the 88-unit catalogue.

## Risks / Trade-offs

- **[Risk] Initial login/home sync delivers up to 88 mails at once on a fresh campaign** → **Mitigation**: `MailTopScene` paginates at 100 rows per page (`_mail_list_response` slices `[start:start + 100]`), so 88 free event unit mails plus weekly/replay mails paginate cleanly across pages 1–2; all deliveries happen in one atomic `candidate.save()` rather than 88 writes.
- **[Risk] A single unit added to `free_event_units.json` missing from an older user's `F_UNIT_MST.ndjson` fails `InitializeRequest`/`RoutineHomeUpdateRequest` loudly while undelivered free event units remain** → **Mitigation**: Matches `player_state.deliver_free_event_units()`'s deliberate fail-closed contract (prevents gifting nonexistent/corrupt unit IDs), and operators can explicitly set `EXVIUS_FREE_EVENT_UNITS=0` for custom/minimal data packs.
- **[Risk] Existing iOS saves that already received some free event units before `fix-ios-test-failures` (via `KQHpi0D7`)** → **Mitigation**: Reuses the exact same `exvius_free_event_units` root receipt map and `mail_id`s, so previously delivered roots are skipped idempotently with zero duplicates, and already-delivered unclaimed mails in the inbox do not trigger collision errors on subsequent syncs.
- **[Risk] `PlayerState.next_mail_id()` increments from `max(mailbox mail_id) + 1`, so deleting higher `9800...` free-event mails while retaining lower ones places subsequent automatic mail IDs inside the `9800...` band** → **Mitigation**: Existing 88 entries are delivered upfront on first sync before later automatic mails; if a future catalogue entry ever collided with an existing automatic inbox ID, the undelivered-entry `occupied` check fails visibly and rolls back rather than silently overwriting or dropping mail.
