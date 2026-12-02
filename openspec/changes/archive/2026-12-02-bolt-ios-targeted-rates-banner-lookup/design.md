# Design

## Context

See [proposal.md](proposal.md) for the measured opportunity. The path is `macos_ios_server.py start` → `ios_server.cli` → `Service.start()` → `Gameplay.start()` → `Engine.initialize()` → `capture_server.Handler._cdn_fetch()` → `rates_delivery.serve()` → `gacha_rates.page()`. The native adapter deliberately takes the existing `capture_server.STATE_LOCK`; it calls the shared replay-aware renderer and does not enter encrypted command dispatch.

Today `gacha_rates.page()` calls `ffbe_gacha.all_banners()` and selects one ID. On the iOS profile that function calls `revival_summons.plan(State.player.data)` and configures every selected banner before the renderer uses one. `SummonPlan` is already a frozen dataclass; its `configure()` returns a copied banner with the current replay context. `gacha_rates.page()` must still build the requested banner's complete HTML and reward tables.

The baseline used `.venv-ios/bin/python -B` (Python 3.12.13, macOS 27.2.1 arm64), no active server, and `NativeRatesRequests`' disposable runtime/save fixture. The selected workload is derived from the checked-in replay catalogue at a fixed synthetic replay offset: the fixture selected 22 banners and the most demanding selected banner had five offers, 2,951 pool rows across offers, and 687 unique synthetic unit-master rows. The native response was 359,200 bytes. No active save, shared campaign, prepared content, certificate, or network setting was used.

The proposed implementation touchpoints currently have mixed line endings: `source/server/gacha_rates.py` and `source/exvius/test_ios_rates.py` use LF; `source/server/ffbe_gacha.py` uses CRLF. Preserve the existing CRLF format when editing `ffbe_gacha.py`.

“Cold” means the first native detail request in a fresh child process after engine initialization, before any rates request in that process. “Warm” means 15 repeated requests in each of seven fresh workers. It is not a cold disk-cache, whole-server-startup, TLS, network, or iPhone measurement. Uninstrumented cold median was 616.82 ms (611.04–627.48); warm median was 24.48 ms (24.05–25.02). A separate timer around `all_banners()` during 30 warm native requests in seven workers measured 15.06 ms median (14.75–30.68, with one scheduling outlier). Three separate `tracemalloc` workers measured a 3,513,720-byte median peak (3,513,206–3,514,262); this is traced Python allocation, not process RSS. One cProfile-only warm request took 106.94 ms under instrumentation and attributed 66.88 ms to `all_banners()` / 60.96 ms to `SummonPlan.banners()` (22 `configure()` calls); those profiled times are attribution only and are not mixed into the uninstrumented latency statistics.

OpenSpec's auto-detected context says “Rust”; direct source, the native Python entrypoint, and the prepared Python 3.12 interpreter establish that this path is Python. The design follows verified source.

### Reproduce the baseline

Run from the repository root. The helper creates private temporary runtime/content roots and synthetic masters; query requests write no campaign or repository data. The first request and 15 warm requests are timed before the separate component, trace, and profile probes.

