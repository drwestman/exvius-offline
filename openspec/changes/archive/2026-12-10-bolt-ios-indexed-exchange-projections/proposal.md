# Proposal

## Why

On the native iOS gameplay server, every login/user-info refresh (`X07iYtp5` `GetUserInfoRequest`), town/event store check (`3VS1Bhmf`), Trust Coin exchange request, and Exchange Shop screen open or purchase (`6nTcSp4R` `GachaSelectEntryRequest`, `W58vo4Hp` `GachaSelectExchangeExeRequest`) evaluates replay exchange eligibility inside `capture_server.Handler._handle()` while holding the single canonical `STATE_LOCK`. Across five fresh Python 3.12.13 processes against read-only `source/out/browser-data` and a disposable progressed iOS campaign (302 units, 301 inventory items including an event currency, 706 medal stores / 10,465 products, 231 exchange details / 2,832 offers), warm per-worker medians measured **30.57 ms** for `reply_pipeline(X07iYtp5)` (the slowest pipeline reply), **20.27 ms** for `exvius_actions_shops.archived_store_schedules()` alone (66% of `X07iYtp5`), **24.93 ms** for `variable_store_check()`, **10.25 ms** for `shop_exchange_list()`, **28.95 ms** (5.61 MiB `tracemalloc` peak) for `exvius_shop_catalogue.entry()`, and **29.34 ms** (4.05 MiB `tracemalloc` peak) for a single-product `exvius_shop_catalogue.purchase()` lookup. These are host-side projection measurements, not encrypted HTTP or physical-iPhone timings.

Separate `cProfile` and inventory-scaling probes identified four compounding causes in the shared exchange-eligibility path:
1. `ExchangePolicy.held()` linearly scans `player.data['inventory']['items']` on every currency check — **701 full scans per `archived_store_schedules()` call** (~62% of its profiled time), causing latency to grow linearly with inventory size (**8.87 ms** at 1 item → **20.45 ms** at 301 items → **31.91 ms** at 601 items).
2. `exvius_actions_shops._replay_policy()` calls `revival_exchanges.policy()` → `revival_events.plan()`, running `event_calendar.select()` over the full Vortex event catalogue (~25% of `archived_store_schedules()`), even though none of its four callers (`archived_store_schedules`, `medal_exchange`, `shop_exchange_list`, `shop_exchange_item`) read Vortex events; additionally, `ExchangePolicy.merchant_open()` re-evaluates `SummonPlan.ids` (rebuilding `tuple(dict.fromkeys(...))`) 706 times per call, and `_replay_merchant_open()` eagerly parses all 10,465 product reward strings before checking whether the merchant is open.
3. `ExchangePolicy.filter_catalogue()` invokes `copy.deepcopy` **136,887 times per call** (~65% of `entry()`) to clone 224 flat detail dicts, 2,699 flat product dicts, and 2,699 nested offer dicts, and rescans all kept offers for every event-shop detail/product row (`O(|shown_products| × |kept|)`).
4. `exvius_shop_catalogue.entry()` copies 2,699 offer dicts it never mutates, `exvius_shop_catalogue.labels()` runs full `catalogue()` just to test `pid` membership, and `exvius_shop_catalogue._purchase()` rebuilds and deep-copies the entire filtered catalogue just to authorize one requested `pid`.

The affected native execution paths are:
- `source/exvius/macos_ios_server.py start` → `ios_server.cli` → `ios_server.service.Service.start()` → `ios_server.hosting.Gameplay.start()` → `ios_server.engine.Engine.initialize(prepared=True)` → `ios_server.game_http.handler()` → `capture_server.Handler.do_POST()` / `_handle()` under `STATE_LOCK` → `ffbe_pipeline.reply_pipeline()` → `ffbe_player.serve_lapis_shop()` → `exvius_actions_shops.archived_store_schedules()` → `revival_exchanges`.
- `capture_server.Handler._handle()` under `STATE_LOCK` → `ffbe_pipeline.reply_pipeline()` → `exvius_actions.serve_actions()` → `exvius_actions_shops` (`variable_store_check`, `medal_exchange`, `shop_exchange_list`, `shop_exchange_item`) and `exvius_gacha_select` (`entry`, `shop_purchase`) → `exvius_shop_catalogue` (`entry`, `purchase`, `labels`, `catalogue`) → `revival_exchanges`.
- Read-only CLI preview path: `source/exvius/macos_ios_server.py rotation` → `ios_server.queries.rotation()` → `revival_exchanges.policy(selected, events=events).describe()`.

