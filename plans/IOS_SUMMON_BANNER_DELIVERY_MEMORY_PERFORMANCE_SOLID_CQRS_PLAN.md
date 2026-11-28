# Native iOS Summon Artwork Startup Memory — SOLID / CQRS Plan

Status: implemented in uncommitted worktree (against baseline `HEAD`
`cfe010e454569e6d6d0d38456491139fd2a9d53f`, November 28, 2026). Code changes,
review hardening, and core host verification suites are complete (see Sections 4
and 5); paired before/after benchmarks, `test_ios_connectivity.py`, and physical
iPhone validation remain pending. This is a startup-memory and read-delivery
change; the existing summon PNG preparation-performance plan targets encoder
time and remains separate.

## 1. Goals & Measured Bottleneck

The prepared iOS engine incurs three overlapping memory costs during startup
validation of summon artwork:

1. `banner_snapshots.load()` loads every fitted summon PNG into a process-lifetime
   `bytes` map (`Banners.files`) while validating it, retaining **346,448,182
   image-body bytes** for delivery.
2. While still holding that snapshot, `banner_snapshots.current()` calls
   `banner_inputs.collect()`, which parses all six `gacha_*.json` metadata
   documents via full-tree `json.loads()` (dominated by the 81.4 MB
   `source/server/gacha_named.json`), driving a **401.2 MB** `tracemalloc` peak
   and **465.3 MB** uninstrumented `ru_maxrss` delta on metadata parsing alone.
3. `banner_inputs.collect()` then reads and retains all 652 source PNGs
   (**80,115,511 bytes**) in `Inputs.images` even though the freshness query only
   needs their paths, hashes, and dimensions.

The real native startup call is `Engine.initialize(prepared=True)` →
`banner_snapshots.current()`; it measured a **751 MB traced Python allocation
peak** (dedicated traced worker) and a **930 MB increase in macOS process
high-water RSS** (uninstrumented worker) for the current corpus. The returned
snapshot retains **346,448,182 image-body bytes** for delivery. The delivery path
currently serves those bytes from memory for every fitted-image GET/HEAD.

The affected path is:

`source/exvius/macos_ios_server.py start` → `ios_server.cli.serve()` →
`Service.start()` → `Gameplay.start()` →
`ios_server.engine.Engine.initialize()` →
`banner_snapshots.current()` → `banner_snapshots.load()` plus source freshness
collection → `capture_server.Handler._cdn_fetch()` →
`ios_server.banner_delivery.serve()`.

Read-only verification callers (`verify-banners` via `ios_server.commands.prepare()`
and `check-update` via `ios_server.update_queries.DefaultSnapshotVerifier.verify_all()`)
also invoke `banner_snapshots.verify()` → `banner_snapshots.current()`.

Keep every source and published-output integrity/freshness check, but retain only
small metadata at startup, discard unneeded JSON subtrees while parsing
`gacha_*.json`, and release each transient PNG buffer immediately after
inspection. Re-open the selected immutable fitted PNG per request, verify it
before sending headers, and stream GET bodies in bounded chunks. Do not change
the renderer or output bytes.

### Implementation-phase targets (not measured gains)

| Metric | Current baseline | Falsifiable target |
|---|---:|---:|
| Cold application-cache `banner_snapshots.current()` time (uninstrumented) | 4.415 s median | No more than 1.10× its paired, same-input baseline median |
| Warm repeated `current()` time (uninstrumented) | 4.394 s median | No more than 1.10× its paired, same-input baseline median |
| Cold `tracemalloc` peak (dedicated traced worker) | 751,297,837 bytes median | At most 25% of its paired baseline peak |
| Cold process high-water RSS delta (uninstrumented worker) | 930,119,680 bytes median | At most 50% of its paired baseline delta |
| Fitted image-body bytes retained after snapshot bind | 346,448,182 bytes | Zero; the bound snapshot retains metadata only |
| Fitted-image GET/HEAD response time | Not measured in this turn | Paired same-host p95 no more than 1.25× baseline for the same paths and method |

The relative targets use a fresh before/after measurement because host memory
pressure and storage timing can vary. All returned image bytes, hashes, sizes,
dimensions, aliases and response headers must remain identical. As of November 28,
2026, the zero-retained-body invariant (`Banners.files` retains `ImageArtifact`
metadata only) is implemented and verified by tests; the paired before/after
latency, `ru_maxrss`, `tracemalloc`, and GET/HEAD p95 targets remain pending the
Section 5 benchmark rerun.

### Non-goals

- Do not change image fitting, renderer settings, snapshot fingerprints, native
  URLs, cache headers, HTTP methods, or content bytes.
