# Spec Delta

## ADDED Requirements

### Requirement: DailyOutgoingGiftResetAndPruning
The server SHALL serve only current-day outgoing friend-gift records and unreceived incoming friend-gift records in the `h5XGny0N` gift list, and SHALL prune prior-day outgoing records and already-received incoming records so friends become eligible to receive gifts again on the next day.

#### Scenario: Friends become giftable again on a new day
- **GIVEN** the player sent gifts to all accepted friends on day 1
- **WHEN** the player logs in or refreshes the friends list on day 2
- **THEN** `h5XGny0N` omits day 1's outgoing gift rows
- **AND** all accepted friends are eligible to receive gifts again in the Send screen

#### Scenario: Same-day sends remain hidden and deduplicated
- **GIVEN** the player sent a gift to a friend earlier on the current day
- **WHEN** the player refreshes the friends list or retries sending to that friend on the same day
- **THEN** `h5XGny0N` includes today's outgoing row for that friend
- **AND** retrying the send does not create duplicate receipts or duplicate quest/trophy progress

#### Scenario: Claimed incoming gifts are omitted after receipt
- **GIVEN** the player receives an incoming gift via `GiftUpdateRequest`
- **WHEN** the claim succeeds and subsequent login or friend-list responses are built
- **THEN** the reward is granted once and the claimed receipt is pruned from `h5XGny0N`
- **AND** retrying the same receipt ID does not grant the reward a second time

### Requirement: AlignedGiftResetDay
The server SHALL determine the current gift day using the campaign's local timezone in iOS replay mode (matching daily quests and friend suggestions) and UTC in legacy mode.

#### Scenario: Campaign local midnight resets gifts in iOS replay mode
- **GIVEN** an iOS replay campaign anchored in a non-UTC timezone
- **WHEN** the clock crosses midnight in the campaign's local timezone
- **THEN** the gift day advances at the same local midnight boundary as daily quests
- **AND** prior-day outgoing send records are excluded from `h5XGny0N`

### Requirement: ProactiveDailyFriendGifts
The server SHALL proactively issue one unreceived incoming gift per accepted friend per day matching the player's preferred gift (`profile.gift_id`, defaulting to `INITIAL_GIFT_ID`) during write-capable daily synchronization or login commands, without mutating state during read-only projections or frozen mode.

#### Scenario: Accepted friends send daily gifts on login
- **GIVEN** the player has accepted friends and has not yet received today's proactive gifts
- **WHEN** a write-capable login or daily synchronization command runs on a new day
- **THEN** one unreceived incoming gift receipt per accepted friend is created with the player's preferred gift reward
- **AND** the receipts appear in `h5XGny0N` ready to claim in the Receive screen

#### Scenario: Sending to a friend who already gifted today does not duplicate incoming gifts
- **GIVEN** an accepted friend already issued a proactive incoming gift to the player today
- **WHEN** the player sends a gift to that friend on the same day
- **THEN** the outgoing send receipt and quest/trophy progress are recorded
- **AND** no second incoming gift from that friend is created for the same day

#### Scenario: Newly accepted friend reciprocates once when gifted mid-day
- **GIVEN** daily proactive gifts already ran earlier today and the player subsequently accepts a new friend
- **WHEN** the player sends a gift to that newly accepted friend on the same day
- **THEN** that friend issues one reciprocal incoming gift for today
- **AND** retrying the send on the same day does not issue another incoming gift

#### Scenario: Frozen mode and read-only queries do not issue proactive gifts
- **GIVEN** the player state is frozen or a read-only projection is evaluated
- **WHEN** gift or friend state is projected
- **THEN** no new incoming gifts are created or persisted

### Requirement: DeterministicFriendGiftPreferences
The server SHALL expose a valid gift master ID in each friend's `Utx8P1Qo` field drawn deterministically from the gift catalogue, honoring an explicit per-friend override when configured in `friends.yaml`, rather than assigning the same hardcoded gift to every friend.

#### Scenario: Generated and curated friends advertise valid varied preferences
- **GIVEN** a friend catalogue containing multiple friends without explicit gift overrides
- **WHEN** the server builds friend list rows
- **THEN** every friend's `Utx8P1Qo` is a valid gift master ID from the gift catalogue
- **AND** the assignment is deterministic across requests and varies across friends

#### Scenario: Curated friend YAML override is preserved
- **GIVEN** a curated friend in `friends.yaml` specifies a valid `gift_id`
- **WHEN** the server builds that friend's list row
- **THEN** `Utx8P1Qo` matches the configured `gift_id`
- **AND** an invalid `gift_id` in `friends.yaml` fails validation loudly
