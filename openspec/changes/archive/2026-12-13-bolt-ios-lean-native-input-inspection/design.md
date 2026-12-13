# Design

## Context

See [proposal.md](./proposal.md) (`## Why`) for the problem statement and affected native iOS lifecycle paths.

> Note on repository context: `openspec/config.yaml` carries stale auto-detected metadata naming Rust; verified repository source for the iOS server adapter is Python 3.12 (`.venv-ios/bin/python -B`) under `source/ios_server/`.

### Baseline Environment, Workload, and Measurements

- **Interpreter & platform:** `.venv-ios/bin/python -B` (CPython 3.12 on macOS arm64), using only standard-library instrumentation (`time.perf_counter`, `resource.getrusage(RUSAGE_SELF).ru_maxrss`, `tracemalloc`).
- **Workload:** Read-only `source/out/browser-data` corpus (364 registered native tables totaling 261.91 MiB raw: 218/219 plaintext master tables, 1 encrypted master `F_LOCALIZED_TEXT_MST`, and 145/145 plaintext localized English text tables totaling 413,720 records; plus 9 metadata documents and 6 summon JSON files totaling 94.92 MiB including 81.24 MiB `gacha_named.json`), paired with disposable private runtime roots created inside `tempfile.TemporaryDirectory()`.
- **Cache conditions:** Cold runs execute each sample in a fresh Python 3.12 process (empty `@lru_cache`, cold module state, OS page cache warm across consecutive runs); warm runs execute 1 warmup call followed by 5 measured repetitions in one process. `tracemalloc` runs in a separate fresh process so allocation-tracking overhead (~10× CPU) never pollutes wall-clock timings.

| Measurement | Condition | Baseline Result | Variability / Notes |
| --- | --- | ---: | --- |
| Cold `native_inputs.collect()` wall time | 5 fresh processes | **1,193.50 ms** median | min 1,187.61 ms, max 1,312.69 ms |
| Cold `native_inputs.collect()` peak RSS | 5 fresh processes (`ru_maxrss`) | **1,257.30 MiB** median | min 1,257.22 MiB, max 1,257.39 MiB; leaves `revival_summons.catalogue.cache_info().currsize == 1` |
| Warm `native_inputs.collect()` wall time | 1 warmup + 5 repeats, 1 process | **801.31 ms** median | min 781.96 ms, max 803.04 ms; `ru_maxrss` 1,257.56 MiB |
| Traced peak allocations | Separate fresh process (`tracemalloc`) | **832.23 MiB** | Python heap allocations only (not full process RSS) |
| Traced live allocations holding result | Separate fresh process (`tracemalloc`) | **486.44 MiB** | 261.91 MiB raw `sources` + ~221 MiB summon cache + ~3.5 MiB provenance/labels |
| Traced permanently retained after `del res; gc.collect()` | Separate fresh process (`tracemalloc`) | **220.90 MiB** | Pinned permanently in `revival_summons.catalogue` `@lru_cache(maxsize=1)` |

Cold unprofiled stage breakdown inside `native_inputs.collect()` (single fresh process, SUM = **1,161.10 ms**):

| Stage | Baseline Time | Share | Root Cause |
| --- | ---: | ---: | --- |
| `text_lines` across all 145 localized tables (413,720 rows) | 438.05 ms | 37.7% | Iterates all 145 `INPUT_TABLES` (124 unused by `native_text.plan`) and AES-ECB re-encrypts every plaintext table before discarding ciphertext |
| `revival_summons.catalogue()` (1,342 banners) | 392.89 ms | 33.8% | Parses full 81.24 MiB `gacha_named.json` + 5 siblings, runs `apply_printed` `deepcopy`, and pins 220.90 MiB in `@lru_cache(maxsize=1)` |
| `F_LOCALIZED_TEXT_MST` decode (3×) + 145 English MD5s | 100.37 ms | 8.6% | Decodes `F_LOCALIZED_TEXT_MST` 3 separate times (~2.1 ms) + computes 145 MD5 digests (~98 ms) |
| `F_MEDAL_EXCHANGE_MST` `master_rows` (18,516 rows) | 80.17 ms | 6.9% | Plaintext master decoder runs `json.dumps` + AES-CBC encryption + Base64 on every row and discards ciphertext (`json.loads` alone is ~13.7 ms) |
| Read + SHA-256 of 219 masters & 145 localized tables | 114.28 ms | 9.8% | Required full-byte hashing (retains all 261.91 MiB raw bytes in `sources` even when caller discards them) |
| Metadata docs (9), `build_catalogue`, `native_text.plan`, scan+xml | 35.34 ms | 3.0% | Necessary metadata/label planning work |