- Do not optimize home-carousel images (which separately retain ~155 MB across
  781 PNGs in `home_banners.current()` and can be addressed in a separate plan),
  ordinary CDN files, Vortex packs, tables, or sound; each has a separate owner
  and delivery contract.
- Do not change campaign state, saves, replay/time policy, gameplay RNG, legacy
  behavior, request recording, CLI output, dependencies, or the active host.
- Do not lazily prepare missing or stale images, add a process-wide cache, or
  claim a measured iPhone speedup from this host benchmark.

## 2. Baseline Measurements & Reproduction

Environment: `.venv-ios/bin/python -B`, Python 3.12.13, Pillow 13.0.0,
macOS 27.2.1 ARM64. The query workload used the read-only shared input
`source/out/browser-data`. `prepare-banners` created its output snapshot under a
disposable temporary private root; no campaign or save was initialized. The
snapshot contained 652 available source images, 1,304 frame entries, 1,302 unique
published PNGs, and 346,448,182 unique PNG bytes.

Timing and `ru_maxrss` are measured in **uninstrumented** workers (no
`tracemalloc`), and Python allocation peaks are measured in **separate**
`tracemalloc` workers. Running `tracemalloc` while parsing the 81.4 MB
`gacha_named.json` adds substantial tracking overhead (~61% wall-clock slowdown
and ~313 MB extra `ru_maxrss`), so combining them in one worker distorts both
latency and RSS.

Five fresh uninstrumented workers measured one first `banner_snapshots.current()`
each, and one additional uninstrumented worker measured one first call plus five
warm repeats (dropping each returned object and running `gc.collect()` between
calls). Five fresh traced workers plus one traced warm-repeat worker measured
`tracemalloc` peak and retained allocations under the same protocol. Imports were
complete before measurement began. “Cold” means a fresh process with no
application cache; the filesystem page cache was warm from snapshot creation and
was not flushed. `current()` has no process-local result cache, so warm calls
reloaded and revalidated the same files.

| Resource measured | Worker mode | Cold first call: median (min–max) | Warm repeats: median (min–max) |
|---|---|---:|---:|
| `banner_snapshots.current()` elapsed time | Uninstrumented | 4.415 s (4.413–4.428 s) | 4.394 s (4.385–4.410 s) |
| `resource.getrusage().ru_maxrss` high-water delta | Uninstrumented | 930,119,680 B (930,004,992–930,316,288 B) | Not useful: the first call had already set the process high-water mark |
| Peak traced Python allocations | `tracemalloc` | 751,297,837 B (751,297,386–751,300,813 B) | 749,257,882 B (749,246,031–749,259,032 B) |

At return, traced allocations were **350,180,595 B median** (350,178,136–350,182,671 B)
and the snapshot held **346,448,182 bytes** of PNG bodies. `ru_maxrss` is a
process high-water value, reported here in macOS bytes; subtracting its pre-call
value is not instantaneous RSS or PSS. `tracemalloc` omits native Pillow
allocations and is not RSS. These are host startup-adapter measurements, not full
engine-startup or iPhone timing.

### Diagnostic attribution

Single-sample attribution probes (separated into uninstrumented and `tracemalloc`
workers; diagnostic only, not repeated latency baselines) isolate where the peak
inside `banner_inputs.collect()` comes from:

- **`banner_inputs.collect()` total:** 1.053 s uninstrumented, 553,631,744 B
  uninstrumented `ru_maxrss` delta, **401,215,566 B** `tracemalloc` peak,
  returning **80,115,511 B** of source PNGs across 652 files (82,672,225 B
  traced at return).
- **`gacha_*.json` full-tree `json.loads()` alone (zero PNGs read):** 0.258 s
  uninstrumented, **465,289,216 B** uninstrumented `ru_maxrss` delta,
  319,858,814 B `tracemalloc` peak in a comprehension — and **401,212,819 B**
  when keeping `raw` alongside `docs` for SHA-256 as `banner_inputs.collect()`
  currently does. Almost all of that allocation comes from
  `source/server/gacha_named.json` (81,353,972 B on disk, expanding to ~286 MB
  live / ~368 MB peak for full-tree `json.loads()`).

This confirms two things:
1. Eliminating only PNG-body retention (`346.4 MB` fitted outputs + `80.1 MB`
   sources) would still leave `banner_snapshots.current()` peaking at ~401 MB
   `tracemalloc` (~53% of baseline) and ≥465 MB uninstrumented `ru_maxrss` delta
   (~50% of baseline) from `gacha_named.json` parsing alone.
