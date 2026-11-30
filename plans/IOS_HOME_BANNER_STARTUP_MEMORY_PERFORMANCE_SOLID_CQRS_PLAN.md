# Native iOS Home Carousel Startup Memory — SOLID / CQRS Plan

Plan status: proposed from read-only baseline measurements on November 29, 2026. No implementation is included.

## 1. Goals & Measured Bottleneck

Keep the replay home-carousel artwork snapshot file-backed after validation instead of retaining every PNG body in the gameplay engine. Preserve source freshness checks and exact native image responses while reducing startup allocations and time.

The native path is:

source/exvius/macos_ios_server.py start → ios_server.cli.serve() → ios_server.service.Service.start() → ios_server.hosting.Gameplay.start() → ios_server.engine.Engine(config, prepared=True).initialize(lease=lease) → ios_server.home_banners.current() → home_banners.load() plus source freshness collection.

Engine initialization binds the returned Home Banners object for its lifetime. The native image path is source/server/capture_server.py Handler._cdn_fetch() → ios_server.banner_delivery.serve() → ios_server.home_banners.Artwork.lookup() → Banners.lookup().

On current shared host data, a disposable published snapshot contained 781 source images and 720 unique published files. The source PNGs totaled 155,298,942 bytes; unique published PNGs totaled 141,289,348 bytes. A first home_banners.current() call took 2.540 seconds median across seven fresh worker processes (2.533–2.543 s); one immediate repeat per process took 2.510 seconds (2.504–2.514 s). With tracemalloc, three fresh workers measured a 301,828,686-byte median peak (301,828,231–301,830,378) and 143,299,422 bytes retained after the query (143,299,065–143,301,161).

The profile attributes 1,562 calls to banner_fit.inspect() and 1,562 full Pillow image loads: one inspection of each published image in home_banners.load(), then another of each source image in home_banners._collect(). The first pass retains the unique published bodies in Banners.files while the second pass retains all source bodies in Inputs.images. This is a startup and host-memory cost; it does not prove a physical-iPhone frame-rate or network-throughput improvement.

### Implementation-phase targets (not measured gains)

| Metric | Current measured baseline | Falsifiable implementation target |
|---|---:|---:|
| First home_banners.current() call, fresh application process | 2.540 s median | At most 80% of a paired same-host, same-input remeasured baseline |
| Warm repeated home_banners.current() call | 2.510 s median | At most 80% of a paired same-host, same-input remeasured baseline |
| Peak traced Python allocations for current() | 301,828,686 bytes median | At most 10% of the paired baseline |
| Traced Python allocations retained after current() returns | 143,299,422 bytes median | At most 4 MiB; no retained PNG bodies |
| Native GET/HEAD compatibility | Exact current bytes and headers required | Exact bytes, length, aliases and status behavior; report paired host p50/p95, with no physical-network claim |

The timing and memory targets are implementation gates, not projected results. Before/after measurements must use the same corpus, interpreter, disposable-root setup and cache conditions.

### Non-goals

- Do not change event selection, replay policy, campaign state, settings, RNG, image bytes, image URLs, prepared generation identity or saved data.
- Do not change summon artwork fitting or its separate performance plan.
- Do not add a process-wide image cache, skip source freshness checks, or make startup repair missing/stale snapshots.
- Do not change ordinary CDN delivery, native table/sound delivery, CLI contracts, legacy behavior, dependencies, launchers or the active installation.

## 2. Baseline Measurements & Reproduction

Environment: existing .venv-ios interpreter, Python 3.12.13, Pillow 13.0.0, macOS 27.2.1 arm64. Input was the existing source/out/browser-data tree, read-only. The benchmark first prepared one home-art snapshot under TemporaryDirectory, then used seven child processes. Each child timed a first current() call and one immediate repeat; three workers separately traced allocations, and one worker separately profiled a third call. Imports and Configuration construction were outside the timers. No test suite ran alongside the measurements.

The OS file cache was not flushed. Preparation warmed the shared input and disposable snapshot; “first” means a fresh Python process with no application result cache, not cold storage, module-import time, whole-server startup or iPhone latency. home_banners.current() has no result cache, so the warm repeat still revalidated the full snapshot and source inventory.

