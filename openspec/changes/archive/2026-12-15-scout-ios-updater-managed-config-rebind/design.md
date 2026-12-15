# Design

## Context

See [proposal.md](proposal.md) (`## Why`) for motivation.

### Verified Root Cause in Current Source

1. In `source/ios_server/config.py` (`Configuration`, `@dataclass(frozen=True)`, lines 15–31), `__post_init__` calls `ios_server.managed_content.resolve(self.data)` once and freezes `content_root` for the lifetime of the `Configuration` instance (fulfilling `PinManagedContentGeneration` in `openspec/specs/ios-server/spec.md`).
2. In `source/ios_server/cli.py` (lines 50, 67–71), `cli.main()` constructs `config = Configuration(args.root, args.data, args.slot)` once and passes it to `update_commands.run_update(config, manifest, archive_dir=args.archive_dir)`.
3. In `source/ios_server/update_commands.py` (`UpdateCommandHandler.execute()`, lines 91–175):
   - Line 113 calls `self._layout_writer.apply(config, manifest_path, ...)`.
   - For `uninstalled` and `managed` layouts, `AutoLayoutWriter` dispatches to `ManagedPackStrategy.apply()` → `pack_install.fetch()`, which creates `.ios-generations/<new_gen>/` and atomically replaces `<data>/ios-current.json`.
   - Lines 124 (`post_pack_status = self._query_handler.check(config, ...)`), 128 (`self._compat_normalizer.normalize(config)`), 132 (`current_status = self._query_handler.check(config, ...)`), 141/148 (`self._snapshot_preparer.prepare_stale(config, ...)`), and 150 (`final = self._query_handler.check(config, ...)`) all continue using the **original pre-`apply()` `config`** whose frozen `content_root` still points to `<data>` (when previously `uninstalled`) or `.ios-generations/<G1>` (when previously at `G1`).
4. Every prepared snapshot verifier and preparer (`sound_snapshots`, `banner_snapshots`, `home_banners`, `preparation`) derives source paths from `config.engine_environment()`, which uses `config.content_root` and `config.managed`, and records `selected.relative_to(config.data)` (including `.ios-generations/<gen>/...`) in snapshot provenance.
5. Existing `ManagedUpdaterTests` in `source/exvius/test_ios_updater.py` (lines 347–382) only called `ManagedPackStrategy().apply(self.config, ...)` directly and then manually created `fresh = Configuration(self.config.root, self.config.data)` before inspecting—never exercising `UpdateCommandHandler.execute()` across a managed installation or generation upgrade.

### Reproducible Read-Only Failing Probes (Disposable `$TMPDIR` Roots)

Both probes execute against unmodified current source using `.venv-ios/bin/python -B` inside an auto-cleaning `tempfile.TemporaryDirectory()` (zero repository writes, zero active-campaign touches):

#### Probe A — Fresh managed install via real `cli.main(['update', ...])`

```sh
PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B -c "
import io, json, tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import test_ios_updater as updater_tests
from ios_server import cli, managed_content as content, pack_manifest as policy

with tempfile.TemporaryDirectory(prefix='scout-cli-probe-') as tmp:
    root = Path(tmp)
    runtime, data, archives = root / 'runtime', root / 'data', root / 'archives'
    data.mkdir(); archives.mkdir()
    manifest = root / 'latest.json'
    files = updater_tests._build_native_files(managed=True)
    raw = updater_tests.zip_bytes(files)
    (archives / 'base.zip').write_bytes(raw)
    manifest.write_bytes(policy.encoded({
        'schema': 1, 'revision': 1, 'version': '2026.12.15.1',
        'packs': [{'id': 'base', 'url': 'https://example.test/base.zip',
                   'size': len(raw), 'unpackedSize': sum(len(v) for v in files.values()),
                   'sha256': policy.digest(raw)}],
    }))
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = cli.main(['update', '--root', str(runtime), '--data', str(data),
                       '--manifest', str(manifest), '--archive-dir', str(archives)])
    doc = json.loads(out.getvalue())
    print('CLI exit code:', rc, 'ok:', doc.get('ok'), 'error:', doc.get('error'))
    print('Active generation:', content.load(data).directory)
"
```

