# Tasks

## 1. RED — Failing Regression Tests for Managed Updater Rebinding

- [x] 1.1 Add failing regression tests in `source/exvius/test_ios_updater.py` (`ManagedUpdaterTests`) covering:
  - Fresh `uninstalled` → managed generation 1 installation via `UpdateCommandHandler.execute()` with real `ManagedPackStrategy`, `DefaultCompatibilityInspector`, and real `preparation.prepare_data` / `preparation.verify_data`, asserting that post-apply inspection/preparation/verification receive the newly published `.ios-generations/<G1>` configuration (`managed=True`) and an immediate fresh `UpdateQueryHandler.check()` returns `update_needed: False`.
  - Managed generation upgrade (generation 1 → generation 2) via `UpdateCommandHandler.execute()` starting from a `Configuration` pinned to generation 1 (with generation 1 tables already prepared and valid), asserting that generation 2 snapshots are rebuilt against generation 2, `execute()` returns `ok: True, update_needed: False`, the pre-upgrade `Configuration` object stays immutably pinned to generation 1, and an immediate fresh `check-update` returns `ok: True, update_needed: False` with `preparation.verify_data()` passing on generation 2.
  - External pointer advancement before `apply()` acquires locks (`installed_now: False` while `ios-current.json` points to generation 2), asserting `UpdateCommandHandler.execute()` still rebinds to generation 2 and prepares snapshots against generation 2.
  - Corrupt or escaping `ios-current.json` after `apply()`, asserting rebinding raises `ValueError` visibly without silent repair or fallback to the stale generation.
  - Verify the new tests fail (RED) against unmodified code with `.venv-ios/bin/python -B source/exvius/test_ios_updater.py`.

## 2. GREEN — Minimal SOLID/CQRS Fix

- [x] 2.1 Add the narrow `ConfigurationResolver(Protocol)` (`refresh(self, config) -> Configuration`) to `source/ios_server/update_types.py` without modifying `source/ios_server/config.py` or `source/ios_server/update_queries.py`; verify static imports and protocol shape with `.venv-ios/bin/python -B -c "import sys; sys.path.insert(0, 'source'); from ios_server.update_types import ConfigurationResolver; assert hasattr(ConfigurationResolver, 'refresh')"`.
- [x] 2.2 Implement `DefaultConfigurationResolver` (`Configuration(config.root, config.data_root, config.slot)`) and inject optional `config_resolver: ConfigurationResolver | None = None` into `UpdateCommandHandler.__init__` in `source/ios_server/update_commands.py`. In `UpdateCommandHandler.execute()`, track `active_config = config`, rebind `active_config = self._config_resolver.refresh(active_config)` whenever `self._layout_writer.apply(...)` runs (computing `generation_changed = active_config.content_root != previous_content_root`), rebind again when `norm_changed` is `True`, and pass `active_config` (with `force_data=bool(packs_changed or generation_changed or norm_changed)`) to post-pack `check()`, `normalize()`, pre-snapshot `check()`, `prepare_stale()`, and final `check()`. Verify all tests in `.venv-ios/bin/python -B source/exvius/test_ios_updater.py` now pass (GREEN).

## 3. Regression Verification and Diff Hygiene

- [x] 3.1 Run the foundation and affected iOS regression suites sequentially with `.venv-ios/bin/python -B`:
  - `.venv-ios/bin/python -B source/exvius/test_ios_server.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_updater.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_pack_install.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_sound_delivery.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_launcher.py`
  - `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py`
  Confirm every suite passes with zero regressions and zero leftover files outside `$TMPDIR`.
- [x] 3.2 Run the read-only Probe B verification from `design.md` inside a disposable `$TMPDIR` directory and verify both fresh managed install (`uninstalled` → G1) and managed generation upgrade (G1 → G2) end with `ok: True`, `update_needed: False`, and a passing fresh `check-update`, while `check-update` performs zero writes, locks, or engine imports.
- [x] 3.3 Check diff hygiene with `git diff --check` (all modified files are pure LF) and confirm `git status --short` contains only the intended source and test changes with no stray temporary files or modifications to `source/ios_server/config.py`, `source/ios_server/update_queries.py`, or `source/server/`.

## Workflow follow-up

- Host unit and integration tests do not establish physical-iPhone acceptance; after implementation, optionally verify `check-update`, `update` (on a disposable managed copy if testing managed packs), and `start` on the Mac host without altering the active campaign save or CA identity.
- Archive the change with `openspec archive "scout-ios-updater-managed-config-rebind"` only after implementation, verification, and review pass.
