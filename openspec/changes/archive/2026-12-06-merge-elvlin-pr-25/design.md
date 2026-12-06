# Design

## Context

See `proposal.md` for motivation. Comparing `main` (`97ab77a`) and PR #25 (`Elvlin/main`, `34d9971`) against their common ancestor (`b520e56`) shows 357 files changed on `main` and 454 files changed on `Elvlin/main`, with only 2 overlapping paths:
- `README.md`
- `source/memorial/android/gradle/wrapper/gradle-wrapper.properties`

PR #25 modifies no `source/server/*.py` files; its changes are concentrated in `source/server/` data files (407 JSON/TSV/PNG/YAML files), `source/exvius/` build/repair scripts (32 files), 6 Android Java files under `source/memorial/android/src/`, and release metadata (`release/`, `data/`, `update/`). Meanwhile, `main` owns the macOS emulator, native iOS server, browser bridge, annual calendar event availability, exploration auto-harvest, and CQRS-structured `revival_*_commands.py` / `revival_*_projections.py` modules.

## Goals / Non-Goals

**Goals:**
- Resolve the two Git merge conflicts cleanly with deterministic line endings (LF) and consistent toolchain versions.
- Minimize divergence from upstream `Elvlin/main` so future upstream merges stay low-conflict.
- Verify that all `main`-owned server, iOS server, emulator, and browser-bridge test suites pass against PR #25's updated game data.
- Keep any compatibility fixes strictly inside `main`-owned code, respecting `main`'s existing SOLID and CQRS separation (command handlers vs. read projections).

**Non-Goals:**
- Refactoring upstream-only Android Java files (`DataUpdates.java`, `DataDownloadActivity.java`, `PreparedGameTables.java`, `SaveSlots.java`) or `source/exvius/` Season 5 content scripts to SOLID/CQRS.
- Implementing new server-side mechanics for newly added upstream data files (`change_limit_burst.json`, `mission_unlocks.json`, `changelog.json`) unless required to keep existing `main` tests green.
- Modifying Gradle plugin versions in `source/memorial/android/build.gradle`.

## Decisions

### 1. Conflict resolution for `gradle-wrapper.properties`
- **Decision**: Keep `main`'s Gradle `9.9.2` distribution URL (`gradle-9.9.2-bin.zip`) with LF line endings.
- **Rationale**: `main` already upgraded `gradle-wrapper.jar`, `com.android.application` (`9.5.2`), and `com.chaquo.python` (`17.2.0`) via Dependabot PRs #5, #6, and #11. Accepting PR #25's `9.7.1` (CRLF) would desynchronize the wrapper properties from `gradle-wrapper.jar` and AGP `9.5.2`.
- **Alternative considered**: Downgrading to `9.7.1` to match upstream — rejected because it breaks alignment with `main`'s already-updated `build.gradle` and wrapper jar.

### 2. Conflict resolution for `README.md`
- **Decision**: Preserve `main`'s macOS Apple Silicon emulator, native iOS server, and browser-streaming sections, `main`'s annual calendar event description, and LF line endings; update the release version/APK links (`v0.1.93`, build `9133`, data revision `r39`) and download/disk space numbers (`21.4 GB` / `25 GB`) from PR #25.
- **Rationale**: `release/app.json` is updated by PR #25 to `v0.1.93` (and read by `source/exvius/macos_emulator.py`), so keeping `README.md` release metadata in sync with `release/app.json` avoids contradicting the repo's actual release manifest while retaining `main`'s platform documentation.
- **Alternative considered**: Keeping `v0.1.36` references in `README.md` — rejected because `release/app.json` and `release/notes-v0.1.93.md` already advance to `v0.1.93`.

### 3. Preserve upstream files verbatim; localize any compatibility fixes to `main`
- **Decision**: Do not refactor PR #25's Android Java files or `source/exvius/` scripts during this merge. If semantic incompatibilities appear during test verification, fix them in `main`-owned adapters/projections/commands (or update brittle test fixtures that hardcoded old data IDs).
- **Rationale**: Refactoring upstream-maintained files guarantees heavy merge conflicts on every subsequent pull from `Elvlin/main`. Keeping upstream files untouched guards future merges while letting `main`'s CQRS layer adapt cleanly to updated data shapes.
- **Alternative considered**: Refactoring `DataUpdates.java` and `PreparedGameTables.java` to SOLID/CQRS as part of this PR — rejected to protect future upstream mergeability.

