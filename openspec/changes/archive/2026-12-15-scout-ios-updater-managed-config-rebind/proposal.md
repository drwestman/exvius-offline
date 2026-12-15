# Proposal

## Why

The native iOS data updater (`macos_ios_server.py update` / `UpdateCommandHandler.execute()` in `source/ios_server/update_commands.py`) fails or produces a silent false-success whenever `ManagedPackStrategy.apply()` activates a new managed pack generation (`ios-current.json`).

By design (`PinManagedContentGeneration`), `ios_server.config.Configuration` is a frozen dataclass that resolves `ios-current.json` once in `__post_init__` and pins `content_root` and `managed` for its lifetime. In `cli.py`, `Configuration(args.root, args.data, args.slot)` is constructed once before `update_commands.run_update(config, ...)` executes. When `UpdateCommandHandler.execute()` calls `self._layout_writer.apply(config, ...)`, `ManagedPackStrategy.apply()` delegates to `pack_install.fetch(...)`, which publishes a new immutable generation under `.ios-generations/<generation>/` and atomically replaces `ios-current.json`. However, `UpdateCommandHandler.execute()` never rebinds `config` after `apply()` (or after a mutating `normalize()`), and continues passing the original stale `config` to post-pack `check()`, `normalize()`, `prepare_stale()`, and final `check()`.

Read-only reproduction probes against disposable `$TMPDIR` roots confirm two high-signal failures on the real production path:

1. **Fresh managed install crashes (`uninstalled` → generation 1):** Initial `config` pins `content_root == data_root` (`managed=False`). After `ManagedPackStrategy.apply()` publishes generation 1 and writes `ios-current.json`, `UpdateCommandHandler.execute()` still passes the stale `config` into `prepare_stale()`. Real `cli.main(['update', ...])` exits `1` (`Missing sound resource table: F_RESOURCE_MST`), and `preparation.prepare_data(config)` raises `FileNotFoundError` looking for `<data>/client/shared_prefs/gamedata.xml` instead of `<data>/.ios-generations/<G1>/static/client/shared_prefs/gamedata.xml`.
2. **Managed generation upgrade silently builds against the old generation and reports false success (generation 1 → generation 2):** Initial `config` pins `content_root == .ios-generations/<G1>`. After `ManagedPackStrategy.apply()` activates `.ios-generations/<G2>`, `UpdateCommandHandler.execute()` checks, prepares, and verifies every snapshot against the stale G1 `config`. Because G1 snapshots are already valid against G1, `UpdateCommandHandler.execute()` skips stale snapshot rebuilds, runs `prepare_data` against G1, and returns `{"ok": true, "updated_now": true, "update_needed": false}` (CLI exit `0`). Immediately afterward, a fresh `check-update` (or `start`) resolves `ios-current.json` → G2 and fails with `update_needed: true` and `Native table inputs changed. Run prepare-data to publish a new generation.`

Expected contract: `Configuration` remains frozen and single-pinned for queries and running engines, while `UpdateCommandHandler` explicitly rebinds a fresh immutable `Configuration` after pack application (and any mutating normalization) so all subsequent compatibility checks, snapshot preparation, and final verification gates target the newly active managed generation.

## What Changes

- **Segregated read-only configuration rebind protocol in `source/ios_server/update_types.py`:** Add a narrow `ConfigurationResolver(Protocol)` with `refresh(self, config) -> Configuration` so `UpdateCommandHandler` depends on an abstraction rather than mutating `Configuration` or coupling directly to concrete path resolution.
- **Explicit post-mutation configuration rebinding in `source/ios_server/update_commands.py`:**
  - Add `DefaultConfigurationResolver` returning a fresh immutable `Configuration(config.root, config.data_root, config.slot)` (re-running `managed_content.resolve()` and all path-containment validations without touching `config.py`).
  - Inject optional `config_resolver: ConfigurationResolver | None = None` into `UpdateCommandHandler.__init__`.
  - In `UpdateCommandHandler.execute()`, track `active_config = config`. Whenever `self._layout_writer.apply(...)` runs, rebind `active_config = self._config_resolver.refresh(active_config)` and detect `generation_changed = active_config.content_root != previous_content_root`. Rebind again if `self._compat_normalizer.normalize(...)` reports `normalized_now`.
  - Pass `active_config` to post-pack `check()`, `normalize()`, pre-snapshot `check()`, `prepare_stale(..., force_data=bool(packs_changed or generation_changed or norm_changed))`, and final `check()`.
