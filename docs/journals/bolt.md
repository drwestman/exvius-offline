## 2026-11-14 - UTF metadata decoding can copy an entire sound bank
**Learning:** `sound_codec.Utf` discards decoded rows after counting them, but `cpk.table` still copied embedded AWB blob cells. Inspection of the largest source bank allocated 32,611,332 extra traced bytes. Constant blob cells also live in the retained schema, so discarding rows alone cannot remove those copies. Slicing the input (`raw[0:len(raw)]`) is only free for exact `bytes`; a `bytearray` bank was still copied whole.
**Action:** Validation-only readers use `cpk.check`, which shares `table`'s validation walk but builds no rows or blob payloads (constant blobs become `(offset, length)` spans). Pass a whole-buffer UTF without slicing. Prefer a separate query function over a flag that changes return types (an earlier `blob_views=True` memoryview variant was replaced after review).

## 2026-11-20 - Validate prepared startup assets once
**Learning:** `Gameplay.preflight()` and `Engine.initialize(prepared=True)` both validated the complete prepared snapshot. On a disposable current-data runtime, that repeated the 735-bank sound checksum and source-freshness walks and added about 15.6 seconds to startup.
**Action:** Keep the campaign-initialized guard in hosting, and let `Engine.initialize()` validate the prepared tables and art once before importing `capture_server`.

## 2026-11-21 - Cache static summon offer identities
**Learning:** A warm iOS summon projection serialized unchanged offer identities 780 times per call. A recursive Python freeze was 4.8x slower than the JSON encoder; a one-catalogue signature cache reduced the 1,053-row projection from about 22 ms to 2.5 ms and retained about 6.2 MB of traced Python allocations. The first cold call stayed about the same because it still builds the signatures.
**Action:** Cache only catalogue-derived signatures against the retained source tuple; recompute replay selection from campaign state and time on every query, and keep the cache bounded to one catalogue.

## 2026-11-22 - Stream sound GETs after verification
**Learning:** Native sound GET retained a full verified bank in memory. A 32.6 MB disposable bank increased process high-water RSS by 32.65 MB; streaming from a verified descriptor reduced request-attributable RSS to about 0.31 MB. Integrity still needs to be checked before response headers, including same-size edits.
**Action:** Open the contained bank with `O_NOFOLLOW`, recheck its size and digest on every request, rewind that same descriptor, and stream only the recorded length in bounded chunks. Do not cache sound integrity by file metadata.

## 2026-11-24 - Native News list builds unused detail projections
**Learning:** The `CQ4jTm2F` native list query runs under the canonical `STATE_LOCK`. `revival_notices.add_rows()` builds a full summary for every retained week, then uses only its caption; an eight-week synthetic baseline measured about 53 ms warm and profiled eight summon plans, eight event plans, and roughly 116,000 recursive copy calls.
**Action:** Keep native captions as a read-only projection separate from HTML summaries, and do not retain campaign- or time-dependent notice results across requests.

## 2026-11-25 - Support reads rebuild the full simulated friend catalogue twice
**Learning:** The iOS `GetReinforcementInfoRequest` reply adapter calls `friend_list` and `friend_reinforcements`; each independently builds all 200 generated peers. A disposable 15-friend/10-suggestion baseline measured 9.29 ms warm and profiled 400 `CompanionDirectory.by_id()` calls although both reply views needed the same request-local rows.
**Action:** Share one targeted request-local friend projection across the two iOS read views. Keep the full catalogue API for other callers and avoid cross-request caching of roster- or replay-dependent eligibility.

## 2026-11-26 - Vortex gate reads build the full summon plan
**Learning:** A fourteen-process native gate projection baseline measured 703 ms cold and 27.2 ms warm under the canonical request lock. Cold profiling attributed 630 ms to `revival_summons.event_context()` and its full `plan()` path, including 1,342 offer-identity encodings, although the gate only reads replay week, window, holiday, and anchor facts.
**Action:** Route only the event-gate projection through narrow replay-calendar facts. Keep full summon plans for exchanges and other consumers, fall back when the active holiday lacks event-history coverage, and do not cache campaign- or time-dependent facts across requests.

