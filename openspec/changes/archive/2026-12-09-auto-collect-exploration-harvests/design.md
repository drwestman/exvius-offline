# Design

## Context

See `proposal.md` for motivation. Currently, `source/server/revival_battle_updates.py` handles exploration collection points in two phases:

1. **`prepare()`**: For live-campaign exploration missions (`Y4VoF8yu == '2'`), rolls one reward per collection point from `source/server/content/upstream/collection_points.json`, stores the map in `attempt['ios_update']['collection']`, and emits `vM21k0do` (`HarvestDetailInfoResponse`) to the client.
2. **`settle()`**: When `attempt['status'] == 'completed'` and `attempt['normal_rewards_recorded']` is true, computes `earned` (a `Counter` of `(kind, id) -> count` across all values in `facts['collection']`), intersects it with client-reported items in `09HRWXDf` (`COLLECTION` channels `EWmQy52k`, `XMgu7qE0`, `1Z2TD5ai`, `7rA9WGQe`), credits the resulting grants, saves `facts['collection_settled'] = True` and `facts['collected']`, and projects them onto the outgoing `09HRWXDf` response.

## Goals / Non-Goals

**Goals:**
- Always-on auto-collection of all pre-rolled collection point items on exploration clear (`attempt.get('cleared') is True`) across all live campaigns (both iOS-revival-updated and non-updated).
- Zero client-side patches or platform-specific automation; works identically for iOS and Android clients.
- Preserve exact existing reported-only behavior on non-clear exits (`cleared=False`) and exact retry idempotency.

**Non-Goals:**
- Adding a user-facing toggle or configuration setting (confirmed always-on).
- Auto-collecting one-time field treasure chests (`source/server/exvius_field_treasures.py`).
- Modifying client UI to hide or visually trigger sparkles mid-map.
- Wiring `source/server/content/field_harvests.json` into `prepare()`.

## Decisions

### 1. Settle directly from `earned` when `attempt.get('cleared') is True`
- **Choice**: In `revival_battle_updates.settle()`, when `not already_collection` and `attempt.get('cleared') is True`, build `grants` for each `kind` in `COLLECTION` directly from `earned` (all `(k, iid)` where `k == kind` and `count > 0`) instead of intersecting with client-reported `09HRWXDf` channels. When `cleared` is not `True`, keep the existing client-reported intersection logic.
- **Rationale**: `earned` is already the authoritative, pre-rolled upper bound for every collection point in the exploration. Crediting `earned` directly when `cleared is True` automatically grants missed sparkles while guaranteeing that manually tapped sparkles are never double-counted.
- **Alternatives considered**:
  - *Client-side hook / auto-walk*: Requires platform-specific Frida hooks or input automation and risks client instability.
  - *Auto-collect on any completed exit (including `cleared=False`)*: Would allow entering an exploration and immediately walking back out the entrance for free infinite harvests.

### 2. Keep `collection_enabled(player)` scope unchanged
- **Choice**: Apply auto-collect on clear to all live campaigns where `collection_enabled(player)` is true, rather than gating behind `enabled(player)` (`ios_revival_update`).
- **Rationale**: Collection point rolling and settlement already run for all live campaigns; keeping auto-collect at the same scope avoids inconsistent behavior between updated and non-updated saves.

### 3. Deterministic channel projection order
- **Choice**: Iterate `COLLECTION.items()` and collect matching `(k, iid), count` entries from `earned` into `collected` using the same `{'kind': k, 'id': iid, 'count': count}` shape so `_project_collection()` writes valid `kind:id:count` CSV strings to `09HRWXDf`.
- **Rationale**: Preserves exact wire format expected by `MissionResultResponse` and existing retry reprojection via `facts['collected']`.

## Risks / Trade-offs

- **Visual mismatch mid-map** → Sparkles remain visible on the exploration map until the player taps them or finishes the map, and untouched items only appear on the Mission Result screen. Acceptable trade-off for a zero-client-mod server solution.
- **Malformed request JSON on clear** → Currently `settle()` parses `plaintext` before computing `earned`; when `cleared is True`, collection settlement does not strictly need `result` from `plaintext`, though keeping the existing parse guard preserves consistent malformed-packet rejection across both branches.
- **Uncovered exploration maps** → Only the 135 explorations present in `collection_points.json` have pre-rolled collection points; explorations with empty `facts['collection']` naturally settle zero collection items without error.
