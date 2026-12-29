# Design

## Context

See [proposal.md](proposal.md) for the motivation and [specs/ios-server/spec.md](specs/ios-server/spec.md) for the provenance-verification and failure contract.

The prepared gameplay startup path is:
`macos_ios_server.py start` → `ios_server.cli.serve()` → `ios_server.service.Service.start()` (acquires exclusive `InstanceLock`) → `ios_server.hosting.Gameplay.start(lease)` → `ios_server.engine.Engine(config, prepared=True).initialize(lease=lease)` → `ios_server.preparation.open_prepared()` → `_complete_inputs(..., retain_all_tables=False, snapshot_manifest=snapshot.manifest)` → `ios_server.native_inputs.inspect_against_snapshot()`.

Read-only `verify-data` and `check-update` (`ios_server.update_queries.check_update()` → `DefaultSnapshotVerifier.verify_all()` → `preparation.verify_data()`) traverse the same `_complete_inputs(..., retain_all_tables=False, snapshot_manifest=snapshot.manifest)` gate without acquiring a writer lock. Both `verify_data()` and `open_prepared()` already cryptographically verify `current.json`, `manifest.json`, and every published table via `load_prepared(config)` before inspecting current inputs, and both discard the `labels` tuple element returned by `_complete_inputs()`.

Explicit `prepare-data` continues to call `_complete_inputs(..., retain_all_tables=True)` → `native_inputs.collect()`, which runs full `SlimBannerLabelLoader` + `native_text.plan()` + full table validation and records the expanded banner document digests inside `manifest.json` at `PIPELINE_VERSION = 11`.

### Baseline Environment and Measurements

- **Environment:** `.venv-ios/bin/python -B`, Python 3.12.13, macOS arm64; standard-library timing, `cProfile`, `tracemalloc`, and `resource` only.
- **Input:** read-only `source/out/browser-data`; 364 native source tables, with startup's Vortex/sound resource retention set (5,300,593 raw table bytes). Banner sources comprise six primary gacha JSON files (99,657,182 bytes; `gacha_named.json` alone is 85,188,020 bytes) and 63 supplemental `LATE_JP_BANNER_IDS` files under `source/server/summon/full/` (4,351,980 bytes). A disposable runtime root under `tempfile.TemporaryDirectory()` has no campaign save (`updated=False`).
- **Cache conditions:** five sequential fresh Python worker processes, three calls per worker. The first call in each worker is application-cache cold; two same-process repeats are warm. OS filesystem cache was not flushed and was likely warm from preceding read-only probes. Profiling and traced-allocation runs used separate fresh workers, not the timed workers.
- **Cold application call (baseline `native_inputs.inspect()`):** median **728.27 ms** (range **719.26–840.44 ms**; independent rerun **724.01 ms**, range 719.84–832.76 ms). **Warm repeats:** median **706.79 ms** (range 701.51–710.38 ms).
- **Uninstrumented phase split (baseline):**
  - `SlimBannerLabelLoader.load()`: **~355–377 ms**, **341.02 MB** peak traced allocations (`gacha_named.json` contains `U+30FC`, causing PEP 393 UTF-8 decode to allocate a 170.37 MB UCS-2 `str` alongside the 85.19 MB raw `bytes` buffer and transient dicts).
  - Non-banner rest of `native_inputs.inspect()`: **~355 ms**, **94.42 MB** peak traced allocations (`_stream_hashes` across 335 tables: **~164 ms**; 21 shipped text decodes + `index`/`medal` + `DOCUMENTS` + `build_catalogue` + `native_text.plan`: **~192 ms**).