| Measurement | Result |
|---|---:|
| Input areas / source images | 856 / 781 |
| Source image bytes | 155,298,942 |
| Published image entries / unique files | 781 / 720 |
| Unique published image bytes | 141,289,348 |
| First current() call | 2,540.245 ms median; 2,533.235–2,543.474 ms |
| Immediate repeated current() call | 2,509.593 ms median; 2,503.773–2,513.563 ms |
| current() peak traced Python allocations | 301,828,686 bytes median; 301,828,231–301,830,378 |
| Allocations retained after current() | 143,299,422 bytes median; 143,299,065–143,301,161 |

One separate cProfile call took 2,853.278 ms under instrumentation. It recorded 1,562 banner_fit.inspect() calls and 1,562 ImageFile.load() calls. That profile is attribution only and is excluded from the uninstrumented timing statistics.

These allocation figures are tracemalloc measurements, not process RSS. Pillow’s native allocations are not fully represented. The host-side microbenchmark does not include the TLS socket, iPhone, app launch, display decode, or the other prepared-table, summon-art and sound validation performed during Engine.initialize().

### Reproduction command

Run from the repository root. It reads source/out/browser-data, creates a disposable snapshot and runtime under the system temporary directory, audits query workers for writes and sockets, and removes the snapshot when the command exits.

~~~sh
.venv-ios/bin/python -B - <<'PY'
import gc, importlib.metadata, json, os, platform, statistics, subprocess, sys, tempfile, time
from pathlib import Path
sys.path[:0] = ['source', 'source/server']
from ios_server.config import Configuration
from ios_server import home_banners

WORKER = r'''
import cProfile, gc, json, os, pstats, sys, time, tracemalloc
from pathlib import Path
sys.path[:0] = ['source', 'source/server']
from ios_server.config import Configuration
from ios_server import home_banners
root, data, role = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
config = Configuration(root, data)
assert not {'capture_server', 'player_state', 'data_paths'} & set(sys.modules)
def audit(event, args):
    if event.startswith('socket.'):
        raise AssertionError('unexpected network activity: ' + event)
    if (event == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike))
            and len(args) > 2 and isinstance(args[2], int)
            and args[2] & (1 | 2 | 8 | 64 | 512 | 1024)):
        raise AssertionError('query attempted a write: ' + str(args[0]))
    if event in ('os.mkdir', 'os.remove', 'os.unlink', 'os.rmdir', 'os.rename', 'os.replace'):
        raise AssertionError('query attempted a filesystem mutation: ' + event)
sys.addaudithook(audit)
def current():
    value = home_banners.current(config)
    assert value is not None
    return value
start = time.perf_counter(); snapshot = current()
first_ms = (time.perf_counter() - start) * 1000
image_count, file_count = len(snapshot.manifest['images']), len(snapshot.files)
del snapshot; gc.collect()
start = time.perf_counter(); snapshot = current()
warm_ms = (time.perf_counter() - start) * 1000
del snapshot; gc.collect()
current_bytes = peak_bytes = None
if role == 'trace':
    tracemalloc.start(); snapshot = current()
    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert len(snapshot.manifest['images']) == image_count
    assert len(snapshot.files) == file_count
    del snapshot; gc.collect()
profile_rows = []
if role == 'profile':
    profile = cProfile.Profile(); profile.enable(); snapshot = current(); profile.disable()
    for (filename, line, name), (_, calls, own, total, _) in pstats.Stats(profile).stats.items():
        if 'home_banners.py' in filename or name in ('read_bytes', 'inspect', 'read', 'load'):
            profile_rows.append({'function': f'{Path(filename).name}:{line}:{name}',
                                 'calls': calls, 'self_ms': own * 1000, 'total_ms': total * 1000})
    profile_rows.sort(key=lambda row: row['total_ms'], reverse=True)
    profile_rows = profile_rows[:12]
    del snapshot; gc.collect()
print(json.dumps({'first_ms': first_ms, 'warm_ms': warm_ms,
                  'retained_bytes': current_bytes, 'peak_bytes': peak_bytes,
                  'images': image_count, 'files': file_count, 'profile': profile_rows}))
'''

