# Design

## Context

See [proposal.md](proposal.md) for impact. The iOS path selects `ios-revival`
before engine imports in `ios_server.engine.Engine`, then `ios_server.hosting`
wraps the canonical `capture_server.Handler` with `ios_server.game_http.handler`.
An encrypted POST reaches `capture_server.Handler.do_POST` / `_handle`, then
`ffbe_pipeline.reply_pipeline`. Its `apply_orb_recharge` step calls
`PlayerState.apply_shop_use` on the live player (handling both orb-family
recharges via `recharge_orb_with_shop` and `shopId == '60'` esper board resets
via `reset_beast_board`, and emitting the `3oU9Ktb7` team-row placeholder);
`apply_to_reply` projects the changed balance and orb/esper state; the later
`save_state` step calls `ffbe_state.save_state`, which ignores a false
`PlayerState.save()` result. The handler then encrypts and returns a normal
HTTP 200 reply.

All current target Python sources and tests are LF-terminated (zero CRLF bytes).
The failing probe uses the actual iOS-profile `Engine`, canonical encrypted
request handling, `ShopUseRequest`, and synthetic shop/campaign fixtures in
the existing test harness. It uses `Engine(prepared=False)` so no prepared
snapshot corpus or listener is needed; request dispatch and the canonical
encrypted gameplay handler are production code. `TemporaryDirectory` uses
`$TMPDIR` and is cleaned in `finally`; no active campaign, shared prepared
data, network, or repository source is touched.

Reproduction command:

```sh
TMPDIR="$TMPDIR" .venv-ios/bin/python -B - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path('source/exvius').resolve()))
from test_ios_arena import ArenaIntegration

probe = ArenaIntegration('test_given_save_failure_when_entering_starting_or_finishing_then_publish_no_partial_campaign')
probe.setUp()
try:
    child = probe.child
    def report_child(*args, **kwargs):
        result = child(*args, **kwargs)
        for line in result.stdout.splitlines():
            if "'probe': 'encrypted ShopUseRequest'" in line:
                print(line)
        return result
    probe.child = report_child
    probe.run_engine('''
from unittest.mock import patch
import player_state
price = '7'
row = {'8f7mxN3j': price, 'G4L0YIB2': 'Synthetic orb recharge'}
point_tag, cap = player_state.ORB_FAMILIES['clsm']['tokens'][0], player_state.ORB_FAMILIES['clsm']['cap']
player.data.setdefault('orbs', {})['clsm'] = {'point': 0, 'anchor_utc': '2026-01-01T00:00:00Z'}
player.dirty = True
assert player.save(str(config.state_file))
before = copy.deepcopy(player.data)
saved_before = config.state_file.read_bytes()
free_before = player.currencies['lapis_free']
with patch.object(player_state, 'shop_mst', return_value=row), \
     patch.object(type(player), 'save', return_value=False):
    reply = request('ShopUseRequest', {'L5Nj3cKE': [{'gdR2tJI9': '21'}]})
assert player.currencies['lapis_free'] == free_before - int(price)
assert player.data['orbs']['clsm']['point'] == cap
assert player.data != before
assert config.state_file.read_bytes() == saved_before
assert reply['J3pAG0I5'][0]['T7sah9rc'] == str(free_before - int(price))
assert reply['3oU9Ktb7'][0][point_tag] == str(cap)
print({'probe': 'encrypted ShopUseRequest', 'http_status': 200,
       'disk_unchanged': True, 'live_campaign_changed': True,
       'reply_reflects_uncommitted_charge': True, 'save_failure_hidden': True})
''')
finally:
    probe.tearDown()
PY
```

Observed output:

```text
{'probe': 'encrypted ShopUseRequest', 'http_status': 200, 'disk_unchanged': True, 'live_campaign_changed': True, 'reply_reflects_uncommitted_charge': True, 'save_failure_hidden': True}
```

Expected behavior is an unchanged live and durable campaign, with no reply
representing a charge or refill that did not commit.

### CQRS Boundaries

This is a gameplay command-path correction only, living in the canonical engine
package (`source/server/revival_shop_commands.py`) alongside sibling
`revival_*_commands.py` modules—separate from macOS hosting/application commands
in `source/ios_server/`. `doctor`, `status`, `rotation`, preparation
verification, `Gameplay.preflight`, and other application queries remain
read-only and must not import the engine, initialize or repair a campaign, write
caches, acquire gameplay locks, or perform network I/O.

Within the request pipeline, command execution and read projection stay
strictly separated:

