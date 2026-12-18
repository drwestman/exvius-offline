# Proposal

## Why

The Android offline release (`v0.1.92` / `v0.1.93`, data revision `r39`) includes 63 additional `9400xxx` summon banners—including late JP collaborations and units such as *FFIV: The After Years*, *DRAGON QUEST XI S*, *Fullmetal Alchemist*, *Star Ocean The Second Story R*, *Revenge of the Lost Nation*, *Visions of Mana*, and *FFVIII*—along with their unit data and assets in `data/latest.json`. However, the iOS server (`ios-revival`) still reads `gacha_named.json` (which stops at `9400176`) and `late_banners.json`, and `banner_inputs` / CDN art roots do not resolve `native/en/sd/area` or `summon_art`, leaving late JP banners unavailable and `deal-9500xxx` banner art returning 404.

## What Changes

- Load the 63 missing `9400xxx` summon banners from `source/server/summon/full/` via an iOS-only additive layer (`revival_late_summons.py`) into the `ios-revival` summon catalogue (`revival_summons.py`), banner snapshot inputs (`banner_inputs.py`), and native text preparation (`native_inputs.py`)—leaving `gacha_named.json` (used by legacy/Android) and checksum-pinned `source/server/content/upstream/*` (and saved `REVISION` compatibility) untouched.
- Preserve the existing iOS replay schedule, holiday year schedule, and replay end dates (`2024-10-30` for updated summons, `2024-08-22` for un-updated summons, economy bundles, and simulated friends):
  - The 48 banners dated `2018-11-06` through `2024-09-20` appear in their matching historical replay weeks (with *Christmas Domino* `9400194`/`9400203` joining the existing `2021` Christmas holiday slot without altering holiday years) without shifting any existing week.
  - The 15 post-Global-EOS banners dated `2024-11-20` through `2024-12-09` (*Visions of Mana* and *FFVIII*) enter the post-replay weekly shuffle once `finished` becomes `True` (and held event/campaign tickets continue to surface their `tab: free` ticket banners).
- Add an iOS-only additive release-date map (`LATE_JP_UNIT_DATES`) for all 30 non-material units in those `9400xxx` banners that currently lack entries in `unit_dates()` (17 featured + 13 non-featured pool units) so they do not leak into earlier 2016–2024 non-featured summon pools (`revival_summons.py`), historical exchanges (`revival_exchanges.py`), or simulated friends (`revival_friends.py`), while extracting `replay_end_date()` so post-EOS unit dates do not extend the replay end date in `revival_summons`, `revival_economy`, or `revival_friends`.
- Update `banner_snapshots._validate_sources()` to accept both `banner_inputs.DOCUMENTS` and `banner_inputs.ALL_DOCUMENTS`, and extend artwork lookup (`banner_inputs._fallback_index()`, `ffbe_config.BANNER_ART_ROOTS`, `capture_server.py:art_roots`) to cover `native/{en,common_lang}/sd/area` (for all 61 unique PNGs of the 63 `9400xxx` banners) and `summon_art/{sub,main,base}` (for `deal-9500xxx-*.png` from `exvius-summon-art-r10.zip`).
- Verify English text labels (`native_inputs.py`), box-summon execution (`9400177`, `9400178`, `9400206`), and special exchange ticket shops (`revival_exchanges.py`).

## Capabilities

### New Capabilities

### Modified Capabilities
- `ios-server`: Extend the iOS summon catalogue, banner/label preparation, CDN banner art roots, and historical unit-release enforcement (summons, exchanges, economy, and friends) to include the 63 `9400xxx` banners from `source/server/summon/full/` and `summon_art` pack assets without mutating legacy or pinned upstream files, while keeping replay end dates pinned (`2024-10-30` / `2024-08-22`).

## Impact

- **Engine / Replay / CDN:** `source/server/revival_late_summons.py`, `source/server/revival_summons.py`, `source/server/revival_economy.py`, `source/server/revival_friends.py`, `source/server/ffbe_config.py`, and `source/server/capture_server.py` (leaving `source/server/gacha_named.json` and `source/server/content/upstream/*` untouched).
- **iOS Server Preparation:** `source/ios_server/banner_inputs.py`, `source/ios_server/banner_snapshots.py`, `source/ios_server/native_inputs.py`, and `prepare-banners` / `prepare-data` outputs.
- **Tests:** `source/exvius/test_ios_summons.py`, `source/exvius/test_ios_native_labels.py`, `source/exvius/test_ios_banner_fitting.py`, `source/exvius/test_ios_cdn.py`, `source/exvius/test_ios_server.py`, `source/exvius/test_ios_preparation.py`, `source/exvius/test_ios_updater.py`, `source/exvius/test_ios_update_policy.py`, `source/exvius/test_ios_daily_economy.py`, `source/exvius/test_ios_friends.py`, and `source/exvius/test_ios_deals.py`.
