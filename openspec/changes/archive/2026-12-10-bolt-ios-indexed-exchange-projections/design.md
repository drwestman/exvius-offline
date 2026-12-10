# Design

## Context

See [proposal.md](proposal.md) for the problem statement and affected execution paths. This design documents the verified baseline, CQRS boundaries, SOLID structure, and invariants for optimizing iOS replay exchange eligibility and catalogue projections across `source/server/revival_exchanges.py`, `source/server/exvius_actions_shops.py`, and `source/server/exvius_shop_catalogue.py`.

### Baseline Environment & Workload

- **Interpreter:** `.venv-ios/bin/python -B` (Python 3.12.13 on macOS arm64; read-only against `source/out/browser-data`, disposable `/tmp` private runtime root and save slot).
- **Workload:** Disposable initialized `ios-revival` campaign with `anchor_utc` set to `2024-06-01T00:00:00Z` (NV era), 302 roster units, 301 inventory items (including the Skeleton Key event currency `20:1209000838` to exercise active event-exchange windows alongside 299 ordinary items), 150 equipment, and 150 materia; pinned clock `revival_summons.clock = 2026-12-10T12:00:00Z` for deterministic replay windows across dates.
- **Static corpus size (`source/out/browser-data`):** 706 medal stores (`F_GACHA_STORE_MST`) containing 10,465 linked type-50 products (`F_STORE_ITEM_MST` / `F_MEDAL_EXCHANGE_MST`: 441 stores with at least one non-unit product, 263 unit-only stores, 2 empty stores with 0 products, 0 malformed reward rows); 231 exchange details / 2,832 products / 2,832 offers in `exvius_shop_catalogue._catalogue()` (filtering to 33 open medal stores and 224 exchange details / 2,699 products at the pinned timestamp).
- **Cache conditions:**
  - *Cold:* application-cache-cold (first call inside each fresh Python process after `Engine.initialize(prepared=False)`) with OS filesystem page cache warm.
  - *Warm:* 15 warm repetitions per worker after a warmup call across 5 fresh Python processes (75 warm samples per operation).
  - *Memory & profiling:* measured in separate dedicated passes (`tracemalloc` single warm call; `cProfile` 10× warm calls) so instrumentation does not inflate wall-clock latency.

### Measured Baseline Results

| Operation | Cache State | Median | Worker Median Range / All-Sample Range | Warm `tracemalloc` Peak (Retained) |
|---|---|---:|---|---:|
| `archived_store_schedules()` | Cold (5 workers) | **757.76 ms** | 751.52–773.10 ms | — |
| `exvius_shop_catalogue.entry({}, {})` | Cold (5 workers) | **73.22 ms** | 71.84–76.80 ms | — |
| `reply_pipeline(X07iYtp5)` | Warm (5×15) | **30.57 ms** | 30.34–31.09 ms / 29.93–50.70 ms | 1,859,694 B / 1.77 MiB (1.77 MiB) |
| `exvius_actions_shops.archived_store_schedules()` | Warm (5×15) | **20.27 ms** | 20.11–20.59 ms / 19.90–21.12 ms | 768,505 B / 0.73 MiB (0.29 MiB) |
| `exvius_actions_shops.variable_store_check({}, {})` | Warm (5×15) | **24.93 ms** | 24.82–25.38 ms / 24.53–43.42 ms | — |
| `exvius_actions_shops.shop_exchange_list({}, {})` | Warm (5×15) | **10.25 ms** | 10.19–10.37 ms / 10.07–11.05 ms | — |
| `exvius_shop_catalogue.entry({}, {})` | Warm (5×15) | **28.95 ms** | 28.82–29.27 ms / 28.39–46.08 ms | 5,878,593 B / 5.61 MiB (2.88 MiB) |
| `exvius_shop_catalogue.catalogue()` (oracle) | Warm (5×15) | **24.37 ms** | 24.19–24.59 ms / 23.85–41.82 ms | — |
| `exvius_shop_catalogue.labels()` | Warm (5×15) | **24.45 ms** | 24.32–24.77 ms / 24.00–45.00 ms | — |
| `exvius_shop_catalogue.purchase()` (single-PID lookup) | Warm (5×15) | **29.34 ms** | 29.10–29.57 ms / 28.83–47.03 ms | 4,251,227 B / 4.05 MiB (1.16 MiB) |

