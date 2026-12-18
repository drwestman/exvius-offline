# Design

## Context

See `proposal.md` for motivation. Key codebase constraints verified during exploration, implementation, and device testing:
- `source/server/revival_summons.py` (`catalogue()`), `source/ios_server/banner_inputs.py`, and `source/ios_server/native_inputs.py` read `gacha_catalogue.json`, `gacha_community.json`, `gacha_named.json`, `gacha_authored.json` (plus `late_banners.json` in `revival_summons` when `updated=True`). `gacha_named.json` stops at `9400176` and is also loaded by legacy/Android (`ffbe_gacha.py`, `build_release_data.py`).
- `source/server/content/upstream/*` (`late_banners.json`, `unit_release_global.json`, `provenance.json`) is checksum-pinned to upstream commit `d6e8858861969a2764e31345884453dde79fc71f` (`REVISION` in `revival_update.py`). Changing `REVISION` invalidates existing iOS saves (`Invalid iOS revival update policy`); mutating upstream files without changing `REVISION` breaks provenance integrity.
- The 63 missing `9400xxx` banners live in `source/server/summon/full/*.json` (backed by unit/text/art data in `data/latest.json` r39). They reference 61 unique PNGs (including `event_4450.png` and `event_4460.png` under `native/en/sd/area`), 3 box summons (`9400177`, `9400178`, `9400206`), 22 step-ups, 13 `tab: free` ticket banners, and 2 Christmas banners (`9400194`, `9400203`, `2021-12-17`).
- Across those 63 banners, 30 non-material units (17 featured + 13 non-featured pool units) lack entries in `unit_release.json` / `unit_release_global.json`.
- `revival_summons.py:_replay_state()`, `revival_economy.py:bundle_active()`, and `revival_friends.py:Directory.__init__()` all derived the replay end date from `max(unit_dates().values())`.
- `revival_summons.py:unit_allowed()` treats `day is None` as eligible (`True`), `revival_exchanges.py:103` calls `revival_summons.unit_dates()` (default `updated=False`) and checks `dates.get(uid, '') < cutoff`, and `revival_friends.py:185` checks `dates.get(uid, '') >= self.cutoff`, all of which treat missing unit dates as eligible.
- `banner_snapshots.py:_validate_sources()` enforced `set(source['documents']) != set(banner_inputs.DOCUMENTS)`, and `banner_inputs._fallback_index()`, `ffbe_config.BANNER_ART_ROOTS`, and `capture_server.py:art_roots` did not include `summon_art` (`exvius-summon-art-r10.zip`), causing `deal-9500xxx` banners to 404 on `/gacha/main/` and `/gacha/sub/`.

## Goals / Non-Goals

**Goals:**
- Surface all 63 missing `9400xxx` banners (and their 61 unique banner PNGs, native text labels, box summons, and exchange-ticket shops) on the iOS `ios-revival` profile without touching `gacha_named.json` or `source/server/content/upstream/*`.
- Keep the existing iOS replay schedule, Christmas holiday year set, and replay end dates (`2024-10-30` for updated summons, `2024-08-22` for un-updated summons, economy bundles, and simulated friends) unchanged.
- Prevent all 30 currently undated non-material units in those banners from leaking into earlier 2016–2024 non-featured summon pools, historical exchanges, or simulated friends.
- Wire `summon_art/{sub,main,base}` into `banner_inputs.py`, `ffbe_config.py`, and `capture_server.py`, and accept `ALL_DOCUMENTS` in `banner_snapshots._validate_sources()`.

**Non-Goals:**
- Implementing Android `v0.1.92`-only summon fields absent from `source/server/*.py`: `secondary_offer.paid_before_free` / `secondary_offer.free_offer` (3 paid 11-pulls → free 4th pull) and `campaign_exchange_currency_id` exchange shortcuts. Paid 11-pulls, step-ups, ticket banners, and held-ticket exchanges continue to work through existing `ios-revival` paths.
- Adding the other 103 missing banners in `source/server/summon/index.json` (raid/event box summons in `71xxx`, `9000xx`, `960xxxx`).
- Extending the replay calendar past `2024-10-30`, changing `IOS_REVIVAL.replay` settings, or changing `revival_update.REVISION`.
- Importing JP units that are not already present in `data/latest.json`, or changing legacy Android catalogue behavior.