## 2026-11-27 - PNG encoding dominates summon-art preparation
**Learning:** Three fresh-root preparations of the current iOS summon-art corpus each took about 122 seconds. A focused profile attributed about 89% of its measured frame-render time to PNG encoding; source discovery was about one second for the full inventory. A temporary level-6 encoder probe preserved decoded pixels on its sample but increased output bytes by 4.55%.
**Action:** Profile the encoder before optimizing artwork scans or source decoding. Any PNG-setting change must pass whole-corpus pixel parity and a strict output-size budget, and must bump `banner_fit.PIPELINE` so existing snapshots cannot be reused silently.

## 2026-11-29 - Home carousel startup retains two PNG inventories
**Learning:** A disposable run of `home_banners.current()` over the current shared corpus measured 2.539 s first-call, 2.507 s warm, a 301.8 MB peak traced allocation and 143.3 MB retained after return. `load()` and source freshness collection each inspect all 781 images; the snapshot retains 720 unique output bodies while freshness temporarily retains 155.3 MB of source PNGs. The summon-art memory plan explicitly leaves this separate subsystem out of scope.
**Action:** Keep home snapshot validation metadata-only, inspect source freshness without retaining PNG bodies, and open and verify only the selected contained image for each GET/HEAD. Do not add a cross-request body cache or skip freshness/integrity checks.

## 2026-11-30 - Prepared startup re-hashes every selected CPK
**Learning:** `Engine.initialize(prepared=True)` reaches `upfront_resources.collect()` through `open_prepared()` and `_complete_inputs()`. With `ALL_CPKS`, that pass streams and hashes 440 distinct CPKs totaling 5.34 GB, taking 2.337 s median on the current host. It is a source-freshness check separate from published-snapshot validation; `verify-data` and `prepare-data` use the same collector.
**Action:** Preserve full-byte hashing on every call and keep query paths read-only. Consider only bounded parallel hashing after paired timing and exact provenance-parity checks; do not replace content validation with stat-only or cached results.

## 2026-12-01 - Untagged replies still run player projections
**Learning:** `PlayerState.apply_to_reply()` builds all player groups before its no-player-tag return. In `groups()`, `_team_row()` settles NRG, `_beast_rows()` synchronizes switches, `_items()` materializes missing `inventory.items`, and `revival_update.settings()` validates update policy, while `party.special` slot initialization occurs on `Q7jV6pno` rather than `groups()`. Permanently disqualifying saves with beasts, quests, Guide, NV EX, or special parties would skip nearly all progressed campaigns.
**Action:** Gate warm untagged-reply skipping on active-feature master-cache readiness and normalized `inventory.items`, run `settle_nrg()`, `_sync_beast_switches()`, and `revival_update.settings()` inline on the fast path, and exclude action-specific `reply_id` branches (`4uCSA3ko`, class-up, enhancement, `Q7jV6pno`).

## 2026-12-02 - Native rates detail configures the full replay list
**Learning:** `gacha_rates.page(banner_id)` runs under the native state lock and calls `all_banners()`, which plans and configures every replay-eligible iOS banner before rendering only the requested one. A disposable progressed-campaign baseline measured 15.06 ms median inside `all_banners()` and 24.48 ms for the complete warm native request.
**Action:** Resolve a detail request from the current `SummonPlan`, configure only the matching eligible banner, and preserve the full-list builder as the serial oracle. Recompute campaign and clock eligibility on every request; do not cache the selected banner.

## 2026-12-04 - Arena ranking repeats one standings pass
**Learning:** A disposable 200-peer native ranking workload measured a 14.30 ms warm median. One request built two separate `Ladder` objects and evaluated 200 peer scores twice; a throwaway request-local shared-ladder probe measured 9.69 ms while preserving the full decrypted reply, player state, save bytes, dirty flag, and global RNG.
**Action:** Reuse standings only within the current ranking request, keyed by the user's score, and create a fresh `Ladder` per request so saved state, profile, root, and replay time cannot cross the cache boundary.

