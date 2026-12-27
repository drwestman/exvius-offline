# Design

## Context

See `proposal.md` for motivation and `specs/ios-server/spec.md` for behavioral requirements.

- `fix-ios-test-failures` enforces read-only `MailListRequest` (`KQHpi0D7`) on `ios-revival` by bypassing `_serve_mail()`'s `deliver_free_event_units()` call under `current_profile().replay is not None`.
- On `ios-revival`, explicit inbox delivery already runs inside `revival_mail_commands.synchronize(state, state_file, *, now=None)` during `InitializeRequest` (`75fYdNxq`) and `RoutineHomeUpdateRequest` (`Daud71Hn`) via `synchronize_for_reply()` in `ffbe_pipeline.py`.
- `source/server/content/free_event_units.json` contains 88 verified free event units with fixed 13-digit `mail_id`s (`9800100008804..9800810005107`), strictly disjoint from `revival_mail_rewards`'s downward range (`939000000000..940000000000`), catch-up/ladder IDs (`920000000000+`), and special login IDs (`930000000001`).
- `player_state.PlayerState.deliver_free_event_units()` only guards `self.mode == 'frozen'` (not `ephemeral`), mutates `self.data` directly without staging/saving atomically, and validates every entry in `free_event_units.json` against `F_UNIT_MST.ndjson`.
- Over 10 existing synthetic iOS test modules (`test_ios_hosting.py`, `test_ios_summons.py`, `test_ios_mail_rewards.py`, etc.) execute `InitializeRequest` / `RoutineHomeUpdateRequest` against minimal starter-only `F_UNIT_MST.ndjson` fixtures.

## Goals / Non-Goals

**Goals:**
- Deliver verified free event units on `ios-revival` exclusively through explicit `InitializeRequest` and `RoutineHomeUpdateRequest` synchronization (`revival_mail_commands.synchronize()`), keeping `MailListRequest` (`KQHpi0D7`), `status`, `doctor`, and `rotation` strictly read-only.
- Stage free event unit deliveries on the same atomic deep-copied candidate transaction as weekly and replay reward mails so any validation error, delivery error, or save failure leaves `player.data`, `player.dirty`, and the save file unchanged.
- Maintain full backwards compatibility with existing v1 iOS saves (which lack a `free_event_units` key in `ios_mail_rewards.settings` and may already have `exvius_free_event_units` receipts from legacy/prior sessions).
- Allow explicit opt-out via saved campaign policy (`EXVIUS_FREE_EVENT_UNITS=0` at campaign initialization), matching `EXVIUS_REPLAY_MAILS`, so starter-only synthetic test harnesses and operators who want pure replay-only campaigns can disable it cleanly without weakening production validation.