- **Observed buggy output:** `CLI exit code: 1 ok: False error: Missing sound resource table: F_RESOURCE_MST` even though `ios-current.json` was published to `.ios-generations/<G1>`, because `sound_snapshots.prepare(config)` received the stale `config` (`content_root == <tmp>/data`, `managed=False`).
- **Expected behavior:** Post-`apply()` rebinding resolves `active_config.content_root == <tmp>/data/.ios-generations/<G1>` (`managed=True`), so snapshot preparation and final verification run against `<G1>`.

#### Probe B — Fresh install + Managed upgrade (`G1` → `G2`) via `UpdateCommandHandler.execute()` + real `preparation.prepare_data` / `preparation.verify_data`

```sh
PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B -c "
import tempfile
from pathlib import Path
import test_ios_updater as updater_tests
from ios_server import managed_content as content, pack_manifest as policy, preparation
from ios_server.config import Configuration
from ios_server.update_commands import UpdateCommandHandler
from ios_server.update_queries import UpdateQueryHandler
from ios_server.update_types import SnapshotCheck

def make_manifest(archives, manifest_path, rev, ver, files):
    raw = updater_tests.zip_bytes(files)
    (archives / f'base-r{rev}.zip').write_bytes(raw)
    manifest_path.write_bytes(policy.encoded({
        'schema': 1, 'revision': rev, 'version': ver,
        'packs': [{'id': 'base', 'url': f'https://example.test/base-r{rev}.zip',
                   'size': len(raw), 'unpackedSize': sum(len(v) for v in files.values()),
                   'sha256': policy.digest(raw)}],
    }))

with tempfile.TemporaryDirectory(prefix='scout-probe-') as tmp:
    root = Path(tmp)
    runtime, data, archives = root / 'runtime', root / 'data', root / 'archives'
    data.mkdir(); archives.mkdir()
    m1, m2 = root / 'm1.json', root / 'm2.json'
    files_v1 = updater_tests._build_native_files(managed=True)
    make_manifest(archives, m1, 1, '2026.12.15.1', files_v1)

    class RealDataOnlyVerifier:
        def verify_all(self, cfg):
            res = preparation.verify_data(cfg)
            return {
                'sounds': SnapshotCheck('sounds', True, None),
                'banners': SnapshotCheck('banners', True, None),
                'home_banners': SnapshotCheck('home_banners', True, None),
                'data': SnapshotCheck('data', bool(res.get('ok')), res.get('error')),
            }
    seen_roots = []
    class RealDataOnlyPreparer:
        def prepare_stale(self, cfg, checks, *, emit=lambda _m: None):
            seen_roots.append((str(cfg.content_root), cfg.managed))
            return {'prepared': {'data': preparation.prepare_data(cfg)}, 'skipped': ['sounds', 'banners', 'home_banners']}

    handler = UpdateCommandHandler(
        query_handler=UpdateQueryHandler(snapshot_verifier=RealDataOnlyVerifier()),
        service_stopper=lambda _cfg: {'stopping': False},
        snapshot_preparer=RealDataOnlyPreparer(),
    )
    # 1. Fresh install crashes because prepare_stale receives <tmp>/data (managed=False)
    try:
        handler.execute(Configuration(runtime, data), m1, archive_dir=archives, emit=lambda _m: None)
    except Exception as exc:
        print('Probe 1:', type(exc).__name__, exc)
    # Prepare G1 properly with a fresh Configuration
    preparation.prepare_data(Configuration(runtime, data))
    # 2. Upgrade G1 -> G2 silently builds against G1 and returns ok=True, update_needed=False
    files_v2 = dict(files_v1, **{'native/common_lang/fixture.dat': b'fixture-v2'})
    make_manifest(archives, m2, 2, '2026.12.15.2', files_v2)
    seen_roots.clear()
    res2 = handler.execute(Configuration(runtime, data), m2, archive_dir=archives, emit=lambda _m: None)
    fresh = UpdateQueryHandler(snapshot_verifier=RealDataOnlyVerifier()).check(Configuration(runtime, data), m2)
    print('Probe 2 execute:', res2['ok'], res2['update_needed'], 'seen_roots:', seen_roots)
    print('Probe 2 active G2:', content.load(data).directory)
    print('Probe 2 fresh check-update:', fresh['update_needed'], fresh['snapshots']['data'])
"
```