```sh
PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B - <<'PY'
import hashlib, json, random, statistics, sys, time, tracemalloc, cProfile, pstats
from datetime import timedelta
from pathlib import Path
sys.path[:0] = ['source', 'source/server', 'source/exvius']
import revival_summons
from test_ios_rates import NativeRatesRequests
from test_ios_summons import NOW, campaign

measure_at = NOW + timedelta(weeks=156)
selected = revival_summons.plan(campaign(), measure_at).banners()
banner = max(selected, key=lambda b: (len(b.get('steps') or []),
    sum(len(o.get('pool') or []) for o in (b.get('steps') or [b])), len(b.get('pool') or [])))
unit_rows = {}
def visit(value):
    if isinstance(value, dict):
        if value.get('unit_id') is not None:
            uid = str(value['unit_id'])
            unit_rows[uid] = max(unit_rows.get(uid, 0), int(value.get('rarity') or 1))
        for child in value.values(): visit(child)
    elif isinstance(value, (list, tuple)):
        for child in value: visit(child)
visit(banner)

workers = []
for trial in range(7):
    case = NativeRatesRequests(); case.setUp(); case.extra_units = list(unit_rows.items())
    captured = {}; run_child = case.child
    def capture_child(script, *args, env=None):
        text_root = Path(args[1]) / 'text_decoded'
        for name in ('F_TEXT_ITEM_NAME.ndjson', 'F_TEXT_IMPORTANT_ITEM_NAME.ndjson'):
            (text_root / name).touch()
        result = run_child(script, *args, env=env); captured['result'] = result
        return result
    case.child = capture_child
    role = 'profile' if trial == 0 else 'trace' if trial < 4 else 'plain'
    body = f'''\nimport copy, hashlib, json, random, time, tracemalloc, cProfile, pstats\nfrom datetime import timedelta\nfrom unittest.mock import patch\nfrom local_game import LocalGame\nfrom test_ios_summons import NOW\nimport ffbe_gacha, revival_summons\npath = "/lapisProd/app/php/web/statics/probability/sg_summons_list.php?gacha_id={banner['id']}"\nwith patch.object(revival_summons, "clock", return_value=NOW + timedelta(weeks=156)):\n    before = copy.deepcopy(player.data); saved = config.state_file.read_bytes(); rng = random.getstate()\n    def request():\n        response = LocalGame.request(engine, "GET", path)\n        assert response.status == 200 and int(response.headers["Content-Length"]) == len(response.body)\n        return response\n    start = time.perf_counter(); cold = request(); cold_ms = (time.perf_counter() - start) * 1000\n    warm_ms = []\n    for _ in range(15):\n        start = time.perf_counter(); response = request(); warm_ms.append((time.perf_counter() - start) * 1000)\n        assert response.body == cold.body\n    body_sha = hashlib.sha256(cold.body).hexdigest()\n    original = ffbe_gacha.all_banners; component_ms = []\n    def timed_all_banners():\n        start = time.perf_counter(); result = original()\n        component_ms.append((time.perf_counter() - start) * 1000); return result\n    ffbe_gacha.all_banners = timed_all_banners\n    for _ in range(30): assert request().body == cold.body\n    ffbe_gacha.all_banners = original\n    assert player.data == before and config.state_file.read_bytes() == saved and random.getstate() == rng\n    traced = None; profile = []\n    if {role!r} == "trace":\n        import gc; gc.collect(); tracemalloc.start(); assert request().body == cold.body\n        current, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()\n        traced = {{"current_bytes": current, "peak_bytes": peak}}\n    if {role!r} == "profile":\n        profiler = cProfile.Profile(); profiler.enable(); request(); profiler.disable()\n        for (filename, line, name), (_, calls, own, total, _) in pstats.Stats(profiler).stats.items():\n            if filename.endswith(("gacha_rates.py", "revival_summons.py", "ffbe_gacha.py", "rates_delivery.py")) or name in ("summon_pool", "expand_pool", "unit_name"):\n                profile.append({{"function": filename.rsplit("/", 1)[-1] + ":" + name, "calls": calls, "self_ms": own*1000, "total_ms": total*1000}})\n        profile.sort(key=lambda row: row["total_ms"], reverse=True); profile = profile[:18]\n    print("BOLT_RESULT=" + json.dumps({{"cold_ms": cold_ms, "warm_ms": warm_ms, "component_ms": component_ms,\n        "response_bytes": len(cold.body), "sha256": body_sha, "trace": traced, "profile": profile}}))\n'''
    try:
        case.run_engine(body)
        result = captured['result']
        line = next(row for row in reversed(result.stdout.splitlines()) if row.startswith('BOLT_RESULT='))
        if result.returncode: raise RuntimeError(result.stdout[-4000:] + result.stderr[-4000:])
        workers.append(json.loads(line.split('=', 1)[1]))
    finally:
        case.doCleanups()

cold = [row['cold_ms'] for row in workers]
warm = [value for row in workers for value in row['warm_ms']]
component = [value for row in workers for value in row['component_ms']]
traces = [row['trace'] for row in workers if row['trace'] is not None]
print(json.dumps({"python": sys.version.split()[0], "workers": len(workers),
    "selected_banners": len(selected), "offers": len(banner.get('steps') or [banner]),
    "pool_rows": sum(len(o.get('pool') or []) for o in (banner.get('steps') or [banner])),
    "unique_unit_rows": len(unit_rows), "response_bytes": workers[0]['response_bytes'],
    "cold_ms_median_min_max": [statistics.median(cold), min(cold), max(cold)],
    "warm_ms_median_min_max": [statistics.median(warm), min(warm), max(warm)],
    "all_banners_ms_median_min_max": [statistics.median(component), min(component), max(component)] if component else None,
    "trace_peaks": [row['peak_bytes'] for row in traces], "profile": workers[0]['profile'],
    "response_sha256": workers[0]['sha256']}, indent=2))
PY
```

