# Design

## Context

See [proposal.md](proposal.md) for the motivation, measured bottleneck summary, and affected end-to-end native iOS path. In the canonical engine, `State.replies` caches parsed templates loaded from `source/server/responses.json`, and `capture_server.Handler._handle()` passes the selected template into `ffbe_pipeline.reply_pipeline()` under `STATE_LOCK`. Earlier pipeline steps (`serve_mail`, `serve_challenge_clear_all`, `serve_panel_quest`, `serve_daily_quest`, `serve_sp_challenge`, `serve_login_bonus`, `serve_event_gate`, and `serve_version_table`) expand hot carriers to 375 KB–1.14 MB. Several downstream single-group projections then call `copy.deepcopy(spec)` over the entire accumulated dictionary even though each step modifies only one group (`0xkoNP8U`, `8J1R5PXG`, `J3pAG0I5`, `F2pYJGt5`, or `c1qYg84Q`). Meanwhile, `ffbe_player._publish_reward_schedules()` mutates `spec.setdefault('jBL5XNf6', []).extend(...)` in place and currently depends on an upstream whole-spec `copy.deepcopy` to avoid mutating `State.replies`.

Baseline environment, workload, and conditions:

- **Interpreter:** `.venv-ios/bin/python -B` (Python 3.12.13 on macOS ARM64); standard library only.
- **Workload:** seven sequential fresh child processes, each with a disposable temporary runtime root under `/tmp` and read-only shared inputs from `source/out/browser-data`. Each worker initializes an isolated iOS campaign (`Engine(cfg, prepared=False).initialize_campaign()`), binds a read-only 364-table `PreparedTables` fixture matching `ios_server.native_tables.TABLES`, measures one application-cache-cold `lEHBdOEf` call, settles one full four-request pass (`lEHBdOEf`, `75fYdNxq`, `X07iYtp5`, `6H1R9WID`) so initial login/daily/gift state is committed, and then times 15 warm four-request cycles (105 warm samples per endpoint). Every worker produced identical fixture dimensions:
  - `lEHBdOEf` (`GetBackgroundDownloadInfoRequest`): 824,101 compact JSON bytes, 7 groups, 1,267 gate rows, 3 switch rows.
  - `75fYdNxq` (`InitializeRequest`, prepared tables bound): 383,136 bytes, 31 groups, 366 version rows, 2 switch rows.
  - `X07iYtp5` (`GetUserInfoRequest`): 375,518 bytes, 33 groups, 2 switch rows.
  - `6H1R9WID` (`RoutineWorldUpdateRequest`): 1,140,081 bytes, 31 groups, 1,267 gate rows.
- **Baseline measurements (uninstrumented wall-clock timings, separate `tracemalloc` pass, separate audited read-only pass):**
  - Combined 4-request warm cycle: per-worker median **79.971 ms** (79.531–80.348 ms); all 105 samples median **80.061 ms** (79.012–103.328 ms).
  - `lEHBdOEf`: cold median **149.311 ms** (148.233–151.580 ms); warm per-worker median **23.886 ms** (23.732–24.057 ms; all samples 23.410–27.670 ms); warm `tracemalloc` peak **4,176,163 B** (4,176,019–4,177,788 B).
  - `75fYdNxq`: warm per-worker median **11.123 ms** (11.040–11.267 ms; all samples 10.916–12.063 ms); warm `tracemalloc` peak **1,727,641 B** (1,727,478–1,728,545 B).
  - `X07iYtp5`: warm per-worker median **16.761 ms** (16.751–16.914 ms; all samples 16.517–36.415 ms); warm `tracemalloc` peak **1,920,726 B** (1,919,880–1,923,141 B).
  - `6H1R9WID`: warm per-worker median **28.133 ms** (27.955–28.355 ms; all samples 27.725–31.776 ms); warm `tracemalloc` peak **4,738,722 B** (4,738,115–4,739,341 B).
