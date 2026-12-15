# Design

## Context

See [proposal.md](proposal.md) for motivation and affected end-to-end execution paths, and [specs/ios-server/spec.md](specs/ios-server/spec.md) for observable behavior requirements.

> **Context metadata note:** `openspec/config.yaml` lists auto-detected `Tech stack: Rust`. That metadata is stale; verified repository source runs on Python 3.12 (`.venv-ios/bin/python -B`) using standard-library modules and existing project dependencies. This design follows verified source.

### Baseline Environment, Workload & Cache Conditions

- **Interpreter & host:** `.venv-ios/bin/python -B` (Python 3.12.13, macOS arm64). All disposable state and the disposable published Vortex pack live inside auto-cleaned `tempfile.TemporaryDirectory()` roots under `$TMPDIR`. Shared content is read-only input from `source/out/browser-data`. The active campaign, persistent runtime root, certificates, DNS, and repository tree are never touched.
- **Workload (`source/out/browser-data`):**
  - Source Vortex pack: `en/sd/area/Ver461_spdungeon1.cpk` (`93.59 MiB`, `1,237` entries).
  - Source Vortex images: `893` collected images (`155.93 MiB`), comprising `812` loose files under `en/sd/area/` and `81` raid backgrounds extracted from `common_lang/sd/area/Ver49_raid1_common.cpk` (`9.45 MiB`). `869` images (`154.76 MiB`) are not yet present in `Ver461_spdungeon1.cpk`.
  - Candidate CPKs scanned by `vortex_icons.collect_from_resources()`: `63` CPKs totaling `283.75 MiB` (including `en/sd/area/Ver461_spdungeon1.cpk` a second time); `62` of those `63` CPKs (`274.30 MiB`) yield zero matches.
  - Disposable rebuilt published Vortex pack: `en/sd/area/Ver210461_spdungeon1.cpk` (`248.38 MiB`, `2,106` entries, `869` appended).
- **Cache & instrumentation separation:**
  - *Timing & RSS:* 5 fresh Python processes per operation (uninstrumented, no `tracemalloc` or `cProfile`), OS filesystem page cache warm. First call in each process is recorded as **cold** (application-cache cold); 3 subsequent calls per process (15 samples) are recorded as **warm**. Delivery GET/HEAD uses 5 repetitions per process (25 samples) with a zero-retention counting sink.
  - *Traced allocations:* Dedicated fresh Python subprocesses running `tracemalloc` without mixing timing claims, measuring `collect()`, `load()`, and combined `load() + collect()` (simulating `open_prepared()` / `verify_data()`).
  - *Call attribution:* Separate single-call `cProfile` runs for `vortex_art.collect()` and `vortex_art.load()`.

### Measured Baseline Results

| Operation | Cache State | Wall Median (Range) | Uninstrumented `ru_maxrss` Median (Before → After) | Separate `tracemalloc` Peak / Held / After `del` |
|---|---|---:|---:|---:|
| `vortex_art.collect()` | Cold (5 procs) | **458.37 ms** (`455.31–464.41`) | `432.73` → **`646.02 MiB`** (`+213.29 MiB`) | **`367.62 MiB`** / **`250.15 MiB`** / `0.01 MiB` |
| `vortex_art.collect()` | Warm (5×3) | **438.83 ms** (worker med `436.67–441.65`, all `436.02–446.53`) | — | — |
| `vortex_art.load()` (`248.38 MiB` pack) | Cold (5 procs) | **380.16 ms** (`379.57–382.57`) | `34.45` → **`287.67 MiB`** (`+253.22 MiB`) | **`251.53 MiB`** / **`248.45 MiB`** / `0.03 MiB` |
| `vortex_art.load()` (`248.38 MiB` pack) | Warm (5×3) | **369.98 ms** (worker med `369.80–370.55`, all `369.63–372.15`) | — | — |
| Combined `load()` + `collect()` (`open_prepared` / `verify_data`) | Fresh proc | — | — | **`616.00 MiB`** peak / **`498.53 MiB`** simultaneous / **`248.40 MiB`** retained after `collect` |
| Current `table_delivery.serve()` GET / HEAD (unverified RAM) | Warm (5×5) | `0.00 ms` / `0.00 ms` (all `0.00–6.29`) | — | `248.38 MiB` pinned in `PreparedTables.files` |
| Delivery tradeoff probe: `verified_blob.verify_and_rewind()` on `248.38 MiB` pack | Warm (5 reps) | **85.78 ms** (`85.76–86.61`) | — | Bounded `256 KiB` chunk buffer |

