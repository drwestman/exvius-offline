# Design

## Context

See [proposal.md](proposal.md) for the opportunity and scope. The measured workload used `.venv-ios/bin/python -B` (Python 3.12.13), read-only input from `source/out/browser-data`, and disposable private campaign roots under `/tmp`. The exact reproduction command was:

```sh
cd /Users/david/Projects/exvius-offline && .venv-ios/bin/python -B /tmp/bolt-ios-arena-baseline.py
```

The temporary standard-library runner creates seven fresh worker processes. Each worker initializes `Engine(config, prepared=False)` against the shared content root, anchors a synthetic campaign at a fixed replay time, sends native `InitializeRequest` and `RbEntryRequest`, and then measures the first `RbRankingRequest` plus ten warm repeats through `LocalGame.request` and the canonical request handler. It uses 200 simulated peers and returns 100 peer rows plus the player's row (101 packed rows). The complete decrypted JSON reply was 6,059 bytes. The runner strips inherited game configuration overrides, uses a fresh temporary save for each worker, prevents writes outside that root and socket or subprocess activity during measurement, and checks player state, save bytes, dirty flag, and global RNG after the read requests. Request records written by the existing transport remain confined to the disposable root.

The first post-entry query is a fresh-process request measurement, not application startup or a pristine process cache: engine initialization and the normal Arena entry request happen first, and `RbEntryRequest` can warm shared master-data caches. The OS file cache was not flushed between workers. First-request latency had a 14.480625 ms median (14.475834–14.571458 ms across seven workers). Ten warm repeats per worker had a 14.303875 ms median (14.153667–14.698167 ms; 70 requests). A separate interleaved paired probe in those workers measured 77 baseline requests at 14.272375 ms median (14.170959–14.718542 ms) and a throwaway request-local shared-ladder/standings-cache probe at 9.692750 ms (9.607125–9.812209 ms), a 32.1% probe difference. The probe changed no repository source and is not an implementation result or a promised gain.

A separate `cProfile` request, excluded from timing, attributed 2 `standings` calls, 400 `points` calls, 400 `strength` calls, and 2 `targets` evaluations to the current rank-and-board projection. The ranking command's two `Ladder` instances each build the same 200-peer ranking view. This profile identifies duplicated computation; it does not establish process RSS, physical-device latency, TCP/TLS overhead, or whole-startup performance. The probe and baseline compare decrypted response objects exactly and preserve player state, save bytes, dirty state, and global RNG.

OpenSpec's auto-detected context calls the stack Rust; the inspected runtime and relevant modules are Python. The planned production and test files use LF line endings. `capture_server.py` has CRLF line endings and is outside the implementation scope.

### CQRS Boundaries

- Startup remains in `ios_server.engine.Engine.initialize()` and the `ios_server.hosting.Gameplay.start` path. It selects the `ios-revival` profile before importing the bound canonical engine. This proposal does not alter prepared-artifact loading or import the engine into diagnostics.
- `RbEntryRequest` remains the mutating command that initializes or rolls over Arena state, saves atomically, and publishes its reply after a successful save. `RbRankingRequest` remains a read-only projection using `execute(..., readonly=True)` against the existing player.
- `capture_server.Handler.do_POST` and `LocalGame.request` retain the existing `STATE_LOCK`. The optimization adds no lock, save, campaign initialization, repair, download, network request, or disk cache to the ranking projection. Existing transport request records are an outer-handler concern and remain under the temporary runtime during profiling.
- A ladder snapshot lives only inside one ranking request. No diagnostic/query endpoint gains an engine import, and no standings result survives a request boundary.

## Goals / Non-Goals

**Goals:**

- Reduce the repeated 200-peer standings work in a native ranking request by reusing one ladder and one immutable standings snapshot.
- Target at least 20% lower median latency on the same workload: first post-entry query at or below 11.5 ms and warm query at or below 11.4 ms.
- Preserve exact decrypted reply parity, rank order, campaign/save/RNG state, current lock behavior, and legacy caller behavior.

**Non-Goals:**

- Changing Arena eligibility, scoring, season selection, replay time, DST handling, rewards, ranking limits, native JSON/encryption, asset delivery, startup, or shared player persistence.
- Adding cross-request/global caching, a new dependency, an alternate runtime, or a benchmark tool to the repository.
- Claiming an iPhone speedup from an in-process host measurement.

## Decisions

### Share the ladder lazily inside the ranking adapter

The iOS `ranking()` adapter currently calls `_arena_rows()`, which constructs a ladder for `rank_of()`, then constructs another for `ranking_entries()`. Add an optional, narrow ladder-factory collaborator to `_arena_rows()`. `ranking()` supplies a request-local lazy factory that memoizes its first `policy.for_model(data, model)` result; `_arena_rows()` calls it only after it has confirmed the season exists, and the adapter calls it again to format the board. Callers that omit the collaborator, including the legacy path and Arena entry, keep their current behavior. The lazy boundary preserves the existing no-season exit before ladder construction.

```mermaid
flowchart LR
  A[Native RbRankingRequest] --> B[Handler under existing STATE_LOCK]
  B --> C[ranking readonly adapter]
  C --> D[season row projection]
  D --> E[request-local lazy ladder factory]
  E --> F[_arena_rows rank_of]
  E --> G[ranking_entries]
  F --> H[one immutable standings snapshot]
  G --> H
  G --> I[unchanged reply serialization and encryption]
```