2. Pruning unneeded JSON subtrees during `json.loads()` (retaining only the
   keys consumed by `banner_inputs.names()`) is required alongside metadata-only
   PNG loading to meet the ≤25% `tracemalloc` peak and ≤50% `ru_maxrss` delta
   targets.

The measured workers installed an audit hook that rejected file writes,
filesystem mutations and socket operations. The only writes in the outer run
were explicit snapshot preparation below a temporary root; the shared data was
read-only. No suite ran concurrently, and no active campaign, listener,
certificate, device setting or service was accessed.

### Reproduction command

Run from the repository root. It prepares one temporary snapshot, runs five
fresh-process cold calls plus five warm repeats in uninstrumented workers
(latency and `ru_maxrss`) and separately in `tracemalloc` workers (traced peaks
and retained allocations), runs the attribution probes, and removes all
temporary outputs on exit. The audit hook applies to all measured queries.

```sh
.venv-ios/bin/python -B - <<'PY'
import gc, json, os, statistics, subprocess, sys, tempfile, time
from pathlib import Path

repo = Path.cwd()
source, server = repo / 'source', repo / 'source/server'
data = repo / 'source/out/browser-data'

worker = r'''
import gc, json, os, resource, sys, time, tracemalloc
from pathlib import Path
root, data, source, server, mode, repeats = sys.argv[1:7]
root, data, source, server = map(Path, (root, data, source, server))
repeats = int(repeats)
sys.path[:0] = [str(source), str(server)]
from ios_server.config import Configuration
from ios_server import banner_inputs, banner_snapshots
config = Configuration(root, data)
def guard(event, args):
    if event == 'open' and len(args) > 2 and isinstance(args[2], int):
        if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            raise AssertionError('query attempted a file write')
    if event.startswith('socket.') or event in ('os.mkdir', 'os.remove', 'os.rename', 'os.rmdir', 'os.symlink'):
        raise AssertionError('query attempted I/O or filesystem mutation')
sys.addaudithook(guard)

def sample_current(label, trace):
    gc.collect()
    rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if trace:
        tracemalloc.start(); tracemalloc.reset_peak()
    started = time.perf_counter()
    pack = banner_snapshots.current(config)
    seconds = time.perf_counter() - started
    if trace:
        current, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    else:
        current = peak = None
    rss_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    row = {
        'label': label,
        'seconds': seconds,
        'traced_current': current,
        'traced_peak': peak,
        'rss_delta': rss_after - rss_before,
        'files': len(pack.files),
        'retained_body_bytes': sum(len(v) for v in pack.files.values() if isinstance(v, bytes)),
    }
    del pack; gc.collect()
    return row

if mode in ('timing', 'trace'):
    trace = mode == 'trace'
    first = sample_current('first', trace)
    warm = [sample_current(f'warm-{i}', trace) for i in range(repeats)]
    print(json.dumps({'first': first, 'warm': warm}, separators=(',', ':')))
elif mode in ('attr_collect_timing', 'attr_collect_trace'):
    trace = mode.endswith('_trace')
    gc.collect()
    rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if trace:
        tracemalloc.start(); tracemalloc.reset_peak()
    started = time.perf_counter()
    collected = banner_inputs.collect(config)
    seconds = time.perf_counter() - started
    current, peak = (tracemalloc.get_traced_memory() if trace else (None, None))
    if trace: tracemalloc.stop()
    rss_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({'seconds': seconds, 'traced_current': current, 'traced_peak': peak,
                      'rss_delta': rss_after - rss_before,
                      'source_bytes': sum(len(v) for v in collected.images.values())}, separators=(',', ':')))
elif mode in ('attr_docs_timing', 'attr_docs_trace'):
    trace = mode.endswith('_trace')
    gc.collect()
    rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if trace:
        tracemalloc.start(); tracemalloc.reset_peak()
    started = time.perf_counter()
    docs = {name: json.loads((banner_inputs.HERE / name).read_bytes()) for name in banner_inputs.DOCUMENTS}
    wanted, count = banner_inputs.names(docs, os.environ.get('GACHA_DEFAULT_BANNER_ART') or banner_inputs.DEFAULT)
    del docs
    seconds = time.perf_counter() - started
    current, peak = (tracemalloc.get_traced_memory() if trace else (None, None))
    if trace: tracemalloc.stop()
    rss_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({'seconds': seconds, 'traced_current': current, 'traced_peak': peak,
                      'rss_delta': rss_after - rss_before, 'wanted': len(wanted), 'banners': count}, separators=(',', ':')))
'''

def run_worker(root, mode, repeats=0):
    res = subprocess.run([sys.executable, '-B', '-c', worker,
                          str(root), str(data), str(source), str(server), mode, str(repeats)],
                         text=True, capture_output=True, check=True)
    return json.loads(res.stdout)

with tempfile.TemporaryDirectory(prefix='bolt-ios-banner-memory-') as tmp:
    root = Path(tmp) / 'runtime'
    sys.path[:0] = [str(source), str(server)]
    from ios_server.config import Configuration
    from ios_server import banner_snapshots
    os.environ.pop('GACHA_DEFAULT_BANNER_ART', None)
    banner_snapshots.prepare(Configuration(root, data))
    pointer = json.loads((root / 'assets/banners/current.json').read_bytes())
    directory = root / 'assets/banners' / pointer['directory']
    manifest = json.loads((directory / 'manifest.json').read_bytes())
    unique = {row['path']: row['size'] for row in manifest['images'].values()}
    print('workload', {'sources': len(manifest['sources']['images']),
          'entries': len(manifest['images']), 'unique_files': len(unique),
          'unique_bytes': sum(unique.values())})

    cold_timing = [run_worker(root, 'timing', 0)['first'] for _ in range(5)]
    warm_timing = run_worker(root, 'timing', 5)['warm']
    cold_trace = [run_worker(root, 'trace', 0)['first'] for _ in range(5)]
    warm_trace = run_worker(root, 'trace', 5)['warm']

    def summarize(rows, key):
        vals = [r[key] for r in rows]
        return {'median': statistics.median(vals), 'min': min(vals), 'max': max(vals)}

    print('uninstrumented cold seconds', summarize(cold_timing, 'seconds'))
    print('uninstrumented warm seconds', summarize(warm_timing, 'seconds'))
    print('uninstrumented cold rss_delta', summarize(cold_timing, 'rss_delta'))
    print('traced cold traced_peak', summarize(cold_trace, 'traced_peak'))
    print('traced warm traced_peak', summarize(warm_trace, 'traced_peak'))
    print('traced cold traced_current', summarize(cold_trace, 'traced_current'))
    print('cold retained body bytes', sorted({r['retained_body_bytes'] for r in cold_timing}))
    print('attr collect timing', run_worker(root, 'attr_collect_timing'))
    print('attr collect trace', run_worker(root, 'attr_collect_trace'))
    print('attr docs timing', run_worker(root, 'attr_docs_timing'))
    print('attr docs trace', run_worker(root, 'attr_docs_trace'))
PY
```

