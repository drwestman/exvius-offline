# Design

## Context

See proposal.md for the measured opportunity and affected request path. The design targets the derived native exploration bundle, where the shared engine already retains parsed battle-index tables in a process-local IndexSource. Reuse is incomplete: field-group selection rescans the group rows for each group, derive_mission rebuilds a parts-by-monster map, and encounter_rows builds another parts map from the same retained rows.

Baseline environment and conditions:

- Prepared interpreter: .venv-ios/bin/python -B, Python 3.12.13 on macOS ARM64; standard library only.
- Workload: synthetic iOS loot settings and save under a disposable temporary worker root; the read-only tracked battle index is the production input. One application-cache-cold call and twelve warm repeats ran in each of seven sequential fresh child processes. Each worker returned the same 195 encounter rows, four enemy slot rows across three distinct battle groups, two monster-part identities, and 48,521-byte compact JSON representation.
- Imports were complete before timing. The application caches for IndexSource, field-group bindings, exploration plans, and scenario bindings were cleared before the first timed call. “Cold” means application-cache-cold; OS filesystem caches were not flushed. The timing covers field_mission_bundle only. It excludes import time, STATE_LOCK wait, request decryption, reply encryption, JSON encoding, TLS, network transfer, and iPhone rendering.
- Baseline: cold median 130.98 ms (130.29–132.04 ms); warm per-worker median 19.04 ms (18.83–19.50 ms), all warm calls 17.29–23.54 ms. A separate warm traced call peaked at 3,869,125 traced Python bytes; this is not RSS. Separate cProfile attribution recorded 398,800 calls in 52 ms under instrumentation, including 235,716 dict.get calls (across three F_BATTLE_GROUP_MST group-row scans, one discarded F_MISSION_PHASE_MST scan, and F_MONSTER_PARTS_MST sort-key lookups) and 34,362 setdefault calls while rebuilding the two parts maps.
- The measurement audit rejected write-mode file opens, create/remove/rename events, and socket connect/bind events during projection. Each worker checked the synthetic save digest before and after. No production runtime, campaign, listener, certificate, prepared asset, network setting, or shared data was modified.
- Target production and BDD files are UTF-8 with LF line endings: source/server/battle_content.py, source/server/revival_exploration.py, source/exvius/test_ios_authored_content.py, and source/exvius/test_ios_exploration_loot.py. The OpenSpec artifacts also use LF.
- openspec/config.yaml contains stale auto-detected Rust metadata. Current source, test scenarios, and the prepared Python 3.12 interpreter confirm that the affected server and engine paths are Python; this design follows those verified sources.

Exact baseline reproduction command, run from the repository root:

~~~sh
.venv-ios/bin/python -B - <<'PY'
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

