# Design

## Context

See [proposal.md](proposal.md) for the measured opportunity. The implementation target is a Python 3.12.13 iOS preparation component on macOS arm64. The OpenSpec auto-detected context labels this repository Rust, but the verified entrypoint, adapters, table code, and prepared interpreter are Python; this design follows the current Python source.

The baseline used `.venv-ios/bin/python -B` and the actual read-only `source/out/browser-data` corpus. Five sequential fresh workers imported and bound `ios-revival`, then collected 364 current source tables (381,364,482 bytes) before timing `native_tables.build()` with identical inputs, generation, labels, provisional economy settings, and registration floors. Each worker timed a first call and an immediate repeat. Application-level transform caches were empty; source bytes were already in memory and the OS filesystem cache was not flushed. No tests ran beside the measurement.

| Measurement | Baseline |
| --- | ---: |
| Input collection, median (min–max) | 1,305.664 ms (1,294.625–1,310.264 ms) |
| First `native_tables.build()`, median (min–max) | 7,222.729 ms (7,159.944–7,340.773 ms) |
| Immediate repeat, median (min–max) | 7,190.351 ms (7,121.866–7,271.034 ms) |
| Output | 364 tables; 381,809,642 bytes |
| Fresh-worker traced peak for one build, median (min–max) | 424,642,272 bytes (identical across three workers) |
| Traced bytes retained after build | 382,010,782 bytes (identical across three workers) |

The `tracemalloc` pass started after source collection and in a fresh process with no previous build result; it excludes source bytes, imports, and process memory not tracked by Python. It is not RSS. A separate cProfile pass took 19.760 seconds with instrumentation and attributed 1,116,742 calls to `cbc_decrypt()`, 219 calls to `validate_master()`, 209 to `normalize_master()`, and 10 to `patch_master()`. The profile also recorded 1,214,971 `_master_rows()` calls. These instrumented durations are not included in the latency table.

The component timer excludes Python imports, input collection, full CPK hashing, optional Vortex/sound/banner preparation, generation writes, TLS, HTTP transfer, and the iPhone. `prepare-data` remains the explicit command that invokes this component. The reproduction command below separates timing workers, fresh-process allocation workers, and an instrumented profile worker. It reads the shared corpus and creates disposable configuration roots under the system temporary directory, which are removed on exit.

```sh
.venv-ios/bin/python -B - <<'PY'
import json, os, statistics, subprocess, sys, tempfile, time
from pathlib import Path

repo = Path.cwd()
worker = r'''
import cProfile, gc, io, json, os, pstats, sys, time, tracemalloc
from pathlib import Path
repo, runtime, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
runtime.mkdir(parents=True, exist_ok=True)
os.environ.update(FFBE_IOS_CONTENT_ROOT=str(repo / 'source/out/browser-data'),
                  FFBE_IOS_ROOT=str(runtime / 'private'), EXVIUS_ENGINE_PROFILE='ios-revival')
sys.path[:0] = [str(repo / 'source'), str(repo / 'source/server'), str(repo / 'source/exvius')]
from engine_profile import select_profile
select_profile('ios-revival')
from ios_server.config import Configuration
from ios_server import native_inputs, native_tables
config = Configuration(runtime / 'private', repo / 'source/out/browser-data')
start = time.perf_counter()
sources, records, fingerprint, context, labels = native_inputs.collect(config)
collect_s = time.perf_counter() - start
assert len(sources) == 364
assert 'capture_server' not in sys.modules and 'player_state' not in sys.modules
def build():
    return native_tables.build(sources, 1, labels=labels,
        economy=context['economy']['settings'], floors=records['registry']['versions'])
result = {'collect_s': collect_s, 'source_tables': len(sources)}
if mode == 'timing':
    start = time.perf_counter(); first = build(); result['first_s'] = time.perf_counter() - start
    start = time.perf_counter(); second = build(); result['repeat_s'] = time.perf_counter() - start
    assert first == second
    result['output_tables'] = len(first[0])
    result['output_bytes'] = sum(map(len, first[0].values()))
elif mode == 'memory':
    gc.collect(); tracemalloc.start(); output = build()
    result['current_traced_bytes'], result['peak_traced_bytes'] = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    result['output_tables'] = len(output[0])
    result['output_bytes'] = sum(map(len, output[0].values()))
elif mode == 'profile':
    profile = cProfile.Profile(); profile.runcall(build)
    stream = io.StringIO()
    pstats.Stats(profile, stream=stream).strip_dirs().sort_stats('cumtime').print_stats(18)
    result['profile'] = stream.getvalue()
print(json.dumps(result))
'''
prefixes = ('FFBE_', 'EXVIUS_', 'STATE_', 'CDN_', 'OUT_', 'GACHA_', 'EVENT_', 'FRIENDS_')
env = {key: value for key, value in os.environ.items() if not key.startswith(prefixes)}
def run(mode, index):
    runtime = Path(temporary) / f'{mode}-{index}'
    proc = subprocess.run([str(repo / '.venv-ios/bin/python'), '-B', '-c', worker,
                           str(repo), str(runtime), mode], env=env,
                          capture_output=True, text=True, timeout=180)
    if proc.returncode:
        raise SystemExit(proc.stderr)
    return json.loads(proc.stdout)
with tempfile.TemporaryDirectory(prefix='bolt-ios-table-build-') as temporary:
    timed = [run('timing', i) for i in range(5)]
    memory = [run('memory', i) for i in range(3)]
    profile = run('profile', 0)
for key in ('collect_s', 'first_s', 'repeat_s'):
    values = [sample[key] for sample in timed]
    print(f'{key}: median={statistics.median(values)}, min={min(values)}, max={max(values)}')
for key in ('current_traced_bytes', 'peak_traced_bytes'):
    values = [sample[key] for sample in memory]
    print(f'{key}: median={statistics.median(values)}, min={min(values)}, max={max(values)}')
assert all(sample['output_tables'] == 364 and sample['output_bytes'] == 381809642
           for sample in timed + memory)
print(profile['profile'])
PY
```