*(Note: `openspec/config.yaml` contains stale auto-detected `Tech stack: Rust` metadata; verified source is Python 3.12 under `source/ios_server/` and `source/server/`.)*

## What Changes

- **Request-local balance indexing and interface-segregated policies (`source/server/revival_exchanges.py`):**
  - Introduce narrow `typing.Protocol` interfaces (`RewardEligibilityPolicy`, `MerchantEligibilityPolicy`, `ExchangeCataloguePolicy`) and a request-local `InventoryBalances` index aggregated once per policy construction from `player.data['inventory']['items']` (never cached across requests).
  - Add a frozen `MerchantPolicy` and factory `merchant_policy(data, now=None, *, summons=None)` backed by `revival_summons.plan(data, now)` (omitting `revival_events.plan()`), precomputing request-local `frozenset` summon IDs, cutoff date, and `O(1)` held balances.
  - Keep `ExchangePolicy(data, events)` and `policy(data, now=None, *, events=None)` backward-compatible while composing `MerchantPolicy`, caching `events.areas` on the request-local instance, adding `offer_allowed(offer)` and `eligible_offer_ids(offers)`, pre-indexing `event_areas` per `detail_id` in one `O(|kept|)` pass, replacing recursive `copy.deepcopy` on flat detail/product rows with flat-row copies (with `copy.deepcopy` fallback for any nested value), and exposing `project_catalogue(raw, *, copy_offers=True)` while keeping `filter_catalogue(raw)` as the full-copy public contract.
- **Pre-indexed static merchant store metadata (`source/server/exvius_actions_shops.py`):**
  - Route `_replay_policy()` through `revival_exchanges.merchant_policy(State.player.data)` since none of its four callers (`archived_store_schedules`, `medal_exchange`, `shop_exchange_list`, `shop_exchange_item`) consume Vortex events.
  - Replace the per-call reward-string parsing and currency-set reconstruction in `_replay_merchant_open()` with frozen `IndexedMerchantStore` DTOs built once inside `@lru_cache(maxsize=1) _replay_stores()` over the static master tables (`F_GACHA_STORE_MST`, `F_STORE_ITEM_MST`, `F_MEDAL_EXCHANGE_MST`), short-circuiting `replay.merchant_open(...)` before checking product unit eligibility and preserving exact empty-store (`False`) semantics.
- **Targeted catalogue projections and single-PID purchase lookup (`source/server/exvius_shop_catalogue.py`):**
  - Keep `catalogue()` calling `policy(...).filter_catalogue(_catalogue())` as the backward-compatible public API and serial oracle.
  - Route `entry()` through `project_catalogue(_catalogue(), copy_offers=False)` (avoiding 2,699 unused offer deep-copies and redundant row re-copying on `ios-revival`).
  - Route `labels()` through `eligible_offer_ids(_catalogue()[2])` without cloning details, products, or offers.
  - Route `_purchase()` on `ios-revival` through direct `_catalogue()[2].get(pid)` lookup + single-offer authorization (`merchant_policy` when `event_areas is None`, `policy` when `event_areas is not None`), preserving `shops._catalogue` test seams, atomic refusal, and stock receipts.
- **Targeted unit/BDD coverage (`source/exvius/test_ios_events.py`, `source/exvius/test_ios_deals.py`):**
  - Add parity tests comparing indexed projections against the unoptimized/serial oracle across anchored/unanchored, active/closed event shops, leftover currencies, duplicate inventory rows, empty medal stores, unreleased units, NV select tickets, mutation isolation, concurrent reads, and legacy profile isolation.

This optimization is purely internal. Native encrypted wire bytes, exchange IDs/prices/limits/labels, historical unit eligibility, leftover-currency windows, atomic purchase staging, save transactions, gameplay RNG, CLI JSON outputs, and legacy Android/browser behavior remain unchanged. No external dependency is added.

## Capabilities

### New Capabilities

### Modified Capabilities

## Impact

- **End-to-end production paths:**
  - `source/exvius/macos_ios_server.py` → `source/ios_server/service.py` → `source/ios_server/hosting.py` → `source/ios_server/engine.py` → `source/ios_server/game_http.py` → `source/server/capture_server.py` → `source/server/ffbe_pipeline.py` → `source/server/ffbe_player.py` / `source/server/exvius_actions.py` / `source/server/exvius_gacha_select.py` → `source/server/exvius_actions_shops.py`, `source/server/exvius_shop_catalogue.py`, `source/server/revival_exchanges.py`.
  - `source/exvius/macos_ios_server.py rotation` → `source/ios_server/queries.py` → `source/server/revival_exchanges.py`.