repo = Path.cwd()
worker = r'''
import hashlib, json, os, sys, time, tracemalloc
from pathlib import Path
from types import SimpleNamespace
repo, runtime = map(Path, sys.argv[1:])
runtime.mkdir(parents=True)
save = runtime / 'state.json'
state = {'ios_loot': {'version': 1, 'settings': {'field_encounters': True, 'writ_chance': 0.5}}}
save.write_text(json.dumps(state), encoding='utf-8')
before = hashlib.sha256(save.read_bytes()).hexdigest()
sys.path[:0] = [str(repo / 'source/server'), str(repo / 'source/exvius')]
from engine_profile import select_profile
select_profile('ios-revival')
import battle_content
from ffbe_state import State
State.player = SimpleNamespace(data=state)
mid = '7110101'
mission = {'qo3PECw6': mid}
def query():
    return battle_content.field_mission_bundle({}, mission)
battle_content._INDEX_SOURCE = None
battle_content._FIELD_GROUP_BINDINGS = None
import revival_exploration
revival_exploration.plans.cache_clear()
revival_exploration._bindings.cache_clear()
def audit(event, args):
    if event == 'open' and len(args) > 1:
        mode = args[1]
        if isinstance(mode, str) and any(flag in mode for flag in 'wax+'):
            raise AssertionError('query opened a file for writing')
    if event in ('os.mkdir', 'os.rename', 'os.remove', 'os.unlink', 'os.rmdir',
                 'socket.connect', 'socket.bind'):
        raise AssertionError(f'query attempted forbidden side effect: {event}')
sys.addaudithook(audit)
start = time.perf_counter_ns()
cold = query()
cold_ms = (time.perf_counter_ns() - start) / 1e6
warm = []
for _ in range(12):
    start = time.perf_counter_ns()
    result = query()
    warm.append((time.perf_counter_ns() - start) / 1e6)
payload_bytes = len(json.dumps(cold, sort_keys=True, separators=(',', ':')).encode())
tracemalloc.start()
query()
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
assert hashlib.sha256(save.read_bytes()).hexdigest() == before
print(json.dumps({'cold_ms': cold_ms, 'warm_ms': warm,
                  'payload_bytes': payload_bytes,
                  'encounter_rows': len(cold.get('6v0LPiRe', [])),
                  'battle_groups': len(cold.get('Bi6hVv34', [])),
                  'monster_parts': len(cold.get('bV34YIJQ', [])),
                  'warm_query_traced_peak_bytes': peak}))
'''
runs = []
with tempfile.TemporaryDirectory(prefix='bolt-ios-field-') as tmp:
    root = Path(tmp)
    for index in range(7):
        completed = subprocess.run(
            [sys.executable, '-B', '-c', worker, str(repo), str(root / f'worker-{index}')],
            text=True, capture_output=True, check=True,
        )
        runs.append(json.loads(completed.stdout))
cold = [run['cold_ms'] for run in runs]
warm_medians = [statistics.median(run['warm_ms']) for run in runs]
all_warm = [sample for run in runs for sample in run['warm_ms']]
peaks = [run['warm_query_traced_peak_bytes'] for run in runs]
print(json.dumps({
    'python': sys.version.split()[0],
    'workers': len(runs),
    'warm_repeats_per_worker': 12,
    'cold_application_cache_ms': {'median': statistics.median(cold), 'min': min(cold), 'max': max(cold)},
    'warm_per_worker_median_ms': {'median': statistics.median(warm_medians), 'min': min(warm_medians), 'max': max(warm_medians)},
    'all_warm_call_ms': {'median': statistics.median(all_warm), 'min': min(all_warm), 'max': max(all_warm)},
    'warm_query_tracemalloc_peak_bytes': {'median': statistics.median(peaks), 'min': min(peaks), 'max': max(peaks)},
    'fixture': {key: runs[0][key] for key in ('encounter_rows', 'battle_groups', 'monster_parts', 'payload_bytes')},
    'all_workers_fixture_equal': all({key: run[key] for key in ('encounter_rows', 'battle_groups', 'monster_parts', 'payload_bytes')} ==
                                     {key: runs[0][key] for key in ('encounter_rows', 'battle_groups', 'monster_parts', 'payload_bytes')}
                                     for run in runs),
}, sort_keys=True))
PY
~~~

Separate attribution command; its instrumented duration is not used in the timing statistics:

~~~sh
.venv-ios/bin/python -B - <<'PY'
import cProfile, io, pstats, sys
from pathlib import Path
from types import SimpleNamespace
repo = Path.cwd()
sys.path[:0] = [str(repo / 'source/server'), str(repo / 'source/exvius')]
from engine_profile import select_profile
select_profile('ios-revival')
import battle_content
from ffbe_state import State
State.player = SimpleNamespace(data={'ios_loot': {'version': 1, 'settings': {'field_encounters': True, 'writ_chance': 0.5}}})
battle_content.field_mission_bundle({}, {'qo3PECw6': '7110101'})
prof = cProfile.Profile()
prof.enable()
result = battle_content.field_mission_bundle({}, {'qo3PECw6': '7110101'})
prof.disable()
stream = io.StringIO()
pstats.Stats(prof, stream=stream).strip_dirs().sort_stats('cumtime').print_stats(28)
print(stream.getvalue())
PY
~~~

