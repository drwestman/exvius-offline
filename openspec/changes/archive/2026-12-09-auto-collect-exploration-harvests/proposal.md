# Proposal

## Why

In exploration maps, players currently have to walk around every corner of the map and manually tap each sparkly collection point to receive its materials. Because the server already pre-rolls and records every collection point reward at mission start, automatically granting all rolled collection items upon clearing an exploration removes tedious backtracking without requiring any client modifications.

## What Changes

- Automatically grant all pre-rolled exploration collection point rewards when an exploration mission is settled with `cleared=True`, regardless of whether the client reported touching each sparkle on the map.
- Preserve existing client-reported-only collection settlement when an exploration ends without clearing (e.g., walking out early).
- Keep the behavior always-on for all live campaigns with no new toggle or configuration required, while preserving existing retry idempotency and avoiding double-counting when players manually tap some sparkles before clearing.
- Add regression tests covering clear with zero reported sparkles, clear with partial reported sparkles, early exit without clear, and retry idempotency.

## Capabilities

### New Capabilities

_(None)_

### Modified Capabilities

- `battle`: Add requirement that clearing an exploration mission automatically settles and projects all pre-rolled collection point rewards for that run once, while non-clear exits retain reported-only settlement.

## Impact

- **Server code**: `source/server/revival_battle_updates.py` (`settle`)
- **Tests**: `source/exvius/test_ios_update_commands.py`
- **APIs / Wire format**: Uses existing `09HRWXDf` collection channels (`EWmQy52k`, `XMgu7qE0`, `1Z2TD5ai`, `7rA9WGQe`) and `attempt['ios_update']` receipt fields; no schema or client changes required.
- **Out of scope**: One-time treasure chests (`source/server/exvius_field_treasures.py`) and unwired exploration datasets (`source/server/content/field_harvests.json`).
