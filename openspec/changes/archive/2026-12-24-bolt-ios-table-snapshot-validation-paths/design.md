# Design

## Context

See `proposal.md` for the measured opportunity. The production loader is `preparation.load_prepared()` in `source/ios_server/preparation.py`; it validates the selected immutable table generation before the prepared engine imports `capture_server`. The `ios-server` capability already specifies read-only verification and exact version delivery. No observable requirement changes, data migration, or spec delta is proposed.

The verified runtime is `.venv-ios/bin/python -B`, Python 3.12.13 on macOS 27.2.1 arm64. The repository config's auto-detected Rust stack label conflicts with the actual Python entrypoint, modules, and isolated interpreter; this design follows the verified Python source rather than that stale metadata.

**Reproducible baseline:** the fixture preparation writes only beneath `tempfile.TemporaryDirectory()` (which uses `$TMPDIR`). It creates the repository's synthetic, full 364-table fixture and snapshot; each timed load is read-only. Five fresh worker processes measure a first load after module imports, followed by five warm same-process repeats each. The OS file cache is warm because the fixture was just prepared; there is no `load_prepared` result cache. This is a host-side loader microbenchmark, not a production-corpus or full-startup result.

```sh
.venv-ios/bin/python -B - <<'PY'
import json, statistics, subprocess, sys
from pathlib import Path
sys.path[:0] = ['source', 'source/server', 'source/exvius']
import test_ios_preparation as fixture
from ios_server import preparation

worker = r'''
import gc, json, sys, time, tracemalloc
from pathlib import Path
sys.path[:0] = ['source', 'source/server', 'source/exvius']
from ios_server.config import Configuration
from ios_server import preparation
config = Configuration(Path(sys.argv[1]), Path(sys.argv[2]))
gc.collect(); tracemalloc.start(); t0 = time.perf_counter()
snapshot = preparation.load_prepared(config)
cold_ms = (time.perf_counter() - t0) * 1000
_, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
tables = len(snapshot.files); payload = sum(map(len, snapshot.files.values()))
del snapshot
warm = []
for _ in range(5):
    gc.collect(); t0 = time.perf_counter()
    snapshot = preparation.load_prepared(config)
    warm.append((time.perf_counter() - t0) * 1000)
    del snapshot
print(json.dumps({'cold_ms': cold_ms, 'peak': peak, 'warm_ms': warm,
                  'tables': tables, 'payload': payload}))
'''
case = fixture.NativePreparation()
case.setUp()
try:
    case.fixture()
    preparation.prepare_data(case.config)
    rows = []
    for _ in range(5):
        run = subprocess.run(
            [sys.executable, '-B', '-c', worker,
             str(case.config.root), str(case.config.data)],
            cwd=Path.cwd(), check=True, capture_output=True, text=True)
        rows.append(json.loads(run.stdout))
    cold = [row['cold_ms'] for row in rows]
    warm = [value for row in rows for value in row['warm_ms']]
    peaks = [row['peak'] for row in rows]
    print(json.dumps({
        'tables': rows[0]['tables'], 'payload_bytes': rows[0]['payload'],
        'cold_ms': [statistics.median(cold), min(cold), max(cold)],
        'warm_ms': [statistics.median(warm), min(warm), max(warm)],
        'cold_tracemalloc_peak_bytes': [statistics.median(peaks), min(peaks), max(peaks)]
    }, sort_keys=True))
finally:
    case.doCleanups()
PY
```

Baseline results: **364 table files / 3,940,909 payload bytes**; first-load median **274.075 ms** (273.102–277.189), warm median **61.961 ms** (61.318–64.492), and first-load traced peak **12,015,862 bytes** (12,015,790–12,015,970). The latter is Python allocation peak, not RSS; **3,940,909 bytes** of table bodies remain in the returned snapshot until it is released. Separate `cProfile` attribution recorded 530,986 calls in 129 ms, including 1,462 `Path.resolve()` calls (54 ms cumulative), 367 `private_path()` calls, and 12,342 `lstat()` calls. Profiling overhead is not mixed into the timing samples.

All expected implementation and test files (`preparation.py`, `test_ios_preparation.py`, `test_ios_full_tables.py`, and `test_ios_hosting.py`) currently use uniform LF endings.

### CQRS Boundaries

- `load_prepared()` remains a read-only validator used by both the startup command and `verify-data`; it performs no writes, network I/O, or lock acquisition. The startup path already holds the runtime lease in `Service.start()`. Diagnostics remain outside the canonical engine aggregate: they do not import `capture_server`, `player_state`, or `data_paths`.
- `verify-data` continues to run its lean source-freshness inspection without preparing data, repairing a save, or starting a service. This optimization changes neither command/query assignment nor any HTTP transport behavior.
- `start` keeps its existing lifecycle: `macos_ios_server.py` → `ios_server.cli.serve()` → `Service.start()` → `Gameplay.start()` → `Engine.initialize(prepared=True)` → `preparation.open_prepared()` → `load_prepared()` → canonical engine import. After startup, `capture_server.Handler._cdn_fetch()` routes table GET/HEAD requests to `ios_server.table_delivery.serve()`; that path is unchanged.

## Goals / Non-Goals

**Goals:**

- Reduce repeated filesystem path-resolution work while each published table is validated.
- Meet the proposal's paired same-fixture targets: warm median at most **55.8 ms**, and fresh-worker first-load median at most **252 ms**.
- Preserve per-file containment validation, all published size/SHA-256/MD5 checks, native decoding and index validation, returned table bytes, and exact path lookup.

