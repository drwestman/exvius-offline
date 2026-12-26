# Proposal

## Why

This fork is 8 commits behind upstream `Elvlin/exvius-offline` (`34d9971..453769f`, releases `v0.2.6` through `v0.2.13` and data revisions `r40` through `r57`), which add Season 5 English text/content, Xenogears True Series Boss Battles, Twinkling Treant raid, Chronicle Battle HP and reward repairs, Step-Up/11-summon updates, story scene recreations, and 17 new data packs. Syncing upstream as-is exposes five hard blockers in `source/ios_server/` (managed pack extraction, Vortex art collection and source size checks, and missing `F_RESOURCE*_CHECKSUM_MST` rows for new Season 5 CPKs and BGMs) plus two iOS gameplay gaps around Twinkling Treant (`ends` calendar window and Present drops/opening).

## What Changes

- **Sync upstream `Elvlin/exvius-offline` (`34d9971..453769f`) into `main`**:
  - Absorb all 8 upstream commits (`v0.2.6` -> `v0.2.13`, data `r40` -> `r57`, 788 changed files across `data/latest.json`, `update/latest.json`, `release/`, `source/server/` data/art, `source/exvius/` build/repair scripts, and `source/memorial/android/` Java files).
  - Resolve the single overlapping file (`README.md`) while retaining `main`'s macOS emulator, native iOS server, browser-streaming, and annual calendar sections with LF line endings and updating release metadata to `v0.2.13` / `r57`.
  - Keep upstream-only files unmodified to preserve clean future upstream syncs.
- **Fix 5 iOS preparation pipeline blockers in `source/ios_server/`**:
  - **Managed pack extraction (`pack_manifest.py`, `pack_layers.py`)**: Skip extracting Android-only `static/client/game-assets.apk` entries present in 14 of the 17 new packs while recording `skipped_bytes` to keep exact `unpacked_size` verification and backwards-compatible `layer.json` for existing layers.
  - **Vortex pack validation & multi-CPK art fallback (`vortex_art.py`)**: Validate `spdungeon1.cpk` integrity against its CPK header size rather than stale `F_RESOURCE_CHECKSUM_MST.MLOSu5E0` (`content-r44` vs `content-r49`), and extend the existing `vortex_icons.collect_from_resources(..., directories=('area',))` fallback to all missing required Vortex images so the 14 PNGs in `Ver1_spdungeon9.cpk` (and `raid_twinkling_treant.png` in `Ver14_raid1.cpk`) resolve cleanly.
  - **Missing `F_RESOURCE_CHECKSUM_MST` rows for upfront CPKs (`upfront_resources.py`)**: Treat missing checksum rows for the 15 new Season 5 CPKs as advertised size `0` during collection and synthesize one missing row per resource ID via `table_codec.append_master()` during preparation, preserving strict `seen == wanted` on verification.
  - **Missing `F_RESOURCE*_CHECKSUM_MST` rows for sound banks (`sound_inputs.py`, `native_sounds.py`)**: Treat missing checksum rows (`400014` in `F_RESOURCE_CHECKSUM_MST` and 16+ Season 5 BGMs in `F_RESOURCE_MAP_CHECKSUM_MST`) as advertised `0` during collection and synthesize missing rows via `table_codec.append_master()` during sound table preparation, preserving strict verification.
- **iOS event calendar & Twinkling Treant gameplay support in `source/server/`**:
  - **Annual calendar `ends` support (`event_calendar.py`)**: Honor explicit `ends` dates on catalogue entries so Twinkling Treant (`6998`, Dec 10–31) stays open through December 31 instead of closing after the 14-day fallback.
  - **Twinkling Treant Present auto-open to Mailbox (`exvius_raid_progress.py`)**: On clear of raid missions declaring `clear_drops`, roll `clear_drops` and immediately roll `present_opening` for each awarded Present, delivering each Present's reward(s) atomically to the player's Mailbox with the Present name and reward label (native stock iOS UX without an Android APK item-open hook).
  - **`Promo Units Summon` (`9700001` -> `9700999`)**: Retain day-1 pullability for Duran (`312000505`) and Angela (`312000605`) while keeping existing historical release dates for the other 10 units, and relocate `offline:promo-units` to `9700999` (`detail_id: '97009991'`) on `updated=True` profiles in both `revival_summons.catalogue()` and `native_inputs.SlimBannerLabelLoader` so it does not collide with checksum-pinned `late_banners.json` `9700001`.
  - **Blank NDJSON line tolerance (`ffbe_player.py`)**: Skip blank lines when reading `F_TEXT_PANEL_QUEST_NAME.ndjson`, `F_TEXT_SPCHALLENGE.ndjson`, and `F_TEXT_MISSION.ndjson` in `_quest_index()` and `_exploration_missions()` to prevent `JSONDecodeError` against upstream `F_TEXT_SPCHALLENGE.ndjson` during party-edit navigation.

## Capabilities

### New Capabilities

<!-- None: all behavioral updates belong to the existing `ios-server` capability. -->

### Modified Capabilities

- `ios-server`: Update managed ZIP layer validation (`static/client/game-assets.apk` skip with byte accounting), Vortex artwork source validation and multi-CPK fallback, sound and upfront CPK missing checksum row synthesis during preparation, annual event `ends` window support, and atomic raid clear-drop present opening to Mailbox.

## Impact

- **Upstream sync**: `README.md`, `data/latest.json`, `update/latest.json`, `release/`, `source/server/` data/JSON/TSV/YAML/art files, `source/exvius/` scripts, `source/memorial/android/src/main/java/com/exvius/local/`.
- **`main`-owned iOS pipeline**: `source/ios_server/pack_manifest.py`, `source/ios_server/pack_layers.py`, `source/ios_server/cpk.py`, `source/ios_server/vortex_art.py`, `source/ios_server/vortex_icons.py`, `source/ios_server/sound_inputs.py`, `source/ios_server/native_sounds.py`, `source/ios_server/table_codec.py`, `source/ios_server/upfront_resources.py`, `source/ios_server/native_inputs.py`.
- **`main`-owned server engine**: `source/server/event_calendar.py`, `source/server/exvius_raid_progress.py`, `source/server/revival_summons.py`, `source/server/ffbe_player.py`.
- **Verification surface**: Synthetic-fixture test suites under `source/exvius/test_ios_*.py`, `source/exvius/test_event_calendar.py`, `source/exvius/test_events.py`, `source/exvius/test_macos_emulator.py`, and upstream repair/story tests (`test_quest_chain_repairs.py`, `test_story_scene_recreation.py`).