**Separate `cProfile` attribution (profile overhead inflates call-heavy code; uninstrumented medians above are authoritative for latency):**
- `vortex_art.collect()` (`744 ms` profiled): `read()` `480 ms` (`1,146` calls, including `169 ms` in `openssl_sha256` across `961` calls and `122 ms` across `2,303` `path.resolve()` calls); `vortex_icons.collect_from_resources()` `365 ms` (including `171 ms` in `vortex_icons._rows()` → `table_codec.master_rows()` encrypting `13,590` plaintext rows via `ffbe_crypto.cbc_encrypt`); `cpk.inspect(art.raw)` `5.1 ms`; `_image()` × `893` `14.0 ms`.
- `vortex_art.load()` (`388 ms` profiled): `openssl_md5` `266 ms` + `openssl_sha256` `76 ms` (`342 ms` total across the `248.38 MiB` pack, which must remain intact for full-byte verification), `Path.read_bytes` `22 ms`, `resource()` → `master_rows()` `12 ms`, `cpk.inspect()` `12 ms`.

**Measurement caveats:**
- `tracemalloc` measures Python heap allocations, not OS process RSS; both are reported separately above.
- Host-side read-only startup/verification and local counting-sink delivery measurements exclude Wi-Fi throughput, TLS framing, and iPhone asset extraction/rendering. Removing `248.4 MiB` of resident RAM and ~200+ ms of Mac startup/verification overhead does not translate into an equivalent end-to-end iPhone gameplay frame-time speedup.
- Moving Vortex delivery from in-memory `PreparedTables.files` to `VerifiedBlobSource` trades `~85.8 ms` of bounded chunk verification before headers on the rare startup download GET/HEAD of `spdungeon1.cpk` to eliminate `248.4 MiB` of permanently pinned server RAM and enforce per-request on-disk integrity.

### Reproducible Baseline Command

Run from the repository root (auto-cleans all temporary files under `$TMPDIR`; reads `source/out/browser-data` read-only):