**Inventory-size scaling (single warm process, 15 reps per size):**

| Inventory Items (`inventory.items`) | `archived_store_schedules()` Warm Median | `exvius_shop_catalogue.entry()` Warm Median |
|---:|---:|---:|
| 1 | 8.87 ms | 23.79 ms |
| 151 | 14.71 ms | 24.83 ms |
| 301 | 20.45 ms | 25.70 ms |
| 601 | 31.91 ms | 27.48 ms |

**Separate 10× `cProfile` attribution:**
- `archived_store_schedules()` (585 ms / 10 calls): `ExchangePolicy.held()` accounts for **363 ms (62.1%)** across 7,010 linear `inventory.items` scans (701/call); `_replay_policy()` → `revival_events.plan()` accounts for **145 ms (24.8%)**, including 70 ms in `event_calendar.select()` that is never read by any caller in `exvius_actions_shops.py`; the remaining overhead is `_replay_merchant_open()` rebuilding `currencies` and reward dicts and re-evaluating `SummonPlan.ids` across 706 stores.
- `exvius_shop_catalogue.entry()` (1,129 ms / 10 calls): `ExchangePolicy.filter_catalogue()` accounts for **813 ms (72.0%)**, dominated by **1,368,870 calls to `copy.deepcopy`** (136,887/call, **735 ms / 65.1%**) across 224 flat detail rows, 2,699 flat product rows, and 2,699 nested offer dicts, plus `revival_events.plan()` (**146 ms**) and per-row `kept.values()` scans for event-shop windows.

**Measurement caveats:**
- Traced Python allocations (`tracemalloc`) measure Python heap allocations during the call, not OS process RSS.
- All timings measure host-side Python execution inside `reply_pipeline` / action handlers (the work performed while holding `STATE_LOCK`); they exclude HTTP parsing, AES request decryption/response encryption, TLS, Wi-Fi RTT, and iPhone client UI rendering. A host projection speedup lowers `STATE_LOCK` hold time and server CPU overhead, which is not equivalent to an equal percentage end-to-end iPhone frame-time speedup.

### Reproducible Baseline Command