- **Separate `cProfile` attribution (5 warm iterations per endpoint in one disposable worker; instrumented durations excluded from timing statistics):**
  - `lEHBdOEf`: 5,412,471 calls in 0.552 s; `copy.deepcopy` = 969,270 calls, 0.463 s cumtime (**83.9%**), driven by `revival_events.EventPlan.gate_windows` (0.219 s) and `ffbe_player.serve_switches` (0.217 s).
  - `75fYdNxq`: 2,279,193 calls in 0.271 s; `copy.deepcopy` = 349,045 calls, 0.213 s cumtime (**78.6%**), driven by `ios_server.preparation.PreparedTables.project_versions` (0.107 s) and `ffbe_player.serve_diamonds` (0.081 s).
  - `X07iYtp5`: 2,093,486 calls in 0.284 s; `copy.deepcopy` = 227,495 calls, 0.128 s cumtime (**45.1%**), including `ffbe_player.serve_diamonds` (0.085 s).
  - `6H1R9WID`: 5,773,601 calls in 0.632 s; `copy.deepcopy` = 932,075 calls, 0.480 s cumtime (**75.9%**), driven by `revival_events.EventPlan.gate_windows` (0.290 s) and `ffbe_player.serve_diamonds` (~0.083 s).
- **Measurement caveats:** "Cold" denotes application-cache-cold after campaign initialization with OS filesystem caches left warm. `tracemalloc` peak reports traced Python heap allocations, not process RSS. Timed runs measure `ffbe_pipeline.reply_pipeline()` directly and exclude HTTP/TLS transport, AES-CBC request decryption and reply encryption, JSON encoding, `STATE_LOCK` wait time, and physical iPhone rendering. A separate post-timing `sys.addaudithook` pass verified zero write-mode file opens, zero filesystem/socket side effects, unchanged save SHA-256, and unchanged `State.replies` on all seven workers.
- **Line endings:** `source/server/ffbe_player.py` uses **CRLF** (4,465 CRLF / 1 LF); edits must preserve CRLF and be checked with `git -c core.whitespace=cr-at-eol diff --check`. All other target files (`source/server/reply_projection.py`, `source/server/exvius_events.py`, `source/server/revival_events.py`, `source/ios_server/preparation.py`, and test/OpenSpec files) use **LF**.
- **Config note:** `openspec/config.yaml` carries stale auto-detected Rust metadata. Verified source files and `.venv-ios/bin/python -B` confirm the affected iOS host and canonical game engine are Python 3.12; this design follows verified source.

Exact reproducible baseline command (run from repository root; disposable `/tmp` runtime only, zero writes to the repository or active installation):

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
import copy, hashlib, json, sys, time, tracemalloc
from pathlib import Path

repo, runtime = map(Path, sys.argv[1:])
sys.path[:0] = [str(repo / 'source'), str(repo / 'source/server')]

from ios_server.config import Configuration
from ios_server.engine import Engine
from ios_server import native_tables, preparation

cfg = Configuration(root=runtime, data=repo / 'source/out/browser-data', slot='bench')
eng = Engine(cfg, prepared=False)
eng.initialize_campaign()
server = eng.server
import ffbe_pipeline

manifest = {
    'version': 6,
    'generation': 1,
    'tables': {t.name: {'version': 210001 + i} for i, t in enumerate(native_tables.TABLES)},
}
server.State.native_tables = preparation.PreparedTables(runtime, manifest, {})
replies = server.State.replies
targets = ('lEHBdOEf', '75fYdNxq', 'X07iYtp5', '6H1R9WID')

t0 = time.perf_counter_ns()
ffbe_pipeline.reply_pipeline(replies['lEHBdOEf'], 'lEHBdOEf', '{}', None, 'lEHBdOEf')
cold_lehd_ms = (time.perf_counter_ns() - t0) / 1e6

for key in targets:
    ffbe_pipeline.reply_pipeline(replies[key], key, '{}', None, key)

save_before = hashlib.sha256(cfg.state_file.read_bytes()).hexdigest()
replies_before = copy.deepcopy(replies)

repeats = 15
samples = {key: [] for key in targets}
cycle_samples = []
sizes = {}
for idx in range(repeats):
    cycle_ms = 0.0
    for key in targets:
        start = time.perf_counter_ns()
        out = ffbe_pipeline.reply_pipeline(replies[key], key, '{}', None, key)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        samples[key].append(elapsed)
        cycle_ms += elapsed
        if idx == 0:
            sizes[key] = {
                'json_bytes': len(json.dumps(out, sort_keys=True, separators=(',', ':')).encode()),
                'groups': len(out),
                'gate_rows': len(out.get('0xkoNP8U', [])),
                'version_rows': len(out.get('c1qYg84Q', [])),
                'switch_rows': len(out.get('8J1R5PXG', [])),
            }
    cycle_samples.append(cycle_ms)

