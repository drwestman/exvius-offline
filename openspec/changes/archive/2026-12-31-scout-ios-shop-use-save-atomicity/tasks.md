# Tasks

## 1. RED — Encrypted ShopUse and legacy parity regressions

- [x] 1.1 Add synthetic-master encrypted `ShopUseRequest` regressions in `source/exvius/test_ios_arena.py` covering: (a) successful orb-recharge charge/refill persistence across reload; (b) forced save failure on orb recharge and on `shopId` `60` esper board reset leaving live campaign, `State.player` identity, durable save bytes, and decrypted reply unchanged while reporting failure via `ffbe_state._note`; and (c) no-write guards for `ephemeral`/`frozen`, `STATE_PERSIST=False`, uninitialized anchor, and refused/no-op shop requests without spurious save-failure diagnostics. Verify the new tests are RED with `.venv-ios/bin/python -B source/exvius/test_ios_arena.py`.
- [x] 1.2 Add a synthetic legacy-profile `ShopUseRequest` parity guard in `source/exvius/test_ios_server.py` (without relying on `test_local_game.py` or `test_macos_emulator.py`) and verify existing legacy reply and state behavior with `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.

## 2. GREEN — iOS-only atomic engine command

- [x] 2.1 Add `source/server/revival_shop_commands.py` with narrow explicit dependencies (`state`, `state_file`, `persist`, `note_fn`) and dispatch it from `source/server/ffbe_pipeline.py` only when `current_profile().replay is not None`; enforce `live`, `persist`, initialized-anchor, and `candidate.data != player.data` guards, stage `PlayerState.apply_shop_use`, save via the player's existing `SaveFileStager`, and publish in place (`player.data, player.dirty = candidate.data, candidate.dirty`) only on success.
- [x] 2.2 On persistence failure, discard candidate output, return a protocol-compatible unchanged-state `3oU9Ktb7` placeholder built from the original `player._team_row()`, report the failure through `note_fn` (`ffbe_state._note`), and verify the encrypted regressions pass with `.venv-ios/bin/python -B source/exvius/test_ios_arena.py`.

## 3. Regression verification

- [x] 3.1 Run the foundation and legacy-parity suite: `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [x] 3.2 Run the save-staging and dual-profile save parity suite: `.venv-ios/bin/python -B source/exvius/test_player_state_save.py`.
- [x] 3.3 Run the affected gameplay suite: `.venv-ios/bin/python -B source/exvius/test_ios_arena.py`.

## 4. Diff hygiene

- [x] 4.1 Run `git diff --check` and confirm only `source/server/revival_shop_commands.py`, `source/server/ffbe_pipeline.py`, and focused tests changed, with zero new `ios_server` imports inside `source/server/` and no save files, generated assets, or unrelated paths touched.

## Workflow follow-up

- Manually verify the successful orb-recharge UI flow on a physical iPhone after implementation; host tests do not establish device acceptance.
- Archive only after implementation and verification pass: `openspec archive "scout-ios-shop-use-save-atomicity"`.
