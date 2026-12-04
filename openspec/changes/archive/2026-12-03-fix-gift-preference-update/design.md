# Design

## Context

See `proposal.md` for motivation and root cause.

`UpdateUserInfoRequest` (`ey8mupb4`) serializes group `MZzST52W` with `9qh17ZUf` (handle name), `Wk1v6upb` (message), and `Utx8P1Qo` (selected gift master ID via `JsonNode::addParam<int>`). Currently `source/server/exvius_actions.py::update_profile` reads only `9qh17ZUf` and `Wk1v6upb`, then calls `_refresh(spec)`, causing `PlayerState.apply_to_reply` to emit `3oU9Ktb7` with `Utx8P1Qo = str(prof.get("gift_id") or 10)`.

Meanwhile, `source/server/exvius_gifts.py` already provides `gift_masters()` (loaded from `source/server/content/gifts.json`) and `sync_daily_friend_gifts()` already reads `player.data["profile"]["gift_id"]`. `source/server/exvius_actions_shops.py::gift_update` also already writes `int(selected)` to `player.data["profile"]["gift_id"]`.

## Goals / Non-Goals

**Goals:**
- Handle `MZzST52W.Utx8P1Qo` in `exvius_actions.update_profile` using the single source of truth for valid gift IDs (`exvius_gifts.gift_masters()`).
- Accept both `int` and `str` wire representations of `Utx8P1Qo` (excluding `bool`) while ignoring omitted or invalid values without breaking handle/message updates.
- Ensure the updated `profile.gift_id` is marked dirty, persisted, and projected in `3oU9Ktb7.Utx8P1Qo`.

**Non-Goals:**
- Changing `GiftUpdateRequest` (`9KN5rcwj`) semantics or `content/gifts.json`.
- Changing how `PlayerState._team_row()` formats `Utx8P1Qo` (it already reads `prof.get("gift_id") or 10`).
- Modifying client binaries or Frida hooks.

## Decisions

### 1. Centralize preferred-gift validation and mutation in `exvius_gifts`
- **Decision**: Add `resolve_preferred_gift(raw_gift, *, fallback=None, require_fn=None) -> str | None` and `set_preferred_gift(player, raw_gift, *, fallback=None, require_fn=None) -> str | None` in `source/server/exvius_gifts.py`. Both accept `isinstance(raw_gift, (int, str)) and not isinstance(raw_gift, bool)` and validate `str(raw_gift)` against `gift_masters()`. `exvius_actions.update_profile()` calls `set_preferred_gift(player, row.get('Utx8P1Qo'))` (lenient mode: ignores omitted/invalid values and frozen players), while `exvius_actions_shops.gift_update()` reuses `resolve_preferred_gift(..., fallback=..., require_fn=_require)` and `set_preferred_gift(State.player, selected)` (strict mode).
- **Rationale**:
  - Keeps gift-preference validation and `profile.gift_id` mutation in a single domain home (`exvius_gifts.py`) instead of duplicating it across `exvius_actions.py` and `exvius_actions_shops.py`.
  - Reuses `gift_masters()` from `content/gifts.json` as the single source of truth.
  - Matches `update_profile`'s existing defensive validation pattern for `name` and `message` (ignoring missing or invalid fields rather than raising an error, so name/message-only updates that omit `Utx8P1Qo` or send `0` preserve the current gift preference).
  - Explicitly rejects `bool` (`not isinstance(raw_gift, bool)`) so Python's `bool <: int` subclassing cannot coerce `True`/`False`.
- **Alternatives considered**: Raising an error on invalid `Utx8P1Qo` in `update_profile` (inconsistent with `update_profile`'s handling of `name`/`message`, and risky if any client screen sends `0` when editing only profile text); keeping inline validation duplicated in `exvius_actions.py` (violates SRP).

### 2. No extra reply group overrides needed
- **Decision**: Rely on the existing `_refresh(spec)` -> `apply_to_reply` -> `_team_row()` path to emit `3oU9Ktb7` with the updated `Utx8P1Qo`.
- **Rationale**: `update_profile` already triggers `_refresh(spec)` and `apply_to_reply` already projects `3oU9Ktb7` from `player.data['profile']['gift_id']`. No additional wire plumbing is required.

## Risks / Trade-offs

- **[Client sending `Utx8P1Qo` as string vs int]** -> Accepting `isinstance(raw_gift, (int, str)) and not isinstance(raw_gift, bool)` and normalizing via `str(raw_gift)` for catalogue lookup and `int(raw_gift)` for storage handles both wire shapes identically.
- **[Import coupling between `exvius_actions` and `exvius_gifts`]** -> `exvius_gifts` has zero imports from `exvius_actions`, so importing `set_preferred_gift` from `exvius_gifts` inside `update_profile` (matching `serve_actions`) keeps module boundaries clean and avoids circular imports.