with tempfile.TemporaryDirectory(prefix='ios-home-banner-profile-') as temporary:
    runtime = Path(temporary) / 'runtime'
    data = Path('source/out/browser-data').resolve()
    config = Configuration(runtime, data)
    prepared = home_banners.prepare(config)
    snapshot = home_banners.load(config)
    source_records = snapshot.manifest['sources']['images']
    source_bytes = sum((data / row['path']).stat().st_size for row in source_records.values())
    unique = {row['path']: row for row in snapshot.manifest['images'].values()}
    published_bytes = sum(row['size'] for row in unique.values())
    del snapshot
    assert not config.state_file.exists()
    results = []
    for index in range(7):
        role = 'trace' if index < 3 else 'profile' if index == 3 else 'plain'
        child = subprocess.run([sys.executable, '-B', '-c', WORKER,
                                str(runtime), str(data), role],
                               check=True, capture_output=True, text=True)
        results.append(json.loads(child.stdout))
    first = [row['first_ms'] for row in results]
    warm = [row['warm_ms'] for row in results]
    traced = [row for row in results if row['peak_bytes'] is not None]
    print(json.dumps({
        'python': sys.version.split()[0],
        'pillow': importlib.metadata.version('Pillow'),
        'platform': platform.platform(),
        'areas': prepared['areas'],
        'source_images': len(source_records),
        'source_bytes': source_bytes,
        'published_images': prepared['images'],
        'published_unique_files': prepared['files'],
        'published_unique_bytes': published_bytes,
        'trials': len(results),
        'warm_repetitions_per_process': 1,
        'first_ms': {'median': statistics.median(first), 'min': min(first), 'max': max(first)},
        'warm_ms': {'median': statistics.median(warm), 'min': min(warm), 'max': max(warm)},
        'tracemalloc_peak_bytes': [row['peak_bytes'] for row in traced],
        'tracemalloc_retained_bytes': [row['retained_bytes'] for row in traced],
        'one_cprofile_call': results[3]['profile'],
    }, indent=2))
PY
~~~

The explicit prepare step above writes only below the temporary runtime root. Query workers refuse filesystem mutations and socket activity. The active runtime, campaign, certificate identity, service, shared source files and device settings are not used for writes or lifecycle actions.

## 3. Architecture Overview (CQRS + SOLID)

~~~mermaid
flowchart LR
  Start["macos_ios_server.py start"] --> Service["Service.start; existing runtime lease"]
  Service --> Gameplay["Gameplay.start"]
  Gameplay --> Engine["Engine.initialize; select ios-revival"]
  Engine --> Current["home_banners.current"]
  Current --> Load["load manifest and verify output hashes"]
  Current --> Inspect["inspect source PNGs without retaining bodies"]
  Load --> Bound["Banners metadata for one root and generation"]
  Inspect --> Bound

  Verify["verify-home-banners"] --> Query["cli.main / commands.prepare"]
  Query --> Current

  Prepare["prepare-home-banners"] --> Command["home_banners.prepare"]
  Command --> Collect["collect PNG bytes for explicit publication"]
  Collect --> Publish["atomic private snapshot publication"]
  Publish --> Load

  Native["capture_server.Handler._cdn_fetch"] --> Delivery["banner_delivery.serve"]
  Delivery --> Source["Banners.open_verified"]
  Source --> Blob["contained descriptor; per-request hash"]
  Blob --> Reply["bounded GET stream or body-free HEAD"]
~~~

### CQRS Boundary

- Query path: verify-home-banners (and check-update via ios_server/update_queries.py) calls home_banners.verify() → current(). It reads the current pointer, manifest, published files and source facts. It performs no writes, network I/O, writer-lock acquisition, campaign initialization, state mutation or capture_server/player_state/data_paths imports. A missing or stale snapshot remains a visible error; the query never prepares it.
- Startup path: start is an explicit lifecycle command. Service.start() already holds the existing exclusive runtime lease before Gameplay.start() calls Engine.initialize(). home_banners.current() performs read-only validation under that existing lease and takes no additional lock. Engine initialization remains responsible for profile selection and prepared asset validation before capture_server is imported.
- Command path: prepare-home-banners (and update via ios_server/update_commands.py) calls home_banners.prepare(), which keeps the existing runtime lock, source collection, immutable generation write and atomic pointer publication. Only this explicit command may stage or publish snapshot files. It does not initialize the campaign or download content.
- Request path: a home image GET or HEAD remains a read-only projection. It opens the selected prepared file, verifies its full recorded size and SHA-256 before headers, then closes the descriptor after the response. It does not read or write saves, select events, advance replay time, create a cache or prepare content.
- Native JSON output for prepare-home-banners and verify-home-banners remains one JSON document on stdout; diagnostics remain on stderr. Ordinary browser/legacy request handling is unchanged.

