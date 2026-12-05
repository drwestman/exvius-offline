# Design

## Context

See [proposal.md](proposal.md) for motivation. Under `ios-revival`, Normal Party loadouts follow a CQRS split across `revival_party_domain.py` (pure rules), `revival_party_commands.py` (write side), and `revival_party_projections.py` (read-only projections), while `legacy` remains untouched.

Live client logs confirmed two wire facts for Arena:
1. `UnitEquipRequest` (`pB3st6Tg` / `Er92Kdhm`) sends `"xBi3L6yR": "2"` with `r21y0YzS` deck IDs for Arena equipment edits, while the client reads Arena equipment list 2 from response tag `IqkX0gV1`.
2. Selecting Party 2 in Arena sends `PartyDeckEditRequest` (`TS5Dx9aZ`) with `CN92arJK[0]` containing `"xBi3L6yR": "2"`, `"r21y0YzS": "0"` (Normal active deck unchanged), and `"igrz05CY": "1"` (Arena active deck), alongside the shared `5Eb0Rig6` deck list (`0..9`). `RbMatchingRequest` (`DgG4Cy0F`) and `RbStartRequest` (`eHY7X8Nn`) carry no deck ID and rely on `8PEB5o7G.igrz05CY` and server state.

## Goals / Non-Goals

**Goals:**
- Persist independent per-`(deck_id, unit_instance_id)` Arena loadouts under `party.arena_deck_loadouts` on `ios-revival`.
- Persist and project the Arena active deck selector (`igrz05CY`) under `party.arena_active_deck` and resolve Arena battle parties from it.
- Project per-deck `IqkX0gV1` rows from `party.arena_deck_loadouts` in `Player.groups()` (for `ios-revival`), `pB3st6Tg`, and Arena endpoints while keeping `IqkX0gV1` suppressed on `TS5Dx9aZ`.
- Include Arena worn equipment and materia in ownership counts, `MBPCGT84`/`rL81fVUI` reconciliation, shop sale/craft protection, and `state_coherence_issues()`.

**Non-Goals:**
- Changing `legacy` profile behavior or `harness/server_regression.py` golden replays.
- Modeling separate Colosseum equipment lists or Arena-only deck lists (Arena shares `5Eb0Rig6` decks `0..9`).
- Rewriting `exvius_arena.py` matchmaking, scoring, or ladder mechanics beyond resolving the active Arena party.

## Decisions

### 1. Map `xBi3L6yR="2"` to an explicit Arena party kind (`"2"`)
- **Decision**: Add `'2': '2'` to `PARTY_KIND_MAP` in `revival_party_domain.py`.
- **Rationale**: Keeps wire parsing unified in `MultiDeckWireLoadoutParser` (including `;`-delimited multi-deck `r21y0YzS`, Brave Shift `|`, vision cards, skins, and `OwnershipValidator`).
- **Deck lookup**: For `party_kind == '2'`, `_read_party_view` reads deck IDs from `player.data['party']['decks']` (the shared `0..9` decks) and active deck from `arena_active_deck` (falling back to `party['active_deck']`), rather than creating a separate `party.special['2']` deck list.
- **Alternative considered**: Storing Arena inside `party.special['2']` with cloned decks. Rejected because live `TS5Dx9aZ` payloads send `5Eb0Rig6` (shared normal decks) with `xBi3L6yR="2"`.

### 2. Store Arena equipment in `party.arena_deck_loadouts` (per-deck, independent of Normal Party)
- **Decision**: Add `party['arena_deck_loadouts']` with the same `{deck_id: {unit_instance_id: loadout_dict}}` shape as `party['deck_loadouts']`.
- **Rationale**: Matches Normal Party Track B's data model, allows Arena Party 1 and Party 2 to equip the same unit differently, and never mutates `party.deck_loadouts` or `roster` entries.
- **Fallback behavior for untouched Arena saves**:
  - When `party.arena_deck_loadouts` is absent (pre-existing save before any Arena equipment edit), `arena_equip_rows()` projects existing single-row-per-unit active-deck rows (or per-deck fallback) cleanly so existing saves open without empty/corrupt rows.
  - Once `party.arena_deck_loadouts` exists, `PerDeckLoadoutStore` initializes decks without clobbering Normal Party, and `IqkX0gV1` projects strictly per-`(deck_id, unit_id)` from `arena_deck_loadouts` (with `fallback_to_unit=False` for entries in `arena_deck_loadouts` so unequipping in Arena stays unequipped).