**Caveats on what the baseline proves and does not prove:**
- Traced Python allocations (`tracemalloc`) measure only Python-allocated objects, not C/OpenSSL buffers or allocator fragmentation; therefore both `ru_maxrss` and `tracemalloc` are reported separately.
- `source/out/browser-data` has plaintext source tables (218/219 masters, 145/145 localized texts), so skipping plaintext re-encryption applies specifically to flat prepared-host layouts; encrypted managed-pack layouts (`static/native`) still benefit from skipping 124 unused AES-ECB localized table decryptions, slim summon-label loading, and bounded raw-table retention.
- These are host-side startup, verification, and update-check measurements; they do not affect encrypted gameplay request latency once `start` is listening and do not establish physical-iPhone acceptance.

**Reproducible read-only baseline command (disposable `$TMPDIR` runtime root, zero repository writes):**

```sh
.venv-ios/bin/python -B - <<'EOF'
import statistics, subprocess, sys
from pathlib import Path

repo = Path.cwd()
py = str(repo / '.venv-ios/bin/python')

cold_script = f"""
import resource, sys, tempfile, time
from pathlib import Path
sys.path[:0] = ['{repo}/source', '{repo}/source/server']
from ios_server.config import Configuration
from ios_server import native_inputs
import revival_summons
with tempfile.TemporaryDirectory() as tmp:
    cfg = Configuration(root=Path(tmp) / 'rt', data=Path('{repo}/source/out/browser-data'), slot='probe')
    t0 = time.perf_counter()
    res = native_inputs.collect(cfg)
    dt = (time.perf_counter() - t0) * 1000
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
    print(f"{{dt:.3f}},{{rss:.3f}},{{revival_summons.catalogue.cache_info().currsize}}")
"""
cold_ms, cold_rss = [], []
for _ in range(5):
    dt, rss, csz = subprocess.check_output([py, '-B', '-c', cold_script], text=True).strip().split(',')
    cold_ms.append(float(dt)); cold_rss.append(float(rss))
print(f"COLD (N=5): wall_med={statistics.median(cold_ms):.2f} ms ({min(cold_ms):.2f}-{max(cold_ms):.2f}), maxrss_med={statistics.median(cold_rss):.2f} MiB, cache={csz}")

tm_script = f"""
import gc, sys, tempfile, tracemalloc
from pathlib import Path
sys.path[:0] = ['{repo}/source', '{repo}/source/server']
from ios_server.config import Configuration
from ios_server import native_inputs
with tempfile.TemporaryDirectory() as tmp:
    cfg = Configuration(root=Path(tmp) / 'rt', data=Path('{repo}/source/out/browser-data'), slot='probe')
    tracemalloc.start()
    res = native_inputs.collect(cfg)
    hold, peak = tracemalloc.get_traced_memory()
    del res; gc.collect()
    retained, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    mb = 1024 * 1024
    print(f"TRACEMALLOC: peak={{peak/mb:.2f}} MiB, hold={{hold/mb:.2f}} MiB, retained={{retained/mb:.2f}} MiB")
"""
print(subprocess.check_output([py, '-B', '-c', tm_script], text=True).strip())
EOF
```

### Target File Line Endings

All affected production files (`source/ios_server/table_codec.py`, `source/ios_server/native_text.py`, `source/ios_server/native_inputs.py`, `source/ios_server/preparation.py`) and test files (`source/exvius/test_ios_preparation.py`, `source/exvius/test_ios_native_labels.py`, `source/exvius/test_ios_full_tables.py`) use LF (`\n`) endings and must keep LF endings.

### CQRS Boundaries

- **Query Side (strictly read-only — zero disk writes, zero network I/O, zero locks, zero engine imports, zero cross-call caching):**
  - `preparation.verify_data(config)` (invoked by `verify-data` and `check-update`), `preparation.open_prepared(config)` (invoked by `Engine.initialize(prepared=True)` during `start` while holding its existing lock), and `native_inputs.inspect(config, *, retain_tables=..., banner_loader=...)`.
  - `table_codec.iter_master_payloads()` and `table_codec.read_text_records()` perform pure decoding and validation without synthesizing encrypted wire lines.
  - `native_inputs.SlimBannerLabelLoader.load()` reads summon metadata files from `revival_summons.HERE` without mutating or populating `revival_summons.catalogue`'s `@lru_cache`.