## Decisions

1. **Shared iOS-only additive loader (`source/server/revival_late_summons.py`):**
   - **Choice:** Keep `source/server/gacha_named.json` and `source/server/content/upstream/*` untouched. Define `LATE_JP_BANNER_IDS` (the 63 IDs), `LATE_JP_UNIT_DATES` (all 30 undated units), and `load_banners()` in `revival_late_summons.py`, consumed by `revival_summons.catalogue()`, `ios_server/banner_inputs.py`, and `ios_server/native_inputs.py`. When `base/summon/full` does not exist (as in isolated synthetic-directory unit tests), `load_banners()` returns empty cleanly; when it does exist, every path is checked against `base` to reject escaping symlinks.
   - **Alternatives considered:** Editing `gacha_named.json` (rejected—mutates legacy/Android catalogue); editing `content/upstream/late_banners.json` + `provenance.json` (rejected—breaks upstream commit provenance or invalidates existing iOS saves if `REVISION` changes).

2. **Merge all 30 unit dates into `revival_summons.unit_dates()` and share `replay_end_date()`:**
   - **Choice:** Merge `LATE_JP_UNIT_DATES` into `revival_summons.unit_dates()` for both `updated=False` and `updated=True` (so `revival_summons`, `revival_exchanges`, and `revival_friends` all see them), and extract `revival_summons.replay_end_date(updated=False)` (ignoring `LATE_JP_UNIT_DATES` and preserving `'2024-10-30' if updated else '2024-08-22'`) for `revival_summons._replay_state()`, `revival_economy.bundle_active()`, and `revival_friends.Directory.__init__()`.

3. **Holiday routing for Christmas Domino (`9400194`, `9400203`, `2021-12-17`):**
   - **Choice:** Allow `revival_summons._holiday_of()` to keep `9400194`/`9400203` in `holidays['Christmas']` under `2021`. Because `2021` already exists in the Christmas holiday years (`2016`–`2023`, alongside `2021-12-23`), `_holiday_years()` selects by year and is unaffected.

4. **Banner snapshot inventory compatibility and `area` / `summon_art` artwork roots:**
   - **Choice:** Export `LATE_DOCUMENTS` and `ALL_DOCUMENTS` from `banner_inputs.py` and accept `set(banner_inputs.DOCUMENTS)` or `set(banner_inputs.ALL_DOCUMENTS)` in `banner_snapshots._validate_sources()` so existing 6-document manifests upgrade cleanly and newly prepared 69-document manifests verify cleanly.
   - **Choice:** Add `native/en/sd/area`, `native/common_lang/sd/area`, and `summon_art/{sub,main,base}` (under `ART_ROOT.parent`, working identically in managed `static/` and flat layouts) to `banner_inputs._fallback_index()`, and add `summon_art` (under `dirname(ART_ROOT)`) to `ffbe_config.BANNER_ART_ROOTS` and `capture_server.py:art_roots` so both fitted `/gacha/sub/` frames and CDN `/gacha/main/` deal banners serve without 404s.

## Risks / Trade-offs

- **Unresolved deal artwork when `exvius-summon-art-r10.zip` is absent from `source/out/browser-data`** → Documented and installed `exvius-summon-art-r10.zip` (`1,682` `summon_art` files) into `source/out/browser-data/summon_art` (`missing: 0` across all `1,010` requested PNGs).
- **Box summons (`9400177`, `9400178`, `9400206`) and `tab: free` ticket banners under `ios-revival`** → Covered by `gacha_box.py` and held-ticket `fixed` surfacing tests under `ios-revival`.
- **Unsupported `paid_before_free` / `free_offer` / `campaign_exchange_currency_id` keys** → Verified `ffbe_gacha.py`, `player_state.py`, and `gacha_rates.py` ignore those keys cleanly.