The current run completed against the existing `.venv-ios` without package
installation. The full snapshot build is preparation work under the disposable
root; its time is excluded from the `current()` timer.

## 3. Architecture Overview (CQRS + SOLID)

```mermaid
flowchart LR
  CLI["macos_ios_server.py start"] --> APP["ios_server.cli / Service"]
  APP --> GAME["Gameplay.start / Engine.initialize"]
  GAME --> CURRENT["banner_snapshots.current"]
  CURRENT --> LOAD["load published PNGs one at a time"]
  CURRENT --> SOURCE["banner_inputs.inspect slim JSON + source facts"]
  GAME --> BIND["Bound Banners metadata"]
  BIND --> REQUEST["capture_server.Handler._cdn_fetch"]
  REQUEST --> DELIVERY["banner_delivery GET / HEAD"]
  DELIVERY --> VERIFY["VerifiedBlobSource: verify, rewind, stream"]
  PREP["prepare-banners command"] --> COLLECT["banner_inputs.collect raw images"]
  COLLECT --> RENDER["banner_fit renderer"]
  RENDER --> PUBLISH["immutable snapshot + atomic pointer"]
  PUBLISH --> LOAD
```

### CQRS Boundary

- **Commands:** `prepare-banners` remains the only operation that collects source
  image bodies for rendering and publishes a new snapshot. It retains its
  `InstanceLock`, validation, immutable generation, atomic pointer and failure
  behavior. No preparation is added to startup or an image request.
- **Queries:** `verify-banners`, `check-update` (`update_queries.py`), and
  `banner_snapshots.current()` validate the selected snapshot and all current
  source facts without writing, downloading, taking a query-specific lock,
  initializing a campaign, or importing the game engine. The startup check still
  runs inside the existing service runtime lease; it does not acquire another
  lock. Engine imports happen only after preparation validation succeeds.
- **Native asset reads:** `banner_delivery.serve()` opens the exact content-
  addressed image using a read-only contained descriptor anchored at the
  configured private root and selected generation. It hashes and verifies the
  same descriptor before headers, rewinds it, then streams GET bytes. HEAD
  verifies and returns the same exact length without a body. There is no disk
  cache, network request, campaign write, `STATE_LOCK` use, or source fallback.