- **Traced memory (baseline full `inspect()`):** `tracemalloc` peak **427,186,931 bytes** and current **9,618,406 bytes** after inspection (retained requested tables: 5,300,593 bytes). Total worker `ru_maxrss` median **485,867,520 bytes** (not a request-attributable delta).
- **Design feasibility probes (non-implementation measurements on the same host):**
  - Pure-Python stdlib JSON streaming was ruled out empirically: plain C `json.loads` (no `object_hook`) takes **347.66 ms** on the 69 banner files; per-banner `json.loads` on `gacha_named.json` alone takes **194.76 ms**; even a minimal regex matching only strings and `{ } [ ]` on `gacha_named.json` takes **910.86 ms** across 4.60M matches.
  - Streaming SHA-256 (`hashlib.file_digest`) over all 69 banner JSONs (104.01 MB) takes **38.28 ms** with **300 KB** peak traced allocations; 4-thread SHA-256 over all 364 `.dat` tables drops from **107–164 ms** serial to **32.86 ms**.
  - A simulated read-only Strategy A + 4-thread probe (434 hashed files + 6 retained tables, even under `tracemalloc`) measured **163.68 ms** and **13.61 MB (`12.98 MiB`)** peak traced allocations.
- **Dated acceptance evidence:** `plans/IOS_DEVICE_ACCEPTANCE.md` records exercised core native flows through November 12, 2026, with no startup timing or memory benchmark. Host profiling does not establish physical-iPhone acceptance.
- **Line endings:** `git ls-files --eol` confirms LF for `native_inputs.py`, `native_tables.py`, `native_text.py`, `preparation.py`, `revival_late_summons.py`, and all targeted iOS tests.

**Reproducible baseline and paired snapshot-verification command** (run from repository root; `source/out/browser-data` is read-only and all disposable roots are auto-cleaned):

```sh
.venv-ios/bin/python -B - <<'PY'
import json, statistics, subprocess, sys, tempfile
from pathlib import Path

repo = Path.cwd()
data = repo / 'source/out/browser-data'
worker = r'''
import cProfile, gc, json, pstats, resource, sys, time, tracemalloc
from pathlib import Path
sys.path[:0] = [str(Path.cwd() / 'source'), str(Path.cwd() / 'source/server')]
from ios_server.config import Configuration
from ios_server import native_inputs, preparation
config = Configuration(Path(sys.argv[1]), Path(sys.argv[2]))
retained = preparation._resource_tables(vortex_art=True, sounds=True)
mode = sys.argv[3]
manifest_path = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] else None
snapshot_manifest = json.loads(Path(manifest_path).read_bytes()) if manifest_path else None
def run_inspect():
    if snapshot_manifest is not None and hasattr(native_inputs, 'inspect_against_snapshot'):
        return native_inputs.inspect_against_snapshot(config, snapshot_manifest, retain_tables=retained)
    return native_inputs.inspect(config, retain_tables=retained)
if mode == 'time':
    samples = []
    for _ in range(3):
        started = time.perf_counter()
        result = run_inspect()
        samples.append((time.perf_counter() - started) * 1000)
        facts = {'tables': len(result.provenance['tables']),
                 'retained_bytes': sum(len(raw) for _, raw in result.retained_sources.values())}
        del result
        gc.collect()
    print(json.dumps({'samples_ms': samples, **facts,
                      'rss_peak_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))
elif mode == 'memory':
    tracemalloc.start()
    result = run_inspect()
    current, peak = tracemalloc.get_traced_memory()
    print(json.dumps({'current_bytes': current, 'peak_bytes': peak,
                      'tables': len(result.provenance['tables']),
                      'retained_bytes': sum(len(raw) for _, raw in result.retained_sources.values())}))
else:
    profile = cProfile.Profile()
    profile.enable()
    result = run_inspect()
    profile.disable()
    rows = []
    for (filename, line, name), (_, calls, total, cumulative, _) in sorted(
            pstats.Stats(profile).stats.items(), key=lambda item: item[1][3], reverse=True):
        if filename.startswith(str(Path.cwd() / 'source')):
            rows.append({'function': name, 'file': filename.removeprefix(str(Path.cwd()) + '/'),
                         'line': line, 'calls': calls, 'cum_ms': round(cumulative * 1000, 2)})
    print(json.dumps({'top': rows[:25]}))
'''
with tempfile.TemporaryDirectory(prefix='bolt-ios-provenance-inspect-') as tmp:
    def run(name, mode, manifest_file=''):
        completed = subprocess.run(
            [sys.executable, '-B', '-c', worker, str(Path(tmp) / name), str(data), mode, manifest_file],
            cwd=repo, capture_output=True, text=True, check=True)
        return json.loads(completed.stdout)
    # Baseline (un-snapshotted full inspect); post-change paired runs also pass a prepared snapshot manifest path.
    timed = [run(f'root-{index}', 'time') for index in range(5)]
    cold = [row['samples_ms'][0] for row in timed]
    warm = [sample for row in timed for sample in row['samples_ms'][1:]]
    memory = run('memory', 'memory')
    profile = run('profile', 'profile')
    print(json.dumps({
        'python': sys.version.split()[0], 'workers': 5, 'calls_per_worker': 3,
        'cold_ms': {'median': statistics.median(cold), 'min': min(cold), 'max': max(cold)},
        'warm_ms': {'median': statistics.median(warm), 'min': min(warm), 'max': max(warm)},
        'tables': timed[0]['tables'], 'retained_bytes': timed[0]['retained_bytes'],
        'total_process_ru_maxrss_bytes_median':
            statistics.median(row['rss_peak_bytes'] for row in timed),
        'tracemalloc': memory, 'cprofile_top': profile['top'],
    }, indent=2))
PY
```