- **Command Side (explicit mutation under `InstanceLock`):**
  - `preparation.prepare_data(config, ...)` acquires `InstanceLock(config.root)`, calls `_complete_inputs(..., retain_all_tables=True)` (or `native_inputs.collect()`), builds and validates all 364 tables via `native_tables.build_localized()` / `build_masters()` / `validate()`, and atomically publishes the new generation.
  - `table_codec.master_rows`, `text_lines`, `patch_master`, `patch_text`, `normalize_master`, and `append_master` remain the write/encoding codecs and serial parity oracles.

## Goals / Non-Goals

**Goals:**
- Reduce cold `native_inputs.inspect()` median wall time from 1,193.50 ms to **≤ 720 ms** (warm from 801.31 ms to **≤ 680 ms**) and peak `ru_maxrss` from 1,257.30 MiB to **≤ 520 MiB**.
- Reduce `tracemalloc` live memory while holding the inspection result from 486.44 MiB to **≤ 15 MiB** and permanently retained memory after release from 220.90 MiB to **≤ 2 MiB** (`revival_summons.catalogue.cache_info().currsize == 0`).
- Also speed up `native_inputs.collect()` for `prepare-data` to **≤ 760 ms** cold median without populating `revival_summons.catalogue`'s cache.
- Maintain 100% equality of `provenance`, `fingerprint`, `context`, and `labels` with the existing serial oracle on both plaintext (`source/out/browser-data`) and encrypted (managed-pack / synthetic) inputs.
- Preserve every containment, positive-version, SHA-256, English MD5/size, structural-validation, and atomic-failure invariant.

**Non-Goals:**
- Replacing stdlib `json.loads` with a custom non-standard JSON parser or third-party package.
- Optimizing `vortex_art.collect()`'s retention of `spdungeon1.cpk` and Vortex PNGs (a separate follow-up candidate).
- Modifying `revival_summons.catalogue()`, `banner_inputs.py`, `sound_inputs.py`, `upfront_resources.py`, or gameplay request handlers.
- Skipping full-byte SHA-256 or MD5 checks or introducing cross-call freshness caching keyed by `stat` metadata.
- Changing `PIPELINE_VERSION`, manifest schema `version: 6`, fingerprint serialization, or CLI JSON output shapes.

## Decisions

### Component & Data Flow

```mermaid
flowchart LR
    subgraph Queries["Read-Only Queries (verify-data / check-update / open_prepared)"]
        VD["preparation.verify_data / open_prepared"] --> CI_Q["_complete_inputs(retain_all_tables=False)"]
        CI_Q --> NI_I["native_inputs.inspect(retain_tables=DOWNSTREAM_RESOURCE_TABLES)"]
    end

    subgraph Commands["Mutating Command (prepare-data under InstanceLock)"]
        PD["preparation.prepare_data"] --> CI_C["_complete_inputs(retain_all_tables=True)"]
        CI_C --> NI_C["native_inputs.collect()"]
    end

    NI_I --> CORE["_collect_inputs(config, retain_tables=...)"]
    NI_C --> CORE

    CORE -->|"1. Scan + SHA-256 all 364 tables; keep only retain_tables"| FS["Shared CDN_OVERLAY / CDN_ROOT"]
    CORE -->|"2. Decode INDEX once + 145 MD5s + medal + 21 SHIPPED_TEXT_TABLES"| TC["table_codec.iter_master_payloads / read_text_records"]
    CORE -->|"3. Slim banner labels (no catalogue lru_cache)"| BL["BannerLabelLoader (SlimBannerLabelLoader)"]
    CORE -->|"4. Label plan + fingerprint"| NT["native_text.plan()"]

    NI_I -->|"6 resource tables (4.71 MiB)"| DS["vortex_art / native_sounds / upfront_resources"]
    NI_C -->|"All 364 tables (261.91 MiB)"| BUILD["native_tables.build_localized / build_masters / validate"]
```

### SOLID Mapping

