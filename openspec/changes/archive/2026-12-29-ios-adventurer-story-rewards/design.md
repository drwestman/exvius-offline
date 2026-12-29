# Design

## Context

See `proposal.md` for motivation and `specs/ios-server/spec.md` for behavioral requirements. Key verified constraints:
- `source/server/content/adventurer_story.json` contains 4 seasons (`1` Lapis, `2` Paladia, `3` Farplane, `4` Levonia) with 143 total milestones, of which **40 unique missions** carry non-empty `materials` arrays (111 `kind: 20` awakening-material rows and 13 `kind: 30` Gil rows with `id: "0"`: 29 in Season 1, 4 in Season 2, 3 in Season 3, 4 in Season 4). Unit recruitment and free event units are already handled by `story_reward_repairs.json` and `revival_free_event_units.py`.
- `player_state.py` stores completed story mission IDs as strings in `data['progress']['cleared_missions']` (populated on mission clear via `record_mission_clear()` and persisted by battle settlement).
- `revival_mail_commands.py` provides the Open/Closed `MailChannel` protocol (`DEFAULT_CHANNELS`) with atomic single-save rollback on `InitializeRequest` (`75fYdNxq`) and `RoutineHomeUpdateRequest` (`Daud71Hn`).
- Existing numeric mail ID bands: `900...` (daily login/emblems), `910...`/`920...`/`930...` (catch-up), `939...`–`940...` (`revival_mail_rewards`), `950...` (annual holiday gifts), `9800...` (`free_event_units`). The `960000000000` band (`960000000000 + int(mission_id)`, spanning `960001110103`..`960014034804`) is unused and strictly disjoint.

## Goals / Non-Goals

**Goals:**
- Deliver all 40 awakening-material milestone bundles from `content/adventurer_story.json` on `ios-revival` whenever their story mission is cleared (both newly cleared and retroactively on login/home sync for existing saves).
- Keep all policy, receipt validation, and catalogue parsing in a pure stdlib-only module (`source/server/revival_adventurer_story.py`) with immutable CQRS read models and zero engine imports in diagnostics.
- Maintain atomic rollback across all mail channels and zero-migration backwards compatibility with existing v1 saves.

**Non-Goals:**
- Implementing Android's custom WebView Adventurer Story tracker UI (`portrait_sources` is ignored by stock iOS).
- Re-delivering unit recruitments already covered by `story_reward_repairs.json` or `free_event_units.json`.
- Mutating `source/server/content/adventurer_story.json` or changing `legacy` profile behavior.

## Decisions

### 1. Dedicated pure policy module `source/server/revival_adventurer_story.py`
- **Decision**:
  - Create a pure stdlib-only module `source/server/revival_adventurer_story.py` owning:
    - `@dataclass(frozen=True) class StoryMilestoneEntry`: immutable value object with `mission: str`, `quest: str`, `season_id: int`, `season_name: str`, `mail_id: str`, `materials: tuple[tuple[int, int, int], ...]`.
    - Constants: `RECEIPTS_KEY = 'exvius_adventurer_story_rewards'`, `MAIL_ID_BASE = 960000000000`, `TITLE_PREFIX = 'Adventurer Story: '`, `ICON_TYPE = 2`, `ATTACH_TYPE = 1`.
    - `catalogue(*, path: Path | None = None) -> tuple[StoryMilestoneEntry, ...]`: reads `content/adventurer_story.json` (`@lru_cache(maxsize=1)` for the default path; direct read when `path` is injected), validates top-level `seasons` list, extracts every milestone with non-empty `materials`, validates canonical positive numeric `mission` IDs (unique across all material milestones), non-empty `quest` strings, positive integer `(kind, int(id), count)` material triples (allowing canonical non-negative `id: "0"` for currency kinds `30`/`9990`), and computes deterministic `mail_id = str(MAIL_ID_BASE + int(mission))`.
    - `read_receipts(data) -> dict[str, bool]`: validates `data.get('exvius_adventurer_story_rewards')` independently of `ios_mail_rewards`; returns `{}` when absent, or requires a `dict` mapping canonical positive numeric mission ID strings to strict `bool` (`type(v) is bool`).
    - `is_enabled(data) -> bool`: reads `revival_mail_rewards.read_state(data)`; returns `False` when uninitialized, else `state['settings'].get('adventurer_story_rewards', True)`.
    - `plan(data, *, entries: tuple[StoryMilestoneEntry, ...] | None = None) -> tuple[StoryMilestoneEntry, ...]`: validates `read_receipts(data)` first, checks `read_anchor(data)` and `is_enabled(data)`, reads `cleared = {str(m) for m in (data.get('progress') or {}).get('cleared_missions') or []}`, and returns every entry whose `entry.mission in cleared` and `not receipts.get(entry.mission)`.