### 4. iOS Updater & Native Table Compatibility with PR #25 r39 Data Packs
- **Decision**: Fix three `main`-owned `source/ios_server/` incompatibilities exposed when running `scripts/Play_Exvius_on_iPhone.command` against PR #25's revision 39 data packs:
  1. **`update_layouts.py` (`_flat_destination`)**: Allow `static/client/game-assets.apk` from any verified pack in the release manifest (not only `pack_id == 'client-assets'`), since `trust-reward-ids-r39` now ships it.
  2. **`table_codec.py` (`SerialMasterRowDecoder`, `BatchedMasterRowDecoder`, `text_lines`)**: Detect and decode plaintext NDJSON / text `.dat` inputs (matching upstream's new `PreparedGameTables.readPlaintext` format where non-Base64 first lines indicate plaintext) while continuing to emit encrypted `.dat` outputs for the stock iOS client.
  3. **`native_inputs.py` (`collect`)**: Ignore `Ver*_*.dat` files in `mst/` whose 8-character tokens are absent from `CLIENT_REGISTRY` / `gamedata.xml` (specifically upstream's newly shipped `Ver10_gJTPrUcS.dat`, `Ver34_5WJ9MQ3n.dat`, and `Ver90_JS1Yuw4I.dat`) instead of aborting snapshot collection, while continuing to strictly validate every registered table.
  4. **`vortex_art.py` (`collect`)**: Resolve `raid_archive.json` `menu_background` images (such as `liveraid2019.png` and `raid_*.png`) from `common_lang/sd/area/` and `F_RESOURCE_MST` / `F_RESOURCE_MAP_MST` CPKs (`raid1_common.cpk`, `spdungeon1.cpk`) using the same lookup pattern as `vortex_icons.py` when not present in `en/sd/area/` or `en_area.cpk`.
- **Rationale**: Upstream v0.1.92/v0.1.93 transitioned data packs to ship plaintext `.dat` tables, additional unmapped `mst/` tables, and `game-assets.apk` in newer delta packs. Adapting `source/ios_server/` keeps `main` compatible with upstream packs without modifying upstream data or build scripts.
- **Alternative considered**: Registering `gJTPrUcS`, `5WJ9MQ3n`, and `JS1Yuw4I` in `CLIENT_REGISTRY` — deferred because none of the three are registered in the stock iOS client's `gamedata.xml`, so serving them would be inert.

## Risks / Trade-offs

- **[Risk] `source/server/friends.yaml` schema/roster shift breaks `ffbe_friends.py`, `revival_friends.py`, or friend/gift tests** (roster reduced from 2,258 to 430 lines; `equipment` values changed from strings to integers; `emblem_id` omitted on entries; old friend IDs such as `900000001` replaced with supporter IDs like `900000103`) → **Mitigation**: Run friend, gift, and iOS friend test suites immediately after merging; ensure friend loaders coerce integer equipment IDs and default missing `emblem_id` to `0`, and update any test assertions that hardcoded removed friend IDs.
- **[Risk] Expanded `field_harvests.json`, `event_archive.json`, and `gacha_*.json` break `main`'s exploration auto-harvest, annual event calendar, or iOS banner/rates projections** → **Mitigation**: Run the full `source/exvius/test_*.py` test suite (including `test_event_calendar.py`, `test_events.py`, `test_ios_*.py`, `test_local_game.py`, and `test_macos_emulator.py`) and fix any projection/loader assumptions in `main`-owned modules.
- **[Risk] `release/app.json` version bump (`v0.1.93`, `versionName: "offline.93"`) breaks `macos_emulator.py` tests** → **Mitigation**: Run `test_macos_emulator.py` and verify APK metadata parsing against the new `versionName` format.
- **[Risk] Plaintext `.dat` inputs in `table_codec.py` break `SerialMasterRowDecoder` / `BatchedMasterRowDecoder` parity or emit unencrypted output to the stock iOS client** → **Mitigation**: Add parity unit tests covering plaintext master and localized text inputs, and assert that `patch_master` / `patch_text` / `normalize_master` still emit valid encrypted Base64 lines.
