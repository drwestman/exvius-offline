# Proposal

## Why

Every native iOS launch, post-battle re-login (`lEHBdOEf` `GetBackgroundDownloadInfoRequest` → `75fYdNxq` `InitializeRequest` → `X07iYtp5` `GetUserInfoRequest`), and world/Vortex refresh (`6H1R9WID` `RoutineWorldUpdateRequest`) runs `ffbe_pipeline.reply_pipeline()` while holding the canonical `STATE_LOCK`. Across seven fresh Python 3.12 workers against a disposable initialized campaign with read-only `source/out/browser-data` and a 364-table `PreparedTables` fixture bound, one warm four-request login and world cycle measured a **79.971 ms** per-worker median (`lEHBdOEf` 23.886 ms, `75fYdNxq` 11.123 ms, `X07iYtp5` 16.761 ms, `6H1R9WID` 28.133 ms). Separate `cProfile` attribution showed that `copy.deepcopy` accounts for 83.9% of `lEHBdOEf`, 78.6% of `75fYdNxq`, 45.1% of `X07iYtp5`, and 75.9% of `6H1R9WID` because six single-group response projections each deep-copy the entire 375 KB–1.14 MB accumulated reply dictionary to modify only one top-level group (`0xkoNP8U`, `8J1R5PXG`, `J3pAG0I5`, `F2pYJGt5`, or `c1qYg84Q`). This is a host-side pipeline measurement, not an encrypted HTTP or physical-iPhone timing.

The affected native execution path is `source/exvius/macos_ios_server.py start` → `ios_server.cli` → `ios_server.service.Service.start()` → `ios_server.hosting.Gameplay.start()` → `ios_server.engine.Engine.initialize(prepared=True)` → `ios_server.game_http.handler()` → `capture_server.Handler.do_POST()` / `_handle()` under `STATE_LOCK` → `ffbe_pipeline.reply_pipeline()` → `ffbe_player.serve_diamonds()`, `ffbe_player.serve_favourite_info()`, `ffbe_battle.serve_version_table()` → `ios_server.preparation.PreparedTables.project_versions()`, `ffbe_player.serve_event_gate()` → `exvius_events.native_gate_dates()`, `revival_events.EventPlan.gate_windows()` / `exvius_events.apply_availability()`, `ffbe_player.serve_switches()`, and `ffbe_player._publish_reward_schedules()`.

## What Changes

- Introduce a small, stateless, stdlib-only copy-on-write projection helper (`source/server/reply_projection.py`) defining a narrow `GroupCloner` protocol, a default `TargetedGroupCloner` that shallow-copies the outer reply dictionary and clones only the targeted group rows (falling back to `copy.deepcopy` for any row containing nested mutable values), and a `DeepCopyGroupCloner` reference oracle for parity tests.
- Replace whole-reply `copy.deepcopy(spec)` calls in the targeted single-group projections with targeted group cloning:
  - `source/server/exvius_events.py`: `native_gate_dates()` (skip copying when no digit timestamps require conversion) and `apply_availability()`.
  - `source/server/revival_events.py`: `EventPlan.gate_windows()`.
  - `source/server/ffbe_player.py`: `serve_switches()` (aligning line 931 with lines 908/917), `serve_diamonds()`, and `serve_favourite_info()`.
  - `source/ios_server/preparation.py`: `PreparedTables.project_versions()`.
- Fix the latent in-place mutation in `source/server/ffbe_player.py:_publish_reward_schedules()` (both the `reward_ids` branch and `spec.setdefault('jBL5XNf6', []).extend(...)`) so both the outer `spec` and `jBL5XNf6` are copied before update, returning the updated `spec` and capturing it in `serve_event_gate()` rather than relying on an upstream whole-spec `copy.deepcopy`.
- Add focused unit and BDD coverage for oracle parity against `DeepCopyGroupCloner`, `State.replies` template immutability across repeated and concurrent projections, nested-value fallback safety, legacy-profile preservation, and read-only query isolation (no writes, no network, no engine imports added to diagnostic paths).