| Principle | Concrete Design Across `source/ios_server/` |
| --- | --- |
| **Single Responsibility (S)** | `table_codec.py` separates read-only payload decoding (`iter_master_payloads`, `read_text_records`) from wire-line encoding/patching (`master_rows`, `text_lines`, `patch_master`, `patch_text`); `native_text.py` owns the authoritative `SHIPPED_TEXT_TABLES` set; `native_inputs.py` separates slim banner-label loading (`SlimBannerLabelLoader`) from table hashing/inventory (`inspect` vs. `collect`); `preparation.py` selects retention scope per query vs. command. |
| **Open/Closed (O)** | New label families added to `native_text.ITEM_TEXT` or `REWARD_NAMES` automatically extend `SHIPPED_TEXT_TABLES` without editing `native_inputs.py`. Alternate banner-label readers or payload decoders plug into `BannerLabelLoader` / `MasterPayloadReader` without modifying orchestration. |
| **Liskov Substitution (L)** | `SlimBannerLabelLoader` and a full-catalogue oracle loader both return ordered `BannerLabelSummary` (or compatible read-only mappings) that produce byte-identical `native_text.plan()` output. `iter_master_payloads` / `read_text_records` uphold identical row ordering and `ValueError` validation contracts as `master_rows` / `text_lines`. |
| **Interface Segregation (I)** | Read-only callers (`verify_data`, `open_prepared`) depend on `native_inputs.inspect()` → `InspectedInputs` (retaining only requested downstream resource tables) and `table_codec.iter_master_payloads()` / `read_text_records()` instead of the full-corpus `collect()` and ciphertext-producing write codecs. |
| **Dependency Inversion (D)** | `native_inputs.inspect()` and `native_inputs.collect()` depend on the narrow `BannerLabelLoader` protocol (defaulting to `SlimBannerLabelLoader`) and `MasterPayloadReader` protocol (defaulting to `table_codec`), enabling deterministic unit tests with injected fakes and serial oracles without monkeypatching module globals. |

### Key Decisions & Alternatives Considered

1. **Segregate `native_inputs.inspect()` from `native_inputs.collect()` via shared core helper:**
   - **Decision:** Introduce `@dataclass(frozen=True) class InspectedInputs(retained_sources: dict, provenance: dict, fingerprint: str, context: dict, labels: dict)` and `inspect(config, *, retain_tables=frozenset(), banner_loader=None) -> InspectedInputs`. In `preparation._complete_inputs(config, vortex_art=False, sounds=False, *, cpk_policy=..., retain_all_tables=True)`:
     - `verify_data()` and `open_prepared()` pass `retain_all_tables=False`, passing `retain_tables` computed strictly from active downstream collectors: `upfront_resources` + `vortex_art` require `('F_RESOURCE_MST', 'F_RESOURCE_VERSION_MST_LOCALIZE', 'F_RESOURCE_CHECKSUM_MST')`, and `sounds=True` adds `sound_inputs.TABLES` (`F_RESOURCE_MAP_*`), totaling at most 6 tables (4.71 MiB vs. 261.91 MiB).
     - For non-retained master tables, compute `sha256` by streaming 1 MiB chunks from the validated contained path (avoiding even a transient 32.91 MiB single-file allocation), while reading `F_LOCALIZED_TEXT_MST`, `F_MEDAL_EXCHANGE_MST`, and `SHIPPED_TEXT_TABLES` only for the duration of their parse and releasing immediately unless listed in `retain_tables`. For non-retained localized text tables outside `SHIPPED_TEXT_TABLES`, stream 1 MiB chunks to compute `sha256`, `md5`, and exact byte `size` in one pass!
     - `collect(config, *, banner_loader=None)` delegates to the same core with `retain_tables=ALL_TABLE_NAMES` and returns the unchanged 5-tuple `(sources, provenance, fingerprint, context, labels)` for `prepare_data()` and all existing callers/tests.
   - **Alternative considered:** Changing `collect()`'s return type or making `prepare_data()` re-read tables on disk in a second pass. Rejected because keeping `collect()`'s 5-tuple signature preserves 100% source compatibility for existing tests and avoids TOCTOU drift between fingerprinting and building in `prepare_data()`.

