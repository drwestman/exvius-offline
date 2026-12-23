# Design

## Context

See `proposal.md` for the measured startup cost. `Engine.initialize(prepared=True)` binds home artwork with `home_banners.current()`. That function must establish current source provenance and validate every published artifact before gameplay can use it. Today its source inspection hashes each image and calls `banner_fit.inspect()`, which fully decodes PNG pixels even when the selected path and content digest match the already validated snapshot. The returned `SourceInventory` and `ImageArtifact` are frozen metadata records; no image body is retained after startup validation.

**Baseline environment and conditions**

- Interpreter: `.venv-ios/bin/python -B`, Python 3.12.13, macOS arm64; standard-library timing and profiling only.
- Workload: current prepared shared content at `source/out/browser-data`; `home_banners.current()` validates all selected source image paths and a matching temporary private home-art snapshot. The measured snapshot contains 726 deduplicated output artifacts (141,612,500 bytes); selected source files total 155,296,034 bytes.
- Application cache: each first measurement is the first call in a fresh child process; two subsequent calls in that same process measure warm repeated work. Each of five workers ran sequentially. There is no home-art memoization in the current implementation. The OS filesystem cache was not flushed and was likely warm from temporary snapshot preparation and workload inventory.
- First-call median: **1,401.185 ms** (1,400.518–1,417.865 ms). Same-process warm median: **1,389.885 ms** (1,387.812–1,399.872 ms). A separate `tracemalloc` run measured a **7,418,318-byte peak** (Python traced allocations, not process RSS). A separate `cProfile` run attributed **1,145.679 ms cumulative** to 787 calls of `banner_fit.inspect()` and **1,076.079 ms** to Pillow image loading; instrumented cumulative time is attribution evidence, not the wall-clock baseline.
- Workload size is obtained from the current input and temporary output during the command below; no asset generation or private campaign data is embedded in the change. The command prepares only the home-art snapshot inside its auto-cleaned temporary root, creates no save, and never writes to the shared corpus.
- `git ls-files --eol` reports LF for `source/ios_server/home_banners.py`, `source/ios_server/banner_fit.py`, `source/exvius/test_ios_home_banners.py`, and `source/exvius/test_ios_hosting.py`. New OpenSpec files also use LF.

**Exact reproducible baseline command**, from the repository root:

```sh
.venv-ios/bin/python -B - <<'PY'
import json, statistics, subprocess, sys, tempfile, time, tracemalloc
from pathlib import Path
repo = Path.cwd()
sys.path[:0] = [str(repo / 'source'), str(repo / 'source/server')]
from ios_server.config import Configuration
from ios_server import home_banners

worker = r'''
import cProfile, json, pstats, sys, time, tracemalloc
from pathlib import Path
repo = Path.cwd()
sys.path[:0] = [str(repo / 'source'), str(repo / 'source/server')]
from ios_server.config import Configuration
from ios_server import home_banners
cfg = Configuration(Path(sys.argv[1]), repo / 'source/out/browser-data')
mode = sys.argv[2]
def run():
    return home_banners.current(cfg)
if mode == 'timed':
    samples = []
    for _ in range(3):
        started = time.perf_counter()
        result = run()
        samples.append((time.perf_counter() - started) * 1000)
    print(json.dumps({'samples_ms': samples, 'artifacts': len(result.files)}))
elif mode == 'profile':
    profile = cProfile.Profile()
    profile.enable()
    result = run()
    profile.disable()
    stats = pstats.Stats(profile)
    rows = []
    for (filename, line, name), (_, calls, _, cumulative, _) in sorted(
            stats.stats.items(), key=lambda item: item[1][3], reverse=True):
        if filename.startswith(str(repo / 'source')) or '/PIL/' in filename:
            rows.append({'function': name, 'file': filename, 'line': line, 'calls': calls,
                         'cum_ms': round(cumulative * 1000, 3)})
    print(json.dumps({'artifacts': len(result.files), 'top': rows[:20]}))
elif mode == 'memory':
    tracemalloc.start()
    started = time.perf_counter()
    result = run()
    elapsed = (time.perf_counter() - started) * 1000
    current, peak = tracemalloc.get_traced_memory()
    print(json.dumps({'elapsed_ms': elapsed, 'current_bytes': current,
                      'peak_bytes': peak, 'artifacts': len(result.files)}))
elif mode == 'audit':
    def audit(event, args):
        if (event == 'open' and len(args) > 2 and isinstance(args[1], str)
                and any(flag in args[1] for flag in 'wax+')):
            raise AssertionError(('write-open', args[:2]))
        if event.startswith('socket.'):
            raise AssertionError((event, args))
    sys.addaudithook(audit)
    before = set(sys.modules)
    result = run()
    imported = sorted({'capture_server', 'player_state', 'ffbe_state', 'data_paths'}
                      & (set(sys.modules) - before))
    print(json.dumps({'artifacts': len(result.files), 'engine_imports': imported}))
'''

def child(root, mode):
    completed = subprocess.run(
        [sys.executable, '-B', '-c', worker, str(root), mode],
        capture_output=True, text=True, check=True)
    return json.loads(completed.stdout)

with tempfile.TemporaryDirectory(prefix='bolt-home-snapshot-') as tmp:
    config = Configuration(Path(tmp) / 'private-root', repo / 'source/out/browser-data')
    prepared = home_banners.prepare(config)
    assert not config.state_file.exists()
    inventory = home_banners.inspect(config)
    source_rows = inventory.sources['images']
    source_bytes = sum((config.data / row['path']).stat().st_size for row in source_rows.values())
    timing_rows = [child(config.root, 'timed') for _ in range(5)]
    first = [row['samples_ms'][0] for row in timing_rows]
    warm = [sample for row in timing_rows for sample in row['samples_ms'][1:]]
    profile = child(config.root, 'profile')
    memory = child(config.root, 'memory')
    audit = child(config.root, 'audit')
    print(json.dumps({
        'python': sys.version.split()[0],
        'workers': len(timing_rows),
        'calls_per_worker': 3,
        'first_ms': {'median': statistics.median(first), 'min': min(first), 'max': max(first)},
        'warm_ms': {'median': statistics.median(warm), 'min': min(warm), 'max': max(warm)},
        'source_paths': len(source_rows),
        'unique_source_hashes': len({row['sha256'] for row in source_rows.values()}),
        'source_bytes': source_bytes,
        'temporary_snapshot_artifacts': prepared['files'],
        'temporary_snapshot_bytes': sum(
            path.stat().st_size for path in (config.root / 'assets/home-banners').rglob('*')
            if path.is_file()),
        'cprofile_top': profile['top'],
        'tracemalloc': memory,
        'read_only_audit': audit,
    }, indent=2))
PY
```