- **Planned production files:** `source/server/revival_exchanges.py`, `source/server/exvius_actions_shops.py`, `source/server/exvius_shop_catalogue.py`.
- **Planned test files:** `source/exvius/test_ios_events.py`, `source/exvius/test_ios_deals.py`, plus regression runs of `source/exvius/test_ios_server.py`, `source/exvius/test_ios_native_labels.py`, `source/exvius/test_ios_summons.py`, `source/exvius/test_events.py`, `source/exvius/test_event_calendar.py`, and `source/exvius/test_local_game.py`.
- **Measured baseline workload (5 fresh Python 3.12.13 processes × 15 warm reps/worker = 75 warm samples; read-only `source/out/browser-data`; disposable progressed iOS save with 302 units and 301 inventory items including Skeleton Key; clock pinned to `2026-12-10T12:00:00Z`):**
  - `reply_pipeline(X07iYtp5)`: **30.57 ms** warm per-worker median (30.34–31.09 ms; all samples 29.93–50.70 ms); **1.77 MiB** warm `tracemalloc` peak.
  - `exvius_actions_shops.archived_store_schedules()`: **757.76 ms** cold median (751.52–773.10 ms); **20.27 ms** warm per-worker median (20.11–20.59 ms; all samples 19.90–21.12 ms); **0.73 MiB** warm `tracemalloc` peak.
  - `exvius_actions_shops.variable_store_check({}, {})`: **24.93 ms** warm per-worker median (24.82–25.38 ms).
  - `exvius_actions_shops.shop_exchange_list({}, {})`: **10.25 ms** warm per-worker median (10.19–10.37 ms).
  - `exvius_shop_catalogue.entry({}, {})`: **73.22 ms** cold median (71.84–76.80 ms); **28.95 ms** warm per-worker median (28.82–29.27 ms); **5.61 MiB** warm `tracemalloc` peak.
  - `exvius_shop_catalogue.catalogue()`: **24.37 ms** warm per-worker median (24.19–24.59 ms).
  - `exvius_shop_catalogue.labels()`: **24.45 ms** warm per-worker median (24.32–24.77 ms).
  - `exvius_shop_catalogue.purchase()` (single-PID lookup): **29.34 ms** warm per-worker median (29.10–29.57 ms); **4.05 MiB** warm `tracemalloc` peak.
- **Falsifiable implementation targets (targets, not measured post-change gains):**
  - `exvius_actions_shops.archived_store_schedules()`: warm per-worker median at least **75% below** paired baseline and **≤4.5 ms**; inventory-scaling delta from 1 to 601 items **≤1.5 ms** (vs. +23.04 ms baseline).
  - `reply_pipeline(X07iYtp5)`: warm per-worker median at least **45% below** paired baseline and **≤15.5 ms**.
  - `exvius_actions_shops.variable_store_check({}, {})`: warm per-worker median at least **60% below** paired baseline and **≤9.5 ms**.
  - `exvius_shop_catalogue.entry({}, {})`: warm per-worker median at least **60% below** paired baseline and **≤11.0 ms**; warm `tracemalloc` peak **≤2.9 MiB**.
  - `exvius_shop_catalogue.purchase()` (single-PID lookup): warm per-worker median at least **75% below** paired baseline and **≤6.5 ms** (and **≤2.5 ms** for unknown or non-event PIDs); warm `tracemalloc` peak **≤1.0 MiB**.
  - `exvius_shop_catalogue.labels()`: warm per-worker median at least **65% below** paired baseline and **≤8.0 ms**.
  - `exvius_actions_shops.shop_exchange_list({}, {})`: warm per-worker median at least **20% below** paired baseline and **≤8.0 ms**.
  - Cold first-call medians (`archived_store_schedules`, `shop_catalogue.entry`): **≤1.05×** paired baseline.
  - Exact output parity against the serial oracle, zero mutation of cached `_catalogue()` / `_replay_stores()` / `State.replies` / campaign state on queries, and zero engine imports added to `revival_exchanges.py` or `ios_server/queries.py`.
- **Non-goals:** do not introduce any cross-request cache of player inventory, replay calendar, or eligibility decisions; do not alter `STATE_LOCK`, `PIPELINE` order, atomic purchase staging (`@_action`), save persistence, `exchange_catalogue.build_catalogue()`, legacy profile behavior, prepared asset formats, or CLI JSON contracts.
