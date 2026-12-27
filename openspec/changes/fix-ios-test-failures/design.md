# Design

## Context

See `proposal.md` for the 3 failures and their root causes.

- `source/ios_server/home_banners.py` avoids redundant PNG pixel decompression on startup (`home_banners.current()`) by:
  1. Opening and validating the snapshot pointer, manifest, and source inventory (`_open_snapshot_header()`),
  2. Passing the validated snapshot's source records (`snapshot_sources`) into `_inspect_inventory()` so each source PNG is hashed and validated with `banner_fit.inspect_dimensions()` only when `(path, sha256)` matches the snapshot (changed/new sources and standalone `home_banners.inspect()` still call full `banner_fit.inspect()`),
  3. Failing stale before validating published outputs, and
  4. Keeping standalone `home_banners.load()` on full `banner_fit.inspect()`.
- `source/ios_server/banner_snapshots.py` and `source/ios_server/banner_inputs.py` do not yet have this fast path: `banner_snapshots.current()` calls `load()` (which calls `banner_fit.inspect()` at `banner_snapshots.py:201`) and then `banner_inputs.inspect()` (which calls `banner_fit.inspect()` at `banner_inputs.py:142`).
- `openspec/specs/ios-server/spec.md` requires `MailListRequest` (`KQHpi0D7`) to be read-only on `ios-revival` (`DeliverIosRewardMailExplicitly`) while keeping legacy mail behavior unchanged (`CommitIosMailReceiptsAtomically`). Currently `source/server/ffbe_player.py:1060-1086` falls through to `_serve_mail()` on `KQHpi0D7` for `ios-revival`, invoking `State.player.deliver_free_event_units()`.

## Goals / Non-Goals

**Goals:**
- Give `banner_snapshots.current()` the same digest-matched non-decoding validation boundary as `home_banners.current()`, covering both source inspection (`banner_inputs.py`) and published output validation (`banner_snapshots.py`).
- Preserve full pixel-decoding `banner_fit.inspect()` for standalone `banner_snapshots.load()`, standalone `banner_inputs.inspect()`, explicit `prepare()`/`collect()`, and any changed, new, or reselected source PNG.
- Enforce read-only `MailListRequest` (`KQHpi0D7`) on `ios-revival` in production code (`ffbe_player.serve_mail()`).
- Keep `legacy` `_serve_mail()` and `player_state.deliver_free_event_units()` unchanged while isolating `LegacyMailCompatibility` from the 88-unit production `free_event_units.json` catalogue.

**Non-Goals:**
- Delivering free event units on `ios-revival` during `InitializeRequest`/`RoutineHomeUpdateRequest` (handled in the separate `deliver-ios-free-event-units` change).
- Changing `banner_snapshots` manifest schema, output filenames, fitting algorithm, or `banner_delivery` GET/HEAD verification.
- Changing `deliver_free_event_units()` validation or `source/server/content/free_event_units.json`.
- Weakening `test_ios_hosting.py`'s global `banner_fit.inspect` assertion or patching `deliver_free_event_units` inside `MailRewardIntegration`.

## Decisions

### 1. Digest-matched `inspect_dimensions()` fast path in `banner_snapshots.current()` and `banner_inputs`
- **Decision**:
  - In `source/ios_server/banner_inputs.py`, add an optional `snapshot_sources=None` parameter to `_collect_images()`, `_build_inventory()`, and `inspect()` (plus `banner_snapshots.inspect()`). For each selected source PNG, compute `sha256` first; when `snapshot_sources` has a matching entry with identical `path` and `sha256`, validate via `banner_fit.inspect_dimensions(raw)`; otherwise call full `banner_fit.inspect(raw)`. `collect()` and standalone `inspect(config)` (with `snapshot_sources=None`) always run full `banner_fit.inspect(raw)`.
  - In `source/ios_server/banner_snapshots.py`, split `load()` into `_open_snapshot_header(config)` and `_load_images(root, directory, doc, *, validated_sources=None)` mirroring `home_banners.py`.
  - In `banner_snapshots.current(config)`: call `_open_snapshot_header(config)` first; pass `snapshot_sources = doc['sources']['images']` (only when `doc['source_root'] == str(config.data)`) to `inspect(config, snapshot_sources=snapshot_sources)`; reject stale snapshots before validating output files; then call `_load_images(config.root, directory, doc, validated_sources=inputs)`.
  - In `_load_image(..., *, dimensions_only=False)`: always verify exact `len(image) == artifact.size` and `digest(image) == artifact.sha256` first (preserving fail-closed checksum errors before Pillow runs). When `dimensions_only=True` (used by `current()` after `doc['sources'] == validated_sources.sources`), validate PNG structure, chunk CRCs, and `(width, height)` with `banner_fit.inspect_dimensions(image)`. Standalone `load(config)` passes `dimensions_only=False` and keeps full `banner_fit.inspect(image)`.