2. **Add read-only `iter_master_payloads()` and `read_text_records()` to `source/ios_server/table_codec.py`:**
   - **Decision:**
     - `iter_master_payloads(raw, key, *, mode='cbc', row_decoder=None)` checks `_is_plaintext_master(raw)`: on plaintext UTF-8 tables it runs the exact `_master_lines(raw, encoding='utf-8')` + `json.loads` + `isinstance(row, dict)` + non-empty check and yields `row` directly without calling `_encrypt_master_row()`; on encrypted tables it delegates to `_master_rows(raw, key, mode=mode, row_decoder=row_decoder)` and yields `row`.
     - `read_text_records(raw, key)` checks `_first_nonempty_bytes(raw)`: on plaintext (`b'^' in first`) it decodes UTF-8 lines, strips blank lines, validates every record has at least 2 `^`-delimited fields and a non-empty key, and yields the record strings without calling `_ecb()` or `base64.b64encode()`; on encrypted tables it validates padding layers `(1, 2)` and record structure identically to `text_lines()` and yields each record string.
     - Both `master_rows()` and `text_lines()` remain completely intact for write/patching paths and serial-oracle tests.
   - **Alternative considered:** Adding a `skip_encrypt: bool = False` flag to `master_rows()` / `text_lines()` that returns `None` for the ciphertext slot. Rejected because returning different shapes/types behind a boolean flag violates Interface Segregation and repeats the anti-pattern noted in `docs/journals/bolt.md` (2026-11-14).

3. **Decode `F_LOCALIZED_TEXT_MST` once and parse only `native_text.SHIPPED_TEXT_TABLES` (21 tables):**
   - **Decision:** Export `SHIPPED_TEXT_TABLES: frozenset[str]` from `source/ios_server/native_text.py`, computed directly from `ITEM_TEXT`, `REWARD_NAMES`, `'F_TEXT_GACHA'`, and the five explicit `fill()` tables (`F_TEXT_ABILITY_NAME`, `F_TEXT_ABILITY_EXPLAIN_SHORT`, `F_TEXT_MONSTER_NAME`, `F_TEXT_MONSTER_SKILL_NAME`, `F_TEXT_DUNGEON_NAME`) — 21 tables total. In `native_inputs.py`:
     - Decode `F_LOCALIZED_TEXT_MST` **once** via `iter_master_payloads()` and reuse that list for English version extraction, all 145 localized MD5/size checks, and `unregistered_localized` collection (preserving the exact duplicate/invalid-version and missing-localized-table checks of `rules.english_versions()`).
     - Only parse localized text records into `shipped` for tables in `SHIPPED_TEXT_TABLES` via `read_text_records()`.
   - **Why non-label localized tables remain safe:** Every one of the 145 localized tables still undergoes containment checking, positive version checking, full-byte SHA-256 hashing into `records`/`fingerprint`, and exact byte-length + MD5 verification against `F_LOCALIZED_TEXT_MST`. On `prepare-data`, `native_tables.build_localized()` and `native_tables.validate()` still structurally decode and validate all 145 tables before publication; on `verify-data` / `open_prepared`, `load_prepared()` validates all 364 published tables and compares source digests against the manifest.
   - **Alternative considered:** Decoding all 145 localized tables via `read_text_records()`. Rejected because even without AES-ECB re-encryption, splitting 413,720 lines into temporary dicts across 124 unused tables wastes ~100–200 ms on plaintext layouts and wastes AES-ECB decryption of 124 unused tables on encrypted managed-pack layouts.

4. **Slim banner-label loader (`BannerLabelLoader` / `SlimBannerLabelLoader`) without `revival_summons.catalogue()`:**
   - **Decision:** Define a narrow `BannerLabelLoader` protocol (`load(self) -> tuple[dict, ...]`) and default `SlimBannerLabelLoader(root: Path | None = None)` rooted at `revival_summons.HERE` (so tests patching `native_inputs.HERE` with only `native_inputs.DOCUMENTS` continue to work identically).
   - `SlimBannerLabelLoader` reads `gacha_catalogue.json`, `gacha_community.json`, `gacha_named.json`, `gacha_authored.json`, `gacha_deals.json` (preserving `revival_deals.banners()` validation: non-empty list of dicts with truthy `id` and no duplicate deal IDs), and `gacha_standard.json` (`serve` default `True`, `setdefault` precedence) using `json.loads(raw, object_hook=_slim_banner_object)` with a shared `_PRUNED = {'__pruned__': None}` sentinel for non-empty pruned dicts (exact same truthiness-preserving idiom as `banner_inputs._slim_object`).
   - Kept keys are strictly `('banners', 'id', 'serve', 'name', 'name_override', 'selection', 'steps', 'draws')`. Each final banner entry retains only those fields (normalizing `selection` to `bool` and `steps` to a lightweight length-preserving tuple or pruned list), never invokes `revival_deals.apply_printed()`, and never calls or populates `revival_summons.catalogue`'s `@lru_cache`.
   - **Alternative considered:** Calling `revival_summons.catalogue()` and then calling `revival_summons.catalogue.cache_clear()`. Rejected because it still pays the 392.89 ms parse + `apply_printed` `deepcopy` cost, still spikes process RSS to 1,257 MiB, and would evict a legitimately warm gameplay cache if ever called in a process that already warmed summons.
   - **Alternative considered:** Hand-written streaming byte scanner over `gacha_named.json`. Rejected as fragile against JSON formatting/escaping changes compared to stdlib `json.loads(..., object_hook=...)`.