- **Keep `Configuration` and CQRS queries strictly unchanged:** `source/ios_server/config.py` and `source/ios_server/update_queries.py` remain untouched; `Configuration` stays frozen/single-pinned (`PinManagedContentGeneration`), and `check-update` / `verify-*` / `plan-data` / `doctor` / `status` remain read-only with zero writes, locks, or engine imports.
- **Targeted RED/GREEN regression tests in `source/exvius/test_ios_updater.py`:** Add end-to-end tests exercising `UpdateCommandHandler.execute()` on (a) fresh `uninstalled` → managed generation 1 installation with real `preparation.prepare_data` / `preparation.verify_data`, (b) managed generation upgrade G1 → G2 verifying snapshots rebuild against G2 and an immediate fresh `check-update` returns `update_needed: False`, (c) `apply()` returning `installed_now: False` after an external pointer advance still rebinding `active_config`, (d) corrupt `ios-current.json` after apply failing visibly without silent repair, and (e) flat-layout updates retaining unchanged `content_root` and incremental idempotency.

## Capabilities

### New Capabilities

<!-- None; rebinding managed configuration across explicit updater mutations refines the existing native iOS server capability. -->

### Modified Capabilities

- `ios-server`: Add `RebindManagedConfigurationDuringUpdate` requiring explicit `update` orchestration (`UpdateCommandHandler`) to rebind a fresh immutable `Configuration` after managed pack activation or mutating normalization so subsequent compatibility checks, snapshot preparation, and final verification gates operate on the newly active generation while `Configuration` itself remains single-pinned and read-only queries remain unchanged.

## Impact

- **Affected production files (all LF):**
  - `source/ios_server/update_types.py`
  - `source/ios_server/update_commands.py`
- **Affected test files (all LF):**
  - `source/exvius/test_ios_updater.py`
- **Affected end-to-end execution paths:**
  - `Play Exvius on iPhone.command` / `Update Exvius iOS Data.command` → `source/exvius/macos_ios_server.py update` → `ios_server.cli.main()` → `ios_server.update_commands.run_update()` → `UpdateCommandHandler.execute()` → `AutoLayoutWriter.apply()` (`ManagedPackStrategy.apply()` → `pack_install.fetch()`) → `DefaultConfigurationResolver.refresh()` (`Configuration(...)` → `managed_content.resolve()`) → `UpdateQueryHandler.check()` / `DefaultCompatibilityNormalizer.normalize()` / `DefaultSnapshotPreparer.prepare_stale()` (`sound_snapshots.prepare()`, `banner_snapshots.prepare()`, `home_banners.prepare()`, `preparation.prepare_data()`) → final `UpdateQueryHandler.check()`.
  - No shared game engine (`source/server/`) or legacy Android/browser code is modified.
- **Compatibility & dependencies:** Python 3.12 standard library only; zero new dependencies. Preserves CLI flags, exit codes, JSON stdout / stderr progress contracts, flat-layout behavior (`source/out/browser-data`), `PinManagedContentGeneration` immutability, and legacy/Android profiles.
- **Note on `openspec/config.yaml` context:** `openspec/config.yaml` still contains stale auto-detected metadata (`Tech stack: Rust`); verified repository source for the native iOS server and updater is Python 3.12 (`source/ios_server/`, `source/exvius/`).
- **Explicit non-goals:** Making `Configuration.content_root` mutable or dynamically resolved on property access (would break `PinManagedContentGeneration` for running engines and read-only queries); modifying `source/ios_server/config.py`, `source/ios_server/update_queries.py`, `source/ios_server/pack_install.py`, or `source/server/`; changing manifest schemas or snapshot formats; or claiming physical-iPhone acceptance from host tests.
