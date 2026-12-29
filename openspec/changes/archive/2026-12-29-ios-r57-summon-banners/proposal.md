# Proposal

## Why

Syncing upstream `Elvlin/exvius-offline` through `v0.2.13` / data revision `r57` (`4060770`) added 359 new summon definitions under `source/server/summon/full/`, including 112 active (`not _list_only`) banners (3 Global 2022 Step-Ups, 60 limited banners, 7 late-JP/Season 5 Step-Ups, 16 Daily Free 10 banners, 1 free banner, and 25 Box Summons) plus real English banner artwork for the two `gacha_authored.json` Box Summons (`9655001` and `9656001`, which currently declare `art: null` and fall back to the Black Friday placeholder). Because `source/server/revival_late_summons.py` still pins only the 63 `v0.1.92` banner IDs, iOS revival players cannot access those 112 banners or see proper banner artwork for `9655001` and `9656001`.

## What Changes

- **Expand the iOS-only additive summon loader (`source/server/revival_late_summons.py`)**:
  - Extend `LATE_JP_BANNER_IDS` from 63 to 175 banners by adding all 112 active (`not _list_only`) `r40`–`r57` banners (`9100376`–`9100378`, `9400224`, `9400237`, `9400264`–`9400274`, `9400600`–`9400637`, `9400640`–`9400662`, `9400664`–`9400665`, `9400760`–`9400764`, `9400773`–`9400775`, `9400900`, `9656004`–`9656027`), while excluding the 244 `_list_only` Android catalogue entries.
  - Add pinned release dates in `LATE_JP_UNIT_DATES` for all 50 currently undated non-material units referenced by those 112 banners (80 entries total in `LATE_JP_UNIT_DATES`, including `100043707`, `210003107`, `339001007`, `810004607`–`810005007`, and the remaining `.pool[].unit_id` Season 5 entries) so they do not leak into earlier 2016–2024 summon pools, historical exchanges, or simulated friends.
  - Keep `revival_summons.replay_end_date()` capped at `2024-10-30` (updated) / `2024-08-22` (un-updated) so existing campaigns' historical replay schedules do not shift; post-`2024-10-30` banners enter post-history weekly rotation, `summon_mode='all'`, and held-ticket/coin surfacing, while the 3 Global 2022 Step-Ups and 2023–2024 banners appear in their historical replay windows.
- **Supply English artwork for authored Box Summons `9655001` and `9656001` without mutating upstream JSON**:
  - Hydrate missing `art` on `9655001` (*Journey of the Alm and the Soul Guard Box Summon*) and `9656001` (*Battle of the Gardens Box Summon*) from `source/server/summon/full/{9655001,9656001}.json` (`spd_20241120_bn_list_VoM_01.png` and `spd_20241130_bn_list_FF8_01.png`) in the iOS catalogue, `banner_inputs`, and `native_inputs` layers without editing `source/server/gacha_authored.json` or `source/server/content/upstream/*`.
- **Keep banner snapshot validation and upgrades compatible (`source/ios_server/banner_inputs.py`, `source/ios_server/banner_snapshots.py`, `source/ios_server/native_inputs.py`)**:
  - Automatically include the expanded `LATE_JP_BANNER_IDS` and `9655001`/`9656001` art source documents in banner snapshot preparation, freshness verification, and `F_TEXT_GACHA` label synthesis, while allowing pre-upgrade manifests (6-document and 69-document) to upgrade cleanly on `prepare-banners` / `prepare-data`.

## Capabilities

### New Capabilities

<!-- None: extends existing iOS late-JP summon and artwork preparation requirements in `ios-server`. -->

### Modified Capabilities

- `ios-server`: Expand `ServeLateJpSummonCatalogue` from the 63 `v0.1.92` banners to all 175 active additive banners (63 existing + 112 active `r40`–`r57` banners) plus non-mutating artwork hydration for authored Box Summons `9655001` and `9656001`, and expand `GateLateJpUnitReleaseDates` to cover all 50 newly added undated non-material units (80 total in `LATE_JP_UNIT_DATES`) while preserving the `2024-10-30` / `2024-08-22` replay end caps.

## Impact

- **`main`-owned server modules**: `source/server/revival_late_summons.py`, `source/server/revival_summons.py`.
- **`main`-owned iOS pipeline**: `source/ios_server/banner_inputs.py`, `source/ios_server/banner_snapshots.py`, `source/ios_server/native_inputs.py`.
- **Upstream files untouched**: `source/server/gacha_named.json`, `source/server/gacha_authored.json`, `source/server/content/upstream/*`, `source/server/summon/full/*.json`.
- **Verification surface**: Synthetic unit and integration tests in `source/exvius/test_ios_summons.py`, `source/exvius/test_ios_banner_fitting.py`, `source/exvius/test_ios_native_labels.py`, `source/exvius/test_ios_unit_rules.py`, and `source/exvius/test_ios_friends.py`.
