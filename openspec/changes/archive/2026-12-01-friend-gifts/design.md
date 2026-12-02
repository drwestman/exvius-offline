# Design

## Context

See `proposal.md` for motivation and scope.

Disassembly of `libgame.so` established how the native client renders the Friends -> Gifts screens:
- `GiftSendScene::initialize()` (`0x2105f80..0x21061c0`) starts from `FriendUnitInfoList::getListByInfoType(1)` (the accepted friends list) and removes any friend whose ID appears as `bUfq8BJ3` in *any* `UserGiftInfo` (`h5XGny0N`) row whose sender `m94IYp6a` equals `UserInfo::getFriendID()`. It performs **no date check** on `f5LHNT4v`.
- `UserGiftInfoList::isNotReceive()` (`0x1d9b6b8`) displays rows in `GiftListScene` (`Receive`) where `m94IYp6a != myFriendId`, `bUfq8BJ3 == myFriendId`, and `Igd28KXq == 0`.
- Currently, `source/server/exvius_actions_shops.py` stores every outgoing and incoming receipt in `exvius_gift.receipts` and emits `list(receipts.values())` verbatim in both `gift_update()` and `serve_feature_state()`. Once a player sends gifts on Day 1, those outgoing receipts remain in `h5XGny0N` forever, causing `GiftSendScene` to strip every friend and display `"You have no friends to send gifts to."`.

## Goals / Non-Goals

**Goals:**
- Ensure `h5XGny0N` always matches the native client's wire contract: only current-day outgoing rows and unreceived incoming rows are served, and stale/claimed receipts are pruned on write.
- Align gift daily reset boundaries with `revival_daily.day()` in iOS replay mode while preserving UTC behavior in legacy mode.
- Issue proactive daily incoming gifts from accepted friends in write-capable daily/login commands (strictly respecting read-only projections and atomic saves).
- Deterministically vary friend gift preferences (`Utx8P1Qo`) across the `content/gifts.json` catalogue while allowing explicit overrides in `friends.yaml`.

**Non-Goals:**
- Changing the native client binary or Frida hooks (`friends_menu.js`).
- Adding online/multi-player peer-to-peer gift exchange.
- Changing the gift reward catalogue in `source/server/content/gifts.json` or adding new gift item types.

## Decisions

### 1. Dedicated Friend-Gift Domain Module & Day Calculation
- **Decision**: Extract the friend-gift domain logic into `source/server/exvius_gifts.py` (with zero imports from `exvius_actions` or `exvius_actions_shops`), and provide `gift_day(data)` returning `revival_daily.day(data)[0]` when `current_profile().replay is not None`, and `time.strftime('%Y-%m-%d', time.gmtime())` in legacy mode.
- **Rationale**: Keeps `exvius_actions_shops.py` focused on shops/crafting/awakenings, eliminates duplicate `content/gifts.json` loading between `ffbe_friends.py` and `exvius_actions_shops.py`, avoids coupling `revival_daily_commands.py` to shop internals, and keeps iOS replay gift resets synchronized with daily quests and friend suggestions.
- **Alternatives considered**: Keeping UTC everywhere (causes confusing mismatch when daily quests reset at local midnight while `Send` stays empty until UTC midnight).

