# Design

## Context

See `proposal.md` for motivation and scope, and `specs/ios-server/spec.md` for behavioral requirements.

Currently, `source/ios_server/upfront_resources.py:collect()` parses three master tables (`F_RESOURCE_MST`, `F_RESOURCE_VERSION_MST_LOCALIZE`, `F_RESOURCE_CHECKSUM_MST`), resolves each eligible CPK through `_find()` (overlay-before-root precedence with containment validation against `config.data`), and streams each file sequentially in 1 MiB chunks to compute byte count and SHA-256.

Verified host measurements on `source/out/browser-data` (Python 3.12.13, macOS ARM64):
- Workload: 440 distinct CPK paths (`5,339,287,450` bytes, 0 missing) under default `collect(config, sources)`; 439 paths (`~5.24 GB`) during gameplay startup when Vortex resource `6108101` (`98,136,020` bytes) is excluded.
- Uninstrumented baseline (3 fresh processes): `2,273.89 ms` cold median (`2,273.35–2,324.48 ms`), `2,272.11 ms` warm median (`2,272.03–2,274.28 ms`), consistent with the plan's `2,336.99 ms` / `2,312.67 ms`.
- cProfile attribution: `5,329` calls to `_hashlib.HASH.update` (`1.585 s`) and `5,769` calls to `_io.BufferedReader.read` (`0.623 s`) in a `2.368 s` pass. Both C-level SHA-256 updates (buffers ≥ 2 KiB) and file reads release the GIL in CPython 3.12.
- File size skew: min `2.3 KiB`, median `9.3 MiB`, p90 `24.0 MiB`, top 5 archives `54.9–158.4 MiB`.
- All four target Python files (`upfront_resources.py` and the three test suites) use LF line endings.

### CQRS Boundaries

- **Command side (`prepare-data`)**: Holds `InstanceLock(config.root)`, validates inputs via `_complete_inputs()`, stages blobs via `upfront_store.BlobStore`, and atomically swaps `assets/tables/current.json`. Hash errors propagate out of `_complete_inputs()` before any blob staging or pointer update.
- **Query side (`verify-data`)**: Read-only; invokes `_complete_inputs()` without acquiring `InstanceLock`, opening sockets, mutating files, or importing `capture_server`, `player_state`, or `data_paths`.
- **Startup (`start`)**: `cli.main()` → `cli.serve()` → `Service.start()` (holds runtime `InstanceLock`) → `Gameplay.start(lease)` → `Engine(config, prepared=True)` / `Engine.initialize(lease=lease)` → `preparation.open_prepared()` → `_complete_inputs()`. Runs ahead of `capture_server` import and acquires no nested lock.

## Goals / Non-Goals

**Goals:**
- Reduce `upfront_resources.collect()` median latency by ≥20% against a freshly remeasured paired sequential baseline (and ≤1,870 ms cold / ≤1,850 ms warm on the 440-file corpus) while keeping full-byte SHA-256 verification on every call.
- Enforce hard resource bounds: at most 4 worker threads, 4 in-flight futures, 4 open file descriptors, and ~4 MiB of live read buffers.
- Introduce clean SOLID/DI boundaries (`CpkInput`, `FileFacts`, `CpkFileHasher`, `StreamingCpkFileHasher`) without changing any caller, manifest schema, `PIPELINE_VERSION`, or CLI JSON contract.

**Non-Goals:**
- Adding any in-memory or on-disk hash cache, stat-only size/mtime shortcut, or cross-call memoization.
- Modifying `ALL_CPKS`, `cpk_foreground_policy`, `preparation.py`, `upfront_store.py`, `table_delivery.py`, shared engine code, or `legacy` profile behavior.
- Claiming whole-startup or physical-iPhone latency improvements from collector microbenchmarks alone (implementation verification will measure prepared `Engine.initialize()` separately).

## Decisions

### 1. Bounded 4-In-Flight Sliding Window over Lockstep Batches of 4
- **Decision**: Schedule hashing with a private `ThreadPoolExecutor(max_workers=4)` (only created when `len(inputs) > 1`, or cleanly closed for any non-empty input) using a bounded sliding window of at most `HASH_WORKERS = 4` in-flight futures (`concurrent.futures.wait(pending, return_when=FIRST_COMPLETED)`), refilling one input as each future completes and storing each `FileFacts` at its original index.
- **Rationale**: Empirical verification on the 440-file corpus showed strong file-size skew (up to `158.4 MiB`). Lockstep batches of 4 (wait for all 4 before submitting the next 4) stalled 3 workers behind large files and took **1,142 ms median**, whereas a bounded 4-in-flight sliding window took **811 ms median** (~29% faster than lockstep batching, ~64% faster than sequential) with the exact same upper bound of 4 workers, 4 open descriptors, 4 in-flight futures, and ~4 MiB live buffers, and without eagerly enqueuing all 440 futures at once.
- **Alternatives considered**:
  - *Lockstep batches of 4*: Simpler loop, but suffers ~330 ms straggler penalty on skewed CPK sizes and slower cancellation when an early task in a batch fails alongside a 158 MiB file.
  - *ProcessPoolExecutor*: Unnecessary IPC/process-spawn overhead on macOS (`spawn` start method) because CPython's `hashlib.sha256` and file `read()` already release the GIL.
  - *Unbounded `executor.submit` for all 440 paths*: Creates 440 pending futures and complicates bounded memory/cancellation guarantees.

