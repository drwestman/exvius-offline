# Tasks

## 1. Daily Gift Reset, Wire Filtering, and Pruning

- [x] 1.1 Add a gift-day helper in `source/server/exvius_gifts.py` using `revival_daily.day()` in iOS replay mode and UTC in legacy mode, and verify day resolution with unit tests covering both modes in `source/exvius/test_actions_shops.py` and `source/exvius/test_ios_friends.py`.
- [x] 1.2 Filter `h5XGny0N` in `serve_feature_state()` and `gift_update()` to emit only current-day outgoing send rows and unreceived (`Igd28KXq == "0"`) incoming rows, prune stale prior-day outgoing and claimed incoming rows on write while preserving idempotent claim retry checks via a claimed-ID ledger, and verify with unit tests in `source/exvius/test_actions_shops.py` (including Day 1 -> Day 2 reset, same-day retry, claimed-ID retry, and unknown/foreign receipt rejection).

## 2. Proactive Daily Friend Gifts

- [x] 2.1 Implement once-per-day proactive incoming gift issuance for accepted friends (using `profile.gift_id` / `INITIAL_GIFT_ID` and tracking `received_from[friend_id] = today`), wired into write-capable daily synchronization (`source/server/revival_daily_commands.py` for iOS replay mode and live login synchronization for legacy mode) while never mutating on read-only projections or frozen mode; verify in `source/exvius/test_ios_friends.py` and `source/exvius/test_actions_shops.py`.
- [x] 2.2 Update `gift_update()` reciprocation to skip creating a duplicate incoming gift when `received_from[friend_id] == today` while still reciprocating once for newly added friends gifted mid-day, and verify with tests in `source/exvius/test_ios_friends.py` and `source/exvius/test_ios_daily_economy.py`.

## 3. Deterministic Per-Friend Gift Preferences

- [x] 3.1 Add deterministic per-friend gift preference selection from `source/server/content/gifts.json` and optional validated `gift_id` override in `source/server/ffbe_friends.py` (`_entry()` and `_friend_list_row()`), and verify varied valid `Utx8P1Qo` values, determinism, and invalid-YAML rejection in `source/exvius/test_actions_shops.py` and `source/exvius/test_ios_friends.py`.

## 4. Integration Verification

- [x] 4.1 Run the full friend and shop test suites (`pytest` / `unittest` for `source/exvius/test_actions_shops.py`, `source/exvius/test_ios_friends.py`, and `source/exvius/test_ios_daily_economy.py`) and verify all tests pass with zero regressions.