### CQRS Boundaries

The transport method does not classify the work: the mission-load POST keeps its existing command behavior, canonical STATE_LOCK, attempt receipts, save-before-publish order, and failure handling. The field bundle projection and row-index lookups remain read-only over already-loaded content; they add no save changes, disk caches, asset preparation, network access, or service lifecycle operations. No application query or diagnostic gains an engine import. Engine profile selection still precedes engine imports, and the index is scoped to the process-bound source rather than campaign or replay state.

## Goals / Non-Goals

**Goals:**

- Reuse immutable keyed row indexes for repeated field-group and monster-parts lookups while reducing warm projection time by at least 30% against a paired same-host baseline.
- Keep the first application-cache-cold projection within 1.10× its paired baseline, warm per-call traced peak at or below 2.4 MB, and added retained index allocation at or below 8 MiB.
- Preserve exact native output, source ordering, duplicate-group behavior, campaign state, random state, save bytes, and error behavior.
- Keep alternate Source implementations usable through a narrow indexed-row seam and a correctness-preserving scan fallback.

**Non-Goals:**

- No result cache for mission bundles, campaign-dependent eligibility, or replay/time-dependent data.
- No changes to HTTP methods, encryption, response fields, asset delivery, advertised metadata, persistence, reward/retry rules, RNG, preparation commands, profile selection, or legacy behavior.
- No claim of end-to-end network or physical-iPhone latency improvement from this host projection measurement.

## Decisions

### Keyed rows live with IndexSource

Add an internal frozen RowIndex DTO in source/server/battle_content.py. It contains the indexed table/key identity and a read-only mapping from key strings to tuples of the original row references. IndexSource owns lazy indexes keyed by table and key column, using its existing root and table cache as the lifetime boundary. Initially build only the two indexes needed by this workload: battle groups by group ID and monster parts by monster ID.

The new index contains row references, not copies, and is bounded by those finite source tables. Build the complete mapping before publishing it; a failed build leaves no partial entry. A narrow per-IndexSource lock guards one-time construction. After publication, reads use immutable tuples and require no index lock. No bundle or campaign result is retained.

Alternatives considered:

- Re-scan per call: no added memory, but retains the measured repeated cost.
- Cache completed bundles: faster lookup, but the result is tied to campaign/profile/content selection and needs a broader invalidation contract; reject it.
- Global index keyed by ad hoc file metadata: duplicates IndexSource ownership and would need new freshness rules; reject it.

### Keep generic Source behavior as the serial oracle

Introduce a narrow IndexedRows typing.Protocol with a keyed row lookup for a table, field, and requested key set. IndexSource implements the protocol. The existing Source abstraction retains its scan implementation as the fallback, so injected and test sources need not implement indexing. The WithGroups adapter in source/server/revival_exploration.py forwards keyed lookups and merges its authored extra rows in the same order as load().

For field-group derivation, use keyed rows instead of filtering the entire group table once per requested group, and skip the discarded F_MISSION_PHASE_MST scan when field_groups is supplied. Resolve only the selected monster-part identities needed by the projected groups. In encounter_rows, query only those selected monster IDs' raw F_MONSTER_PARTS_MST rows through the IndexedRows seam (with scan fallback) instead of rebuilding a whole-table parts map; it must not read derive_mission’s projected bV34YIJQ rows because PARTS_TOKENS strips the 9BetM2Ds drop channel. Preserve stable row ordering, sorted field-group order, group slot sorting, and all existing output copies.

Alternatives considered:

- Make every Source implementation build indexes: broadens the interface and duplicates work for small synthetic sources.
- Special-case IndexSource inside revival_exploration: couples the domain projection to a concrete storage adapter; reject it.
- Add a second result-cache layer: risks retaining mutable campaign-dependent output; reject it.