### CQRS Boundaries

`home_banners.current()` is called both while `Engine.initialize(prepared=True)` binds assets during explicit gameplay startup and from the read-only `verify-home-banners` query. The fast path remains a query: recompute source document hashes, resolve and containment-check every selected source path, hash every source image, validate the home snapshot identity, and verify every bound output file before returning metadata. It adds no disk cache, writes, network I/O, lock, campaign access, save initialization/repair, service startup, or engine import. `home_banners.prepare()` remains the explicit mutating command; it still performs full PNG validation and publishes atomically under `InstanceLock`.

## Goals / Non-Goals

**Goals:**

- Use Pillow's structural/dimension validation without pixel decompression only after the current selected path and complete SHA-256 match the validated snapshot; avoid repeated pixel decoding, not PNG, dimension, or freshness checks.
- Keep changed/new source images on the existing full validation path before reporting stale/error, and keep every published output blob's containment, size, and SHA-256 validation before binding.
- Target a paired `home_banners.current()` median of **500 ms or less and at least 60% below baseline**. These are implementation targets, not achieved results. *(Note: Python `tracemalloc` peak stays ~7.08 MiB because `_resolve_sources()` parses the 1.30 MB `event_art.json` via `json.loads()` before any PNG is inspected; optimizing JSON parsing is out of scope here.)*

**Non-Goals:**

- No metadata-only stat shortcut, skipped digest, cross-request/process cache, snapshot format change, asset preparation change, output-byte/version change, or gameplay/home-selection cache.
- No modification to campaign policies, state locks, runtime leases, startup lifecycle, APIs, HTTP GET/HEAD semantics, or Android/browser behavior.
- No claim that host-side startup validation predicts complete server startup or physical-iPhone responsiveness.

## Decisions

### Avoid pixel decompression only after exact source identity matches

Add `banner_fit.inspect_dimensions(raw)` that uses Pillow's existing PNG format/frame checks and `Image.verify()` to validate PNG structure, chunk checksums, and actual dimensions without calling `Image.load()`. In `home_banners._build_inventory()`, `current(config)` supplies the validated snapshot's source records. For each selected image it checks containment and recomputes the full content SHA-256. Only when both selected relative path and digest match the snapshot does it use the non-decompressing validator; changed, new, or reselected sources still use full `banner_fit.inspect()` before producing the same stale/error outcome as today. Direct `inspect(config)` and explicit preparation remain full validators. Document hashes, area mappings, and missing-source identity remain recomputed and compared.

This removes Pillow pixel decompression from the unchanged-input startup case without treating file metadata or stored dimensions as proof of freshness. Re-reading and hashing every source is intentionally retained; Pillow verifies the image's actual dimensions against snapshot metadata. Same-size edits, restored mtimes, and root/layout changes must still invalidate the snapshot.

**Alternatives considered**

- Keep full PNG decoding on every validation: simplest but retains the measured 1.15 s of repeated pixel decompression for content already validated during preparation and unchanged by its full digest.
- Cache image dimensions or source fingerprints process-wide: avoids checks but requires invalidation by data root, selected overlay, source path, profile/content generation, and source edits; reject to keep each query's current read behavior.
- Trust size/mtime or the snapshot generation alone: misses same-size edits and restored mtimes; reject.
- Trust the recorded dimensions without reopening the PNG: faster but can hide inconsistent metadata; verify actual dimensions and PNG structure through Pillow's existing non-decompressing validation.
- Re-decode only after loading output blobs: output integrity is independent of source freshness; keep both full hashes and exact error checks.