This optimization is purely internal. Native encrypted wire bytes, advertised table versions, event gate dates, switch containers, reward schedules, campaign state, save transactions, gameplay RNG, CLI JSON contracts, and legacy Android/browser behavior remain unchanged. No external dependency is added.

## Capabilities

### New Capabilities

### Modified Capabilities

## Impact

- **End-to-end production path:** `source/exvius/macos_ios_server.py` → `source/ios_server/service.py` → `source/ios_server/hosting.py` → `source/ios_server/engine.py` → `source/ios_server/game_http.py` → `source/server/capture_server.py` → `source/server/ffbe_pipeline.py` → `source/server/ffbe_player.py`, `source/server/exvius_events.py`, `source/server/revival_events.py`, `source/server/ffbe_battle.py`, `source/ios_server/preparation.py`.
- **Planned production files:** new `source/server/reply_projection.py`; edits to `source/server/exvius_events.py`, `source/server/revival_events.py`, `source/server/ffbe_player.py`, and `source/ios_server/preparation.py`.
- **Planned test files:** `source/exvius/test_ios_events.py`, `source/exvius/test_ios_preparation.py`, `source/exvius/test_ios_full_tables.py`, `source/exvius/test_ios_server.py`, plus legacy regression verification via `source/exvius/test_events.py`, `source/exvius/test_event_calendar.py`, and `source/exvius/test_local_game.py`.
- **Measured baseline workload (7 fresh Python 3.12.13 processes × 15 warm repeats/worker = 105 warm samples per endpoint; read-only `source/out/browser-data`; disposable initialized save; 364-table `PreparedTables` bound):**
  - Combined 4-request warm cycle (`lEHBdOEf` + `75fYdNxq` + `X07iYtp5` + `6H1R9WID`): **79.971 ms** per-worker median (79.531–80.348 ms).
  - `lEHBdOEf` (824,101 B, 1,267 gate rows, 3 switch rows): **149.311 ms** cold median (148.233–151.580 ms); **23.886 ms** warm per-worker median (23.732–24.057 ms); **4,176,163 B** warm `tracemalloc` peak.
  - `75fYdNxq` (383,136 B, 366 version rows, 2 switch rows): **11.123 ms** warm per-worker median (11.040–11.267 ms); **1,727,641 B** warm `tracemalloc` peak.
  - `X07iYtp5` (375,518 B, 33 groups): **16.761 ms** warm per-worker median (16.751–16.914 ms); **1,920,726 B** warm `tracemalloc` peak.
  - `6H1R9WID` (1,140,081 B, 1,267 gate rows, 31 groups): **28.133 ms** warm per-worker median (27.955–28.355 ms); **4,738,722 B** warm `tracemalloc` peak.
- **Falsifiable implementation targets (targets, not measured post-change gains):**
  - Combined 4-request warm cycle per-worker median: at least **40% below** paired remeasured baseline and **≤48.0 ms**.
  - `lEHBdOEf`: warm per-worker median at least **55% below** paired baseline and **≤10.5 ms**; cold median **≤1.05×** paired baseline; warm `tracemalloc` peak **≤2.8 MB**.
  - `75fYdNxq` (with 364-table `PreparedTables` bound): warm per-worker median at least **45% below** paired baseline and **≤6.0 ms**; warm `tracemalloc` peak **≤1.2 MB**.
  - `6H1R9WID`: warm per-worker median at least **45% below** paired baseline and **≤15.0 ms**; warm `tracemalloc` peak **≤3.8 MB**.
  - `X07iYtp5`: warm per-worker median at least **10% below** paired baseline and **≤15.0 ms**; warm `tracemalloc` peak **≤1.4 MB**.
  - Zero `State.replies` mutation, zero save/disk/network side effects on warm read-only projections, and exact JSON parity with `DeepCopyGroupCloner` across both `ios-revival` and `legacy` profiles.
- **Non-goals:** do not introduce any cross-request reply cache, remove `STATE_LOCK`, change `PIPELINE` step ordering or `PIPELINE_EDGES`, alter `serve_lapis_shop` or `revival_economy` transaction staging, modify prepared asset formats or CLI contracts, or change gameplay/economy/save rules.