### Cache one immutable standings snapshot per ladder

Add a frozen `_StandingsSnapshot` value in `source/server/revival_arena.py`, containing the validated own score (`isinstance(own_points, int) and not isinstance(own_points, bool)`, permitting negative integers such as `-1` used by `candidate_entries()`) and a tuple of `(points, friend_id)` rows. A `Ladder` retains at most one snapshot: a request for a different own score replaces it. `rank_of()` and `ranking_entries()` read the tuple through the same private snapshot builder. Keep the existing public `standings()` list behavior by returning a fresh list from the tuple (which also lets `revival_arena_commands.settle()` reuse the same ladder's snapshot across `standings(points)` and `rank_of(points)`). The ladder already owns its `Directory`, profile-bound data, and week/time, so the cache key is the own score within that ladder; a newly constructed ladder on each request invalidates all state, root, profile, generation, and time dependencies naturally.

Do not use `functools.lru_cache`, a module cache, or a cache keyed only by score. Such caches can outlive campaign state and replay week, cross profile or content-root boundaries, and retain stale eligibility. At most one tuple of the current peer rows is retained, and its owning ladder is request-local.

### SOLID mapping

- **Single Responsibility (S):** `Ladder` in `revival_arena.py` owns its week-bound standings snapshot; `revival_arena_commands.ranking()` coordinates one read request; `exvius_actions_arena._arena_rows()` continues to map Arena season/user fields. The snapshot is a frozen dataclass containing only the immutable projection rows.
- **Open/Closed (O):** Define a narrow `ArenaLadderFactory(Protocol)` at the `_arena_rows` seam. Existing callers use the current default lookup; the iOS ranking adapter supplies a request-local implementation without changing legacy routing or the reply contract.
- **Liskov Substitution (L):** The `Ladder` object structurally satisfies the ladder-view protocol used by `_arena_rows` and the ranking adapter (`enabled`, week boundaries, `rank_of`, and `ranking_entries`). Returning a fresh list from `standings()` preserves its current mutable-list contract while internal consumers use the immutable tuple.
- **Interface Segregation (I):** The factory protocol exposes only `for_model(data, model)` and the ladder-view protocol exposes only the fields and methods needed for Arena projection. Neither exposes save, filesystem, network, campaign mutation, or asset preparation operations.
- **Dependency Inversion (D):** `_arena_rows()` depends on the protocol rather than constructing a second concrete `Ladder` when a provider is supplied. The iOS command adapter supplies its policy-backed factory; tests can inject a deterministic serial oracle or call counter. `Ladder` keeps its existing clock and data dependencies and needs no new package.

### Cache, Concurrency & Compatibility Invariants

- Cache ownership is one `Ladder` instance and one `_StandingsSnapshot`; changing own score replaces the snapshot. A fresh request builds a fresh ladder, so root, profile, campaign state, prepared-content generation, and replay time cannot cross the boundary. There is no global cache or TTL.
- `Handler.do_POST` keeps the existing `STATE_LOCK`; this request-local cache requires no additional synchronization. Parallel host calls continue to serialize at the existing handler lock. Cache storage is bounded to at most one peer-row tuple (200 peers plus the player's inserted row for the measured workload).
- The score comparison, stable tie-break (`points` descending then friend ID), insertion of the player's own row, top-100 projection, season selection, and user field formatting stay unchanged. `standings()` retains its list return type. Legacy profile and Android/browser callers use their existing default path.
- Error paths keep the existing behavior: invalid season/term, corrupt campaign data, missing masters, or missing season do not repair state or publish a successful write. Read-only ranking never calls save or publishes a mutated player.
- Native request envelopes, encrypted reply fields, JSON keys, packed ranking rows, and the canonical serializer/encryptor remain in place. Path containment and asset-byte behavior are unaffected.

### Alternatives considered

- **Leave both calculations independent:** simplest, but preserves two full peer scans and two target-table builds measured on the current path.
- **Cache on a module or class:** rejected because the result depends on campaign state, replay week/time, profile, and bound data root; it adds invalidation and concurrency hazards for no cross-request requirement.
- **Reuse only the `Directory` or `targets`:** incomplete because current code creates two ladders and still sorts and calculates points twice.
- **Cache a mutable list:** rejected because one consumer could mutate rows observed by the other; the frozen tuple keeps the internal snapshot immutable while preserving the outward list API.

## Risks / Trade-offs

- **Stale results if the snapshot escapes its ladder** → Keep the snapshot private and replace it on score change; construct the provider inside `ranking()` and discard it when the request returns.
- **Added copy cost to preserve `standings()` compatibility** → Have internal rank/entry methods consume the tuple directly; return a list copy only for callers of the existing public list method.
- **Changed error ordering or legacy call behavior** → Use a lazy optional factory only in the iOS ranking path; verify season-missing and invalid-input cases plus the legacy Arena action suite.
- **Host measurements may not predict device results** → After implementation, validate the Arena flow on a physical iPhone when the campaign makes it available. The current device acceptance record keeps Arena story-locked; host timing is not device acceptance.

## Migration Plan

No data migration or feature flag is needed. Apply the internal reuse in the Python modules, run the BDD and regression suites plus the paired benchmark, then perform manual physical-iPhone validation when Arena is available. Rollback is reverting the implementation change; save data and wire contracts do not change.
