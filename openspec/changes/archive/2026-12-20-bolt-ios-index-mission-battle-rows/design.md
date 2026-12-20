# Design

## Context

See `proposal.md` for the measured opportunity and affected native request path. `battle_content.py` already defines `IndexedRows` and `rows_for_keys()`, and `IndexSource` lazily owns a small set of immutable secondary row indexes (`F_BATTLE_GROUP_MST.2fY1IomW` and `F_MONSTER_PARTS_MST.xqartN26`). The regular `derive_mission()` branch still scans all mission phases, rebuilds and sorts `parts_all` across all 17,179 `F_MONSTER_PARTS_MST` rows on every call, scans lottery rows for each combat phase, and filters all battle groups for each resolved phase. The field-specific branch already uses keyed group and monster-parts lookups; this change brings regular mission derivation onto the same seam without repeating or expanding that archived field-projection optimization.

**Baseline environment and conditions**

- Interpreter: `.venv-ios/bin/python -B`, Python 3.12.13, macOS arm64; standard-library measurement only.
- Workload: deterministic first eligible derivable mission from the tracked index; `IndexSource` supplied explicitly; `ios-revival` profile; no authored bundle; `mode="cache"`; `write_cache=False`. Seven sequential fresh subprocesses each measured one initial derivation and ten repeats on that worker's same source instance.
- Cache meaning: the derived bundle cache was absent and could not be written. Candidate selection loaded mission and phase rows before timing; the initial derivation lazily loaded the other needed tables. “Initial” therefore means first uncached derivation, not a fully cold process or cold filesystem.
- Initial derivation median: **120.79 ms** (120.08–122.16 ms). Warm call median over 70 repeats: **11.88 ms** (10.63–23.35 ms). The returned JSON string was 4,262 bytes. These are host-side function timings, not HTTP, TLS, physical-device, or user-perceived latency.
- One separate warm `tracemalloc` invocation peaked at **3,382,711 Python-allocated bytes**; it is not process RSS and excludes allocations made before tracing began. The temporary battle-cache directory did not exist after the measurement.
- A separate single-call `cProfile` pass attributed 31.89 ms cumulative instrumented time to `assemble()` (31.43 ms to `derive_mission()`); generator filters at lines 483 and 462 accounted for 8.87 ms and 4.45 ms cumulative, two `resolve_pool()` calls accounted for 4.41 ms cumulative, and the `parts_all` sort key lambda at line 470 accounted for 2.84 ms cumulative (17,179 calls). Because `cProfile` inflates Python generator frames and keeps C-level `dict.setdefault`/`list.sort` work in `derive_mission()` self-time, an uninstrumented wall-clock breakdown on the same candidate (`1110100`, ~11.8 ms warm median) verified the actual warm-time shares: `parts_all` full-table dict build + sort **~5.02 ms (42.7%)**, lottery + battle-group scans **~2.89 ms (24.6%)**, `skill_dicts` **~1.52 ms (12.9%)**, `mission_phases` scan **~1.43 ms (12.2%)**, `load_break_status` **~0.55 ms (4.7%)**, and `mon_by_part` **~0.40 ms (3.4%)**.
- No writes or socket operations occurred; all content input was the tracked index, and all disposable runtime/cache roots were under `tempfile.TemporaryDirectory()`. OS filesystem caches were not flushed.
- Target implementation and test files (`source/server/battle_content.py`, `source/exvius/test_ios_server.py`, `source/exvius/test_ios_authored_content.py`, `source/exvius/test_ios_exploration_loot.py`) are UTF-8 text with LF line endings. New OpenSpec files use LF. `openspec/config.yaml` advertises Rust, but verified source and the prepared interpreter show this path is Python; this design follows source evidence.

**Exact reproduction command**, from the repository root:

```sh
.venv-ios/bin/python -B - <<'PY'
import json, statistics, subprocess, sys
worker = r'''
import cProfile, hashlib, json, os, pstats, sys, tempfile, time, tracemalloc
from pathlib import Path
repo = Path.cwd()
sys.path[:0] = [str(repo / 'source'), str(repo / 'source/server')]
with tempfile.TemporaryDirectory(prefix='bolt-battle-query-') as tmp:
    from engine_profile import select_profile
    select_profile('ios-revival')
    import battle_content as battle
    src = battle.IndexSource()
    phases = src.load('F_MISSION_PHASE_MST')
    missions = src.load('F_MISSION_MST')
    mid = None
    for row in missions:
        cand = str(row.get('qo3PECw6') or '')
        if not cand or not any(str(p.get('qo3PECw6')) == cand and str(p.get('gou39JeI')) == '2'
                               for p in phases):
            continue
        if battle.event_encounter(cand) is None:
            mid = cand
            break
    if not mid:
        raise SystemExit('no derivable battle candidate')
    cache = Path(tmp) / 'runtime' / 'cache' / 'battles'
    os.environ['FFBE_IOS_ROOT'] = str(Path(tmp) / 'runtime')
    def audit(event, args):
        if (event == 'open' and len(args) > 2 and isinstance(args[1], str)
                and any(flag in args[1] for flag in 'wax+')):
            raise AssertionError(('write', args[:2]))
        if event in ('socket.bind', 'socket.connect'):
            raise AssertionError((event, args))
    sys.addaudithook(audit)
    def build():
        return battle.assemble(mid, authored={}, source=src, cache_root=str(cache),
                               mode='cache', write_cache=False)
    start = time.perf_counter()
    result = build()
    cold = (time.perf_counter() - start) * 1000
    if result is None:
        raise SystemExit('no bundle for selected candidate')
    digest = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
    warm = []
    for _ in range(10):
        start = time.perf_counter()
        again = build()
        warm.append((time.perf_counter() - start) * 1000)
        assert hashlib.sha256(json.dumps(again, sort_keys=True).encode()).hexdigest() == digest
    tracemalloc.start()
    build()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    profile = cProfile.Profile()
    profile.enable()
    build()
    profile.disable()
    stats = pstats.Stats(profile)
    top = []
    for (fn, line, name), (_, calls, _, cumulative, _) in sorted(
            stats.stats.items(), key=lambda stat: stat[1][3], reverse=True):
        if fn.startswith(str(repo / 'source')):
            top.append({'function': name, 'file': fn.removeprefix(str(repo) + '/'),
                        'line': line, 'calls': calls, 'cum_ms': round(cumulative * 1000, 3)})
    print(json.dumps({'cold_ms': cold, 'warm_ms': warm, 'response_json_bytes': len(json.dumps(result)),
                      'peak_traced_bytes': peak, 'cache_dir_exists': cache.exists(), 'top': top[:15]}))
'''
rows = []
for _ in range(7):
    run = subprocess.run([sys.executable, '-B', '-c', worker], text=True, capture_output=True, check=True)
    rows.append(json.loads(run.stdout.splitlines()[-1]))
cold = [row['cold_ms'] for row in rows]
warm = [sample for row in rows for sample in row['warm_ms']]
print(json.dumps({
    'workers': 7, 'repetitions_per_worker': 10,
    'cold_ms': {'median': statistics.median(cold), 'range': [min(cold), max(cold)]},
    'warm_ms': {'median': statistics.median(warm), 'range': [min(warm), max(warm)]},
    'response_json_bytes': rows[0]['response_json_bytes'],
    'peak_traced_median_bytes': statistics.median(row['peak_traced_bytes'] for row in rows),
    'cache_written': any(row['cache_dir_exists'] for row in rows),
    'profile_top': rows[0]['top'],
}, indent=2))
PY
```

### CQRS Boundaries

The measured path is reached by a gameplay mission-load POST; its command handling, canonical `STATE_LOCK`, campaign attempt receipts, `revival_battle_commands.settle()` save-before-publish ordering, and failure handling remain unchanged. `battle_content.assemble()` is profile-aware across the read/write boundary: on `ios-revival` (`persist_cache=False` by default) it acts as a pure in-memory read projection, whereas on `legacy` (`persist_cache=True`) a cache miss retains its existing atomic disk-cache write under `_CACHE_LOCK`. Lazy population of immutable `RowIndex` entries inside `IndexSource` is internal memoization of static reference tables—never domain/campaign state, save state, or cached mutable bundles. The optimization adds neither persistent nor runtime disk caches, network I/O, campaign initialization, save repair, or engine imports to diagnostic/application-query paths (`ios_server/queries.py`). Existing explicit preparation remains the only operation that installs or prepares content.

## Goals / Non-Goals

**Goals:**

- Reduce the same-host paired warm `assemble()` median by at least 70% and to at most 3.5 ms, and keep the separate warm `tracemalloc` peak at or below 2.5 MB, while keeping the initial uncached derivation within 1.25× its paired baseline.
- Bound retained indexes used by regular mission derivation to the exact four table/key pairs and at most 8 MiB total incremental retained allocation (post-GC).
- Preserve exact serialized bundle output, source ordering, `mission_phases`-order `group_ids`, duplicate rows, `EventSource` overrides, missing/corrupt-source behavior, and query-side-effect guarantees.
- Align `rows_for_keys()` scan fallback semantics (`None`-key exclusion and requested-key grouping order) with `IndexSource.rows_for_keys()` so indexed and non-indexed sources satisfy the same contract.