### 2. Receipt Lifecycle, Wire Filtering, and Pruning
- **Decision**:
  - Track per-friend daily markers in `exvius_gift`:
    - `sent`: `{friend_id: "YYYY-MM-DD"}` (already exists; last day the player sent to `friend_id`).
    - `received_from`: `{friend_id: "YYYY-MM-DD"}` (last day `friend_id` issued an incoming gift to the player, whether proactive or reciprocal).
  - Tag or classify receipts cleanly so projection and pruning are deterministic:
    - Outgoing rows (`m94IYp6a == uid`) are only relevant for `today` (checked via `sent.get(bUfq8BJ3) == today` and matching the row's send day, or storing an internal `day` metadata field stripped on wire / keeping `receipts` pruned to current-day outgoing + unreceived incoming).
    - Incoming rows (`bUfq8BJ3 == uid`) are kept while `Igd28KXq == "0"` and pruned once claimed (`Igd28KXq == "1"`).
  - **Read-side safety**: `serve_feature_state()` filters `h5XGny0N` purely in memory (read-only, no state mutation) so even an existing save file with legacy Day-1 outgoing rows immediately unblocks `Send` on the very next login/refresh before any write occurs.
  - **Write-side pruning**: On `gift_update()` and daily proactive gift sync, prune prior-day outgoing rows and claimed incoming rows from `exvius_gift['receipts']` so persisted save files stay small.
  - **Idempotent claim protection**: Since claimed receipts are removed from `receipts`, retrying `GiftUpdateRequest` with an already-claimed receipt ID must remain a safe no-op (or keep a bounded set of recently claimed IDs / ignore unknown IDs? Wait: existing `test_actions_shops.py` tests `self.unchanged('9KN5rcwj', 'WSH38iMI', {'9wXIbKq2': '502,999'})` and `test_gift_receive_owns_receipt_and_never_pays_twice` asserts retrying a claimed ID succeeds without paying twice!).
  - **Important compatibility detail**: Look at `test_actions_shops.py:867` (`self.call('9KN5rcwj', 'WSH38iMI', {'9wXIbKq2': '501'})`) and `test_ios_friends.py:435` (`request('GiftUpdateRequest', claim)` called twice). Both expect retrying an already-claimed receipt ID to **succeed as a no-op** (not fail `_require`), while an unknown/unowned ID (`999` or another player's ID) is rejected! Therefore:
    - Keep `claimed` receipt IDs in a small bounded ledger (e.g., `exvius_gift['claimed']`, or prune `receipts` only for prior days while keeping claimed IDs recorded) so:
      1. Retrying a claimed ID sees `iid in claimed` and silently skips it (never pays twice, never errors).
      2. Unknown or foreign IDs still fail `_require`.
      3. `h5XGny0N` never emits claimed rows (`Igd28KXq == "1"`) or prior-day outgoing rows.
- **Alternatives considered**: Deleting claimed IDs with no ledger (would break idempotent client retries on flaky connections and existing tests); keeping all receipts in `receipts` forever (unbounded save growth).

### 3. Proactive Daily Incoming Gifts
- **Decision**:
  - Issue proactive daily gifts inside write-capable synchronization (`revival_daily_commands.synchronize()` for iOS replay mode, and on login/boot in legacy mode when `State.player.mode == 'live'`), never inside read-only projections (`serve_feature_state` or `serve_friends`).
  - For each accepted friend in `all_friends()` whose `received_from.get(friend_id) != today`, create one unreceived incoming `UserGiftInfo` row (`Igd28KXq = "0"`) using the player's current `profile.gift_id` (defaulting to `INITIAL_GIFT_ID = 10`) and set `received_from[friend_id] = today`.
  - In `gift_update()` when sending to `friend_id`: only create a reciprocal incoming gift if `received_from.get(friend_id) != today`, then record `received_from[friend_id] = today`.
  - Prune stale `sent` / `received_from` entries older than `today` (optional or overwrite in place) and prune prior-day outgoing rows from `receipts` during the same atomic save.
- **Rationale**: Preserves the repository's strict command/projection separation (atomic candidate save under `STATE_LOCK` in iOS replay mode), guarantees at most 1 incoming gift per friend per day regardless of whether the player logs in before sending or adds a new friend mid-day, and respects frozen mode.
- **Alternatives considered**: Generating proactive gifts lazily inside `serve_feature_state()` (violates the read-only projection invariant in `revival_friends` / `revival_daily`).

### 4. Deterministic Per-Friend Gift Preferences (`Utx8P1Qo`)
- **Decision**:
  - Add a deterministic selector `friend_gift_id(friend_id, override=None)` using the valid gift IDs from `content/gifts.json`:
    - If `friends.yaml` provides `gift_id` for a curated friend, validate it against `content/gifts.json` in `_entry()` (fail loudly on invalid IDs, matching `_entry()`'s existing policy).
    - Otherwise, deterministically pick a gift ID from the gift catalogue's ordered master IDs (`content/gifts.json`) using `random.Random(f"exvius-friend-gift-{friend_id}").choice(gift_ids)`.
  - Emit that ID as `Utx8P1Qo` in `_friend_list_row()`.
- **Rationale**: Pure, deterministic across restarts and requests, zero extra persisted state, and works identically for both curated (`friends.yaml`) and generated (`revival_friends.py`) friends.

## Risks / Trade-offs

- **[Existing tests asserting `len(receipts) == 4` or `Igd28KXq == '1'` in `h5XGny0N`]** -> Update those assertions in `test_actions_shops.py` and `test_ios_friends.py` to verify the corrected native client contract (only today's outgoing + unreceived incoming rows in `h5XGny0N`, plus idempotent retry behavior).
- **[Existing saves on devices with Day-1 outgoing rows]** -> Because `serve_feature_state()` filters `h5XGny0N` on read (by comparing outgoing rows against `sent[recipient] == today` and checking `f5LHNT4v` if needed), existing saves recover immediately on the next login without requiring a manual migration or reset.
- **[Unreceived incoming gifts from previous days]** -> Keep unreceived (`Igd28KXq == "0"`) incoming gifts across days until the player claims them, matching retail FFBE (where unclaimed gifts wait in Receive rather than vanishing at midnight). Cap or leave bounded by normal play (e.g., if a player doesn't claim for many days, only 1 proactive gift per friend per day is issued; optionally skip issuing a new proactive gift if an unreceived gift from that friend already exists, or allow stacking up to a reasonable cap — we will keep unreceived gifts claimable and cap proactive issuance to 1 per friend per day).