```sh
.venv-ios/bin/python -B -c "
import json, statistics, subprocess, sys

WORKER = r'''
import json, statistics, sys, tempfile, time, tracemalloc
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = ['source', 'source/server']
from ios_server.config import Configuration
from ios_server.engine import Engine

FIXED_NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
mode = sys.argv[1]

with tempfile.TemporaryDirectory(prefix='bolt-exch-worker-') as tmp:
    cfg = Configuration(Path(tmp), Path('source/out/browser-data').resolve())
    eng = Engine(cfg, prepared=False)
    srv = eng.initialize()
    eng.initialize_campaign()
    p = srv.State.player
    p.data['ios_revival']['anchor_utc'] = '2024-06-01T00:00:00Z'
    base_unit = dict(p.data['roster'][0])
    for i in range(300):
        u = dict(base_unit); u['uid'] = 900000 + i; u['instance_id'] = str(900000 + i); u['level'] = 80
        p.data['roster'].append(u)
    import revival_exchanges, revival_summons, exvius_actions_shops, exvius_shop_catalogue
    from ffbe_pipeline import reply_pipeline
    items = p.data.setdefault('inventory', {}).setdefault('items', [])
    for s in revival_exchanges.event_shops():
        items.append({'item_type': s['currency'][0], 'item_id': str(s['currency'][1]), 'count': 10})
    for i in range(299):
        items.append({'item_type': 20, 'item_id': str(106200000 + i), 'count': 5})
    p.data['inventory']['equipment'] = [{'item_id': str(301000100 + i), 'count': 2} for i in range(150)]
    p.data['inventory']['materia'] = [{'item_id': str(504000100 + i), 'count': 2} for i in range(150)]
    p.save(str(cfg.state_file))
    saved_before = cfg.state_file.read_bytes()

    ops = {
        'archived_store_schedules': exvius_actions_shops.archived_store_schedules,
        'variable_store_check': lambda: exvius_actions_shops.variable_store_check({}, {}),
        'shop_exchange_list': lambda: exvius_actions_shops.shop_exchange_list({}, {}),
        'shop_catalogue_entry': lambda: exvius_shop_catalogue.entry({}, {}),
        'shop_catalogue_oracle': exvius_shop_catalogue.catalogue,
        'shop_catalogue_labels': exvius_shop_catalogue.labels,
        'shop_catalogue_purchase_lookup': lambda: exvius_shop_catalogue.purchase(
            {}, {'4mrD6JuA': [{'jPV7Xc4N': '999999999', 'Qy5EvcK1': '1'}]}),
        'reply_pipeline_X07iYtp5': lambda: reply_pipeline(
            srv.State.replies['X07iYtp5'], 'X07iYtp5', '{}', None, 'X07iYtp5'),
    }
    with patch.object(revival_summons, 'clock', return_value=FIXED_NOW):
        if mode == 'timing':
            cold = {}
            for k in ('archived_store_schedules', 'shop_catalogue_entry'):
                t0 = time.perf_counter(); ops[k](); cold[k] = (time.perf_counter() - t0) * 1000.0
            warm = {}
            for k, fn in ops.items():
                fn()
                samples = []
                for _ in range(15):
                    t0 = time.perf_counter(); fn(); samples.append((time.perf_counter() - t0) * 1000.0)
                warm[k] = {'median': statistics.median(samples), 'min': min(samples), 'max': max(samples)}
            assert cfg.state_file.read_bytes() == saved_before
            print(json.dumps({'cold': cold, 'warm': warm}))
        elif mode == 'memory':
            for fn in ops.values(): fn()
            mem = {}
            for k in ('archived_store_schedules', 'shop_catalogue_entry', 'shop_catalogue_purchase_lookup', 'reply_pipeline_X07iYtp5'):
                tracemalloc.start(); out = ops[k](); cur, peak = tracemalloc.get_traced_memory(); tracemalloc.stop(); del out
                mem[k] = {'peak_bytes': peak, 'retained_bytes': cur}
            print(json.dumps(mem))
    eng.close()
'''

workers = [json.loads(subprocess.run([sys.executable, '-B', '-c', WORKER, 'timing'],
           capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1]) for _ in range(5)]
for k in workers[0]['cold']:
    vals = [w['cold'][k] for w in workers]
    print(f'cold {k:34s} med={statistics.median(vals):7.2f} ms ({min(vals):.2f}-{max(vals):.2f})')
for k in workers[0]['warm']:
    meds = [w['warm'][k]['median'] for w in workers]
    print(f'warm {k:34s} med={statistics.median(meds):7.2f} ms ({min(meds):.2f}-{max(meds):.2f})')
mem = json.loads(subprocess.run([sys.executable, '-B', '-c', WORKER, 'memory'],
                 capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])
for k, v in mem.items():
    print(f'mem  {k:34s} peak={v[\"peak_bytes\"]/1024/1024:.2f} MiB retained={v[\"retained_bytes\"]/1024/1024:.2f} MiB')
"
```

### Target File Line Endings

All planned target files use **LF** endings (`source/server/revival_exchanges.py`, `source/server/exvius_actions_shops.py`, `source/server/exvius_shop_catalogue.py`, `source/exvius/test_ios_events.py`, `source/exvius/test_ios_deals.py`). Preserve LF endings on every edit.

### CQRS Boundaries

- **Read-only Query / Projection side (zero disk writes, zero network I/O, zero locks acquired, zero state mutation, zero engine imports added to `revival_exchanges.py` or `ios_server/queries.py`):**
  - `revival_exchanges.InventoryBalances`, `revival_exchanges.MerchantPolicy`, `revival_exchanges.ExchangePolicy`, `merchant_policy()`, `policy()`, `event_shops()` — pure read models over passed `data`, `now`, `summons`/`events`, and static JSON metadata. Never import `capture_server`, `ffbe_state`, or `player_state`, keeping `ios_server/queries.py:rotation()` strictly engine-import-free.
  - `exvius_actions_shops._replay_stores()`, `_replay_merchant_open()`, `archived_store_schedules()`, `variable_store_check()`, `shop_exchange_list()` — strictly read-only projections over cached static masters and current `State.player.data`.
  - `exvius_shop_catalogue.catalogue()`, `entry()`, `labels()` — strictly read-only projections; never mutate `_catalogue()` cached structures or `State.player.data`.
