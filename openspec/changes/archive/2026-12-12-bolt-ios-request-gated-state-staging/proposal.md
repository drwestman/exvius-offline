# Proposal

## Why

Every native iOS gameplay reply runs `ffbe_pipeline.reply_pipeline()` while `Handler.do_POST()` holds the canonical `STATE_LOCK`. Two steps in that pipeline, `serve_field_treasures` and `apply_party_edit`, each take a whole-campaign rollback snapshot (`copy.deepcopy(State.player.data)` and `copy.deepcopy(player)`) before they check whether the request carries any input they could act on. A request with no treasure or deck-edit group stages and discards two full campaign copies, and the work scales with roster and inventory size.

A read-only baseline measured on a disposable `ios-revival` campaign against `source/out/browser-data` (Python 3.12.13, five fresh processes × 15 warm repetitions per roster size) found the two steps cost a 3.03 ms median combined at a 302-unit roster. That is 1.49 ms for `exvius_field_treasures.serve` and 1.55 ms for `revival_party_commands.handle_party_deck_edit`. The cost grows roughly linearly, from 0.23 ms at 2 units to 5.82 ms at 602 units, and 0.36 MB of traced Python allocations peak per request at 302 units. For a plain `aQm3zP2c` reply the two snapshots are about 45% of the 6.69 ms warm pipeline median. They are 23% of the `X07iYtp5` login/user-info reply (13.22 ms) and 17% of the `6H1R9WID` world refresh (17.84 ms). A separate no-op oracle in the same harness confirmed that, for a request carrying neither group, both steps leave `player.data`, the dirty flag, `State.player` identity, and the save file bytes unchanged. The snapshots are pure overhead for those requests. They are load-bearing only for requests that actually settle a treasure or edit a deck.

The affected native path is `macos_ios_server.py start` → `ios_server.hosting.Gameplay.start()` → `ios_server.engine.Engine.initialize(prepared=True)` → `ios_server.game_http.handler()` → `capture_server.Handler.do_POST()` under `STATE_LOCK` → `ffbe_pipeline.reply_pipeline()` → `exvius_field_treasures.serve()` and `ffbe_player.apply_party_edit()` → `revival_party_commands.handle_party_deck_edit()`.

## What Changes

- In `source/server/exvius_field_treasures.py`, add a pure, read-only request-intent query (a frozen DTO plus a parser) that reads the two treasure-settlement inputs from the already-decoded request. The inputs are town chest rows (`JcxS6A8N`) and mission-result chest rows (`jQsE54Iz` with `09HRWXDf` present in the reply). `serve()` takes its rollback snapshot only when that intent is pending. Settlement bodies, credit rules, rollback-on-exception, and the returned reply stay byte-identical. The snapshot collaborator becomes an injectable keyword-only dependency that defaults to `copy.deepcopy`.
- In `source/server/revival_party_commands.py`, extract the existing deck-row extraction into one shared pure helper. `apply_party_deck_edit()` and a new read-only `deck_edit_requested(plaintext)` both use it, so the gate cannot drift from the command. `handle_party_deck_edit()` enters `_run_staged_command()` (the full-player staged candidate) only when the request needs it. That means a deck-edit group is present, the body is malformed (so the existing diagnostic note still fires), or the player is frozen. The staging runner becomes an injectable keyword-only dependency.
- Keep the existing whole-state snapshot and staged-candidate commands unchanged as the serial oracle. Add BDD parity tests that run the gated path against an always-stage oracle over a table of request shapes, and integration coverage proving that no-input requests leave state and saves untouched while settlement-bearing requests keep their rollback.
- Add no caches. The gate depends only on the request body and the reply, so there is nothing to invalidate.

## Capabilities

### New Capabilities

<!-- None; the optimization extends the existing native iOS server capability. -->

### Modified Capabilities

- `ios-server`: Add a requirement that per-request campaign snapshots and staged candidates are taken only for requests that carry stageable treasure or deck-edit input. This is a resource bound with no observable protocol change. It also adds the rollback, frozen-save, and malformed-body-diagnostic invariants that must keep holding.

## Impact

- **Affected production files (both LF):** `source/server/exvius_field_treasures.py` and `source/server/revival_party_commands.py`. No change to `source/server/ffbe_pipeline.py`, `source/server/ffbe_player.py` (CRLF), `source/ios_server/`, `source/exvius/macos_ios_server.py`, launchers, tools, or data.
- **Affected tests (LF):** new `source/exvius/test_ios_request_staging.py`. The existing `source/exvius/test_actions_shops.py` field-treasure cases and `source/exvius/test_ios_party_equipment.py` deck-edit cases remain the settlement regression suites.
- **Execution paths:** the native path above, plus the legacy `legacy` profile through `exvius_field_treasures.serve()`, which is shared engine code. The gate preserves the legacy profile's behavior, and `ffbe_player.apply_party_edit()`'s legacy branch is not touched.
- **Dependencies and compatibility:** standard library only (`dataclasses`, `typing.Protocol`/`Callable`, `copy`). Encrypted request/reply bytes, CLI interfaces and JSON output, saves, save format, gameplay RNG, reward and retry receipts, and `PIPELINE` order are unchanged. The ios-server query/diagnostic surface is not touched and does not import the engine.
- **Falsifiable targets for the implementation phase (same harness as the baseline in `design.md`; these are targets, not measured gains):**
  - Warm combined median of the two steps for a request with neither input is ≤ 0.10 ms at every roster size (baseline 0.23 ms at 2 units, 3.03 ms at 302, 5.82 ms at 602), with `tracemalloc` peak ≤ 32 KiB at 302 units (baseline 362,874 B).
  - Warm pipeline medians at the 302-unit roster are at least 2.5 ms lower than the paired baseline for `aQm3zP2c` (6.69 ms), `X07iYtp5` (13.22 ms), and `6H1R9WID` (17.84 ms).
  - Settlement-bearing and deck-edit-bearing requests do not regress: the paired median at 302 units is within +5% of baseline (3.04 ms for the two steps).
  - The no-op oracle still holds: `player.data`, dirty flag, `State.player` identity, and save bytes are unchanged after requests with no input.
- **Non-goals:** removing or relaxing rollback or staged-transaction guarantees for requests that settle treasures or edit decks; optimizing the other per-request projections (`apply_to_reply`, `serve_actions`, `settle()` battle candidates, `_run_staged_command` callers other than deck edit); sharing one request-body parse across pipeline steps; caching across requests; reordering `PIPELINE`; changing save format, rewards, or economy; changing the legacy `ffbe_player.apply_party_edit()` branch; physical-iPhone acceptance (host benchmarks do not establish it).