- **Observed buggy output:**
  - Probe 1 raises `FileNotFoundError: .../<tmp>/data/client/shared_prefs/gamedata.xml` because `prepare_stale` received `('<tmp>/data', False)` instead of `('<tmp>/data/.ios-generations/<G1>', True)`.
  - Probe 2 `execute()` returns `ok=True, update_needed=False` while `seen_roots` is still `('<tmp>/data/.ios-generations/<G1>', True)`; an immediate fresh `check-update` returns `update_needed=True` with `data.ok=False` (`Native table inputs changed. Run prepare-data to publish a new generation.`).
- **Expected behavior:**
  - Probe 1 succeeds (`ok=True, update_needed=False`) with `prepare_stale` receiving `('<tmp>/data/.ios-generations/<G1>', True)`.
  - Probe 2 rebuilds prepared tables against `G2`, returns `ok=True, update_needed=False`, and an immediate fresh `check-update` returns `update_needed=False` with `data.ok=True`.

### Target File Line Endings

Verified with Python byte inspection:
- `source/ios_server/update_types.py`: pure LF (`CRLF=0`)
- `source/ios_server/update_commands.py`: pure LF (`CRLF=0`)
- `source/exvius/test_ios_updater.py`: pure LF (`CRLF=0`)
- `openspec/specs/ios-server/spec.md`: pure LF (`CRLF=0`)

### CQRS Boundaries

- **Query side (`update_queries.py` / `check-update`, `verify-data`, `verify-packs`, `plan-data`, `doctor`, `status`):** Strictly untouched and read-only. Every query continues to execute against one single-pinned immutable `Configuration` with zero disk writes, zero network I/O, zero `InstanceLock` acquisitions, and zero engine imports (`capture_server`, `player_state`, `data_paths`).
- **Command side (`update_commands.py` / `update`):** Only the mutating command orchestrator rebinds `active_config` via `ConfigurationResolver.refresh()` after a mutating command step (`DataLayoutWriter.apply()` or mutating `CompatibilityNormalizer.normalize()`). `ConfigurationResolver.refresh()` itself is a pure read-only construction (`Configuration(config.root, config.data_root, config.slot)`) that reads `ios-current.json` without creating files or importing engine modules.

## Goals / Non-Goals

**Goals:**
- Ensure `UpdateCommandHandler.execute()` rebinds a fresh immutable `Configuration` whenever `DataLayoutWriter.apply()` runs (and whenever `CompatibilityNormalizer.normalize()` mutates state) so all subsequent checks, normalizations, snapshot preparations, and final verification gates target the newly active managed generation.
- Detect both explicit pack updates (`packs_changed`) and pointer advances (`active_config.content_root != previous_content_root`) so `post_pack_status` re-runs and `force_data` covers generation transitions cleanly.
- Preserve `Configuration` immutability (`PinManagedContentGeneration`), flat-layout behavior, corruption visibility, and CQRS query purity.

**Non-Goals:**
- Mutating `Configuration` in place or turning `Configuration.content_root` into a dynamic property.
- Changing `pack_install.py`, `managed_content.py`, `config.py`, `update_queries.py`, `update_layouts.py`, or shared engine code under `source/server/`.
- Changing manifest schema, snapshot manifest formats, or CLI flag/JSON contracts.

## Decisions

### Decision 1: Rebind via `ConfigurationResolver` Protocol Inside `UpdateCommandHandler` Rather Than Making `Configuration` Dynamic