- **Rationale**: Unlike `home_banners` (where published outputs are byte-identical copies of source files and can skip Pillow via `verify_and_rewind`), `banner_snapshots` publishes fitted/blurred PNG variants whose bytes differ from the source. Validating fitted outputs with `inspect_dimensions()` after exact size + SHA-256 verification checks PNG structure, frame count, chunk CRCs, and actual dimensions without pixel decompression, while keeping standalone `load()` and `inspect()` on full pixel decode just like `home_banners.py`.
- **Alternatives considered**:
  - *Only changing `banner_snapshots.py:201`*: Fails immediately at `banner_inputs.py:142` and unnecessarily weakens standalone `banner_snapshots.load()`.
  - *Skipping Pillow completely on fitted outputs in `current()`*: Unlike `home_banners`, fitted outputs are distinct blobs not verified during source inspection; keeping `inspect_dimensions()` preserves chunk CRC and actual dimension checks with negligible overhead.
  - *Only narrowing `test_ios_hosting.py`'s mock to `home_banners.DEFAULT_PNG_INSPECTOR`*: Leaves summon startup performing redundant full pixel decoding on every unchanged summon banner.

### 2. Read-only `KQHpi0D7` branch in `ffbe_player.serve_mail()` for `ios-revival`
- **Decision**: Extract the read-only pagination helper (`_mail_list_response(spec, plaintext)` returning `qja26wHb` page slice and `t8TPs6o2` counters from `State.player`) in `source/server/ffbe_player.py`. In `serve_mail()`, when `State.player is not None and current_profile().replay is not None`:
  - `XK7efER9` → `receipt(spec, plaintext)` (unchanged)
  - `SYNC_REPLIES` → `mail_counters()` (unchanged)
  - `KQHpi0D7` → `_mail_list_response(spec, plaintext)` directly without calling `State.player.deliver_free_event_units()`.
  In `_serve_mail()` (used by `legacy`), `KQHpi0D7` continues to call `State.player.deliver_free_event_units()` and then `_mail_list_response(spec, plaintext)`.
- **Rationale**: Directly enforces `DeliverIosRewardMailExplicitly` (`MailListRequest` SHALL be read-only) on `ios-revival` in production without changing `legacy` behavior (`CommitIosMailReceiptsAtomically`). `MailRewardIntegration.test_given_native_login_when_gift_arrives_then_inbox_queries_do_not_issue_or_credit` then passes unmodified as a genuine regression test for read-only `MailListRequest`.
- **Alternatives considered**:
  - *Patching `deliver_free_event_units` in `MailRewardIntegration`*: Masks a real production spec violation on `ios-revival`.
  - *Removing `deliver_free_event_units()` from `_serve_mail()` globally*: Breaks `legacy` profile behavior.

### 3. Isolate `LegacyMailCompatibility` in `source/exvius/test_ios_mail_rewards.py`
- **Decision**: In `LegacyMailCompatibility.test_given_legacy_profile_when_listing_claiming_and_deleting_mail_then_keep_existing_contract`, patch `PlayerState.deliver_free_event_units` to a no-op (returning `False`) inside that single legacy-mail-contract test subprocess so `KQHpi0D7` verifies pagination, claiming, duplicate-receipt idempotency, and bulk deletion against the starter-only synthetic `F_UNIT_MST.ndjson` without injecting 88 unrelated free-event-unit mails.
- **Rationale**: Keeps `test_ios_server.py`'s shared starter-only `write_masters()` minimal and avoids modifying `legacy` production code.
- **Alternatives considered**:
  - *Populating all 88 units from `free_event_units.json` into synthetic `F_UNIT_MST.ndjson`*: Would still fail the test's `assert player.data == before`, `listed['qja26wHb'][0]`, and `assert player.mailbox == []` checks because `legacy` `KQHpi0D7` genuinely delivers those 88 mails into the inbox.

## Risks / Trade-offs

- **[Risk] `banner_fit.inspect_dimensions()` does not decompress PNG IDAT pixel payloads during `current()`** → **Mitigation**: Both source and published files are verified by full SHA-256 (and exact byte length for published outputs) against the immutable manifest prepared with full `banner_fit.inspect()`, `inspect_dimensions()` still verifies PNG signature, frame count, chunk CRCs, and actual dimensions, and any changed/new source or standalone `load()`/`inspect()` runs full `banner_fit.inspect()`.
- **[Risk] Ordering change in `banner_snapshots.current()` checks staleness before validating output blobs** → **Mitigation**: Mirrors `home_banners.current()` exactly; corrupt pointers/manifests/source inventories still fail in `_open_snapshot_header()` first, and corrupt outputs on current snapshots still fail in `_load_images()`.
- **[Risk] Skipping `deliver_free_event_units()` on `ios-revival` `KQHpi0D7` means iOS campaigns do not receive free event units until the follow-up change lands** → **Mitigation**: Matches the current `ios-server` spec (`MailListRequest` must be read-only) and avoids silent un-persisted/non-atomic mutations; explicit login/home delivery is scoped in `deliver-ios-free-event-units`.