- **Command side (explicit state mutations under `STATE_LOCK` + atomic `@_action` staging/rollback):**
  - `exvius_actions_shops.medal_exchange()`, `exvius_actions_shops.shop_exchange_item()`, `exvius_shop_catalogue.purchase()` / `_purchase()` — continue to enforce `replay.anchored` / `read_anchor()`, validate eligibility before payment, stage and roll back via `@_action`, persist atomically via `save_state()`, and leave prior campaign state and save bytes untouched on refusal or failure.

## Goals / Non-Goals

**Goals:**
- Reduce warm `archived_store_schedules()` median by **≥75%** (to **≤4.5 ms**) and eliminate its linear inventory-size scaling (**≤1.5 ms** delta from 1 to 601 inventory items).
- Reduce warm `reply_pipeline(X07iYtp5)` median by **≥45%** (to **≤15.5 ms**), `variable_store_check()` by **≥60%** (to **≤9.5 ms**), and `shop_exchange_list()` by **≥20%** (to **≤8.0 ms**).
- Reduce warm `exvius_shop_catalogue.entry()` median by **≥60%** (to **≤11.0 ms**, `tracemalloc` peak **≤2.9 MiB**), `labels()` by **≥65%** (to **≤8.0 ms**), and `purchase()` single-PID lookup by **≥75%** (to **≤6.5 ms** overall / **≤2.5 ms** for unknown or non-event PIDs; `tracemalloc` peak **≤1.0 MiB**).
- Preserve cold first-call medians within **≤1.05×** paired baseline.
- Maintain 100% behavioral parity with the serial oracle across both `ios-revival` and `legacy` profiles.

**Non-Goals:**
- Cross-request caching of player balances, replay windows, active events, or filtered catalogues.
- Removing or narrowing `STATE_LOCK`, changing `PIPELINE` ordering, altering `exchange_catalogue.build_catalogue()`, changing save formats, or modifying prepared tables/banners/CLI schemas.
- Optimizing `revival_events.plan()` / `event_calendar.select()` itself (tracked independently; this change avoids calling it where Vortex events are unused and leaves Vortex selection untouched).

## Decisions

### Component & Data Flow

```mermaid
flowchart LR
    subgraph "Request-Scoped Gameplay & CLI Paths"
        X07["X07iYtp5 / variable_store_check / medal_exchange / shop_exchange_*"]
        CatEntry["exvius_shop_catalogue.entry / labels / catalogue"]
        CatBuy["exvius_shop_catalogue._purchase (single pid)"]
        Rot["ios_server.queries.rotation (no engine imports)"]
    end

    subgraph "Static Master Caches (immutable, process-local)"
        Stores["exvius_actions_shops._replay_stores() -> dict[str, IndexedMerchantStore]"]
        RawCat["exvius_shop_catalogue._catalogue() -> (details, products, offers)"]
    end

    subgraph "Request-Local Read Models (revival_exchanges.py, never cached)"
        Bal["InventoryBalances (O(1) lookup, built once/request)"]
        MP["MerchantPolicy (SummonPlan + frozenset ids + Bal)"]
        EP["ExchangePolicy (composes MerchantPolicy + EventPlan.areas)"]
    end

    X07 --> MP
    X07 --> Stores
    MP --> Bal
    CatEntry --> EP
    CatEntry --> RawCat
    CatBuy --> RawCat
    CatBuy -->|"event_areas is None"| MP
    CatBuy -->|"event_areas present"| EP
    Rot --> EP
    EP --> MP
```

### SOLID Mapping