The normal timing phase is unprofiled and untraced. The trace phase runs after timing in three workers; the cProfile phase runs after timing in one worker. Re-run the same command before and after implementation with the same interpreter, synthetic fixture, replay offset, selected-banner rule, and worker/repetition counts.

### CQRS Boundaries

- The Drop Rates route is a read-only application query carried by GET, HEAD, or form POST. The adapter intentionally uses the existing `STATE_LOCK` and the already initialized engine state to resolve current replay eligibility. The lookup adds no lock, mutation, save, command dispatch, network request, preparation, or cross-request cache.
- `revival_summons.plan()` recomputes from the current `State.player.data` and clock on every request. The master reads used to build the full rate tables remain in the existing engine projection. Do not move campaign initialization or asset repair into this path.
- `doctor`, `status`, and `rotation` remain separate `ios_server.queries` paths and must retain their existing no-engine-import, no-write behavior. Startup still selects the profile before engine imports; the optimization does not change engine binding.

## Goals / Non-Goals

**Goals:**

- Avoid copying/configuring every selected banner when a rates request names one banner.
- Recompute replay selection, profile policy, alias resolution, holiday behavior, and current clock facts for each request.
- Preserve byte-for-byte HTML, status, headers, GET/HEAD/form behavior, read-only state semantics, and the legacy profile.
- Meet the paired latency and allocation targets in proposal.md without adding a cache.

**Non-Goals:**

- Optimize the no-ID rates index, rates table generation for the requested banner, startup, preparation, or unrelated gameplay projections.
- Cache eligibility, configured banners, HTML, master data beyond existing engine-owned caches, or request results across calls.
- Change shared summon eligibility, purchase behavior, native route parsing, encryption, save data, CLI output, or dependencies.

## Decisions

### Targeted selection behind a narrow renderer seam

Add a `RatesBannerLookup(Protocol)` in `source/server/gacha_rates.py` with one operation: resolve one string ID to the same banner mapping that the current renderer sees, or return `None`. Keep `page(banner_id)` source-compatible and permit a keyword-only lookup collaborator for tests. Its default adapter is a new selected-banner function in `source/server/ffbe_gacha.py`.

For `ios-revival`, the adapter calls the current `revival_summons.plan(State.player.data if State.player else {})`, then finds the requested string ID in `SummonPlan.ids` using the renderer's existing string comparison. For the matching `plan.by_id` row, it calls `plan.configure_readonly()` once — which shares the exact replay-context calculation as `plan.configure()` while shallow-copying the top-level banner dict instead of `copy.deepcopy()`-ing read-only catalogue pool tables — copies the original schedule, sets `disp_order` to `len(plan.ids) - index` as `SummonPlan.banners()` does, and applies `with_global_buttons()` before returning. `SummonPlan.configure()` keeps its deep-copy behavior for `all_banners()` and pull authorization. For `legacy`, retain the current `all_banners()` lookup. Keep `all_banners()` unchanged for all other callers and retain `gacha_rates.page()` as the sole HTML renderer.

The full `all_banners()` selection remains the serial oracle in tests. For every selected ID, the targeted adapter must return an equal banner mapping; an unselected/aliased ID must return `None`. The no-ID page continues to call `all_banners()` because it displays the complete current replay catalogue.

Alternative: cache the fully configured list or rendered page. Rejected because replay time, campaign settings, profile, and alias selection affect eligibility; a persistent result cache would need invalidation on those inputs and would risk stale results. Alternative: bypass `SummonPlan` and inspect catalogue rows directly. Rejected because it could skip duplicate identity, holiday, full-run, update-policy, and replay-window rules.