**Non-Goals:**

- No completed-bundle/result cache, event/catalogue cache, freshness shortcut, change to public requirements, HTTP/CLI contract, preparation, or persistence.
- No claim that this microbenchmark predicts end-to-end request time or physical-iPhone speedup.

## Decisions

### Reuse keyed-row selection for regular mission derivation

Use the existing `rows_for_keys(source, table, key, keys)` seam for `F_MISSION_PHASE_MST.qo3PECw6`, `F_BATTLE_LOTTERY_MST.c2gnh6Jd`, `F_BATTLE_GROUP_MST.2fY1IomW`, and `F_MONSTER_PARTS_MST.xqartN26`. Both the battle-group and monster-parts keys already have `IndexSource` indexes in `_BOUNDED_INDEXES`; add only the phase and lottery key spaces to the bounded allowlist.

In the non-field `derive_mission()` branch, resolve mission phases, lottery pools, and battle-group slots first so the selected `part_ids` are known, then query only those selected monster parts via `rows_for_keys(source, "F_MONSTER_PARTS_MST", "xqartN26", sorted(part_ids))` and sort each selected part's rows by `6Yc4RkdM` before assembling `drop_rows` and `parts_rows`. This eliminates the per-call 17,179-row `parts_all` rebuild and sort (measured ~5.0 ms and ~1.9 MB warm traced allocation) without adding any new table to `_BOUNDED_INDEXES`.

Preserve existing source fallback scans for `Source` implementations without `IndexedRows` (including `EventSource`, which intentionally remains non-indexed so overridden tables from `EventSource.load()` are never bypassed). Preserve **`mission_phases` insertion order** in `group_ids` (unlike the `field_groups` branch, which sorts group IDs), phase sorting, lottery weight/group tie-breaking, group slot sorting, row duplicates, and original row order identical to the current serial filtering behavior.

Alternatives:

- Keep full-table `parts_all` rebuild and index only phases/lottery/groups: saves ~4.3 ms instead of ~10.4 ms, leaves warm peak allocation at 3.38 MB, and has slightly slower cold derivation than reusing the already-indexed `F_MONSTER_PARTS_MST`; reject.
- Keep full-table scans: no extra memory, but leaves the measured repeated filters in the request path.
- Index every column/table (including `F_MONSTER_MST`, `F_MONSTER_SKILL_SET_MST`, `F_MONSTER_SKILL_MST`): broad memory and cold-build cost with small remaining gain (~1.9 ms total); defer unless measured on larger workloads.
- Cache completed bundles: retains mutable output with source/profile/state sensitivities and risks cross-request mutation; reject.
- Special-case `IndexSource` inside `derive_mission()`: couples derivation to a concrete parser; use the existing narrow protocol instead.

### Align `rows_for_keys()` scan fallback semantics (Liskov parity)

Currently `IndexSource.rows_for_keys()` skips `row[key] is None` and emits rows grouped in requested `wanted` key order (`for k in wanted: out.extend(...)`), whereas both the module-level `rows_for_keys()` fallback and `IndexSource`'s unindexed-table fallback scan without excluding `None` and emit rows in interleaved table order. Update both scan fallbacks to exclude `row[key] is None` and group matching rows by `wanted` key order (preserving original within-key row order) so multi-key and `None`-key queries return identical sequences across indexed and non-indexed `Source` implementations.

Alternatives:

- Keep interleaved table order on scan fallbacks and document single-key-only parity: leaves a latent ordering divergence for any multi-key caller (`F_MONSTER_PARTS_MST`, `WithGroups`, future callers); reject.

### Keep index lifetime within its source instance

`IndexSource` owns its immutable row-reference indexes alongside `_tables` and `_indexes`; keys are `(table, key-column)`. Build each full index under the existing per-source `_index_lock`, publish only after successful construction, and preserve the `Source.load()` fallback. A new source or process owns a new index set. Do not key by guessed mtime/generation or suppress existing source validation.

Alternatives:

- Process-global memoization: would need root/profile/content invalidation and can outlive the source; reject.
- Filesystem-persistent index: violates read-only gameplay derivation and introduces freshness/write semantics; reject.

### SOLID Mapping