### SOLID Mapping

| Principle | Concrete mapping |
|---|---|
| Single Responsibility (S) | home_banners.py owns source inventory, snapshot validation and immutable publication. Banners owns read-only metadata and verified file access. banner_delivery.py owns native GET/HEAD headers and bounded response streaming. |
| Open/Closed (O) | Extend the existing VerifiedBlobSource contract already used by table_delivery.py and summon banner delivery. A home snapshot implements verified_size() and open_verified(); banner_delivery.py can route another file-backed source without importing home-specific filesystem logic into the engine or shared game handler. |
| Liskov Substitution (L) | Home Banners and test doubles follow VerifiedBlobSource semantics: unknown paths yield None, known paths yield the recorded length and a verified descriptor, corrupt files fail before success headers, and descriptors close after use. |
| Interface Segregation (I) | Keep collect(config) as the preparation-side result that may retain source PNG bytes. Add inspect(config) returning a frozen SourceInventory with facts only for startup and diagnostics. Keep Banners.files as ImageArtifact metadata; do not expose publication methods through the delivery contract. |
| Dependency Inversion (D) | banner_delivery.py depends on the narrow VerifiedBlobSource Protocol in verified_blob.py, not on a concrete Path layout. Production binds home_banners.Banners; BDD tests bind small fake sources. Reuse open_regular() and verify_and_rewind() for contained, no-follow file reads rather than adding a storage framework. |

### Cache, Concurrency & Compatibility Invariants

- The Engine owns one bound Banners snapshot for its lifetime. Its ImageArtifact metadata is bounded by the currently published image entries and contains paths, byte sizes, SHA-256 digests and dimensions, not image bodies.
- No cross-request result or integrity cache is added. current(config) still validates source freshness for the configured data root on every startup/diagnostic call. Its source facts include metadata-document hashes and every selected image path, digest and dimensions. The published pointer, manifest fingerprint and generation identify the immutable snapshot; the configured root remains its containment boundary.
- Replay week, saved policy, campaign state and wall-clock time affect carousel selection but not PNG identity. The native projection continues to compute those values through the existing engine path; this plan caches none of them.
- Each GET/HEAD reopens the selected image with regular-file and symlink checks, verifies all expected bytes, and uses that same descriptor for the response. Do not replace digest checks with stat metadata or trust a prior request. Memory during verification and streaming is bounded by the shared chunk size, independent of the full corpus size.
- GET bytes, HEAD Content-Length, Content-Type, immutable cache header, close behavior, all existing URL aliases, content-addressed filenames, missing-file 404s and corrupt-file errors remain compatible. The replay generation/version and published bytes do not change.
- Preserve atomic pointer replacement, prior-generation availability after failed preparation, explicit preparation, runtime-lease ownership and legacy profile isolation.

## 4. Planned Modules & File Changes