```sh
.venv-ios/bin/python -B - <<'PY'
import json, statistics, subprocess, sys, tempfile
from pathlib import Path

sys.path[:0] = ['source', 'source/server']
from ios_server.config import Configuration
from ios_server import native_inputs, preparation, vortex_art

WORKER_COLLECT = r'''
import gc, json, resource, sys, tempfile, time
from pathlib import Path
sys.path[:0] = ['source', 'source/server']
from ios_server.config import Configuration
from ios_server import native_inputs, preparation, vortex_art

with tempfile.TemporaryDirectory(prefix='bolt-va-col-') as tmp:
    cfg = Configuration(Path(tmp), Path('source/out/browser-data').resolve())
    retain = preparation._resource_tables(vortex_art=True, sounds=False)
    insp = native_inputs.inspect(cfg, retain_tables=retain)
    rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    t0 = time.perf_counter()
    art = vortex_art.collect(cfg, insp.retained_sources)
    cold_ms = (time.perf_counter() - t0) * 1000.0
    rss_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    del art; gc.collect()
    warm = []
    for _ in range(3):
        t0 = time.perf_counter()
        art = vortex_art.collect(cfg, insp.retained_sources)
        warm.append((time.perf_counter() - t0) * 1000.0)
        del art; gc.collect()
    print(json.dumps({'cold_ms': cold_ms, 'warm_ms': warm,
                      'rss_before_mib': rss_before / 1048576, 'rss_after_mib': rss_after / 1048576}))
'''

WORKER_LOAD = r'''
import gc, json, resource, sys, time
from pathlib import Path
sys.path[:0] = ['source', 'source/server']
from ios_server.config import Configuration
from ios_server import vortex_art

root, gen_dir = Path(sys.argv[1]), Path(sys.argv[2])
manifest = json.loads((gen_dir / 'manifest.json').read_bytes())
outputs = {t.name: (gen_dir / manifest['tables'][t.name]['path']).read_bytes() for t in vortex_art.TABLES}
cfg = Configuration(root, Path('source/out/browser-data').resolve())
rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
t0 = time.perf_counter()
loaded = vortex_art.load(cfg, gen_dir, manifest, outputs)
cold_ms = (time.perf_counter() - t0) * 1000.0
rss_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
del loaded; gc.collect()
warm = []
for _ in range(3):
    t0 = time.perf_counter()
    loaded = vortex_art.load(cfg, gen_dir, manifest, outputs)
    warm.append((time.perf_counter() - t0) * 1000.0)
    del loaded; gc.collect()
print(json.dumps({'cold_ms': cold_ms, 'warm_ms': warm,
                  'rss_before_mib': rss_before / 1048576, 'rss_after_mib': rss_after / 1048576}))
'''

with tempfile.TemporaryDirectory(prefix='bolt-va-bench-') as tmp:
    cfg = Configuration(Path(tmp), Path('source/out/browser-data').resolve())
    retain = preparation._resource_tables(vortex_art=True, sounds=False)
    insp = native_inputs.inspect(cfg, retain_tables=retain)
    art = vortex_art.collect(cfg, insp.retained_sources)
    entry, rebuilt = vortex_art.build_pack(art, 1)
    outputs = {t.name: insp.retained_sources[t.name][1] for t in vortex_art.TABLES}
    vortex_art.project(outputs, entry['version'], rebuilt)
    gen_dir = cfg.root / 'assets/tables' / ('00000001-' + '0' * 64)
    (gen_dir / entry['path']).parent.mkdir(parents=True, exist_ok=True)
    (gen_dir / entry['path']).write_bytes(rebuilt)
    tables_meta = {}
    for t in vortex_art.TABLES:
        rel = t.path(insp.retained_sources[t.name][0])
        p = gen_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(outputs[t.name])
        tables_meta[t.name] = {'path': rel}
    manifest = {'version': 6, 'generation': 1, 'packs': {vortex_art.PACK: entry}, 'tables': tables_meta,
                'sources': {'art': art.provenance}, 'preparation': {'art': art.coverage}}
    (gen_dir / 'manifest.json').write_bytes(json.dumps(manifest).encode())
    del art, rebuilt, outputs, insp
    col = [json.loads(subprocess.check_output([sys.executable, '-B', '-c', WORKER_COLLECT], text=True)) for _ in range(5)]
    ld = [json.loads(subprocess.check_output([sys.executable, '-B', '-c', WORKER_LOAD, str(cfg.root), str(gen_dir)], text=True)) for _ in range(5)]
    print('collect cold median ms:', round(statistics.median(r['cold_ms'] for r in col), 2),
          'rss_after MiB:', round(statistics.median(r['rss_after_mib'] for r in col), 2))
    print('load    cold median ms:', round(statistics.median(r['cold_ms'] for r in ld), 2),
          'rss_after MiB:', round(statistics.median(r['rss_after_mib'] for r in ld), 2))
PY
```

### Target File Line Endings

All affected production and test files use **LF** line endings (verified directly):
- `source/ios_server/cpk.py` (LF)
- `source/ios_server/vortex_icons.py` (LF)
- `source/ios_server/vortex_art.py` (LF)
- `source/ios_server/preparation.py` (LF)
- `source/ios_server/table_delivery.py` (LF)
- `source/exvius/test_ios_vortex_art.py` (LF)
- `source/exvius/test_ios_preparation.py` (LF)
- `source/exvius/test_ios_full_tables.py` (LF)
- `source/exvius/test_ios_sound_delivery.py` (LF)

### CQRS Boundaries

| Side | Entrypoints & Functions | Side Effects Permitted | Strict Prohibitions |
|---|---|---|---|
| **Query / Read-only Inspection** | `verify-data`, `check-update`, `open_prepared()` → `vortex_art.inspect()`, `vortex_art.load()`, `cpk.inspect_stream()`, `vortex_icons.collect_from_resources(..., keep_images=False)` | Read-only opens, chunked hashing, header/TOC validation, in-memory metadata DTO construction | Zero disk writes, zero temp files, zero network I/O, zero `InstanceLock` acquisition, zero engine imports (`capture_server`, `player_state`, `data_paths`), zero `cpk.rebuild()`, zero full-pack RAM retention |
| **Query / HTTP Delivery** | `table_delivery.serve()` → `_serve_verified(handler, snapshot.packs, relative)` → `vortex_art.Delivery.open_verified()` / `verified_size()` | Contained `O_NOFOLLOW`/`O_NONBLOCK` regular-file open, 256 KiB chunked SHA-256 verification, rewind, bounded streaming write | Zero disk writes, zero stock fallback on owned namespace, zero cross-request body or stat/mtime caching, zero campaign mutation |
| **Command / Explicit Preparation** | `prepare-data --vortex-art` → `preparation.prepare_data()` → `vortex_art.collect()` → `vortex_art.build_pack()` → `vortex_art.validate()` → `_publish()` | Under `InstanceLock(config.root)`: full CPK rebuild in memory, atomic staged publication + `fsync` + `os.replace` of `current.json` | Never mutates shared `config.data`; failed builds/writes preserve active pointer and previous generations |

