# Proposal

## Why

On the current iOS gameplay path, a valid encrypted `ShopUseRequest` (which handles orb-family recharges and `shopId` `60` esper board resets via `PlayerState.apply_shop_use`) can spend Lapis and mutate live memory, then still return a normal reply when `PlayerState.save()` fails. The durable save remains unchanged, so the client and server can observe a purchase that disappears after restart; failed persistence must leave the previous campaign authoritative.

## What Changes

- Make the iOS `ShopUseRequest` command boundary stage its campaign update and publish it in place only after persistence succeeds (covering orb-family recharges and `shopId` `60` esper board resets).
- Skip writes cleanly when persistence is disabled (`STATE=0`), the player is non-`live` (`frozen` or `ephemeral`), the iOS campaign is uninitialized, or the request causes no state change.
- On save failure, retain the prior campaign without replacing `State.player` identity, return a protocol-compatible unchanged-state reply projected from the original player, and report the persistence failure through `ffbe_state._note` and `PlayerState.save()` diagnostics.
- Add real encrypted-request regressions for successful persistence, failed persistence, and no-write guards, and add a synthetic legacy-profile `ShopUseRequest` parity check.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ios-server`: Specify atomic persistence, precondition guards, and failure behavior for native `ShopUseRequest` commands.

## Impact

The production path is `source/exvius/macos_ios_server.py start` → `source/ios_server/cli.py` / `hosting.py` → `ios_server.engine.Engine` → the wrapped canonical `capture_server.Handler` → `ffbe_pipeline.reply_pipeline` → `PlayerState.apply_shop_use` → `ffbe_state.save_state`. The mutation is currently performed directly on the live player before the shared save helper; that helper ignores a false save result and the pipeline continues to encrypt a normal reply.

Likely implementation and regression files are `source/server/ffbe_pipeline.py`, a focused engine command adapter at `source/server/revival_shop_commands.py` (matching existing `source/server/revival_*_commands.py` modules so the engine does not depend on `source/ios_server/`), `source/exvius/test_ios_arena.py`, and `source/exvius/test_ios_server.py` (with `source/exvius/test_player_state_save.py` covering save-staging parity). No dependency or wire-envelope change is intended. Preserve legacy `ShopUseRequest` handling, all other gameplay transactions, campaign locking, and read-only query/diagnostic paths. Out of scope: other gameplay commands, economy changes, physical-device acceptance claims, and source implementation in this proposal.