peaks = {}
for key in targets:
    tracemalloc.start()
    ffbe_pipeline.reply_pipeline(replies[key], key, '{}', None, key)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    peaks[key] = peak

def audit(event, args):
    if event == 'open' and len(args) > 1:
        mode = args[1]
        if isinstance(mode, str) and any(flag in mode for flag in 'wax+'):
            raise AssertionError(f'warm projection opened file for writing: {args}')
    if event in ('os.mkdir', 'os.rename', 'os.remove', 'os.unlink', 'os.rmdir',
                 'socket.connect', 'socket.bind'):
        raise AssertionError(f'warm projection attempted forbidden side effect: {event}')

sys.addaudithook(audit)
for key in targets:
    ffbe_pipeline.reply_pipeline(replies[key], key, '{}', None, key)

assert hashlib.sha256(cfg.state_file.read_bytes()).hexdigest() == save_before
assert replies == replies_before
eng.close()
print(json.dumps({
    'cold_lEHBdOEf_ms': cold_lehd_ms,
    'warm_ms': samples,
    'cycle_ms': cycle_samples,
    'peaks': peaks,
    'sizes': sizes,
}))
'''

runs = []
with tempfile.TemporaryDirectory(prefix='bolt-ios-reply-clone-') as tmp:
    root = Path(tmp)
    for index in range(7):
        completed = subprocess.run(
            [sys.executable, '-B', '-c', worker, str(repo), str(root / f'worker-{index}')],
            text=True, capture_output=True, check=True,
        )
        line = [ln for ln in completed.stdout.splitlines() if ln.startswith('{')][-1]
        runs.append(json.loads(line))

targets = ('lEHBdOEf', '75fYdNxq', 'X07iYtp5', '6H1R9WID')
summary = {
    'python': sys.version.split()[0],
    'workers': len(runs),
    'warm_repeats_per_worker': 15,
    'cold_lEHBdOEf_ms': {
        'median': round(statistics.median(r['cold_lEHBdOEf_ms'] for r in runs), 3),
        'min': round(min(r['cold_lEHBdOEf_ms'] for r in runs), 3),
        'max': round(max(r['cold_lEHBdOEf_ms'] for r in runs), 3),
    },
    'endpoints': {},
    'cycle_4req_per_worker_median_ms': {
        'median': round(statistics.median(statistics.median(r['cycle_ms']) for r in runs), 3),
        'min': round(min(statistics.median(r['cycle_ms']) for r in runs), 3),
        'max': round(max(statistics.median(r['cycle_ms']) for r in runs), 3),
    },
    'cycle_4req_all_samples_ms': {
        'median': round(statistics.median(x for r in runs for x in r['cycle_ms']), 3),
        'min': round(min(x for r in runs for x in r['cycle_ms']), 3),
        'max': round(max(x for r in runs for x in r['cycle_ms']), 3),
    },
    'fixture': runs[0]['sizes'],
    'all_workers_fixture_equal': all(r['sizes'] == runs[0]['sizes'] for r in runs),
}
for key in targets:
    meds = [statistics.median(r['warm_ms'][key]) for r in runs]
    all_s = [x for r in runs for x in r['warm_ms'][key]]
    pks = [r['peaks'][key] for r in runs]
    summary['endpoints'][key] = {
        'warm_per_worker_median_ms': {'median': round(statistics.median(meds), 3), 'min': round(min(meds), 3), 'max': round(max(meds), 3)},
        'warm_all_samples_ms': {'median': round(statistics.median(all_s), 3), 'min': round(min(all_s), 3), 'max': round(max(all_s), 3)},
        'tracemalloc_peak_bytes': {'median': int(statistics.median(pks)), 'min': min(pks), 'max': max(pks)},
    }
print(json.dumps(summary, indent=2, sort_keys=True))
PY
~~~

Separate `cProfile` attribution command (instrumented timings are kept strictly separate from baseline latency statistics):

~~~sh
.venv-ios/bin/python -B - <<'PY'
import cProfile, io, pstats, sys, tempfile
from pathlib import Path

repo = Path.cwd()
sys.path[:0] = [str(repo / 'source'), str(repo / 'source/server')]
from ios_server.config import Configuration
from ios_server.engine import Engine
from ios_server import native_tables, preparation

with tempfile.TemporaryDirectory(prefix='bolt-ios-reply-prof-') as tmp:
    runtime = Path(tmp) / 'rt'
    cfg = Configuration(root=runtime, data=repo / 'source/out/browser-data', slot='prof')
    eng = Engine(cfg, prepared=False)
    eng.initialize_campaign()
    server = eng.server
    import ffbe_pipeline
    manifest = {
        'version': 6,
        'generation': 1,
        'tables': {t.name: {'version': 210001 + i} for i, t in enumerate(native_tables.TABLES)},
    }
    server.State.native_tables = preparation.PreparedTables(runtime, manifest, {})
    replies = server.State.replies
    targets = ('lEHBdOEf', '75fYdNxq', 'X07iYtp5', '6H1R9WID')
    for k in targets:
        ffbe_pipeline.reply_pipeline(replies[k], k, '{}', None, k)
    for k in targets:
        pr = cProfile.Profile()
        pr.enable()
        for _ in range(5):
            ffbe_pipeline.reply_pipeline(replies[k], k, '{}', None, k)
        pr.disable()
        s = io.StringIO()
        pstats.Stats(pr, stream=s).sort_stats('cumtime').print_stats(10)
        print(f'=== {k} (5x warm) ===\n' + s.getvalue())
    eng.close()
PY
~~~

### CQRS Boundaries

- **Query / projection side (pure, read-only):** `source/server/reply_projection.py`, `exvius_events.native_gate_dates()`, `exvius_events.apply_availability()`, `revival_events.EventPlan.gate_windows()`, `ffbe_player.serve_diamonds()`, `ffbe_player.serve_favourite_info()` (which retains its existing one-time diagnostic log print without mutating state, saves, or `spec`), `ffbe_player.serve_switches()` (under `ios-revival`), `ffbe_player._publish_reward_schedules()`, and `ios_server.preparation.PreparedTables.project_versions()`. These functions transform an in-memory reply dictionary without touching disk, network, locks, saves, or campaign state, and never mutate their input `spec` or `State.replies`.
- **Diagnostic import boundary:** `source/server/reply_projection.py` imports only Python standard library modules (`contextlib`, `contextvars`, `copy`, `typing`). `source/ios_server/preparation.py` continues to import zero engine modules (`capture_server`, `data_paths`, `ffbe_state`, `player_state`), keeping CLI queries (`verify-data`, `doctor`, `status`, `check-update`) completely isolated from engine initialization.
- **Command / startup side (unchanged):** campaign initialization (`init-campaign`, `initialize_for_reply`), daily/mail/boot synchronization commands, explicit asset preparation (`prepare-data`, `prepare-sounds`, `prepare-banners`, `prepare-home-banners`), staged saves, `STATE_LOCK`, exclusive `InstanceLock`, and legacy `serve_switches` backfill remain untouched.

## Goals / Non-Goals

**Goals:**

- Eliminate redundant whole-reply `copy.deepcopy(spec)` traversals in single-group response projections on the hot native login and world-update path while keeping `State.replies` and caller-owned input specs strictly immutable.
- Close the latent in-place list mutation in `ffbe_player._publish_reward_schedules()` so every projection step enforces its own copy-on-write ownership of the group(s) it modifies.
- Meet these falsifiable implementation-phase targets against a paired, freshly measured baseline on the same host and interpreter:
  - Combined 4-request warm cycle per-worker median: at least **40% lower** and **≤48.0 ms**.
  - `lEHBdOEf` warm per-worker median: at least **55% lower** and **≤10.5 ms**; cold `lEHBdOEf` median **≤1.05×** paired baseline; warm `tracemalloc` peak **≤2.8 MB**.
  - `75fYdNxq` (with 364-table `PreparedTables` bound) warm per-worker median: at least **45% lower** and **≤6.0 ms**; warm `tracemalloc` peak **≤1.2 MB**.
  - `6H1R9WID` warm per-worker median: at least **45% lower** and **≤15.0 ms**; warm `tracemalloc` peak **≤3.8 MB**.
  - `X07iYtp5` warm per-worker median: at least **10% lower** and **≤15.0 ms**; warm `tracemalloc` peak **≤1.4 MB**.
  - Exact JSON parity against `DeepCopyGroupCloner`, zero `State.replies` mutation, and zero disk/network/save side effects during warm projections.

**Non-Goals:**

- Adding any cross-request reply cache, memoizing projections across requests, or relaxing `STATE_LOCK`.
- Reordering `ffbe_pipeline.PIPELINE`, modifying `PIPELINE_EDGES`, or removing `serve_diamonds` from the pipeline.
- Refactoring `ffbe_player._serve_lapis_shop()` (which mixes bundle listing with purchase command handling) or `revival_economy.project()` (which only fires on reward-carrying replies outside the primary login/world bottleneck).
- Modifying encrypted transport, prepared asset formats, manifest schemas, CLI JSON outputs, or gameplay/economy/save semantics.

## Decisions

### Data flow

```mermaid
flowchart LR
    Req["Native POST under STATE_LOCK"] --> Pipe["ffbe_pipeline.reply_pipeline"]
    Pipe --> Dia["serve_diamonds / serve_favourite_info"]
    Pipe --> Ver["serve_version_table -> PreparedTables.project_versions"]
    Pipe --> Gate["serve_event_gate"]
    Gate --> NGD["native_gate_dates"]
    Gate --> Win["gate_windows / apply_availability"]
    Gate --> Sw["serve_switches"]
    Gate --> Sched["_publish_reward_schedules"]
    Dia --> Cloner["GroupCloner Protocol (TargetedGroupCloner)"]
    Ver --> Cloner
    NGD --> Cloner
    Win --> Cloner
    Sw --> Cloner
    Sched --> Cloner
    Cloner --> Out["Private reply dict (untouched groups shared read-only)"]
```

### SOLID Mapping

| Principle | Concrete Design |
|---|---|
| **Single Responsibility (S)** | `source/server/reply_projection.py` owns copy-on-write group cloning and nested-value safety fallback. `exvius_events.py`, `revival_events.py`, `ffbe_player.py`, and `ios_server/preparation.py` retain only their domain projection rules. |
| **Open/Closed (O)** | New single-group reply projections or alternate cloning strategies (such as `DeepCopyGroupCloner` for parity tests) plug into `GroupCloner` via optional `*, cloner: GroupCloner \| None = None` injection or `using_cloner(cloner)` without editing callers or duplicating row-cloning logic. |
| **Liskov Substitution (L)** | `TargetedGroupCloner` and `DeepCopyGroupCloner` satisfy identical `clone_spec(spec, *groups)` and `replace_group(spec, group, rows)` postconditions: the returned dict is a new top-level mapping, missing target group keys stay absent (never inserting `[]`), non-list target groups / non-`dict` rows / `dict` subclasses (`type(row) is not dict`) fall back to `copy.deepcopy`, `replace_group` owns a cloned copy of `rows` under both cloners, every named target group and its rows are private copies safe to mutate in place, untouched sibling groups are read-only, and the input `spec` is never mutated. |
| **Interface Segregation (I)** | `GroupCloner` exposes only two narrow projection methods (`clone_spec`, `replace_group`); module-level convenience wrappers and `using_cloner()` live outside the `Protocol`, and callers never depend on engine state, `PreparedTables`, or HTTP handlers. |
| **Dependency Inversion (D)** | Each targeted projection function accepts an optional keyword-only `*, cloner: GroupCloner \| None = None` parameter (resolving to the active cloner from a `contextvars.ContextVar` initialized to the stateless `TargetedGroupCloner` singleton) rather than hardcoding `copy.deepcopy`, allowing direct unit injection and scoped `using_cloner(DeepCopyGroupCloner())` end-to-end `reply_pipeline()` oracle runs without global monkey-patching. |

### Key Technical Decisions

1. **Create a pure stdlib leaf module `source/server/reply_projection.py` with `GroupCloner`, `TargetedGroupCloner`, `DeepCopyGroupCloner`, and scoped `using_cloner()`.**
   - *Rationale:* Four separate modules (`exvius_events.py`, `revival_events.py`, `ffbe_player.py`, and `ios_server/preparation.py`) need identical copy-on-write cloning semantics. A stdlib-only leaf module (`contextlib`, `contextvars`, `copy`, `typing`) avoids code duplication, guarantees zero engine imports on `ios_server` diagnostic paths, supports direct `*, cloner: GroupCloner | None = None` injection on each targeted projection function, and provides a `contextvars.ContextVar`-backed `using_cloner(cloner)` context manager so fixed-signature `reply_pipeline()` parity tests can run under `DeepCopyGroupCloner` without mutating module globals.
   - *Alternatives considered:* Inlining `dict(spec)` + `[dict(r) for r in rows]` at every call site (rejected: repeats edge-case handling for non-dict rows and nested values across four files, and loses an injectable oracle seam); deep-copying once at `reply_pipeline` entry (rejected: still deep-copies every untouched 1 MB group once per request and breaks direct callers of `project_versions()` / `gate_windows()` / `serve_switches()` that expect input immutability).

2. **Use fast flat-row `dict(row)` copying with automatic fallback to `copy.deepcopy(row)` when a row is not a plain flat `dict` or contains a nested mutable container.**
   - *Rationale:* Auditing all 49 payloads in `source/server/responses.json` confirmed **0** nested dicts or lists inside any reply group row; native FFBE wire rows are flat `{str: str}` mappings. Checking `type(row) is dict and all(type(v) is str or isinstance(v, _SCALAR) for v in row.values())` (falling back to `copy.deepcopy` for `dict` subclasses, non-`dict` rows, non-list group values, or non-scalar values) avoids `copy.deepcopy`'s recursive dispatch and memo-dict overhead on the 99.99%+ flat-row case while guaranteeing LSP parity with `DeepCopyGroupCloner`. Missing target group keys remain absent rather than inserting `[]`, and `replace_group(spec, group, rows)` owns a cloned copy of `rows` under both cloners so post-call mutation of caller-owned `rows` behaves identically.
   - *Alternatives considered:* Unconditional `dict(row)` without nested-value checks (rejected: a caller mutating a nested list inside a synthetic test row could observe aliasing compared to `copy.deepcopy`); unconditionally calling `copy.deepcopy(row)` per row (rejected: still runs ~190k recursive `deepcopy` calls over 1,267 gate rows × ~25 fields).

3. **Apply targeted group cloning to all six measured single-group projections and make `native_gate_dates()` skip copying when no digit timestamps exist.**
   - *Rationale:*
     - `exvius_events.native_gate_dates(spec)` only rewrites digit-only `DATE_START`/`DATE_END` fields in `0xkoNP8U`. On `lEHBdOEf` and `6H1R9WID`, the 2 template `0xkoNP8U` rows in `responses.json` carry digit timestamps, so `TargetedGroupCloner` clones only those 2 rows (avoiding the 31-group whole-spec deep copy on `6H1R9WID`); when no row contains a digit timestamp (such as callers passing already-formatted ISO dates), returning `spec` directly avoids even cloning `0xkoNP8U`.
     - `exvius_events.apply_availability(spec, ...)` and `revival_events.EventPlan.gate_windows(spec)` only filter/update rows in `0xkoNP8U`.
     - `ffbe_player.serve_switches(spec, reply_id=None)` already uses shallow `dict(spec)` on lines 908 and 917 when synthesizing `8J1R5PXG`; updating line 931 to clone only `switch_groups` eliminates a 7.6 ms full-spec deep copy on `lEHBdOEf` that modified 1–3 switch rows.
     - `ffbe_player.serve_diamonds(spec)` and `ffbe_player.serve_favourite_info(spec, reply_id)` replace only a single top-level key (`J3pAG0I5` or `F2pYJGt5`) via `replace_group()`, eliminating 2.8–2.9 ms full-spec deep copies on `6H1R9WID`, `75fYdNxq`, and `X07iYtp5`.
     - `ios_server.preparation.PreparedTables.project_versions(spec)` modifies only `c1qYg84Q`, eliminating a ~3.4 ms full-spec deep copy on prepared `75fYdNxq` (`InitializeRequest`).
   - *Alternatives considered:* Removing `serve_diamonds` from `PIPELINE` (rejected: `serve_diamonds` is referenced by `PIPELINE_EDGES` and legacy regression expectations; replacing its `copy.deepcopy(spec)` with `replace_group()` recovers the full 2.8 ms cost with zero pipeline-edge churn).

4. **Fix in-place `jBL5XNf6` mutation in `ffbe_player._publish_reward_schedules()` and capture its return value in `serve_event_gate()`.**
   - *Rationale:* Both branches of `_publish_reward_schedules()` currently mutate their caller's mapping/list in place: line 3157 writes `spec['jBL5XNf6'] = schedules` directly onto `spec` when `reward_ids` is non-empty, and line 3159 (`schedules = spec.setdefault('jBL5XNf6', []); schedules.extend(...)`) mutates an existing `jBL5XNf6` list in place when `reward_ids` is empty. Previously this only avoided mutating `State.replies` or caller fixtures because upstream steps inside `serve_event_gate` happened to deep-copy `spec`. Cloning the outer `spec` and `jBL5XNf6` via `reply_projection` across both branches, returning the updated `spec`, and capturing `spec = _publish_reward_schedules(spec, raids)` at `serve_event_gate()` line 3202 enforces per-step copy-on-write isolation regardless of upstream copy behavior.
   - *Alternatives considered:* Leaving `_publish_reward_schedules` as-is and relying on `serve_event_gate`'s `_as_spec` (rejected: `_as_spec` is shallow `dict(spec)`, so `spec['jBL5XNf6']` would still alias a caller's or template's `jBL5XNf6` list across requests, and direct callers of `_publish_reward_schedules` would observe outer-dict mutation).

### Cache, Concurrency & Compatibility Invariants

- **Zero new caches:** No cross-request cache is introduced, so retained memory overhead is 0 bytes and there are no root, profile, generation, campaign-state, or clock/DST invalidation hazards.
- **Concurrency & isolation:** Under `STATE_LOCK` (and in concurrent unit tests reading a shared template), no projection mutates its input `spec`, nested rows, or `State.replies`. Every step that edits a group owns a fresh top-level dict and fresh group list/rows before writing.
- **Native & legacy compatibility:** Exact JSON output, encrypted reply bytes, advertised table versions (364 tables + global counters), event gate bounds, switch containers, reward schedules, save persistence, RNG state, and `legacy` Android/browser behavior remain identical.

## Risks / Trade-offs

- **Risk: Another downstream pipeline step mutates an untouched group in place while implicitly relying on an earlier `copy.deepcopy(spec)`.** → Mitigation: Audit all remaining `PIPELINE` steps on the four hot carriers and add a whole-pipeline immutability BDD test that snapshots all 49 `State.replies` templates before running `reply_pipeline` across every carrier (under both `ios-revival` and `legacy` profiles) and asserts exact equality afterward.
- **Risk: Synthetic test inputs containing nested lists/dicts inside a row could alias if shallow-copied.** → Mitigation: `TargetedGroupCloner` falls back to `copy.deepcopy(row)` whenever any value in a row is not an immutable scalar (`str`, `int`, `float`, `bool`, `None`), verified by a dedicated unit test.
- **Risk: Line-ending churn in `source/server/ffbe_player.py` (CRLF).** → Mitigation: Preserve CRLF endings in `ffbe_player.py` and verify diff hygiene with `git -c core.whitespace=cr-at-eol diff --check`.
- **Risk: Importing `reply_projection` from `ios_server/preparation.py` could accidentally pull in engine modules on read-only CLI paths (`verify-data`, `doctor`, `status`).** → Mitigation: Keep `reply_projection.py` strictly stdlib-only and verify via subprocess test that importing `ios_server.preparation` never imports `data_paths`, `capture_server`, `ffbe_state`, or `player_state`.
- **Trade-off: Untouched sibling groups in a returned reply dict share read-only references with the input `spec` until a step modifies them.** → Mitigation: This matches the existing contract already used by `serve_version_table`, `echo_client_group`, `revival_boot.project_early_versions`, and `serve_switches` lines 908/917; replies are serialized to JSON and discarded immediately after `reply_pipeline` returns.
- **Verification limit:** Host unit/BDD tests and `reply_pipeline` benchmarks do not establish physical-iPhone acceptance. After implementation, manually verify on the physical iPhone: fresh launch login, Home/Vortex opening, completing a quest and post-battle re-login, and confirming displayed Lapis, Vortex gates, and switch unlocks remain intact.