1. Modify source/ios_server/home_banners.py.
   - Change `from ios_server.banner_fit import inspect` to `from ios_server import banner_fit` so adding module-level `inspect(config)` does not shadow `banner_fit.inspect`.
   - Add a frozen ImageArtifact DTO for relative path, size, digest, width and height, plus a frozen SourceInventory DTO for query-side source facts and fingerprint.
   - Keep collect(config) for the explicit prepare command. Add inspect(config) that reads and validates one source PNG at a time, records its path/digest/dimensions, then releases its bytes. Both flows share source selection and metadata validation without changing overlay precedence or missing-art reporting.
   - Keep missing-pointer behavior in current(config): read and validate the pointer/manifest header first, return None when no snapshot exists, then inspect current sources and compare the complete source facts and fingerprint. Do not call collect() from a query.
   - Add `root: Path` to `Banners` (matching `banner_snapshots.Banners`) and store `ImageArtifact` metadata in `Banners.files` across both `load()` and `prepare()`. Split manifest reading from image loading so `current()` can pass its validated `SourceInventory` to the internal image loader. Verify every unique published file’s exact size and digest with a contained regular descriptor (checking intermediate directory symlinks plus `O_NOFOLLOW`) and bounded reads, deduplicating repeated `entry['path']` references while asserting metadata equality (mirroring `banner_snapshots._load_image`). Skip the second `banner_fit.inspect()` decode only when `doc['sources'] == validated_sources.sources` and `entry['sha256'] == doc['sources']['images'][name]['sha256']`; because published home images are byte-identical to the recorded source PNGs, the output size and SHA-256 check proves the published file matches the just-validated source PNG.
   - Preserve standalone load(config) validation: when no validated SourceInventory is supplied, inspect each unique published PNG one at a time, then discard its body instead of storing it. Banners.files remains metadata-only in both paths.
   - Implement the existing VerifiedBlobSource methods on Banners using a local contained-open helper (or by sharing `_open_contained_blob` via `verified_blob.py` if preferred). open_verified(relative) resolves only owned URLs, rejects escaping or symlinked paths, opens with O_NOFOLLOW, checks exact size/digest before yielding VerifiedBlob, and closes on exit. Keep lookup(relative) as a compatibility helper that reads one verified image when a byte-returning caller needs it.
   - Leave prepare(config) as the only publisher. It retains the source image bytes needed by _publish(), holds InstanceLock, builds metadata-only `Banners(config.root, directory, doc, files)` for `describe()`, and preserves the active pointer on failed staging or replacement.

2. Modify source/ios_server/banner_delivery.py.
   - Route home-carousel paths through the same file-backed GET/HEAD response helper used for summon images. Verify before response headers, stream GET in bounded chunks and return a body-free HEAD with the verified exact length.
   - Gate home delivery on `getattr(snapshot, 'home', None)` (do not fall back to treating a bare `banner_snapshots.Banners` as a home source on `owns(relative)`, which would return 404 instead of `False` when only summon banners are bound). When `.home` is present but does not implement `VerifiedBlobSource`, fail closed with 404 rather than falling back to unverified `.lookup()`.
   - Keep existing summon delivery unchanged. Preserve the home aliases accepted by home_banners.owns() and current status/header behavior.

3. Modify source/exvius/test_ios_home_banners.py.
   - Add BDD coverage for metadata-only snapshots, bounded startup allocations on a many-image synthetic fixture, source freshness without retained source bytes, file-backed GET/HEAD, exact content and headers across every existing alias, corrupt or missing images, encoded paths, escaping symlinks, concurrent requests and descriptor cleanup.
   - Verify failed publication leaves the previous pointer usable and a corrected retry publishes the expected generation.
   - Add an audit scenario proving verify-home-banners performs no writes, sockets, runtime-lock acquisition, campaign changes or engine imports.
   - Keep carousel policy, row ordering, event dates and URLs byte-for-byte compatible.

No changes are planned to source/exvius/macos_ios_server.py, source/ios_server/cli.py, source/ios_server/commands.py, source/ios_server/engine.py, source/ios_server/hosting.py, source/ios_server/service.py, source/server/capture_server.py, source/server/ffbe_banner.py, source/server/revival_marquee.py, campaign saves, launchers or requirements.

## 5. Verification, Benchmark & BDD Test Plan

### Given / When / Then scenarios