The target files were all LF in the index and worktree (`git ls-files --eol`): `source/ios_server/native_tables.py`, `source/ios_server/table_codec.py`, `source/ios_server/native_inputs.py`, `source/exvius/test_ios_full_tables.py`, and `source/exvius/test_ios_preparation.py`.

### CQRS Boundaries

- `prepare-data` remains an explicit command. Its existing runtime lease, staged generation, checksum/freshness work, atomic pointer publication, and failure cleanup stay in `preparation.prepare_data()`.
- `verify-data` remains a read-only query. It may call `load_prepared()` and `table_codec.validate_master()` and re-collect current source facts, but the decoder does not write, repair, cache, acquire locks, open sockets, import the engine state loader, or change campaign facts.
- The benchmark reads shared source tables and builds output bytes in memory. It creates only disposable roots under the system temporary directory; the post-run `git status --short` check confirms no repository artifacts were left behind.

## Goals / Non-Goals

**Goals:** Reduce time spent constructing per-record cryptography contexts in the native master decoder while retaining the full validation walk. Keep temporary decoder state bounded to one batch plus a single oversized row, and keep peak traced allocation within the paired 1.05× ceiling. Preserve exact output bytes and every existing failure boundary.

**Non-Goals:** Do not skip input or output validation, cache decoded rows or source digests, alter localized-text encoding, change snapshot formats or pipeline versions, or claim whole-command, RSS, network, or physical-device gains from this component benchmark.

## Decisions

### Batch independent cipher records inside `table_codec`

Each master row is encrypted independently with the same registered key and initial CBC IV (or independent ECB blocks). `BatchedMasterRowDecoder` will decode each row's base64 once, stage decoded ciphertext for up to 64 KiB per batch, and decrypt the flattened blocks through the existing cryptography implementation. For CBC batches, decrypting the concatenated ciphertext in a single AES-CBC call with `ffbe_crypto.IV` leaves row 0 and all non-initial blocks of multi-block rows already chained in native code, requiring only a single 16-byte XOR on the first block of each subsequent row (`prev_row_last_cipher_block ^ IV`) before performing the existing per-record padding and JSON checks. A valid single row larger than the batch budget is processed alone; no new row-size limit is introduced. ECB tables use their existing one- or two-layer padding rules.

An internal frozen `CipherRowSpan` DTO carries each original encoded line and its offset/length inside one batch. If a staging error (invalid base64 or unaligned ciphertext) occurs while earlier valid spans are buffered in the batch, the decoder flushes and validates those buffered spans first before raising the staging error so row-level error ordering matches the serial decoder. A narrow `MasterRowDecoder(Protocol)` exposes only row iteration. `SerialMasterRowDecoder` remains available as the test oracle; production defaults to the batched implementation. The decoder and cipher contexts are call-local and stateless across requests.

**Alternative considered:** Keep constructing one CBC/ECB context per row. It is simpler but repeats the operation cProfile measured more than a million times. A whole-table flattened buffer would avoid some context setup but would add unbounded temporary memory, so batching is preferred.