## 2026-12-06 - Cached battle rows still rebuild lookup maps
**Learning:** `IndexSource` retains parsed battle tables, but each native exploration projection still rescans group rows per requested group and rebuilds two parts-by-monster maps. A seven-worker read-only baseline measured 19 ms warm; a separate profile attributed about 236,000 dictionary lookups to group scans and 34,362 insertions to the repeated parts maps.
**Action:** Distinguish cached table rows from cached keyed indexes. Keep any bounded secondary index under the owning `IndexSource` lifetime, and do not cache campaign-dependent mission bundles.

## 2026-12-09 - Single-group reply projections deep-copy accumulated 1 MB payloads
**Learning:** Hot login/world replies (`lEHBdOEf`, `75fYdNxq`, `X07iYtp5`, `6H1R9WID`) expand to 375 KB–1.14 MB inside `reply_pipeline`, and single-group steps (`gate_windows`, `serve_switches`, `serve_diamonds`, `PreparedTables.project_versions`) each call `copy.deepcopy(spec)` over the entire dictionary (accounting for 76–84% of `lEHBdOEf`, `75fYdNxq`, and `6H1R9WID` in `cProfile`). Critically, `ffbe_player._publish_reward_schedules()` mutates `spec.setdefault('jBL5XNf6', []).extend(...)` in place, silently depending on an upstream full-spec `deepcopy` to avoid corrupting `State.replies`. Also, installing `sys.addaudithook` before timing inflates `reply_pipeline` wall time by ~55% because lazy function-scoped imports fire audit events.
**Action:** Clone only the target group(s) with flat-row copies (falling back to `deepcopy` for nested values), always copy `jBL5XNf6` before extending in `_publish_reward_schedules()`, preserve CRLF endings in `source/server/ffbe_player.py`, and run `sys.addaudithook` read-only audits in a separate pass outside the timed loop.

## 2026-12-10 - Exchange projections rescan inventory, build unused event plans, and deep-copy 2,699 offers
**Learning:** On a disposable 301-item progressed iOS campaign, `reply_pipeline(X07iYtp5)` (`GetUserInfoRequest`) measured 30.57 ms warm, with `exvius_actions_shops.archived_store_schedules()` alone taking 20.27 ms (scaling from 8.87 ms at 1 item to 31.91 ms at 601 items). `ExchangePolicy.held()` linearly scanned `inventory.items` 701 times per call; `_replay_policy()` ran `revival_events.plan()` / `event_calendar.select()` although none of its four callers in `exvius_actions_shops.py` read Vortex events; `SummonPlan.ids` rebuilt `tuple(dict.fromkeys(...))` 706 times; and `_replay_merchant_open()` eagerly parsed all 10,465 product reward strings before checking `merchant_open()`. Separately, `ExchangePolicy.filter_catalogue()` made 136,887 `deepcopy` calls per `GachaSelectEntryRequest` (28.95 ms, 5.61 MiB traced peak) and single-PID `GachaSelectExchangeExeRequest` (29.34 ms). Subtle corpus trap: 2 of the 706 stores in `F_GACHA_STORE_MST` have zero linked type-50 products and must evaluate closed (`False`), not non-unit open (`True`).
**Action:** Index `inventory.items` once per request on the policy object (never across requests), segregate `MerchantPolicy` (`revival_summons.plan`) from `ExchangePolicy` (`revival_events.plan`), pre-index frozen static merchant stores in `_replay_stores()` with explicit empty-store `False` handling and `merchant_open()` short-circuiting, and keep `filter_catalogue()` / `catalogue()` as the full-copy serial oracle while routing `entry()`, `labels()`, and single-PID `_purchase()` through targeted projections.