### Keep the hash dependency narrow and local

Use a narrow `HomePngInspector(Protocol)` in `home_banners.py` with distinct `inspect()` and `inspect_dimensions()` operations. The default frozen implementation delegates to `banner_fit`'s full and non-decompressing validators; tests inject a recording wrapper to prove only digest-matched inputs take the latter. Keep path selection, overlay precedence, symlink containment, hashing, stale comparison, and error handling in `home_banners.py`. Keep `SourceInventory` and `ImageArtifact` as frozen metadata DTOs; add no mutable payload cache or new module.

**Alternatives considered**

- Add a filesystem abstraction around the entire home-art module: broadens the change and duplicates existing `Path`-based patterns without helping the measured path.
- Add a boolean flag to `banner_fit.inspect()`: entangles full and metadata-only validation and weakens its single responsibility; use two explicit operations instead.
- Use a process-global helper cache: requires broader cache ownership/invalidation and is unnecessary for a one-time digest per startup.

### SOLID Mapping

- **Single Responsibility (S):** `home_banners.prepare()/collect()` own explicit full validation and publication; freshness inspection owns read-only provenance checks; `banner_fit.inspect()` remains the changed/new PNG validator; `banner_delivery` remains responsible for verified GET/HEAD delivery.
- **Open/Closed (O):** `HomePngInspector` allows deterministic test instrumentation or another validator without changing freshness policy or path selection.
- **Liskov Substitution (L):** the production and test inspectors return identical dimensions or raise equivalent validation errors for identical PNG bytes; full inspection retains the existing decoded-pixel behavior.
- **Interface Segregation (I):** the inspector exposes only two read-only PNG validation operations; it has no filesystem mutation, lock, network, campaign, or lifecycle methods.
- **Dependency Inversion (D):** source inventory construction depends on `HomePngInspector`, with the production adapter delegating to the established `banner_fit` validators.

### Cache, Concurrency & Compatibility Invariants

- **Ownership and invalidation:** introduce no cache. Every invocation recomputes source document and image hashes and revalidates the actual PNG dimensions. The snapshot's `source_root`, documents, selected area map, missing list, image path/hash/dimensions, and published output facts remain part of the freshness/validation comparison. Profile, campaign state, replay time, save generation, and RNG do not affect these source facts and are never cached.
- **Memory:** read one source PNG at a time, hash and validate it, and immediately release it (`del raw`) while retaining metadata rather than image bodies. Do not retain source or output bytes across calls. Preserve bounded chunked streaming verification (`verify_and_rewind`) for published output files.
- **Concurrency and locks:** freshness remains read-only and does not acquire a new lock. `Gameplay.start()` retains its existing exclusive runtime lease and lock lifecycle; explicit preparation retains `InstanceLock`; request delivery retains existing verified-descriptor handling.
- **Failure handling:** missing paths, escaping paths/symlinks, source edits, malformed changed PNGs, corrupt manifests, and corrupt output blobs fail visibly. Failed validation performs no repair, preparation, or partial publication.
- **Compatibility:** keep exact snapshot manifests, home banner IDs/URLs, cache versions, source pixels, GET/HEAD response bytes and lengths, missing-image behavior, saved policy, and legacy profile behavior. A prepared engine still validates every source and bound output before publishing a usable home-art binding.

### Data Flow

```mermaid
flowchart TD
    A[macos_ios_server.py start] --> B[ios_server.cli.serve]
    B --> C[Gameplay.start]
    C --> D[Engine.initialize prepared]
    D --> E[home_banners.current]
    E --> F[Read source docs and resolve contained image paths]
    F --> G[Hash each source image]
    G --> H{Path and SHA-256 match snapshot?}
    H -->|Yes| I[Pillow validates PNG structure and dimensions without pixel decode]
    H -->|No| J[Full banner_fit.inspect and stale/error]
    I --> K[Verify each published output blob]
    K --> L[Bind metadata-only ImageArtifact records]
    M[verify-home-banners query] --> E
    N[prepare-home-banners command] --> O[collect and full PNG validation]
    O --> P[Atomic private snapshot publication]
```

## Risks / Trade-offs

- **A digest still reads every source byte and output verification still reads every published byte** → retain those checks for correctness; target the demonstrated redundant pixel decode only.
- **Snapshot dimension metadata could be inconsistent** → compare it with actual dimensions returned by Pillow's non-decompressing validator; changed/new files still use full validation. Test tampered metadata, same-size edits, and read failures.
- **Filesystem changes during validation** → preserve current overlay selection and containment checks, hash the selected file on each invocation, and fail on I/O errors; do not cache source paths or fingerprints across calls.
- **A partial optimization may not meet the latency target on another host** → use paired same-host before/after runs with identical data and temporary snapshot setup; report host results separately from device acceptance.
- **Mac measurements do not establish device startup acceptance** → after implementation, manually confirm gameplay startup, home carousel display/taps, and relaunch on a physical iPhone without changing the saved campaign or prepared content.
- **Rollback** → revert the freshness-only path; no migration or prepared snapshot rewrite is required.