**Non-Goals:**

- Any content, manifest, version, save, wire-contract, or legacy-profile change.
- A cache across `load_prepared()` calls, replacing full integrity checks with metadata, or reducing table decoding/validation.
- Lowering the snapshot's retained table-body memory; this change adds only one call-local resolved `Path`.
- Claims about end-to-end startup or physical-iPhone latency from this microbenchmark.

## Decisions

### Reuse one resolved generation root per load

```mermaid
flowchart LR
    Entry["macos_ios_server.py start"] --> Service["cli.serve / Service.start"]
    Service --> Gameplay["Gameplay.start / Engine.initialize"]
    Gameplay --> Open["preparation.open_prepared"]
    Open --> Load["load_prepared"]
    Load --> Root["Resolve selected generation once"]
    Root --> File["For each table: private_path root check"]
    File --> Contain["Resolve table path and check against pinned generation"]
    Contain --> Integrity["Size + SHA-256 + MD5 + native validation"]
    Integrity --> Snapshot["PreparedTables exact-byte lookup"]
    Snapshot --> CDN["capture_server → table_delivery GET/HEAD (unchanged)"]
```

Keep the selected generation directory's canonical path in a local variable after validating the pointer and generation. Each file still goes through `runtime.private_path()` for runtime-root containment, and each resolved table path is still compared with the call-local canonical generation path before reading. Reuse only the stable right-hand comparison value; do not cache file paths or hashes. The local value is keyed by the already-selected `config.root` and pointer generation and disappears when `load_prepared()` returns or raises.

Alternatives:

- **Re-resolve the generation directory for every table:** current behavior; it repeats a filesystem walk for the same unchanged base path.
- **Cache path or validation results across startup calls:** rejected because roots, active generations, symlinks, and file contents can change; it would broaden invalidation and freshness risk.
- **Skip per-file resolution or use `stat`/mtime instead of reading and hashing:** rejected because it weakens path containment or integrity guarantees.

### Preserve the existing loader and delivery contracts

`load_prepared(config)` retains its signature and error behavior. `PreparedTables`, already a frozen dataclass in `preparation.py`, continues to own the validated manifest and exact table-byte map. `table_delivery.serve()` and the existing `VerifiedBlobSource` protocol in `verified_blob.py` are untouched; sound and other file-backed assets keep their own per-request verification rules.

Alternatives:

- **Introduce a path cache, global registry, or new manifest field:** rejected; one function-local path value is sufficient and cannot outlive its validated generation.
- **Add a new filesystem `Protocol` or resolver object only to cache this path:** rejected as unnecessary indirection. The existing narrow `runtime.private_path()` helper remains the runtime-root containment seam, and focused tests exercise the production filesystem behavior.

### SOLID Mapping

- **Single Responsibility (S):** `preparation.load_prepared()` remains responsible for validating one published snapshot; `runtime.private_path()` remains responsible for private-root containment. `table_delivery.py` remains responsible for HTTP response delivery.
- **Open/Closed (O):** the optimization applies uniformly to manifest-selected table entries and does not add table-family branches, schema cases, or caller-specific behavior.
- **Liskov Substitution (L):** the existing `PreparedTables` frozen DTO and `load_prepared(config)` contract remain unchanged; callers receive the same table paths and byte values or the same validation errors.
- **Interface Segregation (I):** startup and `verify-data` continue using the existing narrow loader interface. No delivery or diagnostic caller gains a mutation-capable interface.
- **Dependency Inversion (D):** retain the existing `runtime.private_path()` boundary for root containment and the existing `VerifiedBlobSource` protocol for unrelated file-backed delivery. Do not invent a broader filesystem abstraction for a call-local path comparison.

### Cache, Concurrency & Compatibility Invariants

- **Ownership/bounds:** one `Path` value is retained only inside a single `load_prepared()` call. No global, process-lifetime, disk, campaign, or time cache is added; extra retained memory is O(1).
- **Invalidation:** the value is derived from the exact selected `config.root` and pointer generation. A different root or generation invokes a new loader call and computes a new value.
- **Concurrency:** no shared mutable state is introduced. Concurrent verifications each have their own local value; existing runtime-lock behavior at startup remains unchanged.
- **Validation:** every table file is still resolved and checked against both runtime-root and selected-generation boundaries before bytes are consumed. Full-byte length, SHA-256, MD5, localized-index, native decoding, and failure checks remain on every load.
- **Compatibility:** returned bytes, `PreparedTables.lookup()`, manifest/schema versions, HTTP GET/HEAD, bootstrap versions, legacy engine behavior, and error responses do not change.

## Risks / Trade-offs

- **The benchmark fixture is smaller than the shipped corpus** → Keep the target tied to the same 364-file fixture, report the exact 3.94 MB payload, and treat its timings as a loader-subpath baseline only. A paired implementation benchmark and host startup test are required before claiming a gain.
- **Generation directory changes during validation** → Compare each independently resolved file against the single canonical directory selected at the beginning of the load; an escaped or retargeted path still fails. Add regression cases for symlink replacement and corruption.
- **Path checks are security-sensitive** → Do not remove `private_path()`, per-file `resolve()`, or checksum/decode validation. Run exact-path, missing/corrupt, traversal, and symlink tests before considering the target met.
- **No physical device is available to this host measurement** → After implementation, perform manual physical-iPhone startup/gameplay smoke validation on the unchanged prepared generation. Host tests and this benchmark do not establish device acceptance.

No migration or rollback is needed: the proposal changes no persisted data or public contract. Reverting the local path reuse restores the current validation algorithm.