### CQRS Boundaries

- **Read-only queries (`verify-data`, `check-update`):** Both call `preparation.verify_data()`, which validates the active snapshot via `load_prepared(config)` and passes `snapshot.manifest` into `_complete_inputs(..., retain_all_tables=False, snapshot_manifest=snapshot.manifest)`. Inspection only opens and hashes current source files, with zero writes, repair, downloads, locks, network I/O, campaign mutations, engine imports, or `revival_summons.catalogue` / `revival_deals` cache population.
- **Prepared startup gate (`start`):** `Service.start()` holds the exclusive `InstanceLock` → `Gameplay.start(lease)` → `Engine(config, prepared=True).initialize(lease=lease)` → `preparation.open_prepared()` → `_complete_inputs(..., retain_all_tables=False, snapshot_manifest=snapshot.manifest)`. No nested lock or implicit preparation is added; engine import remains strictly after freshness verification.
- **Explicit command (`prepare-data`):** Continues to hold `InstanceLock`, call `_complete_inputs(..., retain_all_tables=True)` → `native_inputs.collect()`, parse and validate all 364 tables and banner labels, record full document + banner digests at `PIPELINE_VERSION = 11`, and atomically publish via `_publish()`. It never takes the verified-snapshot fast-path.
- **Uncached freshness scope:** Every call hashes every `.dat` table, every `DOCUMENTS` file, and every primary/supplemental banner JSON fresh from disk. When `updated=True` (`late_banners` enabled), `revival_update.document()` retains its existing checksum-pinned `@lru_cache` verified against `upstream/provenance.json`, and `document_records['upstream/' + name]` + `context['update']` remain part of the provenance check.

## Goals / Non-Goals

**Goals:**

- Reduce median first-call verified-snapshot inspection (`inspect_against_snapshot()` on the paired 364-table workload with Vortex/sound retained tables) from 728 ms to **≤260 ms** and peak traced Python allocations from 427 MB to **≤48 MiB**.
- Preserve 100% full-byte SHA-256/MD5 freshness, containment, `updated=True` promo-unit remapping (`9700001` → `9700999`), and exact fallback to full validation on any source edit, malformed input, policy change, or legacy snapshot.
- Keep zero external dependencies, zero new persistent cache files, and clean SOLID/CQRS boundaries mirroring `banner_snapshots.py` and `upfront_resources.py`.

**Non-Goals:**