### SOLID Mapping

- **Single Responsibility (S):** IndexSource in source/server/battle_content.py owns process-local immutable content lookup. derive_mission continues to assemble battle rows. revival_exploration.field_bundle and encounter_rows continue to project native field rows and drop strings. Neither module owns save or service lifecycle behavior.
- **Open/Closed (O):** the optional IndexedRows protocol adds an optimized route while the existing Source scan remains correct for new adapters and fixtures. New source types can implement indexed access without changing field projection rules.
- **Liskov Substitution (L):** indexed lookups return the same original rows, in the same stable order and with the same duplicates as filtering Source.load(); indexed and fallback paths must serialize identically.
- **Interface Segregation (I):** IndexedRows exposes only keyed row selection; it has no campaign, clock, filesystem mutation, network, or service methods. The frozen RowIndex DTO exposes only its identity and read-only key-to-row mapping.
- **Dependency Inversion (D):** derive_mission and the field projection consume the Source/index lookup seam, not a fixed file parser or global path. Production injects the process-bound IndexSource; tests inject small synthetic sources and the scan fallback.

### Cache, Concurrency & Compatibility Invariants

- **Owner and key:** indexes belong to one IndexSource instance; the internal key is (table, key field). The instance root and its already-cached table rows bind the index to a content source. A new source/root or a fresh process builds new indexes.
- **Dependencies:** the row index depends only on loaded immutable content rows and the key field. It does not depend on campaign state, replay week, wall-clock time, save generation, RNG, or player settings. Do not cache the selected field bundle or any campaign-dependent output.
- **Memory:** retain at most the two bounded secondary indexes described above, each with references to source rows; enforce and measure the 8 MiB incremental retained-allocation ceiling. The only per-request output remains the existing bundle returned to the handler.
- **Concurrency:** publish each complete index atomically under the per-source initialization lock. Reads after publication are immutable. The canonical STATE_LOCK and its order remain unchanged; no index lock spans response publication or save operations.
- **Compatibility:** preserve source order, duplicate rows, slot ordering, copy isolation, exact encoded reply, and existing missing/corrupt source errors. Keep the generic scan fallback and legacy profile output. Restarting the process discards the indexes and re-reads/validates the source using current behavior.
- **Freshness:** do not replace table parsing, row-count validation, path containment, or other existing freshness checks with mtime checks or cached success flags.

### Projection Flow

~~~mermaid
flowchart TD
    A[Native mission-load request] --> B[Existing handler and STATE_LOCK]
    B --> C[field_mission_bundle]
    C --> D[IndexSource keyed group rows]
    C --> E[field_bundle]
    E --> F[derive_mission selects groups and parts]
    F --> G[Existing private battle DTO copies]
    G --> H[encounter_rows queries keyed raw parts]
    H --> I[Existing native reply and save pipeline]
    D -. generic Source .-> J[Stable scan fallback]
    J --> F
~~~

## Risks / Trade-offs

- **Additional retained memory** → measure the secondary indexes separately from per-call peak and enforce the 8 MiB cap; retain only references for the two required key spaces.
- **Stale indexes if a source object is reused after its files change** → bind indexes to the same IndexSource lifetime as the existing parsed-row cache; restart or create a new source to load changed content. Do not introduce metadata-only freshness shortcuts.
- **Ordering or duplicate drift** → preserve original row sequence in tuple values, compare every encoded fixture reply with the existing serial scan, and test duplicate group identifiers.
- **Concurrent first access** → build then atomically publish under a narrow per-source lock; test simultaneous cold lookup and retry after an injected build failure.
- **Host targets do not prove device performance** → after implementation, compare paired host runs and perform manual physical-iPhone exploration entry, map load, encounter start, and return-to-town checks. Record device observations separately from host timings.
- **No persistence migration is needed** → the proposal changes only transient in-process content indexes; rollback is removal of the index path and restoration of scan-based projection.