### 2. SOLID Hashing Protocol & Immutable DTOs in `upfront_resources.py`
- **Decision**: Define in `source/ios_server/upfront_resources.py`:
  - `HASH_WORKERS = 4` and `HASH_CHUNK_BYTES = 1024 * 1024`.
  - `@dataclass(frozen=True) class CpkInput`: `data_root: Path`, `path: Path`, `key: str`, `relative: str`, `source_version: int`, `advertised: int`.
  - `@dataclass(frozen=True) class FileFacts`: `size: int`, `sha256: str`.
  - `class CpkFileHasher(Protocol)`: `def fingerprint(self, source: CpkInput) -> FileFacts: ...`.
  - `class StreamingCpkFileHasher`: default implementation with configurable `chunk_size: int = HASH_CHUNK_BYTES`. Revalidates `source.path.resolve().is_relative_to(source.data_root.resolve())` immediately before `source.path.open('rb')`, streams `chunk_size` blocks, sums `len(block)` into `size`, updates `hashlib.sha256()`, and returns `FileFacts(size=size, sha256=digest.hexdigest())`.
  - `collect(config, sources, *, exclude_resources=(), cpk_policy=cpk_foreground_policy.ALL_CPKS, hasher: CpkFileHasher | None = None)`.
- **Rationale**: Preserves exact caller compatibility, keeps selection/validation/assembly SRP cleanly separated from file streaming, and enables deterministic unit testing of out-of-order completion, concurrency ceilings, short/zero reads, and mid-run failures via fake hashers without monkey-patching stdlib internals.
- **Alternatives considered**:
  - *Using `hashlib.file_digest()`*: Does not return actual bytes read, which would tempt callers to fall back to `os.stat().st_size` (violating the non-stat-size invariant).
  - *Separate module for the hasher*: Over-fragments a 232-line cohesive module for a single private-use protocol.

### 3. Two-Phase Caller-Thread Discovery Before Worker Scheduling
- **Decision**: Keep all table parsing, `cpk_foreground_policy.should_audit_upfront()` filtering, resource ID / version / advertised-size validation, overlay-before-root `_find()` resolution, containment checks, `missing` collection, and duplicate-key checks (`seen_keys` set covering both planned inputs and missing keys) on the caller thread before scheduling any worker.
- **Rationale**: Guarantees deterministic input order and ensures malformed metadata, duplicate keys, missing advertised sizes, or escaping symlinks fail fast on the caller thread before spawning worker threads.
- **Assembly**: After all `CpkInput` entries are fingerprinted into an index-aligned list of `FileFacts`, build `files[item.key]` in original `inputs` order using `item.path.relative_to(config.data).as_posix()`, `item.relative`, `item.source_version`, `facts.size`, `facts.sha256`, and `item.advertised`, then call `validate(records)` (which continues rejecting `size < 1`, invalid digests, or malformed paths regardless of whether the default or an injected hasher was used).

### 4. Containment Revalidation & Fail-Fast Cleanup Semantics
- **Decision**:
  - `StreamingCpkFileHasher.fingerprint()` checks `source.path.resolve().is_relative_to(source.data_root.resolve())` right before `source.path.open('rb')` and raises `ValueError('Upfront CPK escapes shared content')` on escape. Using `.resolve()` on both sides preserves current symlink behavior (escaping symlinks fail, contained paths succeed) while avoiding macOS `/var` vs `/private/var` mismatches in direct unit tests.
  - On any worker exception in the sliding-window loop: record the first exception, stop submitting further `CpkInput` items, call `fut.cancel()` on remaining pending futures, wait for already-running futures to complete cleanly (via `concurrent.futures.wait` / executor shutdown `wait=True, cancel_futures=True`) so no worker threads or file descriptors leak, and re-raise the original exception.
- **Rationale**: Prevents leaked descriptors/threads on error, preserves exact exception semantics for callers (`prepare-data`, `verify-data`, `open_prepared`), and guarantees partial provenance is never returned or published.

## Risks / Trade-offs

- **Concurrent I/O & CPU burst during startup/verification** → Mitigated by fixing `HASH_WORKERS = 4` (≤4 open descriptors, ~4 MiB live read buffers) rather than scaling with `os.cpu_count()`. On slower external/spinning storage, speedup may be smaller than on Apple Silicon NVMe; the paired benchmark protocol validates actual speedup before accepting.
- **Non-determinism if a custom/buggy hasher mutates shared state** → Mitigated by passing frozen `CpkInput` DTOs and returning frozen `FileFacts` DTOs; `collect()` mutates `files` only on the caller thread after worker completion.
- **TOCTOU window between `_find()` and worker `open()`** → Mitigated (not eliminated on POSIX without `openat` dirfd traversal) by revalidating containment immediately before `open('rb')` in `StreamingCpkFileHasher`, matching and strengthening the existing sequential behavior without breaking contained relative paths.
- **Whole-startup vs. collector-only attribution** → Mitigated by keeping collector benchmarks separate from full prepared `Engine.initialize(prepared=True)` benchmarks and physical-iPhone checks.