| Principle | Concrete Module & Type Mapping |
|---|---|
| **Single Responsibility (S)** | `InventoryBalances` (`revival_exchanges.py`) owns single-pass inventory aggregation; `MerchantPolicy` owns summon-window & held-currency merchant/reward eligibility; `ExchangePolicy` owns event-aware exchange catalogue filtering/projection; `IndexedMerchantStore` (`exvius_actions_shops.py`) owns immutable static merchant-store metadata; `exvius_shop_catalogue.py` owns request-specific projections (`entry`, `labels`, targeted `_purchase`). |
| **Open/Closed (O)** | New exchange eligibility policies or alternate store-index sources can implement `MerchantEligibilityPolicy` / `ExchangeCataloguePolicy` without editing `_replay_merchant_open()` or `exvius_shop_catalogue` callers; `filter_catalogue()` remains closed for breaking signature changes while delegating to `project_catalogue(..., copy_offers=True)`. |
| **Liskov Substitution (L)** | `ExchangePolicy` satisfies `MerchantEligibilityPolicy` and `RewardEligibilityPolicy` identically to `MerchantPolicy` (composing it directly so `anchored`, `held`, `rewards_allowed`, and `merchant_open` share one implementation). `_replay_merchant_open()` supports both `MerchantPolicy` (via optional fast `unit_ids_allowed`) and any conforming `MerchantEligibilityPolicy` mock (falling back to `rewards_allowed(stock.product_rewards)`). |
| **Interface Segregation (I)** | Split eligibility into narrow `typing.Protocol` interfaces: `RewardEligibilityPolicy` (`anchored`, `rewards_allowed`), `MerchantEligibilityPolicy` (adds `held`, `merchant_open`), and `ExchangeCataloguePolicy` (adds `detail_open`, `offer_allowed`, `filter_catalogue`, `project_catalogue`, `eligible_offer_ids`, `describe`). Callers in `exvius_actions_shops.py` and non-event single-PID purchases depend only on `MerchantEligibilityPolicy`, eliminating their hidden dependency on `revival_events.EventPlan`. |
| **Dependency Inversion (D)** | `exvius_actions_shops._replay_merchant_open()` and `exvius_shop_catalogue` helpers accept/depend on the narrow `revival_exchanges` protocols and factories (`merchant_policy`, `policy`) rather than concrete `EventPlan` internals, preserving offline unit testability and `shops._catalogue` / `revival_summons.clock` injection seams. |

### Key Design Decisions & Alternatives

1. **Request-local `InventoryBalances` built once per policy instead of per-call linear scans or cross-request balance caches**
   - *Decision:* Build a lightweight `dict[tuple[str, str], int]` inside `InventoryBalances.from_player_data(data)` once when `MerchantPolicy` is constructed, summing `int(row['count'])` by `(str(row['item_type']), str(row['item_id']))`.
   - *Why:* Eliminates 701–2,832 linear scans of `inventory.items` per request while guaranteeing freshness across inventory grants/spends, save reloads, and profile isolation (zero cross-request cache state). Preserves exact aggregation when duplicate `(item_type, item_id)` rows exist.
   - *Alternative rejected:* Caching balances on `PlayerState` with dirty-flag invalidation. Rejected because `revival_exchanges.py` operates on plain `data: dict` (including read-only `queries.rotation` without `PlayerState`) and direct dict mutations in commands/tests could silently stale a cross-request cache.

2. **Segregate `MerchantPolicy` (`merchant_policy`) from `ExchangePolicy` (`policy`)**
   - *Decision:* `merchant_policy(data, now=None, *, summons=None)` calls `revival_summons.plan(data, now)` directly (no `revival_events.plan()`), precomputes `_summon_ids = frozenset(summons.ids)` once, `_cutoff = None if summons.finished else summons.window['to']`, and caches the reference to `revival_summons.unit_dates()`. `ExchangePolicy(data, events)` composes `MerchantPolicy(data, events.context['summons'])` and caches `_event_areas = events.areas` once on the request-local instance.
   - *Why:* `revival_events.plan()` literally obtains `context['summons']` from `revival_summons.plan(data, now)` via `revival_summons.event_context()`. None of `exvius_actions_shops`'s four callers (`archived_store_schedules`, `medal_exchange`, `shop_exchange_list`, `shop_exchange_item`) ever access `events.events` or `events.areas`. Skipping `event_calendar.select()` over ~766 Vortex events removes ~25% of `archived_store_schedules()` and ~22% of `shop_exchange_list()` with zero semantic change.
   - *Alternative rejected:* Memoizing `revival_events.plan()` by timestamp/state. Rejected because replay/event eligibility depends on campaign data, clock, and test monkeypatches (`events.catalogue`, `summons.clock`); caching it risks stale eligibility across rollovers.

