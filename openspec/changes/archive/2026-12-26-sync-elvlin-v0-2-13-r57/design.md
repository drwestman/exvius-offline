# Design

## Context

See `proposal.md` for motivation. Upstream `Elvlin/exvius-offline` advanced 8 commits beyond the previously synced commit `34d9971` (`v0.1.93`, data `r39`) to `453769f` (`v0.2.13`, data `r57`), touching 788 files and adding 17 new data packs (`season5-data-r40` through `content-r57`). Because PR #26 (`a96c8a1`) squash-merged `34d9971` into `main`, Git's 3-way merge-base with `Elvlin/main` remains `b520e56`. Across `34d9971..453769f`, upstream modified zero `source/server/*.py` or `source/ios_server/*.py` files, and only `README.md` overlaps with `main`.

Static inspection of the 17 new release ZIP central directories, area CPK tables of contents (`Ver461_spdungeon1.cpk`, `Ver1_spdungeon8.cpk`, `Ver1_spdungeon9.cpk`, `Ver14_raid1.cpk`), and `F_RESOURCE*` master tables (`content-r49`, `content-r56`) confirmed five deterministic failures in `source/ios_server/` and two iOS-specific behavioral gaps in `source/server/`.

## Goals / Non-Goals

**Goals:**
- Sync upstream `34d9971..453769f` cleanly without re-conflicting on PR #25 files or modifying upstream-only scripts/data/Java files.
- Resolve all five confirmed `source/ios_server/` pipeline failures against `r40`–`r57` packs while preserving strict verification, containment, backwards compatibility with existing layers/snapshots, and SOLID/CQRS boundaries.
- Make Twinkling Treant (`6998`) fully playable on stock iOS through its Dec 10–31 window with native Mailbox delivery for auto-opened Presents.
- Verify `Promo Units Summon` (`9700001`) keeps Duran (`312000505`) and Angela (`312000605`) pullable on day 1 while preserving historical release dates for the remaining 10 units.

**Non-Goals:**
- Porting Android-only APK or Java features (`RaidRanking.java` online Fused Challenge leaderboard, `SaveSlots.java` / `SaveTransferActivity.java`, client-binary patches such as Auto Play 1–100/Infinite or Overdrive stacking).
- Implementing consumers for unused upstream JSON keys (`login_calendar.json` `rotation`, `menu_timeline.json` `fragment_shop_banners`, `content/adventurer_story.json`, `gacha_authored.json` `activation_dependency`) or exposing the newly added upstream `summon/full/*.json` banners beyond the existing 63 pinned `LATE_JP_BANNER_IDS`.
- Modifying upstream-maintained Android Java files or `source/exvius/` content scripts.

## Decisions

### 1. Apply upstream delta `34d9971..453769f` cleanly; preserve `README.md` merge conventions
- **Decision**: Apply upstream changes relative to `34d9971` (via fetched upstream ref or patch/checkout of the `34d9971..453769f` delta) so files already absorbed in squash-merge `a96c8a1` do not produce spurious conflicts. In `README.md`, keep `main`'s macOS Apple Silicon emulator, native iOS server, browser-streaming, and annual calendar documentation with LF line endings while updating release version/APK links and download size metadata to `v0.2.13` / `r57`.
- **Rationale**: A naive `git merge Elvlin/main` uses `b520e56` as merge-base and replays conflicts already resolved in PR #26.
- **Alternative considered**: Re-running a full 3-way merge from `b520e56` — rejected because it risks silently reverting PR #26 fixes or dependabot Gradle bumps.