- `serve` remains the connection-check mode and `start` remains the explicit
  prepared-gameplay mode. Neither CLI output nor setup diagnostics changes.

### SOLID Mapping

| Principle | Concrete mapping |
|---|---|
| **S — Single Responsibility** | `banner_inputs.collect()` supplies raw bytes to explicit preparation; a new read-only `banner_inputs.inspect()` returns source freshness facts with slim JSON document parsing. `banner_snapshots.py` validates and binds the immutable output generation. `banner_delivery.py` owns native GET/HEAD response behavior. |
| **O — Open/Closed** | Keep `BannerFrameRenderer` and the output manifest unchanged. `banner_delivery` consumes the existing `VerifiedBlobSource` contract, so another prepared image source can be added without changing PNG rendering or source selection. |
| **L — Liskov Substitution** | `banner_snapshots.Banners` implements `VerifiedBlobSource`: unknown names yield no artifact, valid artifacts report the manifest size and yield the same verified descriptor contract, and corrupt or escaping artifacts fail closed. Test fakes obey the same behavior. |
| **I — Interface Segregation** | Reuse `ios_server.verified_blob.VerifiedBlobSource`, which exposes only `verified_size()` and `open_verified()`. It grants delivery no preparation, campaign, lifecycle, or publication methods. Add frozen `SourceInventory` and `ImageArtifact` DTOs for source facts and retained output metadata. |
| **D — Dependency Inversion** | `banner_delivery.serve()` uses the narrow verified-blob protocol rather than reading image bytes from a concrete snapshot map. Production binds the file-backed `Banners`; BDD tests inject a deterministic in-memory/file-backed fake. `banner_inputs.inspect()` and `collect()` share slim document loading, path selection, and provenance rules through private helpers. |

### Cache, Concurrency & Compatibility Invariants

- Retain manifest and per-image metadata only. Release each raw JSON document
  buffer immediately after hashing and slim-parsing it (preserving only the exact
  keys read by `names()`), and release each transient source or output PNG byte
  buffer after its digest/dimension check. Runtime GET/HEAD opens one descriptor
  and uses the existing 256 KiB verified-blob chunk size. Do not retain open
  descriptors or asset bodies across requests.
- Snapshot ownership is the configured private root (`root: Path` stored on
  `Banners`, matching `native_sounds.Delivery`) and the immutable directory
  selected by its atomic pointer. The bound `Banners` object exists only in the
  `ios-revival` engine after profile selection and for that engine's lifetime.
  Source freshness includes the configured data root, source document hashes,
  selected paths, source hashes and dimensions, requested/missing names, Pillow
  version, and renderer pipeline. Recompute all hashes; never use mtime,
  size-only freshness, or a stale cross-request cache. No campaign, saved-state,
  or time dependency applies to this asset query.
- Keep source and output path containment after decoding and rewrites. Anchor
  every output lookup at `self.root` via `private_path(self.root, self.directory.relative_to(self.root) / artifact.path)`
  and verify `path.resolve().is_relative_to(self.directory.resolve())`, open with
  `open_regular()` (`O_RDONLY | O_NOFOLLOW | O_NONBLOCK` + regular-file check)
  during both `load()` and `open_verified()`, and verify size plus SHA-256 on the
  same descriptor before sending headers. The immutable pointer and existing
  writer lock continue to govern concurrent preparation.
- Preserve the four supported native URL prefixes, content-addressed filenames,
  `image/png`, immutable success cache headers, connection close, exact GET bytes,
  exact HEAD lengths, and no HEAD body. Unknown names — including when
  `home_banners.Artwork` is bound with `summons=None` — remain 404 without stock
  or source fallback. A known missing/corrupt/escaping fitted file fails closed
  before writing success headers with an empty 500 (`Content-Type: image/png`,
  `Content-Length: 0`, `Cache-Control: no-store`, `Connection: close`,
  `handler.close_connection = True`); encoded traversal remains rejected by the
  existing route guard.
- Keep home-carousel assets on their current path, ordinary CDN behavior, the
  canonical encrypted API, request recording, Android/browser behavior and the
  `legacy` profile unchanged. Do not bump the renderer pipeline: output bytes and
  rendering semantics are unchanged.

## 4. Modules & File Changes (Completed)