3. **Pre-indexed frozen `IndexedMerchantStore` in `@lru_cache(maxsize=1) _replay_stores()` with short-circuit `merchant_open()`**
   - *Decision:* Transform `_replay_stores()` to return `dict[str, IndexedMerchantStore]` where each frozen DTO holds:
     - `banners: frozenset[str]`
     - `currencies: frozenset[str]`
     - `has_non_unit_product: bool` (True iff at least one linked product contains zero `kind == 10` entries)
     - `unit_reward_sets: tuple[tuple[str, ...], ...]` (distinct tuples of `kind == 10` unit IDs for unit-bearing products)
     - `product_rewards: tuple[tuple[dict[str, str], ...], ...]` (or lazily/compactly retained for fallback protocol mocks if needed, bounded to static master rows)
   - Inside `_replay_merchant_open(replay, store)`:
     1. Return `True` if `stock is None` (preserving existing behavior for non-gacha stores).
     2. Evaluate `if not replay.merchant_open(stock.banners, stock.currencies): return False` **first** (eliminating product-reward inspection for ~673 of 706 closed stores).
     3. If `stock.has_non_unit_product`: return `True` (at least one product has no unit rewards, so `all(int(r['kind']) != 10 ...)` is guaranteed `True`).
     4. Otherwise, if `not stock.unit_reward_sets`: return `False` (critical edge case: **2 of 706 stores in `source/out/browser-data` have zero type-50 products** and must evaluate to `False`, matching `any([]) == False`).
     5. Check `any(replay.unit_ids_allowed(uids) for uids in stock.unit_reward_sets)` (or `any(replay.rewards_allowed(...) ...)` for custom protocol fakes lacking `unit_ids_allowed`).
   - *Why:* Static master tables (`F_GACHA_STORE_MST`, `F_STORE_ITEM_MST`, `F_MEDAL_EXCHANGE_MST`) are already process-immutable and cached by `@lru_cache(maxsize=1) _rows` / `_table` / `_replay_stores`. Moving reward parsing into `_replay_stores()` eliminates 10,465 string splits + dict allocations per request, adds negligible static memory (<1.5 MiB bounded to the fixed master tables), and short-circuits ~95% of stores before inspecting products.
   - *Alternative rejected:* Only moving `merchant_open()` before reward parsing without pre-indexing `currencies`. Rejected because `currencies` is needed *before* `merchant_open()`, so per-call reconstruction across 10,465 products would still run on every closed store.

4. **Flat-row cloning, single-pass `event_areas` index, and targeted `exvius_shop_catalogue` projections**
   - *Decision:*
     - Add a small flat-dict cloner in `revival_exchanges.py` (matching `reply_projection._clone_row`: `dict(row)` when all values have scalar types `(str, int, float, bool, type(None))`, falling back to `copy.deepcopy(row)` otherwise) for `shown_details` and `shown_products`.
     - Build `areas_by_detail: dict[str, set[str]]` in a single pass while constructing `kept`, and precompute `window_by_detail: dict[str, tuple[str, str]]` once per active event `detail_id` (replacing the `O(|shown_products| × |kept|)` nested comprehension).
     - Add `project_catalogue(raw, *, copy_offers: bool = True)`:
       - `filter_catalogue(raw)` calls `project_catalogue(raw, copy_offers=True)` using a fast offer cloner (copying each offer dict, cloning its flat `rewards` dicts and `event_areas` list, with `deepcopy` fallback for unexpected nested values), preserving 100% caller-mutation isolation and exact parity for `exvius_shop_catalogue.catalogue()` and external callers.
       - `exvius_shop_catalogue.entry()` calls `project_catalogue(_catalogue(), copy_offers=False)` on `ios-revival` (skipping cloning 2,699 offer dicts since `entry()` only reads `offer['detail']` and `offer['monthly']`) and uses `shown_details` / `shown_products` directly without a second `[dict(row) for row in ...]` pass (retaining `[dict(row) for row in ...]` on `legacy`).
       - `exvius_shop_catalogue.labels()` calls `policy(...).eligible_offer_ids(_catalogue()[2])` on `ios-revival` (no detail/product/offer copying).
       - `exvius_shop_catalogue._purchase()` on `ios-revival` looks up `raw_offer = _catalogue()[2].get(pid)` directly: if `None`, declines immediately; if `raw_offer.get('event_areas') is None`, authorizes with `merchant_policy(State.player.data)` (`requires_currency` balance check + `rewards_allowed`); otherwise authorizes with `policy(State.player.data).offer_allowed(raw_offer)`. Never mutates `raw_offer` (its existing `rewards = [dict(row, count=row['count'] * quantity) ...]` already allocates fresh grant dicts).
   - *Why:* Eliminates ~136,887 `copy.deepcopy` calls per `entry()` / `purchase()` / `labels()` call and turns single-PID purchase validation from an `O(catalogue)` full-catalogue copy into an `O(1)` dictionary lookup + single-offer check.
   - *Alternative rejected:* Caching the filtered catalogue in `exvius_shop_catalogue`. Rejected because filtered visibility depends on player inventory (`requires_currency`, leftover event currency), replay anchor/clock, and active Vortex events; any cross-request cache would violate cache-correctness invariants.