## Goals / Non-Goals

**Goals:**
- Reduce `vortex_art.inspect()` cold median wall time to **≤ 260 ms** (warm **≤ 250 ms**), `tracemalloc` peak to **≤ 15 MiB**, held metadata to **≤ 2 MiB**, and uninstrumented `ru_maxrss` delta over `native_inputs.inspect()` to **≤ 25 MiB**.
- Reduce `vortex_art.load()` `tracemalloc` peak to **≤ 5 MiB**, permanently retained `Delivery` size to **≤ 0.5 MiB**, and uninstrumented `ru_maxrss` to **≤ 55 MiB**, while preserving full SHA-256 + MD5 + CPK TOC + resource-table validation (**≤ 410 ms** cold median parity).
- Reduce combined `load()` + `inspect()` peak traced allocations from `616.00 MiB` to **≤ 18 MiB** and retained memory from `248.40 MiB` to **≤ 0.5 MiB**.
- Unify Vortex pack delivery onto `verified_blob.VerifiedBlobSource` / `table_delivery._serve_verified`, closing the post-startup integrity/symlink/FIFO gap.

**Non-Goals:**
- Moving the 364 prepared native table files (`PreparedTables.files`) to file-backed delivery (separate follow-up).
- Optimizing `sound_snapshots.load()` / `sound_inputs.collect()` deduplication in `check-update` / `open_prepared` (separate follow-up).
- Enabling `INNER_ICONS_ENABLED` or changing `vortex_art.PIPELINE` / manifest schema version (`6`) / provenance format.
- Caching file integrity by stat/mtime or skipping full-byte SHA-256/MD5 validation on `spdungeon1.cpk` or matched raid CPKs.

## Decisions

### Component & Data Flow

```mermaid
flowchart LR
    subgraph QueryPath["Read-Only Queries (verify-data, check-update, open_prepared)"]
        LP["preparation.load_prepared()"] --> VL["vortex_art.load()"]
        VL --> OCB["verified_blob.open_contained_blob()"]
        VL --> S256["256 KiB stream: size + SHA-256 + MD5"]
        VL --> CKS1["cpk.inspect_stream(stream, size)"]
        VL --> IMP1["table_codec.iter_master_payloads()"]
        VL --> DEL["vortex_art.Delivery (VerifiedBlobSource, ~1 KiB)"]

        CI["preparation._complete_inputs(retain_all_tables=False)"] --> VI["vortex_art.inspect()"]
        VI --> CKS2["cpk.inspect_stream() + 256 KiB SHA-256"]
        VI --> IMG["Per-image validate + SHA-256 + release"]
        VI --> VIC["vortex_icons (TOC-first scan, hash matched CPKs only)"]
        VI --> SI["SourceInventory (no raw/images)"]
    end

    subgraph DeliveryPath["HTTP GET/HEAD Delivery"]
        TD["table_delivery.serve()"] --> SV["_serve_verified(handler, snapshot.packs, rel)"]
        SV --> DEL
        DEL --> VBR["open_contained_blob + verify_and_rewind + 256 KiB stream"]
    end

    subgraph CommandPath["Explicit Preparation (prepare-data --vortex-art)"]
        PD["preparation.prepare_data()"] --> VC["vortex_art.collect() -> Inputs(raw, images)"]
        VC --> BP["vortex_art.build_pack() -> cpk.rebuild()"]
        BP --> PUB["preparation._publish() -> atomic current.json"]
    end
```

### SOLID Mapping