- Do not introduce third-party JSON libraries (`msgspec`, `ijson`, `orjson`), sidecar label caches, or mtime/size freshness shortcuts.
- Do not modify `banner_inputs.py` / `banner_snapshots.py`, CPK collection, artwork/sound preparation, HTTP asset delivery, or campaign gameplay in this change (applying the same provenance fast-path to `banner_inputs.py` can be a separate follow-up).
- Do not treat host inspection measurements as full-engine startup or physical-iPhone latency.

## Decisions

### Record full banner-source digests in `provenance['documents']` and bump `PIPELINE_VERSION` to `11`

Extend `native_inputs` provenance collection to stream-hash and record the full-byte SHA-256 of every banner source read by `SlimBannerLabelLoader`:
- Primary files (`gacha_catalogue.json`, `gacha_community.json`, `gacha_named.json`, `gacha_authored.json`, `gacha_standard.json`; `gacha_deals.json` is already hashed in `DOCUMENTS`, and if `SlimBannerLabelLoader`'s canonical base differs from `native_inputs.HERE.resolve()`, hash `gacha_deals.json` from that banner root under a distinct key so tests patching `native_inputs.HERE` independently of `revival_summons.HERE` keep exact provenance isolation).
- Supplemental files (`summon/full/<bid>.json` for `bid` in `LATE_JP_BANNER_IDS` when `summon/full/` exists under the banner root, validating `summon/full` and every file path for containment just like `revival_late_summons.load_banners()`).
- Bump `native_tables.PIPELINE_VERSION` from `10` to `11`. Existing v6 snapshots continue to load cleanly in `load_prepared()` (which checks `sources` top-level keys without hardcoding `sources['documents']` entries) and report stale cleanly in `verify_data()` / `open_prepared()` until one explicit `prepare-data` publishes a `PIPELINE_VERSION = 11` manifest containing all banner digests.

**Alternatives considered**

- Pure-Python stdlib incremental JSON streaming/validation: rejected after empirical verification showed a minimal regex token scan over `gacha_named.json` takes 911–1,329 ms and per-banner C `json.loads` takes 195+ ms, making the latency target unreachable without relaxing JSON validation.
- Third-party C JSON parser (`msgspec` / `ijson`): rejected to avoid modifying the checksum-locked `.venv-ios` dependency set when provenance verification eliminates the redundant parse entirely.
- Persistent sidecar label cache: rejected; `manifest.json` already provides an immutable, SHA-256-verified provenance record with zero extra cache lifecycle.

### Add a dedicated narrow `inspect_against_snapshot()` CQRS seam (preserve strict LSP on `inspect()`)

Keep `native_inputs.inspect(config, ...)` returning a complete `InspectedInputs` (always including full `labels` matching `collect()`). Add a dedicated read-only function `inspect_against_snapshot(config, snapshot_manifest, *, retain_tables=frozenset(), banner_loader=None, payload_reader=None, table_hasher=None) -> InspectedInputs` (or `SnapshotInspection` / `VerifiedInputs` carrying `retained_sources`, `provenance`, `fingerprint`, `context`, and `labels: dict | None` where `labels` is `None` only on a verified fast-path hit).

Fast-path activation requires **all** of the following:
1. `snapshot_manifest` is a valid dict from an already-verified `load_prepared()` snapshot with `pipeline_version == rules.PIPELINE_VERSION`, `reference_commit == REVIVAL_COMMIT`, `source_root == str(config.data)`, and `version >= 3`.
2. Neither a custom `banner_loader` nor a custom `payload_reader` was injected (ensuring injected oracle/test collaborators always execute).
3. After containment-checking and full-byte hashing all 364 `.dat` tables (verifying English index MD5/size and `unregistered_localized`), `VERSION_TABLE_XML`, all 9 `DOCUMENTS`, all primary and present supplemental banner JSONs, and any active `upstream/*` update documents, plus computing `context['economy']`, `context['coverage']`, and `context.get('update')`:
   - `provenance == snapshot_manifest['sources']` (comparing `tables`, `documents`, and `registry` slices)
   - `context['economy'] == snapshot_manifest['preparation']['economy']`
   - `context['coverage'] == snapshot_manifest['preparation']['coverage']`
   - `context.get('update') == snapshot_manifest['preparation'].get('update')`
4. When all checks match, every input to `native_text.plan()` is cryptographically proven byte-identical to when the verified snapshot was built, so return immediately using `snapshot_manifest['fingerprint']` and `snapshot_manifest['preparation']` without parsing the 104 MB of gacha JSONs, 21 shipped text tables, `F_MEDAL_EXCHANGE_MST`, or `build_catalogue` / `native_text.plan()`.
5. If **any** check disagrees (edited file, malformed JSON whose bytes changed, policy change, `PIPELINE_VERSION` mismatch, or legacy manifest without banner digests), fall back seamlessly to the full `_collect_inputs()` computation so stale detection and exact `ValueError` diagnostics match the full-corpus oracle.

**Alternatives considered**

- Return `labels={}` from `native_inputs.inspect()` on a fast-path hit: rejected; silently returning an empty `labels` dict violates Liskov Substitution for callers expecting `inspect().labels == collect()[4]`.
- Report "stale" immediately on any digest mismatch without falling back to full parsing: rejected; a malformed metadata or banner JSON edited on disk would lose its explicit parse/metadata error diagnostic compared to full inspection.

### Parallelize read-only file hashing with a bounded 4-worker pool behind `TableFileHasher`

Introduce a narrow read-only `TableFileHasher` protocol (`hash_file(target: HashTarget) -> FileHashResult`) with default `StreamingTableFileHasher(chunk_size=1 MiB)` and bounded `HASH_WORKERS = 4`, mirroring `upfront_resources.CpkFileHasher` / `StreamingCpkFileHasher`:
- Resolve and containment-check every table, metadata document, and banner JSON path deterministically before opening (both parent folder and symlink targets).
- Submit all non-retained file hash tasks (master `.dat` SHA-256, localized `.dat` SHA-256+MD5+size, `DOCUMENTS` SHA-256, banner JSON SHA-256) to a local `ThreadPoolExecutor(max_workers=4)` scoped to the single call (no background daemon threads).
- On the first exception (`OSError` or `ValueError`), cancel remaining pending futures, drain running workers cleanly via executor shutdown, and re-raise the error without returning partial provenance.
- Reassemble `provenance['tables']` and `provenance['documents']` in deterministic canonical order on the calling thread.
- Also apply the same bounded 4-worker hasher to non-retained tables in `inspect()` so even un-snapshotted inspection benefits from concurrent SHA-256/MD5 hashing.

**Alternatives considered**

- Unbounded thread pool or multiprocessing: rejected; 4 threads saturate Apple Silicon SHA-256 bandwidth (~33 ms for 364 tables) with minimal memory overhead and zero process-spawn latency.
- Keep serial `_stream_hashes`: rejected; leaves ~130 ms of unnecessary wall-clock latency on the critical startup path.

### Preserve narrow SOLID boundaries

- **Single Responsibility (S):** `StreamingTableFileHasher` owns bounded per-file containment and SHA-256/MD5 streaming; a dedicated `_hash_banner_sources()` / `BannerSourceDigester` helper owns banner file enumeration and containment; `SlimBannerLabelLoader` owns full banner loading, `serve` filtering, duplicate-ID override order, and `updated=True` `campaign_identity` remapping; `native_text.plan()` owns label projection policy.
- **Open/Closed (O):** `_collect_inputs()` and `inspect_against_snapshot()` accept narrow `BannerLabelLoader`, `MasterPayloadReader`, and `TableFileHasher` protocols without modifying orchestration when testing or substituting oracles.
- **Liskov Substitution (L):** `native_inputs.inspect()` keeps its exact return type and full-`labels` invariant; `inspect_against_snapshot()` is an explicit verified-snapshot query contract; all validation/parse/containment errors raise `ValueError` or `OSError` compatible with `preparation.verify_data()` and `preparation._inputs()`.
- **Interface Segregation (I):** `BannerLabelLoader`, `TableFileHasher`, and `MasterPayloadReader` each expose only read-only methods with zero write, lock, cache, or lifecycle concerns.
- **Dependency Inversion (D):** High-level inspection orchestration depends on protocols (`BannerLabelLoader`, `TableFileHasher`, `MasterPayloadReader`) and receives the already-verified `snapshot_manifest` from `preparation.py` rather than reading snapshot pointers itself.

### Data Flow

```mermaid
flowchart TD
    A[macos_ios_server.py start] --> B[ios_server.cli.serve]
    B --> C[Service.start with InstanceLock]
    C --> D[Gameplay.start lease]
    D --> E["Engine(prepared=True).initialize(lease)"]
    E --> F[preparation.open_prepared]
    F --> G[load_prepared verifies current.json + manifest + tables]
    G --> H[_complete_inputs with snapshot_manifest]
    H --> I[native_inputs.inspect_against_snapshot]
    I --> J[4-thread bounded SHA-256/MD5 of 364 tables + 78 JSONs]
    J --> K{All digests + registry + economy + update match manifest?}
    K -- Yes --> L[Return verified provenance/fingerprint/context without parsing 104 MB JSON]
    K -- No --> M[Fallback to full _collect_inputs + SlimBannerLabelLoader + native_text.plan]
    N[verify-data / check-update] --> G
    O[prepare-data command] --> P["native_inputs.collect (full parse + banner digests, PIPELINE_VERSION=11)"]
    P --> Q[Validate all 364 tables and publish atomically]
```

## Risks / Trade-offs

- **[One-time staleness on upgrade]** → Bumping `PIPELINE_VERSION` from `10` to `11` causes existing v6 snapshots to report stale once; running `prepare-data` publishes a v6/`PIPELINE_VERSION=11` generation with banner digests while preserving prior immutable generations and saves.
- **[Unrecorded input affecting `labels`]** → Audit every argument to `native_text.plan(shipped, documents, banners, products, text_rows())`: `shipped` comes solely from `SHIPPED_TEXT_TABLES` (all hashed in `provenance['tables']`), `documents` from `DOCUMENTS` (all hashed in `provenance['documents']`), `products` from `F_MEDAL_EXCHANGE_MST` + `shipped` + `DOCUMENTS` (all hashed), `banners` from the 6 primary + present 63 supplemental JSONs + `upstream/late_banners.json` when `updated=True` (all hashed in `provenance['documents']`), and `text_rows()` is pure code versioned by `PIPELINE_VERSION` / `REVIVAL_COMMIT`.
- **[Test fixtures patching `native_inputs.HERE`]** → Banner source digests resolve from `SlimBannerLabelLoader`'s canonical root (`revival_summons.HERE` unless `root` is overridden), keeping tests that patch only `native_inputs.HERE` with `DOCUMENTS` fully isolated and passing.
- **[Concurrent hash failure cleanup]** → Cancel pending futures and drain active threads on first error (tested with a failing injected `TableFileHasher`), mirroring `upfront_resources.py`.
- **[Host benchmark vs device acceptance]** → Paired host benchmarks measure only isolated native input inspection. After implementation, manually confirm prepared gameplay startup and native banner label display on a physical iPhone; host tests do not establish device acceptance.

## Migration Plan

No campaign save or table binary format migration is needed. `PIPELINE_VERSION` advances from `10` to `11`:
1. Existing prepared snapshots remain readable by `load_prepared()`.
2. `verify-data`, `check-update`, and `start` report the `PIPELINE_VERSION = 10` snapshot as stale until `prepare-data` runs once to publish a `PIPELINE_VERSION = 11` snapshot containing full banner document digests.
3. Rollback simply reverts the code changes (restoring `PIPELINE_VERSION = 10`) without deleting saves or prior generations.