1. **Completed — `source/ios_server/banner_inputs.py`.** Added a frozen
   `SourceInventory` DTO and `inspect(config, *, pipeline: int | None = None) -> SourceInventory`.
   Factored document loading, path selection, native precedence, document
   fingerprints, requested/missing names, and source facts into private helpers
   (`_load_sources`, `_fallback_index`, `_collect_images`, `_build_inventory`)
   so `collect()` and `inspect()` agree exactly (keeping module-level `HERE`
   lookup intact for existing tests that patch `banner_inputs.HERE`). Reads each
   `gacha_*.json` file once, hashes its raw bytes, parses it with stdlib
   `json.loads(raw, object_hook=_slim_object)` keeping only `_DOCUMENT_KEYS`
   (`banners`, `id`, `serve`, `art`, `banner`, `banner_en`, `detail_banner`,
   `detail_banner_en`, `detail_extra`) and `_PRUNED` sentinel semantics, and
   releases `raw` immediately after each document — preserving strict JSON
   validation, exact file digests, and identical error behavior on malformed
   documents while discarding large pool/step/provenance subtrees during
   parsing. `collect()` retains source PNG bytes only for explicit preparation;
   `inspect()` hashes and validates one selected PNG at a time, then releases it.
   Continues checking safe names, containment, PNG validity, dimensions,
   same-size edits, document changes, and Pillow/pipeline identity without
   altering the public `collect()` result used by preparation.
2. **Completed — `source/ios_server/banner_snapshots.py`.** Added frozen
   `ImageArtifact` metadata (`path`, `size`, `sha256`, `width`, `height`) and
   the `SummonSource = VerifiedBlobSource` alias. Stored `root: Path` on
   `Banners` (matching `native_sounds.Delivery`) and changed `Banners.files` to
   `dict[str, ImageArtifact]` instead of PNG bodies. Updated **both** `load()` and
   `prepare()` to construct `Banners` with `root` and `ImageArtifact`
   descriptors instead of raw bytes. Factored manifest verification and source
   validation into `_read_manifest()` and `_validate_sources()`. In `_load_image()`,
   opened each published PNG via `_open_contained_blob()` + `open_regular()`
   (enforcing `O_NOFOLLOW`/regular-file checks and rejecting empty, absolute, or
   `..` relative paths/directories and symlinked directory segments), verified
   `len(image)` and `digest(image)` before invoking Pillow (`banner_fit.inspect()`),
   validated dimensions, and released each buffer. Updated `current()` to compare
   its manifest to `banner_inputs.inspect()`. Implemented `verified_size()` and
   typed `open_verified() -> Iterator[VerifiedBlob | None]` using
   `_open_contained_blob()` and `verify_and_rewind()` from `verified_blob.py`.
   Kept `lookup()` as a one-image verified compatibility helper without caching.
3. **Completed — `source/ios_server/banner_delivery.py`.** Added
   `VerifiedBlobSource` annotations (`_serve_summon`, `_summon_source`,
   `_is_verified_source` `TypeGuard[VerifiedBlobSource]`). For fitted summon
   names (`owned_name(relative) is not None`), resolves the summon source from
   a `VerifiedBlobSource` snapshot or `Artwork.summons`; when `Artwork.summons`
   is `None`, `snapshot` is a `.home`-only wrapper without `.summons`, or the
   resolved object does not implement `VerifiedBlobSource`, returns `404` with
   unknown-path headers rather than falling back to `.lookup()` or raising
   `AttributeError`. Uses `verified_size()` for HEAD and verify-then-stream
   (`CHUNK = 256 * 1024`) the same descriptor for GET via `_serve_summon()`.
   Keeps the existing home-image memory path and all success/unknown-path headers
   unchanged, and returns an empty `500` (`Content-Type: image/png`,
   `Content-Length: 0`, `Cache-Control: no-store`, `Connection: close`,
   `handler.close_connection = True`) before headers for damaged/missing/escaping
   fitted assets without source or ordinary-CDN fallback.
4. **Completed — `source/exvius/test_ios_banner_fitting.py`.** Updated the five
   existing tests that read `Banners.files` as `bytes` to assert against
   `ImageArtifact` metadata, `lookup()`, or on-disk generation files. Added BDD
   and hardening coverage for slim-JSON/source-inventory parity (including
   malformed-document error parity), bounded `tracemalloc` state,
   `Artwork(summons=None, home=...)`, `.home`-only, and lookup-only `404`
   handling, fail-fast tampered-PNG rejection before `fit.inspect`,
   `_open_contained_blob` rejection of empty/absolute/`..` paths, damaged-asset
   empty-500 headers (tamper with restored mtime, missing file, FIFO, file
   symlink, internal generation-directory symlink), verified multi-chunk GET/HEAD
   streaming, `ThreadPoolExecutor` concurrency, generation immutability,
   read-only `sys.addaudithook` verification, and restart behavior.
   `source/exvius/test_ios_home_banners.py` needed no edits. The shared engine,
   `home_banners.py`, CLI, updater, launchers, dependencies, and data remain
   untouched.