- `PlayerState.apply_shop_use` both mutates state and emits a `3oU9Ktb7` team
  row placeholder for `apply_to_reply`. On refusal, precondition failure, or
  save failure, the command adapter discards the candidate's return value and
  builds the `3oU9Ktb7` placeholder strictly from the original authoritative
  `player._team_row()` so uncommitted values can never leak into the reply.
- When `candidate.data == player.data` (no-op or refused `ShopUseRequest`), the
  command suppresses persistence completely so rejected commands perform zero
  disk I/O and never emit spurious save-failure diagnostics.

## Goals / Non-Goals

**Goals:**

- Make a valid iOS `ShopUseRequest` (orb-family recharge or `shopId` `60` esper
  board reset) all-or-nothing across campaign memory, save, and encrypted reply.
- Keep the existing request identifier, encrypted envelope, reply fields, and
  HTTP transport behavior.
- Preserve the live instance lock, `State.player` object identity, and the
  atomic save stager already attached to the player.
- Guard non-live (`ephemeral`/`frozen`), non-persisting (`STATE=0`),
  uninitialized-anchor, and no-op requests without disk writes or false
  persistence-failure diagnostics.

**Non-Goals:**

- Rework the shared `save_state()` contract for unrelated legacy commands.
- Generalize every pipeline mutation into a new transaction framework.
- Change campaign schema, economy prices, caches, preparation, or device setup.

## Decisions

### Stage the iOS ShopUse command in `source/server/revival_shop_commands.py` before publication

At the existing `apply_orb_recharge` pipeline seam in
`source/server/ffbe_pipeline.py`, dispatch requests when
`current_profile().replay is not None` to a focused engine command adapter at
`source/server/revival_shop_commands.py` (never importing `ios_server` from
`source/server`). Pass narrow explicit dependencies (`state`, `state_file`,
`persist`, and `note_fn`) from the pipeline step so the adapter stays decoupled
from module globals.

Command sequence while the request holds `STATE_LOCK`:

1. If `str(reply_id) != SHOP_USE_REQUEST` or `state.player is None`, return
   `spec` unchanged.
2. **Precondition guard:** If `not persist`, `player.mode != 'live'`, or
   `read_anchor(player.data) is None`, perform no mutation and no save; return
   the unchanged-state `3oU9Ktb7` placeholder built from `player._team_row()`
   so the client avoids an empty-body connection error and `ephemeral` mode
   never masquerades as an I/O failure.
3. **Stage:** Clone `candidate = copy.deepcopy(player)` (retaining the same
   `SaveFileStager` because `AtomicSaveStager.__deepcopy__` returns `self`) and
   run `out = candidate.apply_shop_use(spec, reply_id, plaintext)`.
4. **No-op suppression:** If `candidate.data == player.data`, skip `save()` and
   return the unchanged-state placeholder from `player`.
5. **Commit or roll back:** Call `candidate.save(str(state_file))`.
   - **On `True`:** Publish in place with
     `player.data, player.dirty = candidate.data, candidate.dirty` (matching
     `revival_arena_commands`, `revival_bundle_commands`, and
     `revival_battle_commands`). Because `candidate.save()` clears
     `candidate.dirty` to `False`, the later generic `save_state` step does not
     double-write, and existing references to `State.player` remain valid.
     Return `out`.
   - **On `False`:** Discard `candidate` and `out`, keep `player` authoritative
     without altering `State.state_dirty`, emit the persistence failure through
     `note_fn` (`ffbe_state._note(...)`, which `capture_server.Handler._handle`
     logs as `note:` lines alongside `PlayerState.save()` stdout), and return a
     fresh unchanged-state placeholder (`{"3oU9Ktb7": [player._team_row()]}`
     merged over `spec`) so `apply_to_reply` projects the original Lapis, orb,
     and esper state.

```mermaid
flowchart TD
  A["Encrypted ShopUseRequest"] --> B["STATE_LOCK + current_profile().replay dispatch"]
  B --> C{"live + persist + anchored?"}
  C -->|No| I["Project unchanged state from original player"]
  C -->|Yes| D["Clone current PlayerState & run apply_shop_use"]
  D --> E{"candidate.data != player.data?"}
  E -->|No| I
  E -->|Yes| F{"Atomic candidate save succeeds?"}
  F -->|Yes| G["Publish in place (player.data, player.dirty)"]
  F -->|No| H["Discard candidate; report via note_fn"]
  G --> J["Project committed state via apply_to_reply"]
  H --> I
  I --> K["Existing encrypted HTTP 200 reply"]
  J --> K
```