### Cache, Concurrency & Compatibility Invariants

- **Cache ownership & bounds:**
  - `_replay_stores()` (`exvius_actions_shops.py`): `@lru_cache(maxsize=1)` over static process-bound master tables (`F_GACHA_STORE_MST`, `F_STORE_ITEM_MST`, `F_MEDAL_EXCHANGE_MST`). Immutable frozen DTOs only; bounded to one process-bound master corpus (selected before engine import; profile/root changes require a fresh process). Zero player, campaign, or clock data stored.
  - `InventoryBalances`, `MerchantPolicy`, `ExchangePolicy`: strictly **request-local** (zero module-level or cross-request caching). Reconstructed fresh on every query/command with current `player.data` and `clock()`.
- **Concurrency:** All live gameplay requests continue to run under `capture_server.STATE_LOCK`. Frozen `IndexedMerchantStore`, `MerchantPolicy`, and `ExchangePolicy` objects are immutable and safe under concurrent read-only tests (`ThreadPoolExecutor`) with zero shared mutable state.
- **Native & legacy compatibility:**
  - `legacy` profile never invokes `revival_exchanges` (`_replay_policy()` returns `None`; `exvius_shop_catalogue` takes the unmodified non-`ios-revival` branches).
  - `exvius_shop_catalogue.catalogue()` and `ExchangePolicy.filter_catalogue()` preserve exact return shapes, key ordering, and deep caller-mutation isolation.
  - Encrypted wire fields (`3VS1Bhmf`, `E4r63ukD`, `F2rNo6qf`, `TPrh6Ay3`, `qS62ewjH`, `4owH1uT2`), stock receipt keys (`receipt_key`), atomic purchase rollback (`@_action`), and `ios_server/queries.py:rotation()` JSON output remain byte-for-byte compatible.

## Risks / Trade-offs

- **[Risk] Empty medal store misclassified as open** → *Mitigation:* Explicitly set `has_non_unit_product = False` when a store has zero linked products (`unit_reward_sets == ()`), verified by a dedicated unit test and whole-corpus parity check across all 706 real stores (including the 2 empty stores in `source/out/browser-data`).
- **[Risk] Caller mutates `offer` returned by `project_catalogue(..., copy_offers=False)` or `_purchase()`** → *Mitigation:* Keep `copy_offers=True` as the default for both `project_catalogue()` and public `filter_catalogue()`; use `copy_offers=False` only inside `exvius_shop_catalogue.entry()` (which only reads `detail`/`monthly`) and direct read-only lookup inside `_purchase()`, covered by explicit immutability tests verifying `_catalogue()` is unchanged after repeated `entry()`, `labels()`, and `purchase()` calls.
- **[Risk] Test monkeypatching `revival_events.catalogue` or `shops._catalogue`** → *Mitigation:* `_purchase()`, `entry()`, and `labels()` all continue to read through `exvius_shop_catalogue._catalogue()`, preserving existing `patch.object(shops, '_catalogue', ...)` seams; `ExchangePolicy` continues to accept injected `events` and call `revival_events.plan()`, preserving `patch.object(events, 'catalogue', ...)` seams.
- **[Risk] Trade-off: slight increase in static memory retained by `_replay_stores()`** → *Mitigation:* Frozen tuples of compact strings/booleans over 706 stores / 10,465 products replace existing raw `F_MEDAL_EXCHANGE_MST` row-list references in `_replay_stores()`, keeping net retained process memory negligible (measured in paired before/after verification).
- **[Risk] Host benchmarks do not establish physical-iPhone acceptance** → *Mitigation:* After implementation and full host test/benchmark verification, confirm login (`X07iYtp5`), Town/Event Store (`3VS1Bhmf`), Exchange Shop listing & purchase (`6nTcSp4R` / `W58vo4Hp`), Trust Coin exchange, and Medal Exchange on a physical iPhone per `plans/IOS_DEVICE_ACCEPTANCE.md`.
