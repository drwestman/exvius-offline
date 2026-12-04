# Proposal

## Why

When a player selects a preferred friend gift (Wanted Gift) in Friends -> Gifts -> Preferences, choosing Friend Points or any elemental cryst immediately resets back to 20 Gil. The native client sends `UpdateUserInfoRequest` (`ey8mupb4`) with `MZzST52W.Utx8P1Qo` set to the chosen gift master ID, but `exvius_actions.update_profile` ignores `Utx8P1Qo` and triggers a player refresh (`3oU9Ktb7`) that sends back the unchanged default `"10"` (20 Gil), overwriting the client's selection.

## What Changes

- Persist valid preferred gift IDs (`Utx8P1Qo`) submitted in `UpdateUserInfoRequest` (`ey8mupb4`) to `player.data['profile']['gift_id']` (validating against `content/gifts.json` via `exvius_gifts.gift_masters()`).
- Leave the existing `profile['gift_id']` untouched when `Utx8P1Qo` is omitted or invalid (preserving handle/message-only profile edits and ignoring malformed values), and respect frozen mode.
- Add automated tests covering `UpdateUserInfoRequest` gift preference updates, persistence across reloads, `3oU9Ktb7.Utx8P1Qo` projection, omitted-field preservation, and invalid-ID rejection/ignoring.

## Capabilities

### New Capabilities

### Modified Capabilities
- `server`: Add requirement for persisting validated player preferred gift selection (`Utx8P1Qo`) via `UpdateUserInfoRequest` (`ey8mupb4`) and projecting it in `3oU9Ktb7`.

## Impact

- `source/server/exvius_gifts.py`: shared `resolve_preferred_gift()` and `set_preferred_gift()` validation/mutation helpers.
- `source/server/exvius_actions.py`: `update_profile()` (`ey8mupb4` / `UpdateUserInfoRequest`) delegating `Utx8P1Qo` to `exvius_gifts.set_preferred_gift()`.
- `source/server/exvius_actions_shops.py`: `gift_update()` (`9KN5rcwj` / `GiftUpdateRequest`) reusing `exvius_gifts.resolve_preferred_gift()` and `exvius_gifts.set_preferred_gift()`.
- `source/exvius/test_actions_shops.py`, `source/exvius/test_local_game.py`, and `source/exvius/test_ios_friends.py`: tests for `UpdateUserInfoRequest` with `Utx8P1Qo`.
- Wire compatibility: strictly follows the native client `UpdateUserInfoRequest` (`MZzST52W.Utx8P1Qo`) and `UserTeamInfoResponse` (`3oU9Ktb7.Utx8P1Qo`) contract.