| Principle | Concrete Mapping |
|---|---|
| **Single Responsibility (S)** | `cpk.py` owns pure CPK binary structure parsing (`inspect`, `inspect_stream`, `rebuild`); `vortex_icons.py` owns resource-table CPK/member discovery (`collect_from_resources`, `collect`); `vortex_art.py` owns Vortex source inspection (`inspect`), full collection (`collect`), pack projection/validation (`project`, `validate`, `build_pack`), and descriptor-backed pack loading/delivery (`PackArtifact`, `Delivery`, `load`); `preparation.py` owns snapshot composition and atomic publication (`PreparedTables`, `_complete_inputs`, `load_prepared`, `prepare_data`); `table_delivery.py` owns HTTP GET/HEAD response framing (`serve`, `_serve_verified`). |
| **Open/Closed (O)** | `cpk._inspect(reader: ChunkReader, total_len: int)` allows both in-memory bytes and seekable binary streams to share one validation engine without duplicating CPK layout checks. `table_delivery._serve_verified()` already operates over any `VerifiedBlobSource`, so adding `vortex_art.Delivery` extends verified streaming delivery without duplicating HTTP streaming code. |
| **Liskov Substitution (L)** | `vortex_art.Delivery` fulfills `verified_blob.VerifiedBlobSource` (`verified_size` and `open_verified`) with identical contract semantics to `native_sounds.Delivery`, `upfront_store.UpfrontDelivery`, `banner_snapshots.Banners`, and `home_banners.Banners`: `None` for unknown paths, verified rewound `VerifiedBlob` for valid regular contained files, and `ValueError`/`OSError` before headers for missing/corrupt/FIFO/escaping files. |
| **Interface Segregation (I)** | Read-only callers (`verify_data`, `open_prepared`) consume narrow `SourceInventory` via `vortex_art.inspect()` rather than `Inputs` carrying `250 MiB` of raw bytes; HTTP delivery (`table_delivery.serve`) depends only on `VerifiedBlobSource` (`PackSource = VerifiedBlobSource`), never on command-side `build_pack` or `collect`; `cpk._inspect` depends only on a narrow `ChunkReader` callable/protocol. |
| **Dependency Inversion (D)** | `vortex_icons.collect_from_resources()` accepts an optional narrow `CpkOpener` (`open_cpk`) protocol/callable injected by `vortex_art`, defaulting to existing `read` for direct callers; `vortex_art.Delivery` delegates file opening and verification to `verified_blob.open_contained_blob` and `verified_blob.verify_and_rewind`, preserving mockability and offline unit testing with disposable `TemporaryDirectory` fixtures. |

### Key Technical Decisions

1. **Shared `ChunkReader` & `cpk.inspect_stream(stream, size: int)` in `source/ios_server/cpk.py`:**
   - *Choice:* Extract `cpk.inspect(raw)`'s logic into `_inspect(read_at, total_len)` where `read_at(offset: int, length: int) -> bytes` slices `raw` for `inspect(raw)` and seeks/reads exact bytes from `stream` for `inspect_stream(stream, size)`. Validate `type(size) is int and size >= 0` and verify `len(block) == length` on every chunk read.
   - *Rationale:* `cpk.inspect()` reads only the `CPK ` header chunk (`~1 KiB`) and `TOC ` chunk (`~60–150 KiB`) plus `total_len`. Sharing one implementation guarantees zero validation drift between `inspect(raw)` and `inspect_stream(stream, size)`.
   - *Alternatives considered:* (a) `mmap.mmap`: leaves virtual address mappings backed by `248 MiB` files and behaves awkwardly on zero-length/special files or non-mmap streams in tests; (b) copying `inspect()` logic into `vortex_art.py`: violates SRP and risks subtle divergence on TOC column/alignment checks.

