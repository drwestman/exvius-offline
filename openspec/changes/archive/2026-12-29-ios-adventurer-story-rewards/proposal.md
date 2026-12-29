# Proposal

## Why

Upstream `Elvlin/exvius-offline` added `source/server/content/adventurer_story.json`, mapping 143 story-quest milestones across Seasons 1–4 (Lapis, Paladia, Farplane, Levonia), of which **40 milestones** grant awakening-material and Gil bundles (111 `kind: 20` awakening-material rows and 13 `kind: 30` Gil rows across 29 in Season 1, 4 in Season 2, 3 in Season 3, 4 in Season 4) with zero overlap against `story_reward_repairs.json`. Stock iOS does not ship Android's custom WebView Adventurer Story tracker, so iOS players currently never receive those 40 milestone bundles as they progress through the main story.

## What Changes

- **Add a pure Adventurer Story milestone policy module (`source/server/revival_adventurer_story.py`)**:
  - Load and validate the 40 material-bearing milestones from `source/server/content/adventurer_story.json` (`mission`, `quest`, season id/name, and non-empty `materials` rows with positive integer `kind`, `id`, `count`), returning immutable value objects without importing `player_state` or `capture_server`.
  - Validate durable per-mission receipts stored under `data['exvius_adventurer_story_rewards']` (`{mission_id: True}`), independently of `ios_mail_rewards`, failing visibly on malformed receipts without repairing or mutating save data.
  - Support explicit opt-out via saved campaign policy (`EXVIUS_ADVENTURER_STORY_REWARDS=0` at campaign initialization, defaulting to enabled and treating omitted key on existing v1 saves as enabled without mutating `ios_mail_rewards`).
- **Deliver cleared story milestone awakening materials to the iOS Mailbox atomically (`source/server/revival_mail_commands.py`, `source/server/ffbe_pipeline.py`)**:
  - Add an `AdventurerStoryChannel` implementing `MailChannel` in `revival_mail_commands.py` that compares `data['progress']['cleared_missions']` against the 40 material milestones and mails every newly cleared or retroactively already-cleared undelivered milestone once via deterministic non-colliding numeric `mail_id`s in the `960000000000` band (`960000000000 + int(mission_id)`), with title `"Adventurer Story: <quest>"` and all milestone material attachments.
  - Synchronize atomically on `InitializeRequest` (`75fYdNxq`), `RoutineHomeUpdateRequest` (`Daud71Hn`), and after story mission clear settlement (`BattleEndRequest` / mission-clear completion when a newly cleared mission matches a milestone), while keeping `MailListRequest` (`KQHpi0D7`), `status`, `doctor`, and `rotation` strictly read-only.
  - Validate attachments (`_can_credit` and `_mail_item_string`) and `mail_id` uniqueness against `occupied` before persisting, rolling back atomically on any failure.
- **Wire read-only diagnostics (`source/ios_server/queries.py`)**:
  - Validate `exvius_adventurer_story_rewards` receipts in `_saved()` and `content/adventurer_story.json` catalogue integrity in `doctor()` without engine imports.

## Capabilities

### New Capabilities

<!-- None: extends existing `ios-server` explicit reward mail synchronization and story reward delivery. -->

### Modified Capabilities

- `ios-server`: Add `DeliverAdventurerStoryMaterialMilestones` for the 40 awakening-material milestones in `content/adventurer_story.json`, and update `DeliverIosRewardMailExplicitly` and `PreserveRewardMailIdentity` to cover atomic Mailbox synchronization, retroactive delivery for already-cleared story missions, durable per-mission receipts, and read-only diagnostics.

## Impact

- **`main`-owned server modules**: `source/server/revival_adventurer_story.py` (new), `source/server/revival_mail_rewards.py`, `source/server/revival_mail_commands.py`, `source/server/ffbe_pipeline.py`.
- **`main`-owned iOS diagnostics**: `source/ios_server/queries.py`.
- **Upstream files untouched**: `source/server/content/adventurer_story.json`, `source/server/content/story_reward_repairs.json`.
- **Verification surface**: Synthetic unit and integration tests in `source/exvius/test_ios_adventurer_story.py` (new) and `source/exvius/test_ios_mail_rewards.py`.