### 2. Managed pack extraction: skip `static/client/game-assets.apk` with `skipped_bytes` accounting
- **Decision**: Keep `pack_manifest.destination('static/client/game-assets.apk')` raising `ValueError` (preserving the security invariant tested by `test_ios_pack_install.py`). Add `IGNORED_MANAGED_ENTRIES = frozenset({'static/client/game-assets.apk'})` in `pack_manifest.py`. In `pack_layers.members()`, validate skipped entries for regular-file, non-encrypted, non-duplicate invariants, accumulate their `file_size` into `skipped_bytes`, exclude them from extracted `files`, and verify `sum(extracted) + skipped_bytes == pack.unpacked_size`. Only write `'skipped_bytes'` into `layer.json` when `skipped_bytes > 0`, and update `pack_layers.load()` to accept optional positive int `'skipped_bytes'` and check `sum(files) + doc.get('skipped_bytes', 0) == pack.unpacked_size`.
- **Rationale**: 14 of the 17 new packs include a ~115 MB `static/client/game-assets.apk` unused by iOS. Skipping extraction saves ~1.6 GB in `.ios-layers`, keeps `managed_content.validate_inventory()` strictly free of APK binaries, and preserves 100% backwards compatibility with already-extracted `r1`–`r39` layers.
- **Alternative considered**: Allowing `static/client/game-assets.apk` in `pack_manifest.destination()` (mirroring flat layout) — rejected because it weakens managed-layer APK exclusion, breaks `test_ios_pack_install.py`, and wastes ~1.6 GB of disk space per managed installation.

### 3. Missing `F_RESOURCE_CHECKSUM_MST` & `F_RESOURCE_MAP_CHECKSUM_MST` rows: advertise `0` on read, synthesize via `table_codec.append_master()` on prepare
- **Decision**:
  - In `sound_inputs.collect()` and `upfront_resources._collect_inputs()`, when an active resource ID is absent from `F_RESOURCE_CHECKSUM_MST` or `F_RESOURCE_MAP_CHECKSUM_MST` (verified: 15 new Season 5 CPKs + `400014` in `F_RESOURCE_CHECKSUM_MST`, and 16+ new Season 5 BGMs in `F_RESOURCE_MAP_CHECKSUM_MST`), default missing checksum fields to `'0'` (recording `advertised = 0`, which causes `upfront_resources` to detect drift and bump the served version). Keep version lookup strict (`F_RESOURCE*_VERSION_MST_LOCALIZE` already contains all rows).
  - Add a small shared row-template helper (or per-module helper using `table_codec.append_master()`): clone the schema from the first decoded row of the target checksum table (mapping digit strings to `'0'`, empty strings to `''`, and excluding any non-schema comment key such as `'source'`), set the ID column (`9ZCEWn0z` or `Nnb20keZ`) and measured iOS byte-size field(s) (`JwbkKrjA` / `MLOSu5E0`), and append once per missing resource ID during `prepare()` (`verify=False`).
  - Group missing `upfront_resources` keys by resource ID before synthesizing so an ID missing a row with both `common_lang` and `en` active produces a single row, never duplicates.
  - Keep `verify=True` completely strict (`seen == wanted`, no synthesis) so `load_prepared()` proves every synthesized row was persisted and validated.
- **Rationale**: `table_codec.append_master()` already preserves table cipher (`cbc`/`ecb`) and PKCS#7 padding shape. Cloning the first row's schema handles all 19 real `F_RESOURCE_CHECKSUM_MST` columns and 3 real `F_RESOURCE_MAP_CHECKSUM_MST` columns in production while remaining compatible with minimal synthetic rows in existing unit tests. `upfront_resources` (`.cpk`) and `native_sounds` (`sound/`) touch disjoint ID sets on `F_RESOURCE_CHECKSUM_MST`.
- **Alternative considered**: Skipping audit/preparation for resources missing checksum rows — rejected because stock iOS requires accurate checksum table sizes to download and mount new Season 5 CPKs and BGMs.