This is a medium, adapter-contained change: one query-side source inventory with
slim JSON parsing, one metadata-only snapshot binding, one verified image
response path, and focused BDD coverage. Preparation, campaign persistence and
the shared engine remain intact.

## 5. Verification, Benchmark & BDD Test Plan

### Given / When / Then Scenarios

- **Given** a current prepared snapshot and unchanged sources, **when** startup
  loads and verifies it, **then** source/output hashes, dimensions, fingerprints,
  paths, missing names and manifest facts match `banner_inputs.collect()` and the
  full-tree JSON parser exactly, while no PNG body remains in `Banners.files`
  after binding.
- **Given** a malformed `gacha_*.json` document (invalid JSON, missing `banners`,
  missing `id`, or non-dict `art`), **when** `inspect()` or `collect()` parses
  it, **then** slim JSON parsing raises the same failure as full-tree parsing
  without publishing or mutating state.
- **Given** the same-size source image or a source document changes, **when**
  `verify-banners` or `check-update` runs, **then** it reports stale input
  without writing or repairing anything. **When** explicit `prepare-banners`
  runs, **then** it publishes the new snapshot atomically and keeps the old
  immutable generation available to an already-bound engine.
- **Given** each supported language/path alias, **when** native GET and HEAD run,
  **then** GET streams byte-for-byte manifest content with its exact size and
  existing PNG/cache headers, and HEAD has that same length with no body.
- **Given** an unknown fitted name — or a bound `home_banners.Artwork` with
  `summons=None` — **when** GET or HEAD runs, **then** the reply remains 404 with
  no stock/source fallback. **Given** a manifested file is missing, corrupt,
  replaced by a symlink (either the file itself or its generation directory), or
  changed without changing size, **when** it is requested, **then** validation
  fails before success headers or body bytes are emitted, returning an empty 500
  with `Content-Type: image/png`, `Content-Length: 0`, `Cache-Control: no-store`,
  and `Connection: close`.
- **Given** an encoded traversal path, **when** the canonical request router
  decodes and validates it, **then** it is rejected before snapshot lookup and
  cannot escape the content root or generation directory.
- **Given** concurrent image requests, **when** each request is served, **then**
  it owns an independent descriptor and returns the same exact bytes. A concurrent
  explicit preparation keeps the existing `InstanceLock`/atomic-pointer behavior;
  a fresh engine process binds the selected complete generation after restart.
- **Given** a read-only verification or startup validation query, **when** an
  audit hook monitors files, sockets and modules, **then** the query performs no
  writes, network I/O, query-specific lock acquisition, campaign initialization,
  cache creation, or engine import. Existing runtime-lock ownership during
  `start` remains unchanged.
- **Given** an image write or pointer publication fails during explicit
  preparation, **when** the command is retried after correcting the failure,
  **then** the previous pointer remains authoritative until a complete generation
  is published. Campaign/save bytes remain unchanged throughout.
- **Given** the legacy profile or an ordinary CDN path, **when** existing handlers
  serve it, **then** the route and response remain unchanged; only prepared iOS
  fitted-image delivery uses the verified file source.

### Verification Commands for the Implementation Phase

Run with the prepared Python 3.12 interpreter, beginning with the foundation
suite:

```sh
.venv-ios/bin/python -B source/exvius/test_ios_server.py
.venv-ios/bin/python -B source/exvius/test_ios_hosting.py
.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py
.venv-ios/bin/python -B source/exvius/test_ios_launcher.py
.venv-ios/bin/python -B source/exvius/test_ios_preparation.py
.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py
.venv-ios/bin/python -B source/exvius/test_ios_sound_delivery.py
.venv-ios/bin/python -B source/exvius/test_ios_banner_fitting.py
.venv-ios/bin/python -B source/exvius/test_ios_home_banners.py
.venv-ios/bin/python -B source/exvius/test_ios_cdn.py
git diff --check
```

The hosting/connectivity/launcher suites protect startup and lifecycle. Prepared
content, table and sound suites guard shared delivery boundaries; banner/home/CDN
suites protect exact bytes and route separation. No legacy gameplay suite is
required because this plan changes only iOS adapters and leaves the shared
`capture_server.py` and legacy routing untouched. Keep CLI stdout as one JSON
document and diagnostics on stderr; no CLI change is planned.

### Implementation Verification Status (November 28, 2026)

Observed outcomes run after the final code edit against the uncommitted
worktree (`HEAD` `cfe010e454569e6d6d0d38456491139fd2a9d53f`):

