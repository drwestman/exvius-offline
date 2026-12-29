# Design

## Context

See `proposal.md` for motivation and `specs/ios-server/spec.md` for requirements. Key verified constraints:
- `source/server/revival_late_summons.py` already provides the iOS-only additive loader (`LATE_JP_BANNER_IDS`, `LATE_JP_UNIT_DATES`, `load_banners()`) consumed by `revival_summons.catalogue()`, `ios_server/banner_inputs.py`, and `ios_server/native_inputs.py`.
- Upstream `r40`–`r57` added 359 files under `source/server/summon/full/`: 3 are already in `gacha_authored.json` (`9655001`, `9656001`, `9700001`), 244 are marked `_list_only: true` (58 without artwork), and **112 are active (`not _list_only`)**:
  - 3 Global 2022 Step-Ups (`9100376` Taivas, `9100377` Id, `9100378` Grahf, using `unified_under`)
  - 60 limited banners + 7 late-JP/Season 5 Step-Ups (`9400xxx`)
  - 16 Daily Free 10 banners (`daily_limit: 1`) + 1 free banner (`9400xxx`)
  - 25 Box Summons (`9400900`, `9656004`–`9656027`, 12 linked to raid currency via `raid_event_id`)
- Zero ID collisions exist between these 112 banners and existing `gacha_*.json` / `late_banners.json` / `LATE_JP_BANNER_IDS`, and zero of these 112 trigger `_holiday_of()` (leaving holiday years unchanged).
- Across all 112 active banners, 50 non-material unit IDs lacked release dates in `unit_release.json`, `unit_release_global.json`, and the prior 30-entry `LATE_JP_UNIT_DATES`: `100043707` (`2023-10-22`), `339001007` (`2023-11-10`), `210003107` (`2023-12-20`), and 47 `2026-11-30` Season 5 `.pool[].unit_id` entries (`810000107`–`810005007`, `891000012`–`891000068`, `892000022`, `892000034`).
- Note on boundaries: `9656004` (`release: '2024-10-31'`) lands inside the final historical replay week window `['2024-10-25', '2024-11-01')`, and `9400651`, `9400653`, and `9400657` share exact `(None, '2026-11-30')` + `_offer_identity` duplicates with `9400644`/`9400656` (so `revival_summons.plan()` intentionally deduplicates them).
- `gacha_authored.json` defines `9655001` and `9656001` with `art: null`, whereas `source/server/summon/full/9655001.json` and `9656001.json` supply their exact English `art` objects (`spd_20241120_bn_list_VoM_01.png` and `spd_20241130_bn_list_FF8_01.png`).
- `banner_snapshots.py:_validate_sources()` currently checks `set(source['documents']) in (set(banner_inputs.DOCUMENTS), set(banner_inputs.ALL_DOCUMENTS))`. Expanding `ALL_DOCUMENTS` would break loading pre-upgrade 69-document snapshots during incremental inspection unless the prior 69-document inventory is also accepted.

## Goals / Non-Goals

**Goals:**
- Surface all 175 active additive banners (63 existing + 112 active `r40`–`r57`) on `ios-revival` (summon catalogue, rotation, drop rates, native `F_TEXT_GACHA` labels, and fitted banner snapshots) without mutating any upstream JSON file or changing `revival_update.REVISION`.
- Hydrate missing `art` on `9655001` and `9656001` from `source/server/summon/full/{9655001,9656001}.json` consistently across `revival_summons.catalogue()`, `banner_inputs`, and `native_inputs`.
- Gate all 8 newly undated units via `LATE_JP_UNIT_DATES` while keeping `replay_end_date()` capped at `2024-10-30` (updated) / `2024-08-22` (un-updated).
- Preserve backwards-compatible snapshot loading for legacy 6-document and prior 69-document manifests so `prepare-banners` / `prepare-data` upgrades cleanly.

**Non-Goals:**
- Exposing the 244 `_list_only` Android catalogue entries (58 of which lack artwork).
- Extending `replay_end_date()` beyond `2024-10-30` or changing existing replay week dates.
- Editing `source/server/gacha_named.json`, `source/server/gacha_authored.json`, or `source/server/content/upstream/*`.

## Decisions

### 1. Expand `revival_late_summons.py` with the 112 active IDs, 8 unit dates, and non-mutating authored-art hydration
- **Decision**:
  - Keep `PRIOR_LATE_JP_BANNER_IDS` (the 63 `v0.1.92` IDs) and define `R57_ACTIVE_BANNER_IDS` (the 112 active non-`_list_only` IDs) in `source/server/revival_late_summons.py`, exporting `LATE_JP_BANNER_IDS = PRIOR_LATE_JP_BANNER_IDS + R57_ACTIVE_BANNER_IDS` (175 IDs).
  - Add the 8 newly undated unit IDs (`100043707`, `210003107`, `339001007`, `810004607`–`810005007`) to `LATE_JP_UNIT_DATES` with their earliest active banner release dates.
  - Add `AUTHORED_ART_HYDRATION_IDS = ('9655001', '9656001')` and a pure helper `load_art_overrides(base, *, object_hook=None, with_hashes=False)` (with the same symlink containment checks as `load_banners()`) returning `{bid: art_dict}` from `summon/full/{bid}.json` when present.
  - Apply `art` hydration only when a banner in `by_id` has `not banner.get('art')`, creating a shallow copy (`dict(banner, art=override_art)`) in `revival_summons.catalogue()` and `banner_inputs.names()` so upstream `gacha_authored.json` stays untouched and non-empty authored art always wins.