### Cache, Concurrency, and Compatibility Invariants

- **Zero cross-call caching:** `native_inputs.inspect()` and `native_inputs.collect()` hold zero process-global caches. Every call re-scans `CDN_OVERLAY`/`CDN_ROOT`, re-validates containment, re-hashes all 364 tables and 9 metadata documents, re-reads campaign economy/update settings, and re-parses banner labels fresh—so root, profile, generation, saved economy/update settings, and same-size/same-mtime edits always invalidate immediately.
- **No unintended cache side effects:** Neither `inspect()` nor `collect()` populates `revival_summons.catalogue` or `revival_deals.banners`/`printed` `@lru_cache`s.
- **Concurrency:** All new helpers (`SlimBannerLabelLoader`, `iter_master_payloads`, `read_text_records`, `inspect`) are stateless and thread-safe; no shared mutable state or new locks are introduced. `prepare_data()` retains its exclusive `InstanceLock`.
- **Compatibility:** Manifest `version: 6`, `PIPELINE_VERSION`, fingerprint hash, `records`, `context`, `labels`, published table bytes, CLI stdout JSON / stderr diagnostics, and `legacy` / Android paths are 100% unchanged.

## Risks / Trade-offs

- **[Risk] `SlimBannerLabelLoader` key drift if `native_text.plan()` later reads a new banner field** → Mitigation: Document the exact field contract beside `_BANNER_LABEL_KEYS` and add a real-corpus / synthetic parity test in `test_ios_native_labels.py` comparing `native_text.plan()` fed by `SlimBannerLabelLoader` directly against `native_text.plan()` fed by `revival_summons.catalogue()`. Any newly read banner field will fail the parity test immediately.
- **[Risk] `SHIPPED_TEXT_TABLES` drift if `native_text.plan()` adds a new `fill()` or `shipped[...]` lookup** → Mitigation: Define `SHIPPED_TEXT_TABLES` in `source/ios_server/native_text.py` right next to `plan()`, derived programmatically from `ITEM_TEXT`, `REWARD_NAMES`, and explicit table constants, and enforce parity in tests against a full-145-table `shipped` dict.
- **[Risk] Subtle `object_hook` interaction if a nested dict inside a banner carries `'id'` or `'steps'` or `'selection'`** → Mitigation: Keep `json.loads` `object_hook` scoped cleanly using the `_PRUNED` sentinel (matching `banner_inputs._slim_object`) so top-level `doc['banners']` rows retain their own `id`/`name`/`name_override`/`selection`/`steps`/`draws` while nested objects inside `steps` remain non-empty elements preserving `len(steps)`, and test against every single banner in the real `gacha_*.json` corpus plus adversarial nested-dict synthetic banners.
- **[Risk] `gacha_named.json` still causes a transient ~325 MiB `tracemalloc` spike during `json.loads(..., object_hook=...)`** → Mitigation: Accepted trade-off for keeping 100% stdlib spec-compliant JSON parsing; the transient spike is immediately freed (holding ≤ 15 MiB, retained ≤ 2 MiB, total `ru_maxrss` cut by > 700 MiB from 1,257 MiB to ~440 MiB).
- **[Risk] Encrypted managed-pack layouts vs. plaintext host layouts** → Mitigation: Unit and parity tests must exercise both encrypted CBC/ECB tables (matching managed packs) and plaintext UTF-8 tables (matching `source/out/browser-data`).
- **[Risk] Manual physical-iPhone validation** → Host unit tests, parity suites, and Mac benchmarks do not establish physical-iPhone acceptance; after implementation, verify `check-update`, `verify-data`, and `start` on a Mac hosting session if desired, noting wire bytes and protocol behavior are unchanged.
