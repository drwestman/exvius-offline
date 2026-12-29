# Tasks

## 1. Pure Adventurer Story Milestone Policy (`source/server/`)

- [x] 1.1 Create `source/server/revival_adventurer_story.py` (pure stdlib-only, no `player_state`/`capture_server` imports) implementing immutable `StoryMilestoneEntry`, `RECEIPTS_KEY = 'exvius_adventurer_story_rewards'`, `MAIL_ID_BASE = 960000000000`, `catalogue(*, path=None)` (loading and validating all 40 awakening-material milestones from `content/adventurer_story.json` with deterministic `960000000000 + int(mission)` IDs), `read_receipts(data)`, `is_enabled(data)`, and `plan(data, *, entries=None)` filtering by `data['progress']['cleared_missions']`; add unit tests in `source/exvius/test_ios_adventurer_story.py` covering all 40 production milestones (29/4/3/4 across Seasons 1–4), uncleared exclusion, duplicate-mission/malformed-catalogue rejection, and malformed receipt rejection
- [x] 1.2 Add `'adventurer_story_rewards'` to `OPTIONAL_SETTINGS` in `source/server/revival_mail_rewards.py` (initialized from `EXVIUS_ADVENTURER_STORY_REWARDS`, defaulting to `True`, treating omitted key on existing v1 saves as enabled without backfill writes), and verify v1 backwards compatibility and opt-out behavior in `source/exvius/test_ios_adventurer_story.py` and `source/exvius/test_ios_mail_rewards.py`

## 2. Explicit Mailbox Channel, Post-Clear Sync, & Read-Only Diagnostics (`source/server/`, `source/ios_server/`)

- [x] 2.1 Add `AdventurerStoryChannel` to `DEFAULT_CHANNELS` in `source/server/revival_mail_commands.py` (validating all material attachments via `_can_credit()` / `_mail_item_string()`, checking `entry.mail_id not in occupied` for undelivered grants, delivering `"Adventurer Story: <quest>"` mails atomically, recording `exvius_adventurer_story_rewards[mission] = True`, and validating receipts in `receipt()`), and wire post-story-clear synchronization in `source/server/ffbe_pipeline.py` on `ios-revival` so newly cleared story milestones deliver immediately under `STATE_LOCK`
- [x] 2.2 Wire `revival_adventurer_story.read_receipts(data)` into `source/ios_server/queries.py:_saved()` and `revival_adventurer_story.catalogue()` into `doctor()` without importing engine state loaders, and add synthetic integration tests in `source/exvius/test_ios_adventurer_story.py` covering newly cleared mission delivery, retroactive multi-milestone delivery on login/home sync, claim/delete/reload idempotency, unclaimed mail coexistence, rollback on invalid attachment/collision/save failure, disabled/frozen/ephemeral refusal, and strictly read-only `MailListRequest`/`status`/`doctor`/`rotation`

## 3. Cross-Suite Integration Verification

- [x] 3.1 Run the synthetic iOS Adventurer Story, mail, battle, and server test suites (`test_ios_adventurer_story.py`, `test_ios_mail_rewards.py`, `test_ios_map_quests.py`, `test_ios_server.py`, `test_ios_hosting.py`) and confirm zero regressions and zero edits to `source/server/content/adventurer_story.json`
- [x] 3.2 Run `openspec validate ios-adventurer-story-rewards` and verify all planning and spec checks pass