- **Rationale**: Reuses the single additive boundary established in `2026-12-17-ios-late-jp-summons`, keeps legacy/Android unaffected, preserves checksum-pinned `content/upstream/*`, and ensures `revival_summons`, `banner_inputs`, and `native_inputs` stay in exact lockstep.
- **Alternative considered**: Editing `gacha_authored.json` to copy the `art` dicts for `9655001` and `9656001` — rejected because `gacha_authored.json` is upstream-owned and editing it creates recurring merge conflicts on future upstream syncs.

### 2. Accept 6-document, prior-69-document, and expanded `ALL_DOCUMENTS` inventories in `banner_snapshots.py`
- **Decision**:
  - In `source/ios_server/banner_inputs.py`, include `AUTHORED_ART_DOCUMENTS = tuple(f'summon/full/{bid}.json' for bid in AUTHORED_ART_HYDRATION_IDS)` in `LATE_DOCUMENTS` (or `ALL_DOCUMENTS`), export `PRIOR_ALL_DOCUMENTS` (base 6 + 63 `PRIOR_LATE_JP_BANNER_IDS`), and record SHA-256 digests for all hydrated art source files alongside `LATE_JP_BANNER_IDS` so edits to `summon/full/{9655001,9656001}.json` trigger snapshot staleness detection.
  - In `source/ios_server/banner_snapshots.py:_validate_sources()`, accept `set(source['documents']) in (set(banner_inputs.DOCUMENTS), set(banner_inputs.PRIOR_ALL_DOCUMENTS), set(banner_inputs.ALL_DOCUMENTS))` while keeping strict digest and symlink checks.
- **Rationale**: Prevents existing prepared snapshots built against the 69-document inventory from failing with `'invalid source inventory'` before `prepare-banners` / `prepare-data` regenerates them, while freshness checks (`current()`) still detect the missing new documents as stale and require preparation.
- **Alternative considered**: Only accepting `DOCUMENTS` and `ALL_DOCUMENTS` — rejected because `load()` on an existing 69-document snapshot would raise `ValueError('invalid source inventory')` instead of reporting staleness cleanly.

### 3. Verify `daily_limit`, `raid_event_id` box summons, and `unified_under` step-ups under `ios-revival`
- **Decision**: Audit all 112 banners' PNG references against shipped `banner_art` / `summon_art` / `area` roots and verify via synthetic tests that:
  - Daily Free 10 banners (`daily_limit: 1`) honor per-day draw limits under `ios-revival`.
  - Raid-linked and free Box Summons (`9400900`, `9656004`–`9656027`, plus `9655001`/`9656001`) resolve cleanly through `gacha_box.py` and held-currency surfacing.
  - Global 2022 Step-Ups (`9100376`–`9100378`) surface in their Jan–Feb 2022 replay weeks without collapsing unexpectedly via `_offer_identity()`.
- **Rationale**: Catches any schema/engine mismatch in synthetic tests before device testing.

## Risks / Trade-offs

- **[Risk] One or more of the 89 unique PNG filenames referenced by the 112 banners is absent from `banner_art`, `summon_art`, and `native/{en,common_lang}/sd/area`** -> **Mitigation**: Audit all 89 PNGs during implementation; if any upstream banner references an unpacked `spdungeon*.cpk` PNG, either verify its presence in `banner_inputs._fallback_index()` or document/handle missing-art reporting cleanly without breaking preparation.
- **[Risk] `banner_inputs` / `native_inputs` reading 177 `summon/full/*.json` files slows startup freshness checks** -> **Mitigation**: Keep `_slim_object()` pruning in `banner_inputs.py` and `SlimBannerLabelLoader` in `native_inputs.py` so only minimal metadata is parsed and retained, and rely on existing 4-thread hashing for digest verification.
- **[Risk] Post-`2024-10-30` banners with `source` starting with `'translated-jp'` are skipped before `finished=True`** -> **Mitigation**: Verified none of the 112 active banners use `'translated-jp'` as their `source` prefix (`Japan content/Season`, `https://jp.finalfant`, `https://altema.jp/ff`, `historical-global-su`), so 2022–2024 banners surface in their replay windows and post-`2024-10-30` banners enter post-replay rotation / `all` mode / held-currency surfacing as intended.
