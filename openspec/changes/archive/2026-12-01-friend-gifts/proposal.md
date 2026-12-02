# Proposal

## Why

Players who have friends visible in the Friends `List` screen see `"You have no friends to send gifts to."` when opening Friends -> Gifts -> `Send` after their first day of gifting. `GiftSendScene::initialize()` in the native client hides any friend who appears as a recipient (`bUfq8BJ3`) in *any* outgoing `UserGiftInfo` (`h5XGny0N`) row sent by the player (`m94IYp6a`) without checking its timestamp, while the server currently serves every historical outgoing and claimed receipt forever. In addition, offline friends currently never send gifts unless the player sends first, all friends hardcode the same 20 Gil gift preference (`Utx8P1Qo = "10"`), and gift daily resets use UTC instead of the campaign's local day.

## What Changes

- **Daily outgoing gift reset and wire pruning**: Filter and prune `h5XGny0N` (`UserGiftInfo`) so only today's outgoing send records and unreceived (`Igd28KXq == "0"`) incoming gift receipts are served to the client, unblocking daily sending on Day 2+ and stopping unbounded receipt growth.
- **Aligned daily reset boundary**: Compute the gift reset day using the campaign's local timezone in iOS replay mode (matching daily quests and friend suggestions), falling back to UTC in legacy mode.
- **Proactive daily gifts from accepted friends**: During daily synchronization / login commands (never from read-only projections), generate one unreceived incoming gift per accepted friend per day matching the player's preferred gift (`profile.gift_id`), while enforcing at most one incoming gift per friend per day so sending to a friend who already gifted today does not double-deliver and newly added friends can still reciprocate once that day.
- **Varied friend gift preferences**: Assign each friend a deterministic requested gift ID (`Utx8P1Qo`) from `content/gifts.json` (with optional `gift_id` override in `friends.yaml` for curated friends) instead of hardcoding `"10"` for every friend.

## Capabilities

### New Capabilities

_(None)_

### Modified Capabilities

- `server`: Add durable friend-gifting requirements covering daily `h5XGny0N` send-history filtering/pruning, campaign-day reset alignment, proactive once-per-day incoming friend gifts with deduplicated reciprocation, and deterministic per-friend gift preferences.

## Impact

- `source/server/exvius_gifts.py`: cohesive friend-gift domain module (`gift_masters()`, `friend_gift_id()`, `gift_day()`, `visible_gift_rows()`, `prune_gift_state()`, `sync_daily_friend_gifts()`, `record_gift_sends()`, `collect_gift_claims()`, `finalize_gift_claims()`).
- `source/server/exvius_actions_shops.py`: `gift_update()` and `serve_feature_state()` delegating gift domain logic and `h5XGny0N` projection to `exvius_gifts`.
- `source/server/revival_daily_commands.py` and `source/server/exvius_actions.py`: proactive daily incoming gift issuance on write-capable login/home/daily commands (atomic save under `STATE_LOCK` in iOS replay mode; legacy `75fYdNxq`/`Daud71Hn` login/home sync).
- `source/server/ffbe_friends.py`: `_entry()`, `all_friends(data=None)`, and `_friend_list_row()` (`Utx8P1Qo` preference per friend via `exvius_gifts.friend_gift_id`, optional YAML override).
- `source/exvius/test_actions_shops.py`, `source/exvius/test_ios_friends.py`, `source/exvius/test_ios_daily_economy.py`: update and expand tests for multi-day reset, `h5XGny0N` pruning, proactive daily delivery, deduplication, and friend preferences.
