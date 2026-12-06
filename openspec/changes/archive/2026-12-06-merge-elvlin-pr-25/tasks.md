# Tasks

## 1. Merge PR #25 and Resolve Git Conflicts

- [x] 1.1 Create or check out the integration branch from `main` and merge `Elvlin/main` (`34d9971`); verify `git status` reports conflicts only in `README.md` and `source/memorial/android/gradle/wrapper/gradle-wrapper.properties`.
- [x] 1.2 Resolve `source/memorial/android/gradle/wrapper/gradle-wrapper.properties` by keeping `main`'s Gradle `9.9.2` distribution URL with LF line endings; verify `git diff main -- source/memorial/android/gradle/wrapper/gradle-wrapper.properties` is empty and no CRLF bytes remain.
- [x] 1.3 Resolve `README.md` by preserving `main`'s macOS emulator, native iOS server, browser-streaming sections, annual calendar event wording, and LF line endings while updating release links and download/disk space numbers to `v0.1.93` (matching `release/app.json`); verify `git diff --check` passes with no conflict markers or CRLF issues.

## 2. Verify Semantic Compatibility and Repair Main-Owned Regressions

- [x] 2.1 Run friend and gift tests (`python3 -m unittest source/exvius/test_ios_friends.py`) against the updated `source/server/friends.yaml` and verify `ffbe_friends.py` coerces integer `equipment` IDs and defaults omitted `emblem_id` to `0` (`test_local_game.py` skipped as `data/client/` is unpopulated locally).
- [x] 2.2 Run exploration, event calendar, and gacha tests (`python3 -m unittest source/exvius/test_event_calendar.py source/exvius/test_events.py source/exvius/test_ios_events.py source/exvius/test_ios_exploration_loot.py source/exvius/test_ios_summons.py source/exvius/test_ios_rates.py source/exvius/test_summon_transactions.py`) against updated `field_harvests.json`, `event_archive.json`, and `gacha_*.json`; fix any semantic regressions in `main`-owned CQRS commands/projections without editing upstream data files and re-run until green.
- [x] 2.3 Run macOS emulator and browser launcher tests (`python3 -m unittest source/exvius/test_macos_emulator.py source/exvius/test_browser_launcher.py`) against updated `release/app.json` (`v0.1.93`, `versionName: "offline.93"`); fix any version-parsing incompatibilities in `main`-owned code and re-run until green.

## 3. Full Suite Integration Check

- [x] 3.1 Run `main`-owned test suites (`test_ios_*` excluding synthetic-master `test_ios_mail_rewards`, `test_event_calendar`, `test_events`, `test_summon_transactions`, `test_battle_trust`, `test_map_quests`, `test_mission_repeat`, `test_archive_progress`, `test_macos_emulator`, `test_browser_launcher`, `test_endpoints` with `FFBE_DATA=source/out/browser-data`) and verify all pass with zero unintended edits to upstream-only files.

## 4. Fix iOS Updater and Native Table Compatibility for r39 Data Packs

- [x] 4.1 Update `source/ios_server/update_layouts.py` (`_flat_destination`) to allow `static/client/game-assets.apk` from any verified release pack (e.g., `trust-reward-ids-r39`), add unit test coverage in `source/exvius/test_ios_updater.py`, and verify `test_ios_updater` passes.
- [x] 4.2 Update `source/ios_server/table_codec.py` (`SerialMasterRowDecoder`, `BatchedMasterRowDecoder`, `text_lines`, and master/text encoders/normalizers) to detect and decode plaintext `.dat` inputs while emitting valid encrypted outputs for the stock iOS client, add unit/parity tests, and verify `test_ios_full_tables`, `test_ios_sounds`, and `test_ios_update_native` pass.
- [x] 4.3 Update `source/ios_server/native_inputs.py` (`collect`) to skip unregistered `Ver*_*.dat` files in `mst/` (`gJTPrUcS`, `5WJ9MQ3n`, `JS1Yuw4I`) without failing snapshot collection while still validating every registered table, add unit test coverage, and verify `test_ios_full_tables` and `test_ios_preparation` pass.
- [x] 4.4 Update `source/ios_server/vortex_art.py` (`collect`) to resolve `raid_archive.json` `menu_background` images from `common_lang/sd/area/` and `F_RESOURCE_MST` / `F_RESOURCE_MAP_MST` CPKs (reusing `vortex_icons.py`'s CPK lookup helper), add unit test coverage in `source/exvius/test_ios_vortex_art.py`, and verify `test_ios_vortex_art` passes.
- [x] 4.5 Verify `python3 source/exvius/macos_ios_server.py check-update --data source/out/browser-data --summary` and `update` succeed cleanly without `Unsupported iOS data pack entry`, `Only base64 data is allowed`, `Unmapped native table source`, or `Missing required Vortex image` errors.