### 4. Vortex pack size validation & multi-CPK art resolution (`cpk.py`, `vortex_art.py`, `vortex_icons.py`)
- **Decision**:
  - In `vortex_art._scan()`, stop aborting when `pack_size` differs from `F_RESOURCE_CHECKSUM_MST.MLOSu5E0` (`content-r44` ships a valid 98,423,264-byte `Ver461_spdungeon1.cpk` while `content-r49` still advertises 98,136,020). Instead delegate structural validation to `cpk.inspect()` / `cpk.inspect_stream()` (which accept `FileSize in (0, total_len)` and 2048-byte sector-padded `TocSize` within `toc_end - toc <= TocSize <= start - toc`), and stream-hash the actual file length (`pack_size`). `vortex_art.project()` already rewrites `MLOSu5E0` to the rebuilt pack's exact byte size.
  - Add `allow_indexed: bool = False` on `cpk._inspect()`, `cpk.inspect()`, and `cpk.inspect_stream()`, and pass `allow_indexed=True` from `vortex_icons.collect_from_resources()` so read-only inspection of upstream indexed companion CPKs (`Ver1_spdungeon9.cpk`, `Ver1_area34_KA6RJsV8_common.cpk`, `Ver1_area35_Sr7shBG6.cpk`) accepts `EtocOffset`/`ItocOffset`/`GtocOffset`, power-of-two `Align >= 8`, and `start + size <= total_len + 8`.
  - Extend the existing `vortex_icons.collect_from_resources(..., directories=('area',))` fallback from `missing_raid` to all missing required Vortex images (`missing_required` = both `raid_bgs` and regular `event_archive.json` / `event_art.json` images absent from loose `en/sd/area/` and base `spdungeon1.cpk`). Keep `added` (`event_history.json`) optional-gap reporting unchanged.
- **Rationale**: All 14 newly missing event/dungeon PNGs live uncompressed inside `native/en/sd/area/Ver1_spdungeon9.cpk` (registered in `F_RESOURCE_MST` under `area` with `86SWOBTb='1'`), and `raid_twinkling_treant.png` lives uncompressed inside `Ver14_raid1.cpk`. Reusing the existing `vortex_icons.collect_from_resources` pipeline extracts all 15 cleanly into the prepared upfront `spdungeon1.cpk` without adding new CPK lookup code.
- **Alternative considered**: Serving `spdungeon9.cpk` separately without embedding its images into `spdungeon1.cpk` — rejected because `vortex_art.py` validates every `event_archive.json` / `event_art.json` image into the prepared `spdungeon1.cpk` inventory and `spdungeon9.cpk` ships with a stale `Ver1_` across `r40`/`r47`/`r56`.

### 5. Annual event calendar `ends` support (`event_calendar.py`)
- **Decision**: In `event_calendar.periods(row)`, when no explicit `row['windows']`, pinned `ranked` override, `permanent` marker, or `recorded` run exists, check `row.get('ends')`. If `release` and `ends` are both present, construct `(date.fromisoformat(release), date.fromisoformat(ends))` validated via `_period()` (rejecting reversed ranges); otherwise keep the existing 14-day fallback `(first, first + timedelta(days=13))`.
- **Rationale**: Twinkling Treant (`6998`) declares `"release": "2026-12-10", "ends": "2026-12-31"` in `event_archive.json`. Honoring `ends` keeps it open all 22 days without hardcoding an override in `event_history.json`, and naturally handles any future upstream event using `ends`.
- **Alternative considered**: Adding a hardcoded window for `6998` in `event_history.json` — rejected because `event_archive.json` already carries the authoritative `ends` date.

### 6. Twinkling Treant Presents auto-open to Mailbox (`exvius_raid_progress.py`)
- **Decision**: In `exvius_raid_progress.py` personal raid settlement (inside the existing `before, dirty_before` atomic rollback block and guarded by `receipt_id` idempotency):
  - When the raid event defines `clear_drops` for `str(mission_id)`, select one weighted entry `(id, count)` from `clear_drops[str(mission_id)]`.
  - Look up `str(drop['id'])` in top-level `present_opening` from `raid_archive.json`. For each unit of `count`, roll one weighted outcome from `present_opening[present_id]['outcomes']`, validate `player._can_credit(row)` for every reward in `outcome['rewards']`, and deliver one Mailbox message via `player.deliver_mail(f"{event['name']}: {present['name']}", attachments, message=outcome['label'])`.
  - Record rolled present outcomes in the saved `receipt` so retries never re-roll or duplicate mail, and any failure rolls back `player.data` and `player.dirty` atomically.