- **Rationale**: Mirrors `revival_free_event_units.py` cleanly (SRP, ISP, DIP, immutable read models), validates only cleared undelivered milestones, and keeps unit tests fast and decoupled via injectable `path`/`entries`.
- **Alternative considered**: Embedding awakening material grants inside `story_reward_repairs.json` or `player_state.py` first-clear loot — rejected because `story_reward_repairs.json` is upstream-owned, mutating `player_state.py` would affect `legacy` and lack retroactive delivery for already-cleared saves, and Mailbox delivery gives stock iOS players clear visibility ("Adventurer Story: <quest>") with atomic receipt tracking.

### 2. Optional `adventurer_story_rewards` setting in `ios_mail_rewards.settings`
- **Decision**: Add `'adventurer_story_rewards'` to `OPTIONAL_SETTINGS` in `source/server/revival_mail_rewards.py`, record `'adventurer_story_rewards': env.get('EXVIUS_ADVENTURER_STORY_REWARDS', '1') == '1'` in `initialize()`, and validate `type(...) is bool` when present. Existing v1 saves omitting the key load immutably as enabled (`True`) with no backfill writes.
- **Rationale**: Consistent with `free_event_units` and `holiday_gifts`; lets synthetic tests opt out explicitly when testing unrelated mail counts.

### 3. `AdventurerStoryChannel` in `revival_mail_commands.py` + post-clear synchronization
- **Decision**:
  - Implement `AdventurerStoryChannel` in `source/server/revival_mail_commands.py` and append it to `DEFAULT_CHANNELS`:
    - `plan(data, now)` delegates to `revival_adventurer_story.plan(data, entries=...)`.
    - `stage(candidate, grants, occupied, now)` validates every attachment in `grants` via `candidate._can_credit()` and `_mail_item_string()`, verifies `entry.mail_id not in occupied` (undelivered entries only, so unclaimed previously delivered milestone mails never block future syncs), delivers one Mailbox entry per milestone via `candidate.deliver_mail(TITLE_PREFIX + entry.quest, entry.materials, mail_id=entry.mail_id, message=f'Season {entry.season_id} ({entry.season_name}) story milestone awakening materials.', icon_type=ICON_TYPE, attach_type=ATTACH_TYPE, send_date=send_date)`, sets `receipts[entry.mission] = True`, adds `entry.mail_id` to `occupied`, and marks `candidate.dirty = True`.
  - Synchronize automatically on `InitializeRequest` (`75fYdNxq`) and `RoutineHomeUpdateRequest` (`Daud71Hn`) via `DEFAULT_CHANNELS`, AND trigger `synchronize(state, state_file, channels=(AdventurerStoryChannel(),))` on `ios-revival` after `MissionEndRequest` / battle-end settlement whenever `progress.cleared_missions` gained a milestone mission so players see the reward badge right after finishing a story stage instead of waiting for a home refresh.
  - Wire `revival_adventurer_story.read_receipts(data)` into `revival_mail_commands.receipt()` and `ios_server/queries.py:_saved()`, and `revival_adventurer_story.catalogue()` into `ios_server/queries.py:doctor()`.
- **Rationale**: Combines immediate post-stage responsiveness with guaranteed retroactive catch-up on login/home sync, while preserving strict read-only `MailListRequest` and single-save atomicity.

## Risks / Trade-offs

- **[Risk] A long-running existing iOS save that has already cleared Seasons 1–4 receives up to 40 Adventurer Story mails on its first login after upgrade** -> **Mitigation**: `MailTopScene` paginates at 100 rows per page (`_mail_list_response` slices 100/page), and all 40 deliveries commit in a single atomic `candidate.save()` without creating 40 separate disk writes.
- **[Risk] Post-battle settlement runs inside a reply pipeline where `State.player` is already being saved** -> **Mitigation**: Run `AdventurerStoryChannel` synchronization after battle settlement records `cleared_missions` under `STATE_LOCK` (same `synchronize()` atomic candidate pattern), or only when `player.mode == 'live'` and `STATE_PERSIST` is true, so failed saves never leave half-applied state.
- **[Risk] A synthetic test clearing `1110103` (Earth Shrine - Exit) expects zero new mailbox rows** -> **Mitigation**: Audit existing `test_ios_*.py` battle/mission tests that clear `1110103` and set `EXVIUS_ADVENTURER_STORY_REWARDS='0'` only in tests explicitly asserting an empty inbox unrelated to Adventurer Story, while adding dedicated enabled-by-default integration tests in `source/exvius/test_ios_adventurer_story.py`.