### Inject the decoder at the table-build boundary

`native_tables.build(..., *, row_decoder=None)` selects the default decoder and passes the narrow collaborator through `build_masters()`, `update_tables.prepare()`, `validate()`, `english_versions()`, and every codec helper that parses master rows (`master_rows()`, `patch_master()`, `normalize_master()`, `validate_master()`, `append_master()`). Existing calls remain source-compatible. The serial decoder runs the same transforms in tests as the parity oracle. `table_codec.master_rows()`, `patch_master()`, `normalize_master()`, `validate_master()`, and `append_master()` keep their current return and error contracts; only an optional keyword-only decoder is added where required.

**Alternative considered:** Select the decoder through a module global or environment setting. That would make concurrent tests and profile changes harder to reason about and would add hidden process-wide state.

### Keep every integrity and publication check

Both decoder implementations validate every base64 record, ciphertext alignment, cipher mode, padding layer, JSON object shape, and empty-table condition. `native_tables.validate()` still parses the complete generated output and checks table/index consistency. `native_inputs.collect()` still re-reads and hashes every current source before preparation or verification. Exact bytes, table versions, checksums, index fields, missing/corrupt handling, and atomic publication must match the serial oracle.

**Alternative considered:** Trust generated output and remove the final validation pass. That would violate the project's integrity invariant and is excluded even though the pass appears in the profile.

### SOLID Mapping

- **Single Responsibility (S):** `ios_server.table_codec` owns only table row decoding/encoding and padding; `ios_server.native_tables` owns table transformations, version resolution, and output validation; `ios_server.preparation` owns runtime locking and snapshot publication.
- **Open/Closed (O):** Add the batched decoder behind the `MasterRowDecoder` protocol without changing callers that use the existing default codec helpers. New decoder strategies can be exercised without modifying preparation lifecycle code.
- **Liskov Substitution (L):** The serial oracle and batched decoder yield the same row order and `(encoded line, JSON object, double-padding flag)` values, and raise on the same malformed CBC/ECB inputs. Both can stand in for the protocol.
- **Interface Segregation (I):** `MasterRowDecoder` only exposes row iteration; `CipherRowSpan` carries immutable, batch-local offsets. Neither abstraction has filesystem, campaign, network, lock, or publication methods.
- **Dependency Inversion (D):** `native_tables.build()` and its validation helpers depend on `MasterRowDecoder`, not on a specific cipher-context strategy. The default batched decoder is supplied at the boundary; tests inject the serial oracle.

### Cache, Concurrency & Compatibility Invariants

- Add no retained cache. The bounded batch and cipher context belong to one iterator invocation and are discarded when that batch is yielded. No key depends on root, profile, generation, campaign, or time because no decoded result survives the call.
- Concurrent decoders use independent local cipher contexts and buffers. Do not add a lock or share mutable decoder state. `prepare-data` retains its existing exclusive runtime lease; `verify-data` acquires no new writer lock.
- Preserve the `ios-revival` profile binding before engine imports. The decoder stays within `source/ios_server`; it does not alter Android/browser or legacy code paths.
- Keep `PIPELINE_VERSION`, manifest schema, input fingerprints, versions, original encrypted output bytes, GET/HEAD responses, and checksum behavior unchanged. No migration or cache invalidation step is needed when the optimization produces byte-identical tables.

## Risks / Trade-offs

- **CBC block grouping or XOR boundaries could corrupt a row:** Compare every valid synthetic CBC/ECB result with the serial oracle, including multi-block rows, both padding shapes, CR/LF separators, and records that cross the batch threshold; reject malformed rows at the same phase.
- **Batch descriptors and flattened buffers could raise peak allocation:** Enforce the 64 KiB batch budget, process an oversized row alone, measure one build in a fresh traced process, and fail the paired allocation target if peak exceeds 1.05× baseline.
- **The host component target may not translate to complete `prepare-data` latency:** Keep full preparation timing as a separate implementation-phase report; this proposal only claims the measured `native_tables.build()` cost.
- **Host parity does not establish native-client acceptance:** After implementation, perform a normal iPhone reconnect and table-backed screen smoke check when the device is available. Automated codec tests and host benchmarks do not establish physical iPhone gameplay acceptance.

## Migration Plan

No data or migration change is required. Byte-identical output keeps the existing pipeline version, prepared generations, and private campaign usable. Rollback is a code revert; verify the existing generation and rerun explicit preparation only if another input or transformation change makes the snapshot stale.