### Flow

```mermaid
flowchart LR
  Start["macos_ios_server.py start"] --> Engine["Service → Gameplay → Engine.initialize"]
  Engine --> Handler["capture_server.Handler._cdn_fetch"]
  Handler -->|"existing STATE_LOCK"| Adapter["ios_server.rates_delivery.serve"]
  Adapter --> Page["gacha_rates.page(id)"]
  Page --> Lookup["RatesBannerLookup Protocol"]
  Lookup --> Profile["ffbe_gacha selected-banner adapter"]
  Profile --> Plan["revival_summons.plan(current state, current clock)"]
  Plan --> One["configure requested banner only"]
  One --> Page
  Page --> HTML["same rates HTML and response contract"]
```

### SOLID Mapping

- **Single Responsibility (S):** `ffbe_gacha.py` resolves the currently served banner for the selected engine profile; `gacha_rates.py` renders the returned banner's offers and reward tables; `rates_delivery.py` continues to own form parsing and HTTP response behavior.
- **Open/Closed (O):** `RatesBannerLookup` lets the renderer use a production selected-banner adapter or a BDD serial-oracle adapter without changing its HTML logic. Other `all_banners()` consumers remain unchanged.
- **Liskov Substitution (L):** Every lookup implementation returns the same mapping as the current `all_banners()` row for an eligible ID and `None` for a missing or ineligible ID. The existing frozen `SummonPlan` remains the replay-policy DTO; no new mutable result cache or wrapper DTO is required.
- **Interface Segregation (I):** The one-method lookup accepts only a banner ID and returns only the banner required by the page. It exposes no campaign write, save, clock mutation, transport, or catalogue-publication operations.
- **Dependency Inversion (D):** `gacha_rates.page()` depends on the narrow lookup Protocol rather than the concrete full-catalogue builder. The default implementation lives beside profile-aware banner composition in `ffbe_gacha.py`.

### Cache, Concurrency & Compatibility Invariants

- Add no cache. The current replay state and clock are read on each request; no root/profile/generation/state/time invalidation problem is introduced. Existing source-catalogue and master-data cache ownership remains unchanged and process-local after profile/data-root binding.
- Retain the existing `STATE_LOCK` around native rates rendering. Add no lock, parallel work, or shared cache. No result from a previous request is reused, even when the ID matches; concurrent calls each resolve against current state after entering the existing lock.
- `SummonPlan` remains the only replay selection authority. Preserve aliases, duplicate-offer selection, holiday selection, historical cutoffs, update-policy flags, full-run overlap, and post-history rotation. Do not filter only by date or skip integrity/freshness checks elsewhere.
- Preserve all eligible detail HTML bytes, reward ordering/rates, GET/HEAD/POST handling, Content-Length, cache headers, errors, no-ID index content, save/RNG/request-record immutability, and legacy behavior. No asset bytes, native table versions, profile defaults, or save formats change.
- No new filesystem or network access is introduced. Existing engine-side catalogue/master reads and their cache behavior remain part of the current renderer.

## Risks / Trade-offs

- **A targeted result omits a transformation applied by `all_banners()`** → compare each selected banner mapping and rendered HTML against the full-list oracle across permanent, multi-step, secondary-offer, selection, ticket, alias, holiday, and update-policy cases.
- **A catalogue or campaign changes between requests** → do not retain eligibility or configured banners; call the replay planner for every request and test a clock/replay rollover between successive requests.
- **A new helper alters legacy behavior** → keep the legacy lookup on the existing `all_banners()` path and retain the legacy native-resource regression.
- **Host gains fail to translate to iPhone time** → treat the target as a host request-path measure only; repeat the physical native Drop Rates acceptance after implementation. Host tests and cProfile do not prove iPhone latency.
- **The large page body remains the dominant cost after lookup** → compare paired warm request timings and traced allocations; if the target misses, keep the results and profile evidence instead of weakening output parity or replay validation.

## Migration Plan

No save migration, preparation, restart setting, or dependency change is required. Rollback removes the targeted adapter and restores `page()` to its current full-list lookup; `all_banners()` and the native response contract remain available throughout.