2. **Segregated `vortex_art.inspect()` vs. `vortex_art.collect()` with `iter_master_payloads()` and TOC-first `vortex_icons` scanning:**
   - *Choice:* Replace `master_rows()` with `table_codec.iter_master_payloads()` in `vortex_art.resource()` and `vortex_icons._rows()`. Introduce `SourceInventory(version, provenance, coverage)` and `vortex_art.inspect(config, sources) -> SourceInventory` sharing a single internal `_scan(config, sources, *, keep_payloads: bool)` helper with `collect(config, sources) -> Inputs`.
   - *Source path resolution & containment:* Pre-resolve `config.data` and each root (`CDN_OVERLAY`, `CDN_ROOT`) once and verify each root and parent subdirectory is contained in `config.data` (rejecting any `..`/absolute path). For a candidate file `path = root / relative`: if `not path.exists() and not path.is_symlink()`, skip without calling `path.resolve()` (eliminating ~900 wasted `realpath` walks on empty `CDN_OVERLAY`). Whenever `path.exists() or path.is_symlink()`, run `path.resolve().is_relative_to(data_root)` and preserve exact symlink rules (`is_file()` allowed if target is contained in `config.data`; dangling `is_symlink()` raises `Invalid Vortex source link`; escaping target raises `Vortex source escapes shared data`).
   - *Source CPK & loose images:* When `keep_payloads=False`, stream-hash `spdungeon1.cpk` in `256 KiB` chunks while verifying exact byte count against `CHECKSUM`, rewind and call `cpk.inspect_stream(stream, size)`, and validate/hash/release each loose PNG/JPEG one at a time.
   - *TOC-first resource CPK scanning in `vortex_icons.collect_from_resources()`*: Inject an `open_cpk` helper from `vortex_art` that resolves/checks containment for `f'{locale}/sd/{directory}/Ver{version}_{name}'`, opens the file, and returns `(stream, size, rel_path)` (or `None`). `vortex_icons` calls `cpk.inspect_stream(stream, size)` on every candidate CPK (preserving full structural validation of all 63 scanned CPKs). Only when at least one uncompressed entry in `entries` matches `remaining` does it rewind and stream-hash the full archive (`sha256` for `record['sha256']`), seek-read each matched member (`begin = header['TocOffset'] + entry['FileOffset']`, `stream.read(entry['FileSize'])`), run `validate(name, blob)`, record `member_sha256`, and store `blob` in `images` only when `keep_images=True`.
   - *Rationale:* Eliminates `274.30 MiB` of non-matching CPK reads/hashes (62 of 63 CPKs), `13,590` wasted plaintext AES encryptions, and `249.52 MiB` of discarded payload buffers while guaranteeing byte-for-byte identical `provenance`, `coverage`, and `version`—including same-size edit detection on both matched members and unrelated members inside a matched CPK (`test_ios_vortex_art.py:320`).
   - *Alternatives considered:* (a) Skipping TOC inspection on non-matching CPKs by hardcoding `raid1_common.cpk`: breaks Open/Closed and would silently accept corrupt scanned CPKs or miss raid art relocated to another CPK; (b) caching `vortex_art.inspect()` across calls: violates freshness invariants (must detect same-size in-place edits on every verification/startup).

3. **Descriptor-backed `vortex_art.Delivery` (`VerifiedBlobSource`) in `vortex_art.py`, `preparation.py`, and `table_delivery.py`:**
   - *Choice:* Add frozen `PackArtifact(path, size, sha256, md5, version)` and `Delivery(root, directory, artifacts)` implementing `VerifiedBlobSource` (`verified_size`, `open_verified`, plus non-caching verified `lookup`). `vortex_art.load(config, directory, manifest, outputs)` validates manifest/provenance/version policy, opens the published pack via `verified_blob.open_contained_blob(config.root, directory, entry['path'])`, streams `256 KiB` chunks computing size, SHA-256, and MD5 simultaneously, rewinds and runs `cpk.inspect_stream(stream, entry['size'])`, checks header/TOC/table agreement (via shared `_validate_metadata_and_tables()` using `iter_master_payloads()`), and returns `Delivery`.
   - *Snapshot & delivery wiring:* Add `packs: VerifiedBlobSource | None = None` to `PreparedTables` (default `None` so existing test constructors remain valid). In `load_prepared()`, assign `packs = vortex_art.load(...)` instead of `files.update(...)`. In `prepare_data()`, construct `vortex_art.Delivery` from `destination` and `manifest['packs']` (leaving `art_rules.PACK` out of `PreparedTables.files`). In `PreparedTables.lookup(relative)`, fall back to `self.packs.lookup(relative)` when `self.packs is not None`. In `table_delivery.serve()`, check `if getattr(snapshot, 'packs', None) is not None:` + `vortex_art.owns(relative)` and delegate to `_serve_verified(handler, snapshot.packs, relative)`.
   - *Rationale:* Eliminates `248.38 MiB` of permanently pinned RAM in every running iOS server, matches the exact `VerifiedBlobSource` architecture of `native_sounds`, `upfront_store`, `banner_snapshots`, and `home_banners`, and enforces per-request `O_NOFOLLOW`/`O_NONBLOCK`/`S_ISREG` + SHA-256 verification before HTTP 200 headers.
   - *Alternatives considered:* (a) Keeping `spdungeon1.cpk` in `PreparedTables.files` and only optimizing `vortex_art.collect()`: leaves `248.4 MiB` permanently pinned in the running server and leaves the post-startup integrity gap open; (b) caching verified pack bytes after first GET: reintroduces the `248.4 MiB` RAM pin and bypasses per-request corruption detection.