- **Rationale**: Stock iOS FFBE has no inventory item-open UI/endpoint for `F_ITEM_MST` items `106990401`–`106990403` (Android uses a custom APK hook), and `present_opening` outcomes include 6-item Forticite bundles and Lapis (`kind=50`) that native single-slot summon screens cannot render. Auto-opening to Mailbox provides an immediate, 100% native stock iOS experience with zero client patches.
- **Alternative considered**: Dropping `106990401`–`106990403` into inventory and adding a CLI command to open them — rejected because it forces players out of the iOS app to claim raid rewards.

### 7. `Promo Units Summon` (`9700001` -> `9700999`) collision remap & day-1 unit behavior
- **Decision**: Make no code change to unit-release gating: Duran (`312000505`) and Angela (`312000605`) have no entry in `unit_dates()` and are already allowed on day 1 by `unit_allowed()`, while the other 10 units keep their existing historical release dates. Because upstream `gacha_authored.json` defines `Promo Units Summon` (`offline:promo-units`) as `9700001`, colliding with checksum-pinned `late_banners.json` `9700001` (`Cloud Strife, Avalanche's Barret Featured Summon`), relocate `offline:promo-units` to `9700999` (`detail_id: '97009991'`) when `updated=True` in `revival_summons.catalogue(updated=True)`, and mirror the same remap (plus `revival_history.apply(by_id)`) in `native_inputs.SlimBannerLabelLoader(updated=True)` so `F_TEXT_GACHA` publishes accurate labels for both `9700001` and `9700999`.
- **Rationale**: Preserves both banners and their English labels on updated iOS profiles without modifying checksum-pinned `late_banners.json` or populating `revival_summons.catalogue` cache during input inspection.

### 8. Skip blank NDJSON lines in `ffbe_player.py`
- **Decision**: In `ffbe_player._quest_index()` and `ffbe_player._exploration_missions()`, skip blank lines (`if not line.strip(): continue`) when decoding `F_TEXT_PANEL_QUEST_NAME.ndjson`, `F_TEXT_SPCHALLENGE.ndjson`, and `F_TEXT_MISSION.ndjson` (preserving CRLF endings).
- **Rationale**: Upstream `F_TEXT_SPCHALLENGE.ndjson` contains a blank line at line 3326 that triggered `JSONDecodeError` on live iPhone party-edit navigation (`apply_party_edit` -> `score_quest_action` -> `_quest_index`). Covered by `BlankNdjsonLinesTest` in `source/exvius/test_ios_daily_economy.py`.

## Risks / Trade-offs

- **[Risk] Upstream `Ver1_spdungeon9.cpk` or other new CPKs change size across packs without incrementing `Ver1_`** -> **Mitigation**: `upfront_resources.py` audits all `.cpk` rows (`audit_all_cpks=True`), detects size/SHA-256 drift against advertised size `0` (and across generations via `prior_upfront`), and bumps their served versions monotonically.
- **[Risk] Synthesized `F_RESOURCE*_CHECKSUM_MST` row omits a column expected by stock iOS parser** -> **Mitigation**: Clone the exact column set of the first stock row in the source table (all 19 columns for `F_RESOURCE_CHECKSUM_MST`, all 3 for `F_RESOURCE_MAP_CHECKSUM_MST`), stripping only non-schema metadata keys like `'source'`, and cover both 19-column real-shape fixtures and minimal test fixtures in unit tests.
- **[Risk] `exvius_raid_progress.py` `present_opening` reward includes a unit (`kind=10`), equipment (`kind=21`), materia (`kind=22`), or Lapis (`kind=50`) that requires special Mailbox attachment formatting** -> **Mitigation**: Validate all reward kinds present in `raid_archive.json['present_opening']` (`10`, `20`, `21`, `22`, `50`) through `player.deliver_mail` and `player._can_credit` in synthetic unit tests (including multi-item 6-Forticite bundles and rollback on delivery failure).
- **[Risk] `source/server/` data updates (127 new events, 12 new raids, 3 new authored banners, 121 new `friends.yaml` lines) break existing assertions in `test_ios_*.py`, `test_events.py`, or `test_event_calendar.py`** -> **Mitigation**: Run the full synthetic test suite (excluding `test_local_game.py` per repo testing conventions) immediately after syncing and fix any brittle fixture assumptions or incompatibilities strictly in `main`-owned modules.
