# Tasks

## 1. Expand Additive Summon Loader & Unit Date Gating (`source/server/`)

- [x] 1.1 Update `source/server/revival_late_summons.py` to export `PRIOR_LATE_JP_BANNER_IDS` (63 `v0.1.92` IDs), `R57_ACTIVE_BANNER_IDS` (all 112 active non-`_list_only` `r40`–`r57` IDs), combined `LATE_JP_BANNER_IDS` (175 IDs), `AUTHORED_ART_HYDRATION_IDS = ('9655001', '9656001')`, `load_art_overrides()` (with symlink containment validation), and the 8 newly undated unit release dates (`100043707`, `210003107`, `339001007`, `810004607`–`810005007`) in `LATE_JP_UNIT_DATES`; verify via synthetic unit tests in `source/exvius/test_ios_unit_rules.py` that all 175 banners load cleanly, zero `_list_only` banners are included, zero non-material units lack release dates, and `replay_end_date()` stays capped at `2024-10-30` (updated) / `2024-08-22` (un-updated)
- [x] 1.2 Update `source/server/revival_summons.py` (`catalogue()`) to apply `load_art_overrides(HERE)` to `9655001` and `9656001` only when `not banner.get('art')` without mutating `source/server/gacha_authored.json`, and add synthetic tests in `source/exvius/test_ios_summons.py` verifying historical-window surfacing of Global 2022 Step-Ups (`9100376`–`9100378`), post-`2024-10-30` surfacing of Daily Free 10 (`daily_limit: 1`), Season 5 banners, and Box Summons (`9400900`, `9656004`–`9656027`), non-leakage of the 8 new units into earlier pools/exchanges/friends, unchanged holiday years, and real banner art on `9655001`/`9656001`

## 2. Banner Snapshot Inventory, Art Resolution, & Native Labels (`source/ios_server/`)

- [x] 2.1 Update `source/ios_server/banner_inputs.py` to include `AUTHORED_ART_DOCUMENTS` (`summon/full/9655001.json`, `summon/full/9656001.json`) alongside `LATE_DOCUMENTS` in `ALL_DOCUMENTS`, export `PRIOR_ALL_DOCUMENTS` (base 6 + 63 prior IDs), hydrate `art` for `9655001`/`9656001` in `names()` when `not row.get('art')`, and audit all 89 unique PNG filenames referenced by the 112 active banners against `banner_art` / `summon_art` / `area`; verify with synthetic tests in `source/exvius/test_ios_banner_fitting.py`
- [x] 2.2 Update `source/ios_server/banner_snapshots.py` (`_validate_sources()`) to accept `DOCUMENTS`, `PRIOR_ALL_DOCUMENTS`, and `ALL_DOCUMENTS` (while rejecting unexpected keys or escaping symlinks), and verify `source/ios_server/native_inputs.py` (`SlimBannerLabelLoader`) publishes accurate `F_TEXT_GACHA` names for all 175 additive banners and hydrated `9655001`/`9656001`; verify `source/exvius/test_ios_banner_fitting.py` and `source/exvius/test_ios_native_labels.py` pass

## 3. Cross-Suite Integration Verification

- [x] 3.1 Run the synthetic iOS summon, banner, label, unit-rule, exchange, and friend test suites (`test_ios_summons.py`, `test_ios_banner_fitting.py`, `test_ios_native_labels.py`, `test_ios_unit_rules.py`, `test_ios_friends.py`, `test_ios_rates.py`, `test_ios_hosting.py`) and confirm zero regressions and zero edits to upstream-owned JSON files
- [x] 3.2 Run `openspec validate ios-r57-summon-banners` and verify all planning and spec checks pass