- **Alternative considered**: Single per-unit Arena override map (`party.special['2'].loadouts`). Rejected because the user confirmed per-deck Arena equipment is desired and GL's `UnitEquipResponse` rows carry `r21y0YzS`.

### 3. Persist `CN92arJK.igrz05CY` as `party.arena_active_deck`
- **Decision**: In `apply_party_deck_edit` (`revival_party_commands.py`), whenever `CN92arJK[0]` includes `igrz05CY` with value `"-1"` or a valid deck ID in `party['decks']`, persist it in `party['arena_active_deck']`. When `xBi3L6yR == "2"`, do not treat `party_kind == '2'` as a 6-slot special party (Arena decks are 5-slot shared `5Eb0Rig6` decks).
- **Projection & battle resolution**:
  - `Player.groups()` emits `"igrz05CY": str(party.get("arena_active_deck", "-1"))` in `8PEB5o7G` under `ios-revival` (defaulting to `"-1"` when unset).
  - `exvius_arena._party()` resolves `arena_active_deck` when it names a valid deck in `party['decks']`, otherwise falls back to `party['active_deck']`.
- **Alternative considered**: Suppressing `8PEB5o7G` on `DgG4Cy0F` without persisting `igrz05CY`. Rejected because live logs proved the client explicitly sends `igrz05CY` in `TS5Dx9aZ` before `DgG4Cy0F`, and `RbStartRequest`/`RbEndRequest` must know the real Arena deck so `_results()` validates Party 2's units.

### 4. Include `IqkX0gV1` in `Player.groups()` under `ios-revival`
- **Decision**: Emit `"IqkX0gV1": self.arena_equip_rows()` in `Player.groups()` when `current_profile().name == 'ios-revival'`, while keeping `IqkX0gV1` in `_UNIT_AND_EQUIP_REBUILD_TAGS` (so `TS5Dx9aZ` omits it and `pB3st6Tg` / login `X07iYtp5` include it).
- **Rationale**: Ensures `UnitEquipResponse` (`pB3st6Tg`) immediately confirms saved Arena loadouts to the client and login refreshes restore them across restarts without breaking the Manage Party exit chain.

### 5. Count Arena worn gear in ownership and shop-sale protection
- **Decision**: Extend `owned_equipment_counts`, `owned_materia_counts`, and simultaneous worn-count helpers in `revival_party_domain.py` to scan `party.arena_deck_loadouts` alongside `party.deck_loadouts` and special-party loadouts.
- **Rationale**: Prevents `item_sell` / crafting from selling gear worn by an Arena party and keeps `MBPCGT84` / `rL81fVUI` reconciled.

## Risks / Trade-offs

- **Risk: Pre-existing `ios-revival` tests expect `xBi3L6yR="2"` to be rejected as unsupported** -> **Mitigation**: Update the unsupported-party-type fixture in `source/exvius/test_ios_party_equipment.py` from `'2'` to `'99'` and replace the old single-row `IqkX0gV1` assertion with per-deck Arena assertions where appropriate.
- **Risk: `IqkX0gV1` in `Player.groups()` could affect `legacy` golden replays** -> **Mitigation**: Gate `IqkX0gV1` in `Player.groups()` and `igrz05CY` persistence strictly on `current_profile().name == 'ios-revival'`.
- **Risk: Unequipping all gear in Arena could silently fall back to Normal Party `roster` gear** -> **Mitigation**: Project `arena_deck_loadouts` entries with `fallback_to_unit=False` once initialized, mirroring `resolve_normal_deck_unit_loadouts` semantics.