- Given a valid current snapshot with many distinct images, when verify-home-banners or prepared startup validates it, then only bounded image buffers and metadata are retained, source freshness is checked against the same paths/digests/dimensions, and the campaign/save bytes remain unchanged.
- Given the same source image edited in place without changing its length, when verify-home-banners runs, then inspect() detects the changed digest and reports a stale snapshot without writing or repairing it.
- Given a missing/corrupt/escaping published image, when load() or current() runs, then startup fails visibly before binding a partial Banners object and does not modify the pointer or image.
- Given a prepared image, when each supported URL alias receives GET or HEAD, then GET returns exact stored PNG bytes and HEAD returns the exact same Content-Length with an empty body and unchanged headers.
- Given a file changes after startup validation, when GET/HEAD verifies that file, then the request fails before success headers; a prior request cannot authorize a later body.
- Given concurrent requests for different or identical home images, when they stream, then each uses its own contained descriptor, exact bytes and length, and closes the descriptor even after a client write failure.
- Given preparation fails before pointer replacement, when preparation is retried after correcting the source or failure, then the old pointer remains usable until a complete new generation is atomically published.
- Given verify-home-banners runs under an I/O audit, when the query returns, then it has made no writes, network calls, locks, campaign changes or capture_server imports. The explicit prepare command is tested separately as the sole snapshot writer.
- Given legacy mode or summon-image paths, when the same banner delivery adapter runs, then their prior behavior remains unchanged.

### Implementation-phase verification commands

Run these in order with the prepared Python 3.12 interpreter. Socket-dependent suites need a test environment that permits their loopback listeners.

~~~sh
.venv-ios/bin/python -B source/exvius/test_ios_server.py
.venv-ios/bin/python -B source/exvius/test_ios_hosting.py
.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py
.venv-ios/bin/python -B source/exvius/test_ios_launcher.py
.venv-ios/bin/python -B source/exvius/test_ios_home_banners.py
.venv-ios/bin/python -B source/exvius/test_ios_banner_fitting.py
.venv-ios/bin/python -B source/exvius/test_ios_preparation.py
.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py
.venv-ios/bin/python -B source/exvius/test_ios_sound_delivery.py
.venv-ios/bin/python -B source/exvius/test_ios_updater.py
git diff --check
~~~

Current source shows the HomeEngine integration scenario prepares tables with preparation.prepare_data(self.config) before constructing Engine(config, prepared=True), while Engine.initialize() also requires `--vortex-art` (`packs`), prepared `sounds`, and prepared summon banners (`prepare-banners`). Record the current test baseline before implementation and keep any existing fixture-prerequisite failure separate from a regression in this change.

### Before/after benchmark protocol

- Re-run the Section 2 workload before and after on the same Mac, input root, Python/Pillow versions and disposable generation procedure. Keep the first current() call and warm repeat in fresh child processes; do not flush or claim to flush the OS file cache.
- Run tracemalloc and cProfile separately from latency samples. Report source/published image counts and bytes, first/warm median and min–max, retained and peak traced allocations, and cProfile call counts. Do not label traced bytes as RSS or a home-banner microbenchmark as full-server startup.
- Verify every source digest and PNG dimension, every published byte length and SHA-256, the immutable pointer, and exact GET/HEAD bodies and headers. Do not relax source freshness, path containment or per-request integrity to meet timing targets.
- After implementation, compare the same synthetic many-image fixture and a fresh disposable snapshot of current shared inputs. Confirm that no save, certificate, prepared shared file, server process or device setting was touched.
- Check repository status and run git diff --check; use git -c core.whitespace=cr-at-eol diff --check if any existing CRLF file is intentionally changed.

CLI stdout remains one JSON result for prepare-home-banners and verify-home-banners; diagnostics stay on stderr. Host tests and this benchmark do not establish physical-iPhone acceptance.

## 6. Risks, Tradeoffs & Manual iPhone Validation

File-backed delivery trades one long-lived image-body map for a fresh open and full checksum before each home image response. This bounds retained memory but adds host disk/hash work to GET and HEAD. Keep the prepared artifacts immutable, verify before headers, and measure host adapter p50/p95 against a paired baseline. The implementation should not claim a physical speedup from the current() benchmark.

The startup fast path skips a second PNG decode only after the source inspector has validated the current source PNG and dimensions, and only when the published file’s complete digest and size match that source identity. Standalone load() keeps its PNG validation, one file at a time, while discarding each body. Keep manifest, containment, size, freshness and digest checks strict; this plan does not accept metadata-only or stat-only integrity.

After implementation, manually open the Home carousel on the physical iPhone and confirm the same images, URLs, ordering, taps and return navigation, including after a normal app/server restart. Confirm there is no missing-art or required-data prompt. This must be a new device observation; the dated acceptance record’s existing Vortex and other core-flow results do not prove carousel download or rendering performance.
