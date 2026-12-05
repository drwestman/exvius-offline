# Proposal

## Why

Under `ios-revival`, Arena party equipment edits are silently dropped (`unit-equip: skipped unsupported party type xBi3L6yR='2'`) and selecting a non-default Arena party (e.g., Party 2 via `CN92arJK.igrz05CY="1"`) snaps back to Party 1 when choosing an opponent. Players cannot maintain independent Arena loadouts or reliably fight with any Arena party other than the active Normal Party.

## What Changes

- Support Arena party type `xBi3L6yR="2"` in `UnitEquipRequest` (`pB3st6Tg` / `Er92Kdhm`) under `ios-revival`, persisting independent per-`(deck_id, unit_instance_id)` Arena loadouts under `party.arena_deck_loadouts` (supporting `;`-delimited multi-deck payloads and Brave Shift forms).
- Persist the Arena active deck selector (`CN92arJK.igrz05CY`, valid deck id or `"-1"`) in `PartyDeckEditRequest` (`TS5Dx9aZ`) under `ios-revival`, project it in `8PEB5o7G` (`UserActualInfoResponse`), and resolve Arena battle parties from it in `exvius_arena._party()` (falling back to `party.active_deck` when `"-1"` or unset).
- Project Arena equipment list 2 (`IqkX0gV1`) per-deck from `party.arena_deck_loadouts` under `ios-revival` via `arena_equip_rows`, and include `IqkX0gV1` in `Player.groups()` for `ios-revival` (while keeping `IqkX0gV1` suppressed on `TS5Dx9aZ` replies).
- Include `party.arena_deck_loadouts` in `owned_equipment_counts`, `owned_materia_counts`, `MBPCGT84`/`rL81fVUI` reconciliation, shop-sale/crafting worn-item protection, and `state_coherence_issues()` validation.
- Keep `legacy` profile behavior untouched.

## Capabilities

### New Capabilities

### Modified Capabilities
- `ios-server`: Extend `ManagePartyEditAndEquipPersistence` to persist independent per-deck Arena equipment (`xBi3L6yR="2"` / `party.arena_deck_loadouts`), persist and project the Arena active deck (`igrz05CY`), project per-deck `IqkX0gV1` rows, and include Arena worn gear/materia in ownership accounting and shop/craft protection.

## Impact

- `source/server/revival_party_domain.py`: `PARTY_KIND_MAP`, Arena loadout resolution, `owned_equipment_counts`, `owned_materia_counts`, worn-count accounting.
- `source/server/revival_party_commands.py`: `MultiDeckWireLoadoutParser`, `OwnershipValidator`, `PerDeckLoadoutStore`, `apply_party_deck_edit` (`igrz05CY` handling).
- `source/server/revival_party_projections.py`: per-deck Arena `IqkX0gV1` projection helper.
- `source/server/player_state.py`: `Player.groups()` (`8PEB5o7G.igrz05CY`, `IqkX0gV1` under `ios-revival`), `arena_equip_rows()`, `state_coherence_issues()`.
- `source/server/exvius_arena.py`: `_party()` resolving `arena_active_deck` when set.
- `source/exvius/test_ios_party_equipment.py` and `source/exvius/test_ios_arena.py`: update unsupported-`xBi3L6yR` fixture from `'2'` to an unsupported kind (e.g., `'99'`) and add Arena equipment/deck persistence and battle-party tests.
