# Proposal

## Why

PR #25 merges upstream `Elvlin/main` (`v0.1.92` and `v0.1.93`, 454 changed files) into `main`, bringing new content, battle/unit repairs, Android local-runtime updates, and updated game data tables, but is blocked by two Git merge conflicts (`README.md` and `source/memorial/android/gradle/wrapper/gradle-wrapper.properties`). Resolving these conflicts cleanly while verifying semantic compatibility with `main`'s custom server, iOS server, macOS emulator, and browser-streaming features lets us absorb upstream releases without introducing regressions or creating structural divergence that would cause heavy conflicts on future upstream merges.

## What Changes

- Merge `Elvlin/main` (`34d9971`) into `main` (`97ab77a`), resolving the two Git merge conflicts:
  - `README.md`: Retain `main`'s macOS Apple Silicon emulator, native iOS server, and browser-streaming sections, annual calendar event description, and LF line endings, while updating the release version/APK links and download size notes to `v0.1.93` (matching `release/app.json`).
  - `source/memorial/android/gradle/wrapper/gradle-wrapper.properties`: Keep `main`'s Gradle `9.9.2` distribution URL and LF line endings so it stays consistent with `main`'s `gradle-wrapper.jar`, AGP `9.5.2`, and Chaquopy `17.2.0` in `source/memorial/android/build.gradle`.
- Keep all upstream-only files (`source/memorial/android/src/...`, `source/exvius/...`, and `source/server/` data files) unmodified unless a test failure requires an adjustment, preserving clean future merges from `Elvlin/main`.
- Run `main`'s Python/server/iOS/emulator test suites against the merged tree and fix any semantic incompatibilities in `main`-owned modules (preserving `main`'s existing SOLID and CQRS boundaries) — especially around updated `source/server/friends.yaml`, `source/server/content/field_harvests.json`, `source/server/event_archive.json`, `source/server/gacha_*.json`, `release/app.json`, and `source/ios_server/` updater/native-table/vortex-art compatibility with PR #25's r39 data packs (`update_layouts.py` for `static/client/game-assets.apk` in newer packs, `table_codec.py` for plaintext `.dat` inputs, `native_inputs.py` for unmapped upstream `mst/` tables, and `vortex_art.py` for `raid_archive.json` `menu_background` artwork in `common_lang/sd/area/` / `raid1_common.cpk`).

## Capabilities

### New Capabilities

<!-- None: this change merges upstream content and resolves conflicts without introducing new spec-level capabilities. -->

### Modified Capabilities

<!-- None: no spec-level requirements are changing (`skip_specs: true` is set in `.openspec.yaml`). Existing `main` capabilities (annual calendar events, exploration auto-harvest, friend gifts, iOS server, macOS emulator, browser streaming) are preserved. -->

## Impact

- **Conflicting files resolved**: `README.md`, `source/memorial/android/gradle/wrapper/gradle-wrapper.properties`.
- **Upstream data & content absorbed**: 407 files under `source/server/` (JSON, TSV, PNG, `friends.yaml`), 32 scripts under `source/exvius/`, 6 Java files under `source/memorial/android/src/`, plus `release/`, `data/`, and `update/` metadata.
- **Verification surface on `main`**: `source/server/` (including `ffbe_friends.py`, `revival_friends.py`, `revival_exploration.py`, `event_calendar.py`), `source/ios_server/`, and `source/exvius/test_*.py`.