```mermaid
flowchart TD
    Start["cli.main('update') -> Configuration(root, data, slot)"] --> Stop["service_stopper(config)"]
    Stop --> Initial["initial = query_handler.check(active_config, manifest)"]
    Initial -->|not ok or not update_needed| DoneEarly["Return early (updated_now=False)"]
    Initial -->|update_needed| NeedsPacks{"packs_needed or not layout_valid?"}
    NeedsPacks -->|yes| Apply["pack_result = layout_writer.apply(active_config, ...)"]
    Apply --> Rebind1["active_config = config_resolver.refresh(active_config)"]
    Rebind1 --> GenDelta["generation_changed = (active_config.content_root != prev_content_root)"]
    NeedsPacks -->|no| PostCheck
    GenDelta --> PostCheck["post_pack_status = query_handler.check(active_config) if (packs_changed or generation_changed) else initial"]
    PostCheck --> NormCheck{"normalization.any_needed or packs_changed?"}
    NormCheck -->|yes| Normalize["norm_result = compat_normalizer.normalize(active_config)"]
    Normalize --> NormRebind{"norm_changed?"}
    NormRebind -->|yes| Rebind2["active_config = config_resolver.refresh(active_config)"]
    NormRebind -->|no| PreSnap
    NormCheck -->|no| PreSnap
    Rebind2 --> PreSnap["current_status = query_handler.check(active_config, manifest)"]
    PreSnap --> Prepare["snapshot_preparer.prepare_stale(active_config, checks, force_data=packs_changed or generation_changed or norm_changed)"]
    Prepare --> Final["final = query_handler.check(active_config, manifest)"]
    Final --> Return["Return verified UpdateStatus (ok iff all gates pass on active_config)"]
```

- **Rationale:** `Configuration` is frozen specifically to guarantee `PinManagedContentGeneration` for running engines and read-only queries. Rebinding inside `UpdateCommandHandler` via an explicit `ConfigurationResolver` fixes the stale-configuration bug at the exact command boundary where `ios-current.json` changes, without weakening immutability anywhere else.
- **Alternatives considered:**
  - *Make `Configuration.content_root` a dynamic property that re-reads `ios-current.json` on every access:* Rejected—violates `PinManagedContentGeneration`, risks torn reads mid-query or mid-engine-startup if `ios-current.json` flips concurrently, and adds repeated disk I/O to every `engine_environment()` call.
  - *Call `Configuration(config.root, config.data_root, config.slot)` inline without a protocol:* Works functionally, but hardcodes concrete construction inside `UpdateCommandHandler`, making unit testing with custom/fake configs harder and breaking the Dependency Inversion pattern established across `update_types.py`.

### Decision 2: Rebind Whenever `apply()` Executes (Not Only When `installed_now` Is True) and Track `generation_changed`

- **Rationale:** If an external `fetch-data` or concurrent run advanced `ios-current.json` to the target manifest between initial `Configuration` construction and `apply()` acquiring its locks, `pack_install.fetch()` returns `installed_now: False`. Rebinding unconditionally whenever `apply()` executes—and computing `generation_changed = active_config.content_root != previous_content_root`—ensures `UpdateCommandHandler` still moves to the active generation, re-runs `post_pack_status`, and passes `force_data=bool(packs_changed or generation_changed or norm_changed)` to `DefaultSnapshotPreparer`.
- **Also rebind after mutating normalization:** `_normalize_published_managed()` replaces the generation directory and rewrites `ios-current.json`. Calling `self._config_resolver.refresh(active_config)` when `norm_changed` is `True` validates the newly written pointer and guarantees `active_config` reflects post-normalization state.
- **Alternatives considered:**
  - *Rebind only when `packs_changed` is True:* Misses the case where `apply()` detects the target generation was already activated before lock acquisition (`installed_now: False` while `config.content_root` is still stale).

### SOLID Mapping

