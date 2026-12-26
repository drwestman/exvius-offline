# Tasks

## 1. Upstream Delta Sync (`Elvlin/exvius-offline` `34d9971..453769f`)

- [x] 1.1 Fetch `Elvlin/exvius-offline` `453769f` and apply the `34d9971..453769f` delta onto a branch from `main` without replaying PR #26 conflicts, verifying `git status` shows expected upstream files and zero unintended edits to `source/server/*.py` or `source/ios_server/*.py`
- [x] 1.2 Resolve `README.md` keeping `main`'s macOS Apple Silicon emulator, native iOS server, browser-streaming, and annual calendar sections with LF line endings while updating release version/APK links and download size numbers to `v0.2.13` / `r57`, verifying `file README.md` shows LF endings and release links match `release/app.json` and `data/latest.json`
- [x] 1.3 Run `source/exvius/test_macos_emulator.py` (verifying `release/app.json` `versionCode: 9147`) and syntax-check (`py_compile`) upstream-dependency-bound tests `source/exvius/test_quest_chain_repairs.py` and `source/exvius/test_story_scene_recreation.py`

## 2. Managed Pack Extraction for `r40`–`r57` (`source/ios_server/`)

- [x] 2.1 Add `IGNORED_MANAGED_ENTRIES = frozenset({'static/client/game-assets.apk'})` in `source/ios_server/pack_manifest.py` (keeping `destination('static/client/game-assets.apk')` rejecting with `ValueError`) and update `source/ios_server/pack_layers.py` (`members()`, `extract()`, `load()`) to skip those entries after regular/non-encrypted/non-duplicate validation while recording optional `'skipped_bytes'` in `layer.json` when nonzero and validating `sum(files) + skipped_bytes == pack.unpacked_size`
- [x] 2.2 Add synthetic unit tests in `source/exvius/test_ios_pack_install.py` covering delta packs with `static/client/game-assets.apk` (skip extraction, exact `skipped_bytes` verification, duplicate skipped entry rejection, and backwards compatibility with legacy `layer.json` files lacking `'skipped_bytes'`) and verify `test_ios_pack_install.py` and `test_ios_updater.py` pass

## 3. Vortex Source Size Validation & Multi-CPK Art Fallback (`source/ios_server/`)

- [x] 3.1 Update `source/ios_server/vortex_art.py` (`_scan()`) to validate `spdungeon1.cpk` structural integrity via CPK header size (`header['FileSize'] == pack_size`) instead of failing when upstream `F_RESOURCE_CHECKSUM_MST.MLOSu5E0` lags behind, and extend the `vortex_icons.collect_from_resources(..., directories=('area',))` fallback to all missing required Vortex images (resolving companion `area` CPKs like `Ver1_spdungeon9.cpk` and `Ver14_raid1.cpk`)
- [x] 3.2 Add synthetic unit tests in `source/exvius/test_ios_vortex_art.py` covering a drifted `spdungeon1.cpk` source size and required `event_archive.json` / `event_art.json` banners stored uncompressed in a companion `area` CPK (`spdungeon9.cpk`), and verify `test_ios_vortex_art.py` passes

## 4. Missing Checksum Row Synthesis for Upfront CPKs & Sound Banks (`source/ios_server/`)

- [x] 4.1 Update `source/ios_server/upfront_resources.py` (`_collect_inputs()`, `project()`) so audited CPKs with positive versions absent from `F_RESOURCE_CHECKSUM_MST` record `advertised = 0` on collection and synthesize one schema-conforming row per missing resource ID via `table_codec.append_master()` during preparation (grouping multi-locale missing keys per ID, excluding non-schema `'source'` keys, and preserving strict `seen == wanted` on `verify=True`), and verify with new synthetic tests in `source/exvius/test_ios_foreground_cpk_download.py` and `source/exvius/test_ios_incremental_versioning.py`
- [x] 4.2 Update `source/ios_server/sound_inputs.py` (`collect()`) and `source/ios_server/native_sounds.py` (`_project()`) so sound banks with positive versions absent from `F_RESOURCE_CHECKSUM_MST` or `F_RESOURCE_MAP_CHECKSUM_MST` record `ios_size = 0, android_size = 0` on collection and synthesize one schema-conforming row per missing resource ID via `table_codec.append_master()` during preparation (preserving strict `seen == wanted` on `verify=True`), and verify with new synthetic tests in `source/exvius/test_ios_sounds.py` and `source/exvius/test_ios_sound_delivery.py`

## 5. Annual Event Calendar `ends`, Twinkling Treant Presents, & Promo Units Summon (`source/server/`)

- [x] 5.1 Update `source/server/event_calendar.py` (`periods()`) to honor explicit `ends` dates on catalogue entries (validated via `_period()`) when no pinned override window exists, add synthetic tests in `source/exvius/test_event_calendar.py` verifying Twinkling Treant (`6998`) stays open December 10 through December 31 inclusive, and verify `test_event_calendar.py` and `test_ios_events.py` pass
- [x] 5.2 Update `source/server/exvius_raid_progress.py` personal raid clear settlement to roll weighted `clear_drops` and `present_opening` (from `raid_archive.json`) once per accepted attempt receipt, delivering each opened Present's reward bundle (kinds `10`, `20`, `21`, `22`, `50`, including multi-item Forticite bundles) atomically to the player's Mailbox titled with the event and Present name and outcome label, with idempotent retries and full rollback on failure; add synthetic unit tests covering all reward kinds, idempotency, and rollback and verify they pass
- [x] 5.3 Add a synthetic regression test verifying `Promo Units Summon` (`9700001` in synced `gacha_authored.json`) allows Duran (`312000505`) and Angela (`312000605`) on day 1 while gating the remaining 10 units by their historical release dates, and verify the iOS summon test suite passes

## 6. Cross-Suite Integration Verification

- [x] 6.1 Run the full synthetic iOS, server, friend, event, summon, and preparation test suites (excluding `source/exvius/test_local_game.py`) against the synced upstream data and verify all tests pass with zero regressions
- [x] 6.2 Validate the OpenSpec change with `openspec validate sync-elvlin-v0-2-13-r57` and verify `git diff --stat` confirms all compatibility fixes remain localized to `main`-owned modules