- **Single Responsibility (S):** `IndexSource` in `source/server/battle_content.py` owns immutable keyed access to source rows; `derive_mission()` owns battle-bundle assembly (with phase/slot resolution separated cleanly from selected-parts drop/unit projection); `capture_server.Handler._handle()` retains request orchestration and persistence.
- **Open/Closed (O):** the optional `IndexedRows` protocol enables optimized adapters while generic `Source` implementations (including `EventSource`) continue using stable scans. `_BOUNDED_INDEXES` remains the explicit module-scoped allowlist for `IndexSource`.
- **Liskov Substitution (L):** with aligned `None`-key exclusion and requested-key grouping order in both scan fallbacks, indexed and scan paths return the exact same matching source rows in the exact same order (for both single-key and multi-key calls), including duplicates; their bundles serialize identically and preserve `mission_phases`-order `group_ids`.
- **Interface Segregation (I):** `IndexedRows` exposes only `rows_for_keys`; frozen `RowIndex` contains table/key identity and a read-only key-to-tuple mapping, not campaign, filesystem-mutation, clock, or network behavior.
- **Dependency Inversion (D):** derivation calls `rows_for_keys()` against the source abstraction rather than checking for concrete `IndexSource`; production injects the process-bound index source and tests inject serial-only or synthetic sources.

### Cache, Concurrency & Compatibility Invariants

- **Ownership and dependency key:** only `IndexSource` retains indexes, keyed by table/key column and bound to that source's already-loaded rows and root. The indexes do not depend on profile-specific campaign state, replay time, save generation, or RNG.
- **Memory:** limit regular-derivation indexes to the four bounded pairs—`F_MISSION_PHASE_MST.qo3PECw6`, `F_BATTLE_LOTTERY_MST.c2gnh6Jd`, and the already-indexed `F_BATTLE_GROUP_MST.2fY1IomW` and `F_MONSTER_PARTS_MST.xqartN26`—retaining row references rather than row copies. Verify total post-GC incremental retained allocation stays within 8 MiB (verified ~6.72 MiB across all four). Do not retain output bundles.
- **Concurrency:** publish each completed index atomically under `IndexSource._index_lock`; do not widen the lock across reply assembly or persistence. Preserve the existing request `STATE_LOCK` and `_CACHE_LOCK` ordering and coverage. (Note: `IndexSource.load()` itself is unguarded by `_index_lock`; production gameplay requests remain serialized by `STATE_LOCK`, and concurrent first `rows_for_keys()` calls remain serialized by `_index_lock`.)
- **Freshness:** preserve file/header/row-count validation on initial table load. A changed content root uses a new `IndexSource`; no mtime-based freshness bypass.
- **Compatibility:** retain exactly serialized reply content, row ordering, `mission_phases` group ordering, `EventSource` override semantics, source fallback behavior, native encryption/envelope, legacy profile disk-cache semantics, save/RNG/retry behavior, and missing/corrupt-source errors. iOS continues not to persist battle cache entries.

### Data Flow

```mermaid
flowchart TD
    A[macos_ios_server.py start] --> B[ios_server.cli and Gameplay.start]
    B --> C[Engine.initialize and capture_server]
    C --> D[Handler._handle under existing command lock]
    D --> E[battle_content.assemble]
    E --> F[derive_mission]
    F --> G[rows_for_keys on Source seam]
    G --> H[IndexSource immutable keyed rows]
    G -. non-indexed source .-> I[stable Source.load scan]
    F --> J[existing native reply and save pipeline]
```

## Risks / Trade-offs

- **First-derivation index-build latency** → eagerly building the four lazy indexes adds ~20 ms net on the first uncached derivation (~1.18× baseline), amortized across all subsequent requests in the process; enforce the ≤ 1.25× cold-start ceiling in paired benchmarks.
- **Retained index allocation grows process memory** → restrict to the four measured table/key spaces, store references, and verify post-GC incremental retained allocation (≤ 8 MiB) and the warm `tracemalloc` ceiling (≤ 2.5 MB).
- **Index construction failure or concurrent first access** → construct locally, publish only when complete under the existing source lock, and test simultaneous lookup plus retry after a failed build.
- **Ordering, `None`-key, or duplicate mismatch changes native bytes** → align scan fallbacks with indexed grouping and `None`-key exclusion, preserve `mission_phases` insertion order for `group_ids`, and compare indexed and serial-only source output byte-for-byte including tied lottery weights, duplicate rows, multi-key interleaved queries, `EventSource`, and missing keys.
- **Host measurements may not predict device benefit** → repeat before/after in fresh workers with identical data and cache conditions; manual physical-iPhone mission-load timing remains necessary after implementation.
- **Rollback** → no data migration or generated cache is introduced; reverting the implementation restores scans without changing prepared content or saves.

## Migration Plan

No migration. Deploy the implementation with the existing Python engine and retain a direct source-scan fallback. Roll back by reverting the implementation; existing prepared content, campaign saves, and persistent battle caches are untouched.