### Cache, Concurrency & Compatibility Invariants

- **Memory bounds:** Zero cross-request pack or image caches. Peak buffer size during `vortex_art.load()`, `vortex_art.inspect()`, and `table_delivery.serve()` is bounded to `verified_blob.CHUNK` (`256 KiB`) plus one CPK header/TOC (`~150 KiB`) or one loose PNG/JPEG (`~0.2–1 MiB`) at a time.
- **No stat/mtime caching:** Every `vortex_art.inspect()`, `vortex_art.load()`, and `vortex_art.Delivery.open_verified()` / `verified_size()` performs full-byte hashing from an open descriptor so same-size, same-mtime edits are always caught.
- **Containment & symlink boundaries:**
  - Private published pack (`vortex_art.load` and `vortex_art.Delivery`): `verified_blob.open_contained_blob()` rejects directory symlinks, leaf symlinks (`O_NOFOLLOW`), FIFOs/special files (`O_NONBLOCK` + `S_ISREG`), and path escapes.
  - Shared read-only sources (`vortex_art.inspect` and `vortex_art.collect`): preserves exact existing shared-data symlink semantics (contained symlinks to regular files inside `config.data` allowed; escaping targets raise `'escapes shared data'`; dangling links raise `'Invalid Vortex source link'`).
- **Concurrency:** `vortex_art.Delivery` is a frozen dataclass with no mutable state. Concurrent HTTP GET/HEAD requests each open, verify, rewind, stream, and close their own independent file descriptor via `with ExitStack()`.
- **Compatibility:** Manifest schema (`version: 6`, plus legacy schema 4/5 read support), `vortex_art.PIPELINE` (`4`), provenance JSON shape, fingerprint SHA-256, `cli.py` JSON stdout fields, `PreparedTables.lookup()` return bytes, `vortex_art.collect()` / `vortex_art.validate()` signatures, and legacy/Android behavior are unchanged.

## Risks / Trade-offs

- **Per-request verification latency on `spdungeon1.cpk` GET/HEAD (~85.8 ms median on host SSD/page cache) → Mitigation:** `spdungeon1.cpk` is downloaded only once per client asset generation during upfront download, not per gameplay action. Re-verifying before headers matches `UpfrontDelivery` (which already streams larger upfront CPKs up to `166 MiB`+) and `native_sounds.Delivery`, trading ~86 ms on a rare 248 MiB download for `248.4 MiB` lower permanent server RSS and post-startup tamper protection.
- **Existing unit test asserting `len(pack.files) == 365` (`source/exvius/test_ios_vortex_art.py:395`) → Mitigation:** Update that single test assertion (matching `test_ios_sound_delivery.py:206`'s `len(pack.files) == 364` pattern) to verify `len(pack.files) == 364`, `pack.packs is not None`, `entry['path'] not in pack.files`, and `pack.lookup(entry['path'])` parity.
- **Subtle containment regression if non-existent overlay optimization skips symlink detection → Mitigation:** Only skip `path.resolve()` when `not path.exists() and not path.is_symlink()` *after* verifying relative-path safety and parent-root containment; add explicit unit tests for escaping symlinks, dangling symlinks, and overlay precedence in both `inspect()` and `collect()`.
- **Dormant `INNER_ICONS_ENABLED` path (`vortex_icons.collect`) → Mitigation:** Route `vortex_icons.collect()` through the updated `collect_from_resources(..., keep_images=..., open_cpk=...)` and verify existing `test_ios_vortex_art.py` inner-icon tests (which monkeypatch `INNER_ICONS_ENABLED = True`) pass unchanged.
- **Host benchmarks do not establish physical-iPhone acceptance → Mitigation:** After implementation and automated tests pass, perform a manual physical-iPhone smoke test (fresh startup / upfront download of `spdungeon1.cpk` and Vortex gate navigation) before claiming device acceptance.
