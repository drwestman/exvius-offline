# Proposal

## Why

A disposable native-profile `RbRankingRequest` with 200 synthetic peers measured a 14.48 ms median for the first query after Arena entry and a 14.30 ms median across warm repeats; a fresh ranking request constructs two `Ladder` objects and evaluates the same 200-peer standings twice. This affects the iOS gameplay projection path and is a meaningful, contained hotspot under the existing state lock.

## What Changes

- Reuse one request-scoped Arena ladder and its immutable standings result for the user's rank and returned ranking rows.
- Keep the cached result bounded to the request and keyed by the user's score; retain fresh ladder construction for every request so campaign state and time cannot leak across queries.
- Add BDD coverage for response parity, read-only state, request isolation, concurrent calls under the existing lock, and failure behavior.
- Keep transport, encrypted JSON, ranking order, legacy profile behavior, and save semantics unchanged.

## Capabilities

### New Capabilities

### Modified Capabilities

<!-- Internal computation reuse only; observable requirements remain unchanged. -->

## Impact

- Production path: `source/exvius/macos_ios_server.py` → `source/ios_server/cli.py` → `source/ios_server/service.py` → `source/ios_server/hosting.py::Gameplay.start` (`source/ios_server/engine.py::Engine.initialize` + `source/ios_server/game_http.py::handler`) → `source/server/capture_server.py::Handler.do_POST` → `source/server/ffbe_pipeline.py` → `source/server/exvius_actions_arena.py::rb_ranking` → `source/server/revival_arena_commands.py::ranking` → `source/server/revival_arena.py::Ladder`.
- Expected implementation seam: `Ladder` and the iOS profile adapter in `revival_arena_commands.py`; regression coverage in `source/exvius/test_ios_arena.py` and `source/exvius/test_actions_arena.py`.
- No public API, JSON, save format, dependency, or spec-level requirement changes. Android/browser callers retain their current behavior; legacy profile gets no shared cross-request cache.
- Success targets for implementation: at least 20% lower median latency for the same warm ranking workload (≤11.4 ms) and first post-entry query (≤11.5 ms), with exact decrypted reply parity and unchanged player/save/RNG state. These are targets, not measured gains.
- Non-goals: changing ranking policy, standings eligibility, scoring, campaign time, engine initialization, prepared asset behavior, request persistence, or the physical iPhone setup.