**Non-Goals:**
- Modifying `legacy` profile `_serve_mail()` or `player_state.deliver_free_event_units()`.
- Gating `free_event_units.json` entries by replay calendar dates (most entries in `free_event_units.json` do not carry release dates; all enabled units are delivered once per root, matching upstream Elvlin's semantics).
- Editing `source/server/content/free_event_units.json` or adding new unit definitions.

## Decisions

### 1. Persist `free_event_units` in `ios_mail_rewards.settings` with v1 backwards compatibility
- **Decision**:
  - In `revival_mail_rewards.initialize(data)`, record `'free_event_units': os.environ.get('EXVIUS_FREE_EVENT_UNITS', '1') == '1'` alongside `'weekly_gift'` and `'replay_mails'` in `data['ios_mail_rewards']['settings']`.
  - In `revival_mail_rewards.read_state(data)`, accept `set(settings)` as either `{'weekly_gift', 'replay_mails'}` (existing v1 saves) or `{'weekly_gift', 'replay_mails', 'free_event_units'}` (new v1 saves), requiring `type(settings['free_event_units']) is bool` when present.
  - Treat an omitted `'free_event_units'` key in an existing v1 save as enabled (`True`) when planning free event unit delivery, without mutating `ios_mail_rewards.settings` during read-only queries (`status`, `doctor`, `rotation`).
  - Also validate `data.get('exvius_free_event_units')` in `read_state(data)` when present: must be a `dict` mapping non-empty canonical numeric root strings to `bool` values (`type(v) is bool`), failing visibly on corruption so `ios_server/queries.py` reports malformed receipts without repair.
- **Rationale**: Mirrors `EXVIUS_REPLAY_MAILS` / `settings['replay_mails']`, keeps campaign policy immutable once initialized (surviving later env changes), upgrades existing player saves automatically with zero migration risk, and keeps read-only diagnostics (`_saved()` in `queries.py`) strictly read-only.
- **Alternatives considered**:
  - *Bumping `ios_mail_rewards.version` to 2*: Unnecessary breaking schema change for existing saves and diagnostics.
  - *Adding a separate top-level `ios_free_event_units` policy block*: Duplicates lifecycle plumbing in `revival_campaign.py` and `queries.py` for what is functionally a third reward-mail channel.
  - *Always running free event units unconditionally without a setting*: Forces every starter-only synthetic test fixture to duplicate all 88 unit rows into `F_UNIT_MST.ndjson` or mock production code.

### 2. Stage free event units inside `revival_mail_commands.synchronize()` using a read-only catalogue loader
- **Decision**:
  - Add a pure, validated catalogue loader `revival_mail_rewards.free_event_unit_catalogue()` (reading `source/server/content/free_event_units.json`, validating JSON structure, unique non-empty canonical `unit`/`root`/`name`, positive integer `mail_id`, and unique `mail_id`s, raising `ValueError` on malformed metadata).
  - Add a pure planner `revival_mail_rewards.plan_free_event_units(data)` that validates `read_state(data)` + `read_anchor(data)`, checks whether `free_event_units` is enabled (defaulting to `True` when omitted from a v1 save), and returns undelivered entries (where `not data.get('exvius_free_event_units', {}).get(row['root'])`).
  - In `revival_mail_commands.synchronize(state, state_file, *, now=None)`:
    - Refuse when `player is None or player.mode != 'live'` (covering both `frozen` and `ephemeral`).
    - Compute both `due = policy.plan(player.data, now)` and `free_units = policy.plan_free_event_units(player.data)`. If neither is non-empty, return `False` without copying or saving.
    - Deep-copy `candidate = copy.deepcopy(player)` once.
    - Apply `due` weekly/replay grants (existing logic) and validate every entry in `free_event_unit_catalogue()` against `unit_mst(row['unit'])` (exists, `str(master.get('I3SKJ4q0')) != '1'`, `str(master.get('woghJa61')) == row['root']`), attachment creditability (`candidate._can_credit({'kind': 10, 'id': int(row['unit']), 'count': 1})`), and `_mail_item_string`, plus distinctness against `occupied` (existing mailbox IDs and `ios_mail_rewards.issued` IDs) before delivering each undelivered free event unit via `candidate.deliver_mail(...)` and recording `candidate.data.setdefault('exvius_free_event_units', {})[row['root']] = True`.
    - Persist `candidate.save(str(state_file))` once; only after save succeeds publish `player.data, player.dirty = candidate.data, candidate.dirty`.
- **Rationale**: Preserves single-transaction atomicity across all iOS reward-mail channels, guarantees `frozen`/`ephemeral` refusal, avoids calling `deliver_free_event_units()` directly on live `State.player`, and validates the entire free-event-unit catalogue fail-closed whenever `free_event_units` is enabled and undelivered entries exist (or on sync) without leaving partial mailbox state on error.
- **Alternatives considered**:
  - *Calling `candidate.deliver_free_event_units()` inside `synchronize()`*: `deliver_free_event_units()` re-reads the file itself, ignores `ios_mail_rewards.issued` ID collision checks, and uses a different error/validation path; sharing validation via `revival_mail_rewards` keeps CQRS separation (pure policy/loader vs. command execution) clean and testable in isolation.

### 3. Synthetic iOS test harness integration
- **Decision**:
  - For synthetic iOS test harnesses that deliberately construct starter-only `F_UNIT_MST.ndjson` (e.g., `test_ios_server.py`, `test_ios_summons.py`, `test_ios_hosting.py`, `test_ios_arena.py`, `test_ios_friends.py`, `test_ios_full_tables.py`, `test_ios_sound_delivery.py`, `test_ios_vortex_art.py`, `test_ios_banner_fitting.py`), set `EXVIUS_FREE_EVENT_UNITS='0'` in their minimal starter-only initialization environments so unrelated subsystem tests do not depend on the 88-unit production catalogue.
  - Add dedicated unit and integration tests in `source/exvius/test_ios_mail_rewards.py` that populate matching synthetic `F_UNIT_MST.ndjson` rows (using `free_event_units.json` or a controlled patched catalogue) with `EXVIUS_FREE_EVENT_UNITS='1'` (default) to verify full end-to-end delivery, claiming, deletion, reload idempotency, save-failure rollback, `frozen`/`ephemeral` refusal, corrupt catalogue/receipt rejection, v1 save upgrade compatibility, and read-only `MailListRequest` / diagnostics.
- **Rationale**: Production campaigns receive free event units by default with full strict validation against `F_UNIT_MST.ndjson`, while unrelated synthetic test suites stay fast, minimal, and decoupled from the 88-unit catalogue.

## Risks / Trade-offs

- **[Risk] Initial login/home sync delivers up to 88 mails at once on a fresh campaign** → **Mitigation**: `MailTopScene` paginates at 100 rows per page (`_mail_list_response` slices `[start:start + 100]`), so 88 free event unit mails plus weekly/replay mails paginate cleanly across pages 1–2; all 88 deliveries happen in one atomic `candidate.save()` rather than 88 writes.
- **[Risk] A single unit added to `free_event_units.json` missing from an older user's `F_UNIT_MST.ndjson` fails `InitializeRequest`/`RoutineHomeUpdateRequest` loudly** → **Mitigation**: Matches `player_state.deliver_free_event_units()`'s deliberate fail-closed contract (prevents gifting nonexistent/corrupt unit IDs), and operators can explicitly set `EXVIUS_FREE_EVENT_UNITS=0` for custom/minimal data packs.
- **[Risk] Existing iOS saves that already received some free event units before `fix-ios-test-failures` (via `KQHpi0D7`)** → **Mitigation**: Reuses the exact same `exvius_free_event_units` root receipt map and `mail_id`s, so previously delivered roots are skipped idempotently with zero duplicates.