**Why this differs from sibling `revival_*_commands.py` error handling:**
Sibling commands (`revival_arena_commands`, `revival_bundle_commands`,
`revival_battle_commands`, etc.) raise `OSError` on save failure, which aborts
`capture_server.Handler._handle` because `_handle` does not catch `OSError`
around `reply_pipeline`. For `ShopUseRequest`, returning an unchanged-state
HTTP 200 reply (matching `apply_shop_use`'s existing refusal contract so the
native client re-renders truthful balances rather than showing a connection
error) while reporting the persistence failure through `ffbe_state._note` and
`PlayerState.save()` preserves native protocol compatibility and test
observability.

**Alternatives considered:** Placing the adapter under `source/ios_server/`
would invert the layering (`source/server` engine depending on the macOS host
app) and fail standalone engine imports. Changing `ffbe_state.save_state()`
globally to raise on failure would alter legacy failure behavior and still
would not roll back the already-mutated live player. A general pipeline
transaction wrapper would expand the blast radius beyond this command.

### SOLID Mapping

- **Single Responsibility (S):** `source/server/revival_shop_commands.py` owns
  iOS `ShopUseRequest` preconditions, candidate staging, persistence outcome,
  failure diagnostics, and in-place publication; `PlayerState` in
  `source/server/player_state.py` retains the orb-recharge and esper-board-reset
  domain rules; `ffbe_pipeline.reply_pipeline` remains the ordered request
  orchestrator.
- **Open/Closed (O):** The existing pipeline step dispatches via
  `current_profile().replay is not None`. The iOS adapter adds the atomic
  failure boundary without altering the legacy branch or broadening
  `ffbe_state.save_state()`.
- **Liskov Substitution (L):** The candidate is the same `PlayerState` type and
  uses the same `save()` contract as the original; non-`live` modes are guarded
  before `save()` so policy refusal is never conflated with I/O failure, and
  in-place `player.data, player.dirty` publication preserves `State.player`
  identity for all callers.
- **Interface Segregation (I):** The command accepts narrow explicit arguments
  (`state`, `state_file`, `persist`, `note_fn`) and depends only on player
  mutation and persistence. Queries receive no writer, transaction, or engine
  capability; no query module imports this adapter.
- **Dependency Inversion (D):** Core engine `source/server/ffbe_pipeline.py`
  depends only on sibling engine module `source/server/revival_shop_commands.py`
  (never on `source/ios_server/`), and persistence continues through the
  player's narrow `SaveFileStager` `Protocol` in `source/server/save_staging.py`,
  including the iOS-contained `AtomicSaveStager`. Tests can supply a failing
  stager or `note_fn` without sockets or physical storage errors. Keep the
  existing frozen `Configuration` and campaign schema; no new wire or save DTO
  is required.

### Concurrency, Persistence & Compatibility Invariants

- The pipeline remains inside the current `STATE_LOCK`; the exclusive iOS
  runtime lease remains held for the engine lifetime. Candidate save and
  publication happen within that request boundary.
- `AtomicSaveStager` remains the sole file-publication boundary: unique staging
  file, same-directory atomic replacement, cleanup on pre-publication failure,
  and no writes through symlinks. A failed save leaves the prior save and
  original player unchanged.
- No cache is added, so there are no new invalidation keys or retained memory.
- The encrypted URL, request ID, request body, envelope, existing reply group
  names, and HTTP status remain compatible. Failure replies represent the
  unchanged campaign and diagnostics identify the failed persistence; legacy
  ShopUse continues through its current path.
- No calendar, gameplay RNG, retry receipt, or campaign policy is advanced by
  a failed transaction.

## Risks / Trade-offs

- **[Persistence failure handling may be mistaken for a successful purchase]**
  → Return only a projection of the unchanged player and retain the explicit
  runtime error diagnostic; test the decrypted reply as well as memory and
  save bytes.
- **[Candidate copies can omit injected persistence collaborators]** → Verify
  the copied player retains the same `SaveFileStager` and add a failure-path
  test through the encrypted production handler.
- **[Host coverage does not establish client UI behavior]** → After
  implementation, manually verify an orb recharge on a physical iPhone and
  confirm the displayed Lapis/orb state; do not infer device acceptance from
  host tests.

## Migration Plan

No save migration or dependency change is needed. Restart the iOS gameplay
process after deploying the code change. Rollback is a code revert; campaign
files remain readable by the prior version because their schema is unchanged.
