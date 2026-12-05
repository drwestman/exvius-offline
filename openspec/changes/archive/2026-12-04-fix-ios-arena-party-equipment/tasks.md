# Tasks

## 1. Domain Rules and Ownership Accounting

- [x] 1.1 Update `PARTY_KIND_MAP` in `source/server/revival_party_domain.py` to map `'2'` -> `'2'`, add Arena per-deck loadout resolution helpers (`resolve_arena_deck_unit_loadouts` / `ensure_arena_deck_loadouts_initialized` / `active_arena_deck_id`), and include `party.arena_deck_loadouts` in `owned_equipment_counts`, `owned_materia_counts`, and simultaneous worn-count accounting; verify with unit tests in `source/exvius/test_ios_party_equipment.py` covering Arena ownership counts and shop-sale protection.

## 2. Write Commands (Arena Equipment & Active Deck)

- [x] 2.1 Update `MultiDeckWireLoadoutParser`, `_read_party_view`, `OwnershipValidator`, and `PerDeckLoadoutStore` in `source/server/revival_party_commands.py` to parse, validate, and persist `xBi3L6yR="2"` multi-deck (`;`-delimited) equipment, materia, vision card, skin, and Brave Shift updates into `party.arena_deck_loadouts` without mutating `party.deck_loadouts` or `roster`; update the unsupported-`xBi3L6yR` test fixture in `source/exvius/test_ios_party_equipment.py` from `'2'` to `'99'` and verify Arena write persistence and isolation tests pass.
- [x] 2.2 Update `apply_party_deck_edit` in `source/server/revival_party_commands.py` so `xBi3L6yR="2"` edits the shared 5-slot `party.decks` and persists valid `CN92arJK.igrz05CY` values (`"-1"` or valid deck ID) into `party.arena_active_deck` without overwriting `party.active_deck`; verify with unit tests in `source/exvius/test_ios_party_equipment.py` reproducing the `TS5Dx9aZ` payload (`r21y0YzS="0"`, `igrz05CY="1"`, `xBi3L6yR="2"`).

## 3. Projections, Arena Battle Resolution, and Coherence

- [x] 3.1 Add per-deck Arena `IqkX0gV1` projection in `source/server/revival_party_projections.py` and wire `Player.arena_equip_rows()` and `Player.groups()` in `source/server/player_state.py` (under `ios-revival` only) to emit saved `igrz05CY` in `8PEB5o7G` and include `IqkX0gV1` in `Player.groups()` (still suppressed on `TS5Dx9aZ`), plus validate `party.arena_deck_loadouts` and `party.arena_active_deck` in `state_coherence_issues()`; verify `pB3st6Tg`, `TS5Dx9aZ`, login `X07iYtp5`, and reload projection tests pass.
- [x] 3.2 Update `_party()` in `source/server/exvius_arena.py` to resolve `party.arena_active_deck` when set to a valid deck ID (falling back to `party.active_deck` when `"-1"` or unset); add an end-to-end test in `source/exvius/test_ios_arena.py` (or `test_ios_party_equipment.py`) verifying `TS5Dx9aZ` (`igrz05CY="1"`) -> `RbMatchingRequest` -> `RbStartRequest` -> `RbEndRequest` fights and settles with Party 2 while Normal Party stays on Party 1.

## 4. Integration and Regression Verification

- [x] 4.1 Run the full party, arena, and legacy regression test suites (`pytest source/exvius/test_ios_party_equipment.py source/exvius/test_ios_arena.py source/exvius/test_actions_arena.py` and `python3 harness/server_regression.py` if applicable) and verify all tests pass with zero `legacy` regressions and empty `state_coherence_issues()`.