| Command | Outcome | Notes |
|---|---|---|
| `.venv-ios/bin/python -B source/exvius/test_ios_banner_fitting.py` | **25 passed** | Covers updated snapshot metadata, slim-JSON parity, bounded `tracemalloc`, audit hook, streaming, concurrency, fail-fast digest check, path containment, and `404`/`500` paths |
| `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py` | **18 passed** | Run unsandboxed for local TCP/Unix sockets; covers live TLS/HTTP banner & engine delivery |
| `.venv-ios/bin/python -B source/exvius/test_ios_server.py` | **24 passed** | Foundation engine/adapter checks |
| `.venv-ios/bin/python -B source/exvius/test_ios_launcher.py` | **11 passed** | Launcher/dispatch checks |
| `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py` | **22 passed** | Shared preparation boundaries |
| `.venv-ios/bin/python -B source/exvius/test_ios_cdn.py` | **6 passed** | Ordinary CDN boundary |
| `.venv-ios/bin/python -B source/exvius/test_ios_updater.py` | **10 passed** | Supplemental check covering `banner_snapshots.prepare` integration |
| `.venv-ios/bin/python -B source/exvius/test_ios_home_banners.py` | **25 passed, 1 failed** | Pre-existing unrelated fixture failure in `HomeEngine.test_given_prepared_engine_when_home_views_run_...` (`engine.py:51` requires `prepare-sounds` / `--sounds`, omitted on line 343 of that test) |
| `.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py` | **27 passed, 1 failed** | Pre-existing unrelated fixture failure in `PreparedEngineDelivery.test_given_prepared_engine_when_initialized_...` (`engine.py:51` requires `prepare-sounds` / `--vortex-art --sounds`) |
| `.venv-ios/bin/python -B source/exvius/test_ios_sound_delivery.py` | **27 passed, 1 failed** | Pre-existing unrelated fixture failure in `SoundTableDelivery.test_given_prepared_engine_when_initialized_...` (`engine.py:51` requires `--vortex-art --sounds`) |
| `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py` | **Not run** | Socket suite not executed in this session |
| `git diff --check` | **Passed** | Clean whitespace; only the four planned `source/` files and this plan changed |
| Paired Before/After Benchmark & Physical iPhone Check | **Pending** | Targets in Section 1 await a paired Section 5 benchmark run and manual device verification |

### Before/After Benchmark Protocol

- Rerun the separated-worker reproduction above before and after implementation
  with the same source corpus, Python/Pillow versions, temporary prepared root,
  worker counts, audit hooks and host. Do not run suites or other benchmarks
  concurrently.
- Keep uninstrumented timing/`ru_maxrss` workers separate from `tracemalloc`
  workers so allocation-tracing overhead does not distort elapsed time or RSS.
  Report cold and warm uninstrumented `current()` time, uninstrumented macOS
  `ru_maxrss` high-water delta, `tracemalloc` peak, and retained body bytes
  separately. Keep the OS page-cache condition explicit and do not describe
  traced allocations as RSS.
- Measure fitted GET and HEAD separately with the same representative snapshot
  paths and a bounded hashing sink (35 requests per method). Compare p50/p95 to a
  paired baseline, verify every GET hash and byte count, and confirm HEAD emits
  no body. This isolates the file-backed response cost from iPhone networking.
- Preserve the output manifest, renderer pipeline and source tree. Keep all
  preparation writes under the temporary private root and confirm the active
  campaign, shared inputs, certificate files and listeners were not touched.
  Finish with `git diff --check` (or the repository's CRLF-aware form for any
  existing CRLF file) and confirm only the planned files changed.

## 6. Risks, Tradeoffs & Manual iPhone Validation

File-backed delivery gives up fast in-memory sends and hashes each requested
image before headers. It reads an image once to verify and again to stream GET;
HEAD reads it once for verification. The per-response p95 target limits this
latency tradeoff, and no file metadata or integrity result may be cached across
requests. Startup still performs complete validation; it just releases each
image and each JSON document buffer after checking it. Slim JSON parsing via
`object_hook` discards all keys outside the `names()` allowlist; any future
change to `banner_inputs.names()` that reads an additional JSON key must also
add that key to the allowlist (guarded by the full-tree parity test).

The November 12 device-acceptance checkpoint records successful native Summon
display and the November 11 retry records the first banner opening after required
assets installed. Those observations establish compatibility context, not startup
or transfer speed. After implementation, use the existing supported iPhone setup
to reopen the Summon list and representative paid/base detail images, confirm
images finish downloading and render correctly, and check for new missing-art or
required-data errors after an app and clean server restart. Host benchmarks do
not establish physical-iPhone latency or memory savings. Keep device settings,
certificate identity, active save, prepared installation and DNS unchanged during
the implementation's manual acceptance.