| Principle | Concrete Design Mapping |
|---|---|
| **Single Responsibility (S)** | `Configuration` (`source/ios_server/config.py`) retains sole ownership of immutable single-generation pinning and path containment; `DefaultConfigurationResolver` (`source/ios_server/update_commands.py`) owns post-mutation configuration rebinding; `UpdateCommandHandler` (`source/ios_server/update_commands.py`) orchestrates update stages with the active configuration. |
| **Open/Closed (O)** | Custom configuration rebinding policies or test doubles can be injected into `UpdateCommandHandler(..., config_resolver=...)` without modifying `UpdateCommandHandler`, `Configuration`, or `UpdateQueryHandler`. |
| **Liskov Substitution (L)** | Any `ConfigurationResolver` implementation returns a valid immutable `Configuration` bound to the same `(root, data_root, slot)` and pointing to the currently active `content_root`, behaving identically across `uninstalled` → `managed`, `managed` G1 → G2, and `flat` layouts. |
| **Interface Segregation (I)** | `ConfigurationResolver` (`source/ios_server/update_types.py`) exposes only `refresh(self, config) -> Configuration`, keeping read-only pointer re-resolution separate from mutating `DataLayoutWriter`, `CompatibilityNormalizer`, and `SnapshotPreparer` protocols and excluded from read-only `UpdateQueryHandler`. |
| **Dependency Inversion (D)** | `UpdateCommandHandler.__init__` depends on the narrow `ConfigurationResolver` `typing.Protocol` (defaulting to `DefaultConfigurationResolver`), matching the existing DI pattern for `DataLayoutWriter`, `CompatibilityNormalizer`, and `SnapshotPreparer`. |

### Concurrency, Persistence & Compatibility Invariants

- **Locks and atomicity:** `UpdateCommandHandler` retains `service_stopper` first, followed by existing `InstanceLock(config.root)` + `InstanceLock(data_root / '.ios-installer')` inside `ManagedPackStrategy.apply()` / `FlatBrowserDataStrategy.apply()` / `DefaultCompatibilityNormalizer.normalize()`, and `InstanceLock(config.root)` inside each snapshot `prepare()` command. Rebinding reads the atomically replaced `ios-current.json` pointer after `apply()` releases its locks and performs zero writes.
- **Corruption & containment preservation:** `DefaultConfigurationResolver.refresh()` constructs a new `Configuration(config.root, config.data_root, config.slot)`, which invokes `managed_content.resolve(self.data)` → `managed_content.load()` and full containment checks. Corrupt `ios-current.json`, missing `installation.json`, checksum mismatches, or symlinks escaping `data_root` fail visibly with `ValueError` without silent repair.
- **Cache invalidation:** No cross-generation cache is introduced; snapshot verifiers (`sound_snapshots`, `banner_snapshots`, `home_banners`, `preparation`) recompute input provenance from `active_config.content_root` and invalidate prior-generation snapshots automatically.
- **Native/legacy compatibility:** Zero edits to `source/server/`, `source/ios_server/config.py`, `source/ios_server/cli.py`, launchers, or flat-layout behavior. Existing callers passing 0–5 arguments to `UpdateCommandHandler(...)` remain 100% source-compatible because `config_resolver` is an optional keyword/defaulted parameter at the end of `__init__`.

## Risks / Trade-offs

- **[Risk] Injected test fakes passing lightweight `SimpleNamespace` objects instead of `Configuration` to `UpdateCommandHandler.execute()`** → Mitigation: All existing tests in `source/exvius/test_ios_updater.py` use real `Configuration` instances, and `DefaultConfigurationResolver.refresh()` uses `Configuration(config.root, config.data_root, config.slot)`. Custom test harnesses that use synthetic config doubles can inject a pass-through `config_resolver`.
- **[Risk] Extra `ios-current.json` read on flat layouts after `apply()`** → Mitigation: On flat layouts, `managed_content.load(data_root)` checks `(data_root / 'ios-current.json').exists()` (a single `stat()` call) and immediately returns `None`, keeping `content_root == data_root` with negligible overhead (< 0.1 ms).
- **[Risk] Physical-iPhone acceptance** → Mitigation: Host unit and integration tests using synthetic fixtures do not establish physical-iPhone acceptance; after implementation, verify `macos_ios_server.py check-update`, `update`, and `start` on the Mac host without altering the active campaign save or CA identity.
