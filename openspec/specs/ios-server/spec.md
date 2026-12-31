# Native iOS Server Foundation

## Purpose

This specification covers the profile/calendar foundation, replay-aware summons,
events, exchanges, friends, arena, reward mail, daily economy, quest trust, replay notices,
pinned exploration encounters and rare quest loot,
complete registered native-table preparation, managed-pack installation,
opt-in engine delivery, native gameplay hosting and independent hello-only connectivity of
[plans/IOS_SERVER_SOLID_CQRS_PLAN.md](../../../plans/IOS_SERVER_SOLID_CQRS_PLAN.md).
Physical iPhone gameplay acceptance remains pending. Reference commit:
`47a13c084f42cf1b83b53173d0c21065c78fc2de`.

Selective later capabilities carry their own `d6e8858` provenance under the
[update implementation ledger](../../../plans/IOS_REVIVAL_UPDATE_IMPLEMENTATION.md).
The ledger identifies unfinished upstream capabilities; this pin is not a
full-parity claim.

## Requirements

### Requirement: SelectImmutableEngineProfile

The engine SHALL select `legacy` or `ios-revival` before binding engine modules.
Existing LocalGame entrypoints SHALL select legacy. A bound interpreter SHALL
reject switching profiles. Both profiles SHALL retain the canonical handler,
cipher, save format, and corruption-preservation behavior.

#### Scenario: Reject profile mixing

- **GIVEN** an interpreter bound to one engine profile
- **WHEN** a caller selects the other profile
- **THEN** selection fails before rebinding any paths or loading another campaign.

### Requirement: IsolateIosRuntime

The iOS adapter SHALL use separate shared content and private runtime trees.
It SHALL accept prepared host data and managed static/native layouts, use private
state and runtime policies, and hold an exclusive instance lock while initialized.
Initialization failure SHALL release the lock.

#### Scenario: Reuse data without importing its campaign

- **GIVEN** prepared content containing an unrelated save
- **WHEN** an iOS campaign initializes
- **THEN** content and the unrelated save remain unchanged
- **AND** the new campaign is stored under the private runtime root.

### Requirement: KeepDiagnosticsReadOnly

Doctor, status, rotation, verify-data, plan-data and verify-packs SHALL neither
import the engine state loader nor create files, initialize campaigns, download
assets, or start services. Malformed
saved data SHALL be reported without repair, quarantine, or replacement. Read-only
queries SHALL validate canonical player metadata through `state_validation` before
reporting a save as usable.

#### Scenario: Inspect an unconfigured installation

- **GIVEN** missing data and no private runtime directory
- **WHEN** diagnostics or calendar previews run
- **THEN** missing prerequisites and a provisional calendar are reported
- **AND** the filesystem remains unchanged.

#### Scenario: Report malformed canonical save metadata

- **GIVEN** a syntactically valid save whose root is not an object, whose `meta` is not an object, or whose `meta.overlay` is not a list of strings
- **WHEN** `status`, `doctor`, `rotation`, or `Gameplay.preflight` inspects the save
- **THEN** the query rejects the save with an actionable `ValueError` (reported as an error by `status` and `doctor`)
- **AND** the save bytes and directory contents remain unchanged
- **AND** the query does not import `player_state` or `capture_server` or create files.

### Requirement: InitializeCampaignExplicitly

`InitializeRequest` or `init-campaign` SHALL atomically persist the replay
anchor, immutable settings, starting simulated friendships, reward-mail settings,
and home-carousel settings in one save without changing an existing anchor.
Candidate state SHALL publish only after save; projections SHALL not create an
anchor, and frozen persistence SHALL reject initialization.

#### Scenario: Retry after initialization

- **GIVEN** an initialized campaign
- **WHEN** initialization repeats after a request retry or process restart
- **THEN** the original anchor and settings remain unchanged.

#### Scenario: Fail the initialization save

- **GIVEN** a loaded campaign
- **WHEN** its candidate initialization cannot save
- **THEN** initialization reports failure
- **AND** the original player and previous save remain authoritative.

### Requirement: PreserveReplayCalendar

The calendar SHALL start at December 16, 2016, roll over Sunday at 22:00 Eastern,
advance three historical weeks per real week until the historical week's start
reaches August 20, 2020, and advance two thereafter. Stopped-server time SHALL
count. Recorded settings SHALL take precedence over future default changes.

#### Scenario: Cross daylight saving time

- **GIVEN** a week containing an Eastern DST transition
- **WHEN** the next rotation boundary is computed
- **THEN** the boundary remains Sunday at 22:00 local time.

### Requirement: ShareReplaySummonPolicy

The iOS rotation query, encrypted summon catalogue, drop-rate pages, and summon
commands SHALL use the same persisted calendar and banner selection policy.
They SHALL select Global release sets in the historical window, retain permanent
families with the pinned NV-era/dated-period gates, deduplicate calendar aliases,
and use the pinned holiday catch-up and deterministic post-history rotation rules.
The legacy catalogue SHALL retain its existing behavior.

#### Scenario: Inspect future summons before initialization

- **GIVEN** no initialized iOS campaign
- **WHEN** rotation previews several weeks
- **THEN** all weeks use one provisional anchor and list their actual banner sets
- **AND** no campaign, directories, counters, or runtime state are created.

#### Scenario: Submit an expired banner

- **GIVEN** a client opened a banner before the Eastern weekly boundary
- **WHEN** it submits the encrypted purchase request after the boundary
- **THEN** the current catalogue contains the next historical release sets
- **AND** the old request returns no award without changing balances, roster, or save bytes.

### Requirement: LimitHistoricalSummonPools

The iOS engine SHALL enforce pinned unit-release metadata across tier weights,
step/secondary/mixed/guaranteed pools, finite boxes, and select summons, while
retaining pinned holiday and one-off ticket exceptions. Unavailable forced rewards
SHALL decline before spending, corrupt metadata SHALL fail visibly, and summon
commands SHALL require an initialized campaign (queries SHALL not initialize it).

#### Scenario: Guarantee cannot be fulfilled

- **GIVEN** an eligible banner whose guaranteed reward is outside its allowed historical pool
- **WHEN** a pull is attempted
- **THEN** no currency or ticket is spent and no counter, box, or roster is changed.

#### Scenario: Filter a tier without changing its printed share

- **GIVEN** a tier contains both released and future units
- **WHEN** its pool is expanded
- **THEN** future units are excluded before dividing that tier's rate among eligible units.

### Requirement: PreserveOneOffTicketExceptions

The iOS SP ticket bundles 990000108 and 990000109 SHALL be limited to one purchase
per campaign. Bundle 990000107 SHALL be unavailable. Already held plain SP tickets
SHALL retain the replay cutoff. Legacy bundle definitions SHALL remain unchanged.

#### Scenario: Retry a one-off ticket purchase after restart

- **GIVEN** a campaign has purchased one of the one-off SP ticket bundles
- **WHEN** the campaign reloads and the purchase is submitted again
- **THEN** it is rejected before charging or granting another ticket.

### Requirement: SelectReplayVortexEvents

The iOS Vortex and archive menu SHALL use annual `America/New_York` month/day
dates from pinned metadata (independent of campaign age/summon replay), honoring
explicit `ends` dates when no pinned override exists, remove closed gates,
retain distinct mission sets and undated rotations, and exclude pinned clone
mission IDs across all iOS campaigns. Queries SHALL not create state or fetch
art; closed clones SHALL reject new entry while allowing pending attempts to settle.

#### Scenario: Project the current annual window

- **GIVEN** a captured response includes an event outside its annual month/day dates
- **WHEN** the Vortex is projected
- **THEN** only eligible archive gates remain alongside unrelated gate rows
- **AND** the selected gates carry their actual annual UTC bounds
- **AND** player data and save bytes remain unchanged.

#### Scenario: Honor an explicit event end date beyond fourteen days

- **GIVEN** an archive event entry declaring `release` `2026-12-10` and `ends` `2026-12-31` with no overriding pinned window
- **WHEN** the annual event calendar is evaluated on December 26 in `America/New_York`
- **THEN** the event remains open with annual bounds covering December 10 through December 31 inclusive
- **AND** player data and save bytes remain unchanged.

#### Scenario: Open Mana Mystery in an existing campaign

- **GIVEN** an anchored iOS campaign without an update policy and all ten Mana Mystery missions
- **WHEN** its Vortex gate list is projected
- **THEN** only missions 7080101 through 7080105 are advertised, one per difficulty
- **AND** captured rows for clones 7080106 through 7080110 are removed without changing the save.

### Requirement: LoadPinnedAuthoredEventAreas

The iOS catalogue SHALL include the nine pinned history additions (118 missions)
without altering the legacy catalogue, validating identities and content before
advertising gates. Annual windows SHALL follow existing event policy, News SHALL
deduplicate the two Halloween areas while Vortex keeps both gates, and queries
SHALL use fallback art without fetching or installing artwork.

#### Scenario: Open the Halloween Vortex

- **GIVEN** an initialized iOS campaign with validated Halloween event content
- **WHEN** the recorded annual event window is active
- **THEN** both Halloween gates appear with valid native art references
- **AND** their News campaign is announced once without campaign or save writes.

### Requirement: IsolateAuthoredBattleReconstructions

Only the iOS profile SHALL load and validate the pinned six-mission Halloween
reconstruction packet, failing visibly on bad/missing packets while leaving
unrelated lookups and legacy paths unchanged. Added missions SHALL use canonical
exploration/story/battle paths and atomic settlement, refusing closed new entries
while allowing pending attempts to resume and settle once.

#### Scenario: Finish a Halloween battle after rollover

- **GIVEN** an authorized pending Halloween battle persisted before its week closed
- **WHEN** the campaign reloads, resumes, and settles it
- **THEN** original supported rewards are granted once
- **AND** a repeated result grants nothing and a new closed entry remains unavailable.

### Requirement: ServePinnedExplorationEncounters

The iOS profile SHALL serve the 248 finite exploration plans and 285 group
formations (preserving declared omissions and scripted bosses, keeping legacy
behavior unchanged) without creating opening combat phases or disk caches.
Future field battles SHALL roll keep-one drop candidates without populating
the normal drop ledger or inventory until canonical settlement of reported fights.

#### Scenario: Load an exploration before fighting

- **GIVEN** a valid finite field encounter plan
- **WHEN** its mission resource command runs
- **THEN** map/script groups remain alongside the finite encounter rows, without an opening battle
- **AND** no hypothetical enemy drops enter inventory or the normal result ledger.

#### Scenario: Load a partial multi-zone plan

- **GIVEN** a pinned plan with distinct zone budgets or declared missing monsters
- **WHEN** its field bundle is derived
- **THEN** each native field receives only its matching zone's finite encounters
- **AND** declared gaps remain visible without replacing scripted bosses.

### Requirement: RecordIosLootPolicyAndFixedBonuses

Campaign initialization SHALL record `EXVIUS_FIELD_ENCOUNTERS=1` and
`EXVIUS_CALAMITY_WRIT_DROP=0.5` once (surviving env edits; malformed settings
fail without repair). Ordinary waves and planned future field drops MAY append
one Calamity Writ via injected RNG and the recorded chance. Capture and fixed
Enlightenment loads SHALL record native drops and Writ counts with the pending
attempt for atomic settlement, ignoring client counts and rolling back on failure.

#### Scenario: Retry a protected chamber after reload

- **GIVEN** a loaded capture or Enlightenment attempt with recorded rare loot
- **WHEN** the campaign reloads, resumes, clears, and retries its result
- **THEN** resume performs no new rare-loot roll, and the original bonus pays once
- **AND** capture rewards and fixed stone quantities remain authoritative.

### Requirement: AuthorizeReplayEventEntry

New iOS event entries SHALL revalidate eligibility before opening an attempt or
spending stamina/orbs. A pending previously authorized attempt SHALL remain
resumable after rollover and retain the canonical settlement/retry protections.
An event command SHALL not initialize a missing replay anchor. Unrelated story
missions SHALL retain their existing entry behavior.

#### Scenario: Resume across rollover

- **GIVEN** an event battle began before rollover
- **WHEN** its pending resource load repeats after the event closes
- **THEN** the same attempt can resume without creating another attempt
- **AND** after settlement, another entry into the closed event is refused without save changes.

### Requirement: ApplyReplayExchangeEligibility

Custom exchange listings, labels, and purchases (plus native medal and Trust Coin
purchases) SHALL enforce current historical unit eligibility atomically before
payment, refusing mixed batches with ineligible rewards and ignoring ticket
exemptions. Event exchanges SHALL remain open while active or currency is held;
stock receipts SHALL survive rollovers, monthly resets SHALL use recorded timezone,
and refused purchases SHALL not write state.

#### Scenario: Reject an unreleased exchange reward

- **GIVEN** a client requests an unreleased unit with sufficient payment
- **WHEN** the encrypted exchange command executes
- **THEN** the purchase is refused before charging or granting
- **AND** the eligible listing, labels, and stock counts remain consistent.

#### Scenario: Redeem leftover currency

- **GIVEN** an event has closed and its currency remains in the campaign
- **WHEN** exchanges are projected
- **THEN** that event's exchange remains available
- **AND** spending the last currency leaves the closed exchange unavailable.

### Requirement: InitializeVortexSwitchesExplicitly

Campaign initialization SHALL persist the mission-switch container and the Vortex
unlock resolved from the shipped function/switch masters. An older initialized
campaign missing those switches SHALL be upgraded atomically by initialization
without replacing its replay anchor. Failed saves SHALL preserve the original
campaign. Projections SHALL derive a fresh empty mission container without writing.

#### Scenario: Backfill an older campaign

- **GIVEN** an existing replay anchor without the Vortex unlock
- **WHEN** initialization saves successfully
- **THEN** only the missing initialization facts are persisted and the anchor is unchanged
- **AND** repeated initialization does not save again.

### Requirement: LoadPinnedIosSummonDeals

The iOS catalogue SHALL merge pinned deal definitions and printed banner bonuses
before replay selection. Existing authored bonuses and stronger guarantees SHALL
be retained. Metadata loading and rotation previews SHALL not import engine state,
download artwork, or create files. The legacy catalogue SHALL remain unchanged.

#### Scenario: Add a printed multi-summon bonus

- **GIVEN** an eligible banner whose secondary offer lacks a printed bonus
- **WHEN** the iOS catalogue is projected and the secondary offer is purchased
- **THEN** the printed bonus is listed and granted by that offer
- **AND** its cost is charged once without changing the source banner definition.

### Requirement: ShareDealOfferAndPoolRules

iOS purchases and drop-rate pages SHALL resolve the same effective step/offer
(pool overrides, weighted choices, guarantees, extra slots). Date ranges and
limited/collab exclusions SHALL filter ordinary pools before distributing rates;
named guarantees SHALL respect the replay cutoff. Invalid/zero-weight mandatory
pools SHALL decline before spending, and limits SHALL follow recorded timezone.

#### Scenario: Keep an explicitly printed step guarantee

- **GIVEN** a step-up's ordinary pool ends the day before its featured units arrived
- **AND** a later step explicitly guarantees one of those units
- **WHEN** the campaign has reached that release and the step is purchased
- **THEN** the named guarantee is fulfilled while ordinary draws keep their printed cutoff.

### Requirement: StageIosSummonAwardsAtomically

The iOS command boundary SHALL stage payment, main rewards, bonuses, and counters
on a candidate player. Only a successful complete transaction SHALL publish the
candidate. A refused or failed grant SHALL preserve the original data and dirty
flag. Persistence SHALL retain the canonical save path and locking contract.

#### Scenario: Fail after granting a candidate unit

- **GIVEN** an affordable iOS summon
- **WHEN** granting a candidate unit or bonus fails after partial candidate changes
- **THEN** the original balances, roster, stock counters, and save remain unchanged.

### Requirement: BoundResummonReplacement

iOS re-summon deals SHALL persist remaining redos and main result snapshots. A free
redo SHALL replace only unchanged, unused main units (retaining the paid bonus and
leaving paid count/payment unchanged) and refuse missing/changed/deployed units.
Detail/user projections SHALL be read-only and refresh after purchase; each
accepted redo consumes one attempt.

#### Scenario: Redo after a campaign reload

- **GIVEN** a paid re-summon result and remaining free redos
- **WHEN** the campaign reloads and an eligible redo is purchased
- **THEN** the previous main units are replaced without accumulating results or bonuses
- **AND** exhaustion prevents further redos or another paid purchase.

### Requirement: RedeemDealSelectTickets

NV select-ticket bonuses SHALL expose their native-master exchanges while tickets
are held. Exchange IDs, prices, purchase limits, and historical reward checks SHALL
remain stable across reloads. Spending the last ticket SHALL hide its exchange.
Ticket ownership SHALL not bypass the historical unit cutoff.

#### Scenario: Earn and redeem a select ticket

- **GIVEN** an affordable deal whose printed bonus includes a select ticket
- **WHEN** its encrypted purchase succeeds and that ticket is redeemed
- **THEN** the ticket is granted once, spent at the master price, and the selected unit is credited
- **AND** a paid-purchase retry or exhausted-stock redemption does not grant again.

### Requirement: InitializeSimulatedFriendsExplicitly

iOS initialization SHALL create the pinned deterministic crowd's starting
friendships once (defaulting to 200 accounts, 15 starting friends, and 10 daily
suggestions plus YAML helpers) and record crowd/suggestion counts so env edits
cannot alter existing campaigns. It SHALL preserve removals, favorites, anchors,
and capacity limits, backfilling older campaigns atomically.

#### Scenario: Fail a friend backfill

- **GIVEN** an existing replay anchor and a removed friend
- **WHEN** the friend initialization candidate cannot save
- **THEN** the original player and save remain unchanged
- **AND** a successful retry preserves the anchor and the removal.

### Requirement: ProjectSimulatedFriendsWithoutWrites

Friend lists, search, details, suggestions, and companions SHALL be read-only
without seeding friendships, modifying YAML, or consuming RNG. Helpers SHALL
rotate weekly using deterministic seeds and eligible shipped forms from owned
`F_UNIT_MST.woghJa61` families (excluding guests, materials, standalone shifts,
and statless placeholders), capped by form max and highest owned level.
Unowned-family projections SHALL emit empty rows without altering stored state.

#### Scenario: Read native social pages

- **GIVEN** an initialized campaign
- **WHEN** encrypted friend, suggestion, search, and reinforcement requests run
- **THEN** they return complete native rows for the current relationships
- **AND** campaign data and save bytes remain unchanged.

#### Scenario: Borrow another form of an owned character

- **GIVEN** a lower-rarity owned unit and a higher-level stored copy in the same family
- **WHEN** friend lists, search, details, suggestions, boot and companion lists are projected
- **THEN** every helper belongs to an owned family and respects its highest owned level
- **AND** eligible forms vary deterministically by friend and week without duplicate-copy weighting.

#### Scenario: Lose the last owned copy

- **GIVEN** friends lending units from an owned family
- **WHEN** the last copy is sold or consumed and the next projection runs
- **THEN** that family is absent, including after reload
- **AND** an empty eligible pool clears display rows while preserving stored friendships.

### Requirement: PersistIosFriendCommands

iOS requests and agreements with known local players SHALL accept immediately,
subject to the canonical capacity limit. Favorites and removal tombstones SHALL
persist across reloads. Retried commands SHALL not duplicate relationships or
invite quest progress. Each command SHALL stage and save its candidate before
publishing it. Frozen, unknown, self, invalid-category, and over-capacity commands
SHALL leave the campaign unchanged. Legacy friendship behavior SHALL be retained.

#### Scenario: Remove a generated or curated helper

- **GIVEN** an accepted friend
- **WHEN** the friend is removed and the campaign reloads or initializes again
- **THEN** the friend remains absent from accepted and companion lists
- **AND** a later explicit request may restore the friendship.

### Requirement: GiftAcceptedIosFriends

The canonical gift transaction SHALL accept currently accepted iOS friends,
including generated accounts. Removed or unknown recipients SHALL be refused.
Existing per-friend UTC-day reciprocal limits, receipt ownership, atomic batch
validation, quest/archive progress, and one-time collection SHALL be preserved.

#### Scenario: Retry a generated friend's gift

- **GIVEN** an accepted generated friend
- **WHEN** a gift is sent repeatedly and its reciprocal receipt collected after reload
- **THEN** one send and one reciprocal receipt are recorded for the UTC day
- **AND** collecting the same receipt again grants no additional reward.

### Requirement: ProjectHistoricalArenaLadder

With simulated crowd enabled, iOS Arena SHALL use the shipped weekly season for
the historical slice (or last shipped season), generating up to five distinct
historically eligible base units per rival from the rank pool (ratios 0.50–1.50
step 0.05; 5 opponents every 10 min; top 100 plus player row). Curated rivals
SHALL retain configured units when disabled, and global RNG SHALL remain untouched
with Eastern DST-aware boundaries.

#### Scenario: Change owned units without changing Arena rivals

- **GIVEN** generated opponents or the curated fallback roster
- **WHEN** owned families or levels change
- **THEN** Arena retains its original rival units and levels
- **AND** friend/companion projections independently apply ownership and family level caps.

#### Scenario: Inspect a moving leaderboard

- **GIVEN** an initialized Arena week
- **WHEN** ranking or restart is requested, including after the week ends
- **THEN** the recorded week and points are projected without rewards, rollover, or save writes
- **AND** pending battle snapshots retain their original season and opponents.

### Requirement: SettleArenaWeeksExplicitly

`RbEntryRequest` SHALL initialize Arena and settle completed played weeks once
against their own season/leaderboard (mapping to Global's 300,000-rank scale),
moving settled points to lifetime totals before reset. Skipped weeks SHALL grant
no rewards, missing rewards SHALL preserve unpaid weeks for retry, active battles
SHALL delay rollover, and clock rollback/malformed data SHALL not reset state.

#### Scenario: Return after several weeks away

- **GIVEN** a played week with positive points
- **WHEN** a later Arena entry occurs after several weeks away
- **THEN** only the recorded played week receives its placement reward
- **AND** repeated entry or reload neither grants it again nor changes the saved configuration.

### Requirement: CommitArenaBattlesAtomically

Arena matching SHALL persist rival members, ratio, AI, and initiative before
start, reusing recorded battles across retries and validating all started members
on settlement/retirement. Canonical streak, medal, orb, and archive rules SHALL
apply (wins using snapshotted ratio), staging all mutations before publishing so
save failures preserve prior state. Legacy and disabled-crowd behavior SHALL
remain unchanged.

#### Scenario: Fail a battle settlement save

- **GIVEN** a started five-unit rival battle
- **WHEN** settlement cannot save
- **THEN** the original pending battle and campaign remain authoritative
- **AND** a successful retry grants its result once.

### Requirement: DeliverIosRewardMailExplicitly

The iOS profile SHALL mail the weekly summon gift once per rotation week, due Global replay mails, enabled verified free event units, enabled cleared Adventurer Story awakening-material milestones, and enabled annual holiday gifts from `login_calendar.json['rotation']['holidays']`. `InitializeRequest`, `RoutineHomeUpdateRequest`, and story-milestone settlement SHALL synchronize due mail atomically; `MailListRequest`, diagnostics, and previews SHALL be read-only, and frozen/ephemeral commands SHALL grant nothing.

#### Scenario: Return after several weeks

- **GIVEN** a previously synchronized campaign
- **WHEN** a later login or home synchronization reaches additional history
- **THEN** one current weekly gift and all unissued due historical mails are delivered
- **AND** repeated synchronization leaves the inbox, issue ledger, and save bytes unchanged.

#### Scenario: Synchronize verified free event units on login or home refresh

- **GIVEN** a live `ios-revival` campaign with `free_event_units` enabled and shipped `F_UNIT_MST.ndjson` containing every unit in `content/free_event_units.json`
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** each undelivered free event unit is mailed once as an unclaimed unit attachment with its configured `mail_id` and its root recorded in `exvius_free_event_units` in a single atomic save
- **AND** subsequent `MailListRequest`, `status`, `doctor`, and `rotation` queries remain strictly read-only without mutating `player.data` or the save file.

#### Scenario: Refuse free event unit delivery when disabled or non-live

- **GIVEN** an `ios-revival` campaign that has `free_event_units` disabled or is in `frozen` or `ephemeral` mode
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` runs
- **THEN** no free event unit mails or `exvius_free_event_units` receipts are written and the save file remains unchanged.

#### Scenario: MailListRequest and diagnostics stay read-only when cleared milestones are pending

- **GIVEN** a live `ios-revival` save with a cleared Adventurer Story milestone not yet synchronized
- **WHEN** `MailListRequest` (`KQHpi0D7`), `status`, `doctor`, or `rotation` runs
- **THEN** no mail is delivered and `player.data` and the save file remain unmodified.

#### Scenario: Deliver annual fixed and movable holiday gifts on their local calendar date

- **GIVEN** a live `ios-revival` campaign with `holiday_gifts` enabled (including existing v1 saves where the key is omitted) whose saved-timezone local date matches a fixed holiday (`01-01`, `02-14`, `10-31`, `12-25`) or movable holiday (Gregorian Easter Sunday or US Thanksgiving — 4th Thursday of November)
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** that holiday's gift mail is delivered once with its configured title, message, attachments, and deterministic numeric `mail_id` in the `950000000000` band, and recorded in `exvius_holiday_gifts` under `<year>:<holiday>` in the same atomic save
- **AND** subsequent `MailListRequest`, `status`, `doctor`, and `rotation` queries remain strictly read-only.

#### Scenario: Refuse holiday gift delivery when disabled or non-live

- **GIVEN** an `ios-revival` campaign initialized with `EXVIUS_HOLIDAY_GIFTS=0`, or running in `frozen` or `ephemeral` mode
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` runs on a holiday date
- **THEN** no holiday gift mail or `exvius_holiday_gifts` receipt is written and the save file remains unchanged.

### Requirement: PreserveRewardMailIdentity

Reward issue keys, free-event-unit receipts, per-mission Adventurer Story receipts, and per-year holiday gift receipts SHALL survive inbox deletion without reissuing delivered gifts. Numeric inbox IDs SHALL stay distinct across all mail bands, malformed settings, receipts, or unsupported attachments SHALL fail atomically without resetting ledgers, and diagnostics SHALL report errors read-only.

#### Scenario: Mix reward and existing mail

- **GIVEN** catch-up mail and automatically numbered Arena mail
- **WHEN** weekly and replay gifts are delivered, received, and deleted
- **THEN** every native mail ID remains distinct
- **AND** issue records prevent duplicate delivery even when the inbox is empty.

#### Scenario: Claim, delete, and reload free event unit mail without reissue

- **GIVEN** an `ios-revival` campaign whose free event unit mails have been synchronized
- **WHEN** a player claims and deletes a free event unit mail (while other free event unit mails may remain unclaimed in the inbox), reloads from disk, and triggers another `InitializeRequest` or `RoutineHomeUpdateRequest`
- **THEN** the claimed unit is credited once to the roster, its root receipt in `exvius_free_event_units` prevents re-delivery, and unclaimed already-delivered free event unit mails do not block subsequent weekly or replay synchronization
- **AND** existing v1 saves lacking the `free_event_units` setting key load cleanly as enabled without mutating `ios_mail_rewards` or reissuing prior weekly/replay mail.

#### Scenario: Roll back on invalid free event unit catalogue or save failure

- **GIVEN** a `free_event_units.json` entry whose unit is missing from `F_UNIT_MST.ndjson`, is a Brave Shift form, has a mismatched root, has an undelivered `mail_id` colliding with an existing inbox or issued reward ID, or fails atomic save persistence
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** synchronization fails visibly before publishing any partial weekly, replay, or free-event mail
- **AND** the previous inbox, `ios_mail_rewards` ledger, `exvius_free_event_units` receipts, and save bytes remain intact.

#### Scenario: Report malformed free event unit receipts or catalogue read-only

- **GIVEN** a campaign save (initialized or uninitialized) with malformed `exvius_free_event_units` receipts, or a damaged `content/free_event_units.json` catalogue
- **WHEN** `status`, `doctor`, or `rotation` inspects the installation
- **THEN** diagnostics report the error visibly without repairing or modifying the save or catalogue files
- **AND** no engine state loader is imported.

#### Scenario: Claim, delete, and reload Adventurer Story milestone mail without reissue

- **GIVEN** an `ios-revival` campaign that has received an Adventurer Story milestone mail for cleared mission `1110103`
- **WHEN** the player claims and deletes the mail (while other milestone mails may remain unclaimed in the inbox), reloads from disk, and triggers another `InitializeRequest` or `RoutineHomeUpdateRequest`
- **THEN** all awakening materials in the bundle are credited once, `exvius_adventurer_story_rewards["1110103"]` prevents re-delivery, and unclaimed already-delivered milestone mails do not cause ID collision errors on subsequent syncs.

#### Scenario: Roll back on invalid Adventurer Story milestone attachment, ID collision, or save failure

- **GIVEN** an Adventurer Story milestone entry with an unsupported attachment, an undelivered `mail_id` colliding with an existing inbox or issued reward ID, or a failing save operation
- **WHEN** synchronization runs
- **THEN** synchronization fails visibly before publishing any partial weekly, replay, free-event, or Adventurer Story mail
- **AND** the previous inbox, `ios_mail_rewards` ledger, `exvius_adventurer_story_rewards` receipts, and save bytes remain intact.

#### Scenario: Report malformed Adventurer Story receipts or catalogue read-only

- **GIVEN** a campaign save (initialized or uninitialized) with malformed `exvius_adventurer_story_rewards` receipts, or a damaged `content/adventurer_story.json` catalogue
- **WHEN** `status`, `doctor`, or `rotation` inspects the installation
- **THEN** diagnostics report the error visibly without repairing or modifying the save or catalogue files
- **AND** no engine state loader is imported.

#### Scenario: Claim, delete, and reload annual holiday gift mail without same-year reissue

- **GIVEN** an `ios-revival` campaign that has received a holiday gift mail for year `Y`
- **WHEN** the player claims and deletes the mail, reloads from disk, and synchronizes again on the same holiday date in year `Y`
- **THEN** `exvius_holiday_gifts["<Y>:<holiday>"]` prevents duplicate delivery in year `Y`
- **AND** when the same holiday arrives in year `Y + 1`, a new distinct `mail_id` (`950000000000 + (Y + 1) * 100 + index`) is delivered once.

#### Scenario: Roll back on invalid holiday gift attachment, ID collision, or save failure

- **GIVEN** a holiday gift entry with an unsupported attachment, a `mail_id` colliding with an existing inbox or issued reward ID, or a failing save operation
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** synchronization fails visibly before publishing any partial weekly, replay, free-event, or holiday mail
- **AND** the previous inbox, `ios_mail_rewards` ledger, `exvius_holiday_gifts` receipts, and save bytes remain intact.

#### Scenario: Report malformed holiday receipts or rotation metadata read-only

- **GIVEN** a campaign save (initialized or uninitialized) with malformed `exvius_holiday_gifts` receipts, or a damaged `login_calendar.json['rotation']`
- **WHEN** `status`, `doctor`, or `rotation` inspects the installation
- **THEN** diagnostics report the error visibly without repairing or modifying the save or metadata files
- **AND** no engine state loader is imported.

### Requirement: CommitIosMailReceiptsAtomically

iOS mail receipt and deletion SHALL reuse the canonical parsing, inventory,
metadata, and ownership rules, but stage changes and save before publishing them.
Duplicate receipts SHALL grant nothing. Delivery or receipt save failures SHALL
preserve the previous inbox, issue ledger, and inventory so retry can succeed.
Legacy mail behavior SHALL remain unchanged.

#### Scenario: Fail a receipt save

- **GIVEN** an unreceived gift
- **WHEN** receipt cannot save
- **THEN** neither its attachments nor its received marker are published
- **AND** a successful retry grants the attachments once.

### Requirement: RecordIosEconomyAndDailyFacts

The iOS profile SHALL record earned-Lapis multiplier (5), daily reward (150),
completion bonus (200), custom-quest switch (true), and selection count (5),
surviving env edits and failing visibly on invalid data. Explicit daily updates,
login/home, or gameplay SHALL freeze day-seeded distinct daily quests without
consuming gameplay RNG, retaining same-day pre-port sets and claims.

#### Scenario: Restart after changing defaults

- **GIVEN** a recorded daily set and economy
- **WHEN** the process restarts with different environment defaults
- **THEN** the day's displayed rewards and claim amounts remain the recorded amounts
- **AND** selection and diagnostics do not mutate the campaign.

### Requirement: SeparateDailyQueriesAndClaims

Daily screens SHALL project recorded progress/rewards using campaign timezone
(reporting expired sets after midnight without rolling or creating days), and
gameplay SHALL score successful canonical actions via completion/receipt guards.
Claims SHALL require current-day completed unclaimed quests and live persistence,
staging grants and the daily completion bonus atomically and preserving prior
state on failure.

#### Scenario: Fail the completion bonus

- **GIVEN** all selected quests are complete
- **WHEN** claim-all cannot grant or save the completion bonus
- **THEN** no daily reward or claim marker is published
- **AND** retry can grant the entire set and bonus once.

### Requirement: ConvertEarnedLapisAtCreditAndProjection

Earned Lapis SHALL use the recorded multiplier, while purchases, refunds, direct
edits, and normalized daily grants bypass conversion. Canonical returns and
receipts SHALL keep source denomination; native projections SHALL convert display
amounts without mutating payloads or re-multiplying retries. Explicit preparation
SHALL install custom daily text and converted displays privately without queries
writing shared tables; legacy behavior SHALL remain unchanged.

#### Scenario: Buy Lapis while earned Lapis is boosted

- **GIVEN** a saved multiplier of five
- **WHEN** an earned 100-Lapis mail and a purchased 5,000-Lapis bundle are claimed
- **THEN** the mail displays and credits 500 Lapis once
- **AND** the bundle credits exactly 5,000 Lapis with its original charge and stock limit.

### Requirement: RevalidateIosDatedBundles

The iOS catalogue SHALL include pinned bundles (including Bonus Present Ticket
and 12 Hill of Fortune runs) overlapping the saved replay window's exclusive end,
removing stale/expired rows and using saved timezone for daily stock. Purchases
SHALL stage contents, charge, and stock receipt atomically, refusing stale or
sold-out selections while leaving legacy bundles unchanged.

#### Scenario: Submit a stale bundle purchase

- **GIVEN** a previously visible dated bundle
- **WHEN** replay rollover closes its sale period before purchase
- **THEN** purchase is refused without changing the balance, inventory, limit, or save.

### Requirement: RecordIosQuestTrust

Campaign initialization SHALL record quest-trust settings once (enabled, 30% hit
chance, 10 points/hit, 5% upgrade chance, 50 points/upgraded hit; 1000 points =
100%) surviving env edits, with atomic backfill on missing settings. Invalid
defaults or saved settings SHALL fail visibly without reset, and diagnostics/planning
SHALL neither initialize nor save.

#### Scenario: Backfill an existing campaign

- **GIVEN** an anchored campaign without recorded trust settings
- **WHEN** explicit initialization succeeds
- **THEN** trust settings are saved without changing the replay anchor or previous rewards
- **AND** later initialization retains those settings despite changed process defaults.

### Requirement: RollTrustOncePerClearedAttempt

Each eligible own-party unit SHALL roll independently once per cleared loaded
attempt (including zero-EXP clears), replacing normal gain on large hits and
capping at the unit's trust requirement. Mastered units, moogles, helpers,
defeats, exits, zero-wave scenes, and duplicate results SHALL not roll. Mastery
rewards SHALL credit once, field nine SHALL show capped before/after trust, and
legacy trust rules SHALL remain unchanged.

#### Scenario: Cap a large hit at mastery

- **GIVEN** an own-party unit with 995 of 1000 trust points
- **WHEN** a cleared attempt rolls a 50-point hit
- **THEN** the unit reaches 1000, the native result shows 995 to 1000, and its original mastery item is granted
- **AND** retrying after reload neither rolls again nor grants another item.

### Requirement: CommitIosNormalBattleResultsAtomically

After daily sync, `MissionEndRequest` SHALL stage trust, mastery rewards, quest
progress, completion effects, attempt receipt, and source-denomination echo
together before saving once. Grant, projection, or save failures SHALL preserve
prior state, frozen/ephemeral/no-persistence requests SHALL be refused, and
attempt identity and delayed-retry limits SHALL remain the wire contract.

<!-- manual -->
#### Scenario: Persist a monster-defeat town quest with the battle receipt

- **GIVEN** an accepted counted-monster quest and a loaded monster-family mapping
- **WHEN** an encrypted MissionEndRequest reports a successful wolf battle
- **THEN** native quest progress and its consumed attempt receipt save together
- **AND** the reply publishes the saved count, leaving NPC hand-in pending
- **AND** save or projection failure preserves the previous counter and receipt for retry.
<!-- /manual -->

#### Scenario: Fail after planning a mastery award

- **GIVEN** a pending battle that will reach mastery
- **WHEN** a reward, later result projection, or final save fails
- **THEN** the previous trust, inventory, daily counters, attempt, and echo remain authoritative
- **AND** a successful retry may settle that attempt once.

### Requirement: RecordReplayNoticeSettings

Explicit campaign initialization SHALL record notice enablement and retained-list
length once, defaulting to enabled and eight weeks. Retention SHALL be bounded
to 1–52 weeks. Existing campaigns MAY backfill missing settings atomically without
changing their replay anchor or read receipts. Saved settings SHALL take precedence
over process defaults; malformed settings or receipts SHALL fail visibly without
reset. Diagnostics SHALL validate without repair or engine imports.

#### Scenario: Backfill notice configuration

- **GIVEN** an anchored campaign with existing native read receipts and no notice settings
- **WHEN** initialization saves successfully
- **THEN** it adds only the missing settings without changing the anchor or receipts
- **AND** a failed save preserves the previous campaign.

### Requirement: ProjectReplayNewsWithoutWrites

`NoticeUpdateRequest` SHALL list current and previous retained replay weeks
(IDs >= 880000, read indexes >= 500, UTC-year read masks, saved-timezone DST
dates), replacing captured replay rows without mutating state or RNG. Summaries
SHALL use canonical iOS summon/event policies, overlap real notice weeks for
Vortex, and include only validated authored additions.

#### Scenario: Inspect News after rollover

- **GIVEN** a saved campaign with a read notice older than the retained list
- **WHEN** encrypted News and native user-state queries run after rollover
- **THEN** the board lists the current retained weeks and preserves the old read mask
- **AND** the campaign and save bytes remain unchanged.

### Requirement: PersistIosNoticeReadsExplicitly

`NoticeReadUpdateRequest` SHALL stage accepted read IDs and native year/index
coordinates, validate projections, and save atomically while preserving static
IDs and existing receipts. Unknown, malformed, future, or disabled IDs and
frozen/ephemeral/duplicate requests SHALL not write; saved coordinates SHALL
override captured changes, and legacy behavior SHALL remain unchanged.

#### Scenario: Retry a read after a failed save

- **GIVEN** an unread replay notice
- **WHEN** its read-receipt save fails
- **THEN** its read marker is not published
- **AND** retrying successfully records it once, surviving reload and year rollover.

### Requirement: RenderReplayNoticePagesLocally

The content adapter SHALL serve `/exvius/notices/<week>.html` for elapsed iOS
replay weeks (rejecting future, negative, malformed, uninitialized, disabled,
and legacy requests; GET/HEAD sharing content length). Pages SHALL escape text,
summarize offers/rewards, use contained local art URLs (omitting unsafe names),
and perform no art fetches, saves, read marks, or reward grants.

#### Scenario: Open an archived notice

- **GIVEN** an elapsed notice outside the eight-week News list
- **WHEN** its page is opened or requested with HEAD
- **THEN** it shows that week's canonical content with local artwork references
- **AND** neither the campaign nor shared content changes.

### Requirement: SeparateViewCachingFromPreparation

iOS battle views SHALL read existing caches or derive in memory without writing
disk caches. Explicit preparation MAY persist under the private cache root.
Legacy callers SHALL retain their existing cache behavior.

#### Scenario: Read battle views without writing disk caches

- **GIVEN** an iOS battle view request without explicit preparation
- **WHEN** the battle view is derived
- **THEN** existing caches are read or derived in memory without writing disk caches

### Requirement: PrepareCoreNativeTablesExplicitly

`prepare-data` SHALL acquire the private runtime lock and read inputs read-only
to atomically publish a 364-table Global-1167 snapshot (219 CBC/ECB JSON masters,
145 ECB English tables), preserving passthroughs, tutorial upfront packs, quest
visibility, v910 Drop Rates URL, and 22 custom daily quests. Versions SHALL advance
monotonically on changes, reusing identical generations and failing before
publication on missing/corrupt inputs without altering sources or saves.

#### Scenario: Interrupt snapshot publication

- **GIVEN** a valid prepared generation and changed preparation inputs
- **WHEN** a table write or active-pointer replacement fails
- **THEN** the old generation remains available with its original versions and bytes
- **AND** a retry can publish the new generation without rewriting the old one.

#### Scenario: Preserve unregistered localized metadata

- **GIVEN** the five declared English index names without registered client mappings or files
- **WHEN** the complete snapshot is prepared
- **THEN** those original index rows remain unchanged and are reported as unregistered
- **AND** they acquire no invented table files or advertised prepared versions.

### Requirement: VerifyNativeTableBytesReadOnly

`verify-data` SHALL validate the active pointer/manifest, table paths, versions,
byte sizes, SHA-256/MD5 checksums, native decoding, and localized index references
read-only, detecting changed inputs/rules and distinguishing missing vs corrupt
preparation. Verified snapshots SHALL provide exact path lookup and private
version-response projections.

#### Scenario: Inspect prepared native files

- **GIVEN** a valid snapshot whose source inputs are unchanged
- **WHEN** verify-data runs and its versions are projected for an asset consumer
- **THEN** every advertised snapshot version resolves to its validated bytes
- **AND** text MD5s/sizes agree with the localized index without filesystem writes.

### Requirement: DeliverPreparedNativeTablesExplicitly

`Engine(config, prepared=True)` SHALL require a complete current snapshot and
recorded economy policy, failing and releasing the lock on bad/stale preparation
while keeping legacy/hello services unchanged. Bound iOS snapshots SHALL project
complete versions and serve exact bytes for `mst/`, `localized_texts/en/`,
Vortex pack, and sounds (404 on absent versions, HEAD without body) read-only.

#### Scenario: Deliver every encrypted initialization version

- **GIVEN** an initialized campaign and current schema-3 preparation
- **WHEN** the opt-in engine answers encrypted initialization and table GET/HEAD requests
- **THEN** all 364 unique table versions resolve to the snapshot bytes
- **AND** canonical global master/resource/app version rows retain their original values
- **AND** stale/unknown paths return 404 and traversal returns 400 without query writes.

### Requirement: PrepareVortexArtworkExplicitly

`prepare-data --vortex-art` SHALL build English `spdungeon1.cpk` from shared
inputs and canonical event/dungeon/raid art (retained on refreshes), hashing
sources, enforcing containment, validating source CPK integrity against its
header size, and validating images. Missing required art SHALL fall back to
registered `area` CPKs and `common_lang/sd/area/` before failing; missing
added-event art SHALL use the common-pack fallback without downloads.

#### Scenario: Add an image after a reported gap

- **GIVEN** an added-event image was unavailable during preparation
- **WHEN** that image becomes available and preparation runs again
- **THEN** its content enters the new pack and the reported gap clears
- **AND** old generations remain unchanged.

#### Scenario: Recover from a failed native artwork trial

- **GIVEN** revision 3's inner-icon embedding failed physical iPhone acceptance
- **WHEN** normal Vortex preparation runs
- **THEN** a higher pack version restores the previous banner-only inventory
- **AND** the experimental inner-icon collector stays disabled
- **AND** campaign contents and shared icon master mappings remain unchanged.

#### Scenario: Resolve required Vortex artwork from companion area CPKs despite stale source size

- **GIVEN** an updated English `spdungeon1.cpk` whose valid CPK file size differs from the upstream `F_RESOURCE_CHECKSUM_MST` row and required `event_archive.json` / `event_art.json` banners stored uncompressed in a registered companion `area` CPK (`spdungeon9.cpk`)
- **WHEN** Vortex preparation runs
- **THEN** the source `spdungeon1.cpk` passes structural integrity checks, all companion CPK banners are extracted and embedded into the rebuilt `spdungeon1.cpk`, and the prepared checksum row records the rebuilt pack's exact byte size.

### Requirement: PreserveNativeBannerPackLayout

The CPK builder SHALL preserve payloads, compression, IDs, and duplicate names,
emitting masked UTF chunks with flag `0`, `Sorted=1`, synchronized `TotalFiles`,
8-byte alignment, and zero-offset null strings. Inspection SHALL reject flag/mask
or `TotalFiles` mismatches; encoder revisions SHALL advance pack versions.

- **Implementation**: `rebuild::source/ios_server/cpk.py`
- **Implementation**: `inspect::source/ios_server/cpk.py`
- **Implementation**: `encode_table::source/ios_server/cpk.py`

#### Scenario: Preserve compressed original entries

- **GIVEN** a flat source pack with compressed entries and duplicate original names
- **WHEN** archive images are appended
- **THEN** original payload bytes, IDs and extract sizes remain intact
- **AND** the rebuilt pack has valid masked metadata, sizes and aligned offsets.

#### Scenario: Preserve reserved null-string cells

- **GIVEN** a native UTF table with constant and per-row null-string cells
- **WHEN** the table is encoded
- **THEN** those cells reference string-pool offset zero
- **AND** ordinary filenames reference their own nonzero offsets.

#### Scenario: Rebuild from an unmasked source pack with TotalFiles and unsorted TOC

- **GIVEN** a flat source CPK whose `CPK ` and `TOC ` chunks use unmasked flag `0x000000ff` with plaintext `@UTF` payloads, per-row `TotalFiles` equal to the source file count, and `Sorted=0`
- **WHEN** archive images are appended via the CPK builder
- **THEN** the rebuilt pack writes flag `0x00000000` with XOR-masked `@UTF` payloads on both `CPK ` and `TOC ` chunks
- **AND** `TotalFiles` equals the rebuilt `Files` count and `Sorted` is `1`
- **AND** strict CPK inspection accepts the rebuilt pack.

#### Scenario: Reject chunk flag/mask contradictions and stale TotalFiles

- **GIVEN** a CPK whose `CPK ` or `TOC ` chunk carries flag `0x000000ff` with a masked payload, flag `0x00000000` with a plaintext `@UTF` payload, an unsupported chunk flag, or a nonzero `TotalFiles` differing from `Files`
- **WHEN** the pack is inspected in memory or via streaming inspection
- **THEN** inspection fails with a `ValueError` before publication or delivery.

### Requirement: PublishVortexPackWithItsResourceTables

Schema-4 preparation SHALL atomically publish the pack with all 364 tables
(resource 6108101 as upfront `TUTO` with exact version/size), advancing versions
monotonically and failing on overflow. Schema-1/2/3 snapshots and pre-pipeline-5
Vortex snapshots SHALL remain upgradeable via incremental preparation (while
failing staleness checks on gameplay startup), and failures SHALL preserve the
active pointer.

- **Implementation**: `prepare::source/ios_server/vortex_art.py`

#### Scenario: Interrupt pack publication

- **GIVEN** a valid table snapshot and Vortex preparation enabled
- **WHEN** writing the pack or replacing the pointer fails
- **THEN** the old generation remains authoritative
- **AND** a retry can reuse complete unpublished files and publish consistent tables and pack.

#### Scenario: Upgrade a pre-pipeline-5 snapshot with legacy Vortex CPK header

- **GIVEN** an active generation published under Vortex art pipeline 4 whose `spdungeon1.cpk` has a legacy mismatched `CPK ` chunk flag or stale `TotalFiles`
- **WHEN** verification or gameplay startup checks the snapshot
- **THEN** it is rejected as stale because the Vortex pipeline fingerprint changed
- **AND** when `prepare-data --vortex-art` runs, it reads the prior generation to preserve carried-forward versions for unchanged tables, sounds, and upfront CPKs and publishes a new generation with a strictly validated `spdungeon1.cpk` at a bumped version.

### Requirement: VerifyAndDeliverVortexWithoutPreparation

Verification SHALL validate pack paths, bytes, hashes, layout, and table agreement via bounded streaming reads, and detect stale art or metadata without building a pack, writing files, or importing the engine. Prepared engines SHALL bind metadata-only Vortex pack descriptors; GET/HEAD SHALL verify contained regular files per request, stream GET, omit HEAD bodies, return 404 for unpublished versions without stock fallback, and return empty 500 on damaged or escaping packs.

#### Scenario: Request a stock Vortex version

- **GIVEN** an opt-in iOS engine bound to a prepared Vortex snapshot and a stock pack on disk
- **WHEN** the client requests the old pack version
- **THEN** it receives 404 rather than stock bytes
- **AND** exact GET/HEAD requests match the snapshot without filesystem or campaign writes.

#### Scenario: Stream a verified Vortex pack without retaining pack bytes in memory

- **GIVEN** a prepared native-table snapshot with a published English Vortex pack
- **WHEN** the snapshot is loaded for verification or gameplay startup and served over GET and HEAD
- **THEN** the snapshot validates full-byte size, SHA-256, MD5, CPK header/TOC layout, and resource-table agreement without retaining the full pack body in memory
- **AND** GET streams the exact published bytes from a verified rewound descriptor in bounded chunks while HEAD sends the verified `Content-Length` with an empty body
- **AND** no files, directories, runtime locks, or campaign writes occur.

#### Scenario: Corrupt or escape a bound Vortex pack after startup

- **GIVEN** an initialized prepared iOS engine or verified Vortex pack delivery binding
- **WHEN** the published Vortex pack is modified in place (including a same-size edit), deleted, replaced by a FIFO, or replaced by a symlink escaping the generation before a GET or HEAD request
- **THEN** delivery fails before sending success headers and returns an empty 500 response
- **AND** open file descriptors close cleanly without falling back to stock files or writing to disk.

### Requirement: PrepareSummonDetailArtworkExplicitly

`prepare-banners` SHALL lock the private runtime and publish an immutable artwork
generation without changing table/CPK versions, collecting overrides, locale
variants, and step extras read-only (exact URLs before contained basenames).
Missing art SHALL be reported; corrupt/escaping sources SHALL fail visibly.

- **Implementation**: `collect::source/ios_server/banner_inputs.py`
- **Implementation**: `prepare::source/ios_server/banner_snapshots.py`

#### Scenario: Supply an unavailable banner image

- **GIVEN** a detail image is missing and listed in the preparation report
- **WHEN** that image arrives and prepare-banners runs
- **THEN** both frame variants are published and its gap clears
- **AND** unrelated content filenames and prior generations remain intact.

### Requirement: FitSummonImagesToNativeFrames

Fitting SHALL use the pinned blur2 policy, preserving native source scale on a
centered blurred/darkened canvas. Paid/layout-1/2 frames SHALL use 640:183;
layout-0/base frames SHALL use 640:392. Images within six percent of the target
ratio SHALL retain their exact input bytes. Both variants SHALL be prepared for
each available source PNG. Output names SHALL contain the complete output SHA-256;
list artwork SHALL remain unchanged.

- **Implementation**: `render::source/ios_server/banner_fit.py`

#### Scenario: Keep lettering at native scale

- **GIVEN** a 640 by 392 detail image for a paid summon
- **WHEN** it is prepared
- **THEN** the image is centered without scaling in a 1371 by 392 canvas
- **AND** its base-frame variant retains the original bytes.

### Requirement: VerifySummonSnapshotsWithoutRendering

Artwork verification SHALL validate pointer, manifest, variant inventory,
output names, PNGs, dimensions, and hashes without rendering/writing, checking
source bytes, catalogues, pipeline, and renderer freshness. Corrupt facts SHALL
not be repaired, and failures SHALL preserve the active generation for retry.

- **Implementation**: `load::source/ios_server/banner_snapshots.py`
- **Implementation**: `verify::source/ios_server/banner_snapshots.py`

#### Scenario: Detect a same-size source edit

- **GIVEN** a valid artwork generation
- **WHEN** a source PNG changes without changing its byte size
- **THEN** verification reports staleness without changing files
- **AND** explicit preparation publishes new content names only for changed outputs.

### Requirement: DeliverPreparedSummonNamesReadOnly

An opt-in prepared engine SHALL bind current artwork and refuse stale/corrupt
artwork before state imports (releasing its lock on failure). Summon entry,
step/result, and box refreshes SHALL rename only prepared detail/carousel refs,
leaving missing names, bare fields, and legacy/unprepared paths unchanged.

- **Implementation**: `Banners::source/ios_server/banner_snapshots.py`

#### Scenario: Use the same image on different summon layouts

- **GIVEN** a source image is used by both a base and a paid summon
- **WHEN** their native groups are projected
- **THEN** each detail references the correct prepared frame variant
- **AND** costs, rewards, counters, layouts and list images remain unchanged.

### Requirement: ServeFittedImagesWithoutPreparation

Prepared artwork GET/HEAD SHALL use only the bound snapshot bytes for its
content-addressed filenames and supported native URL prefixes. HEAD SHALL omit
the body; unknown prepared names SHALL return 404 without stock fallback. Path
validation SHALL run first. Reads SHALL not fit images, download, write caches or
change campaigns. Canonical API request recording SHALL retain its existing path.

- **Implementation**: `serve::source/ios_server/banner_delivery.py`

#### Scenario: Request an unknown fitted image

- **GIVEN** a prepared engine with verified artwork
- **WHEN** a client requests an unpublished fitted filename
- **THEN** it receives 404 without fallback or source lookup
- **AND** valid GET/HEAD requests match the published bytes, length and PNG type.

### Requirement: PrepareSoundBanksExplicitly

`prepare-sounds` SHALL run independently of table/artwork preparation, reading
encrypted resource/version/size masters for both families, requiring positive
exact versions, preferring native iOS banks, and recording source hashes. Missing
exact versions SHALL fail without substitution; missing checksum rows SHALL be
recorded with zero advertised sizes rather than failing collection, and stale
sizes remain recorded.

#### Scenario: Reuse an exact sound bank

- **GIVEN** two resource records naming the same exact sound bank
- **WHEN** sound preparation resolves them
- **THEN** it records both resource identities and one source bank
- **AND** reports size discrepancies without changing shared masters.

#### Scenario: Prepare sound banks whose resource IDs lack checksum table rows

- **GIVEN** valid sound entries in `F_RESOURCE_MST` or `F_RESOURCE_MAP_MST` with positive versions and available Android or iOS `.acb` sources, but no corresponding rows in `F_RESOURCE_CHECKSUM_MST` or `F_RESOURCE_MAP_CHECKSUM_MST`
- **WHEN** sound preparation runs
- **THEN** those banks are collected, converted/validated, and recorded with zero advertised sizes without mutating shared inputs.

### Requirement: ConvertPinnedSoundWithoutReencoding

Android sound preparation SHALL strip keyless HCA type-1 encryption and switch
HCA-MX flags to HCA while preserving lengths, validating bounded UTF/AFS2 and
HCA CRCs before mutation. Keyed ciphers, unsupported encodings, external AWBs,
and corrupt streams SHALL fail visibly; native iOS banks remain byte-identical.

- **Implementation**: `prepare::source/ios_server/sound_codec.py`

#### Scenario: Encounter a damaged last frame

- **GIVEN** a bank with valid earlier streams and a corrupt final frame
- **WHEN** sound preparation runs
- **THEN** it rejects the bank without publishing or mutating the source
- **AND** a valid bank converts to the pinned fork's exact output bytes.

### Requirement: PublishFileBackedSoundGenerations

Sound commands SHALL process one bank at a time under the private runtime lock,
validating outputs and a second input inventory before atomically updating
`assets/sounds/current.json` (reusing repeated inputs). Failures SHALL preserve
the prior pointer and support retry without altering shared data or campaigns.

- **Implementation**: `prepare::source/ios_server/sound_snapshots.py`

#### Scenario: Interrupt sound publication

- **GIVEN** an existing sound generation and changed source bytes
- **WHEN** pointer replacement fails
- **THEN** the old generation remains authoritative
- **AND** retry can validate and reuse complete unpublished artifacts.

### Requirement: VerifySoundsWithoutPreparation

`verify-sounds` SHALL validate paths, hashes, lengths, waveform counts, native
formats, and input freshness without writes, locks, downloads, or engine imports,
distinguishing missing vs corrupt snapshots and rejecting escaping symlinks.
Artifact-only reports `delivery_ready: false`; coordinated tables expose `sound_delivery_ready: true`.

- **Implementation**: `verify::source/ios_server/sound_snapshots.py`

#### Scenario: Verify a same-size source edit

- **GIVEN** a prepared sound generation and changed source bytes of the same length
- **WHEN** verification runs
- **THEN** it reports stale inputs without creating or repairing files
- **AND** no engine or campaign state is loaded.

### Requirement: CoordinateSoundVersionsAndSizesAtomically

`prepare-data --sounds` SHALL require current sound preparation and publish
schema 5+ (364 tables plus pinned sound directory/SHA-256), advertising common
sound versions and measured iOS sizes while leaving other languages/Android sizes
intact. For sound resources absent from source checksum tables, preparation
SHALL append one conforming checksum row per missing ID with its measured iOS
size so verification stays strict. Feature flags persist; failures preserve state.

#### Scenario: Decrease a source file version

- **GIVEN** sound and table versions were already published
- **WHEN** sound inputs use a lower source version and are explicitly prepared again
- **THEN** the new table generation publishes higher sound and table client versions
- **AND** overflow fails before replacing the active pointer.

#### Scenario: Synthesize missing sound checksum rows during preparation

- **GIVEN** a prepared sound snapshot containing resource IDs absent from the source `F_RESOURCE_CHECKSUM_MST` or `F_RESOURCE_MAP_CHECKSUM_MST`
- **WHEN** coordinated table preparation and read-only verification run
- **THEN** preparation appends one schema-conforming checksum row per missing resource ID populated with the prepared iOS byte size
- **AND** subsequent read-only verification passes strictly without synthesizing rows.

### Requirement: BindSoundFilesWithoutCopyingTheCorpus

Coordinated table manifests SHALL reference immutable sound files without copying
them or retaining all banks in memory, validating pinned refs/tables and current
sound freshness before state imports (releasing lock on failure). Bound engines
SHALL keep their sound generation for life; unbound engines stay unaffected.

- **Implementation**: `load::source/ios_server/native_sounds.py`
- **Implementation**: `open_prepared::source/ios_server/preparation.py`

#### Scenario: Replace the current sound pointer

- **GIVEN** a coordinated table snapshot pins a valid immutable sound generation
- **WHEN** the mutable sound pointer changes or becomes corrupt
- **THEN** inspection still validates the pinned files and resource tables
- **AND** freshness verification reports the changed preparation without substitution.

### Requirement: DeliverExactSoundBanksReadOnly

Prepared sound bindings SHALL serve exact GET/HEAD paths read-only (one bank at
a time), verifying containment, length, and SHA-256 before replying and omitting
HEAD bodies. Unknown/old versions SHALL 404; damaged/missing/escaping files
SHALL return empty 500 without converting, downloading, or mutating campaigns.

- **Implementation**: `Delivery::source/ios_server/native_sounds.py`
- **Implementation**: `serve::source/ios_server/table_delivery.py`

#### Scenario: Corrupt a bank after binding

- **GIVEN** an initialized engine with a verified sound binding
- **WHEN** a bound file changes or escapes its generation before GET or HEAD
- **THEN** delivery fails visibly with an empty 500 response
- **AND** no source fallback, conversion or filesystem mutation occurs.

### Requirement: PrepareReplayHomeArtworkExplicitly

prepare-home-banners SHALL read event-art/history mappings and available exact
native PNGs, preserve every image byte, and publish a private immutable generation
through assets/home-banners/current.json. It SHALL validate names, identities,
containment and PNGs, deduplicate identical files, report missing sources, reuse
identical inputs and preserve the active pointer on publication failure.

- **Implementation**: `prepare::source/ios_server/home_banners.py`

#### Scenario: Supply previously missing event art

- **GIVEN** a home artwork snapshot reports a missing source PNG
- **WHEN** the PNG becomes available and preparation runs again
- **THEN** a new immutable generation includes its original bytes and clears the gap
- **AND** no campaign or shared source file changes.

### Requirement: SelectReplayHomeRowsFromRecordedPolicy

The home carousel SHALL use recorded enabled/limit/tap policy (default enabled,
6 images, limit 1–52) and prepared art, selecting active annual events by release
descending and deduplicating filenames. Disabled, unprepared, unanchored, or
finished replay SHALL use era fallback; queries SHALL not mutate campaign facts.

- **Implementation**: `entries::source/server/revival_marquee.py`
- **Implementation**: `rows::source/server/revival_marquee.py`

#### Scenario: Roll the replay week forward

- **GIVEN** recorded policy and immutable prepared images
- **WHEN** the campaign enters another replay week
- **THEN** rows reflect the active event policy without a retained week-selection cache
- **AND** missing images and duplicate filenames consume no extra slots.

### Requirement: PreserveNativeHomeCacheAndTapContracts

Rows SHALL use banner ID `7000000 + area`, snapshot generation as cache version,
local `HomeBanner_<id>.png` URLs, and rebased UTC windows. Eligible taps SHALL
use type-6 stage-list links; native/disabled taps retain Vortex links. Both
carriers SHALL share selection and `MARQUEE_FLAG` controls; legacy stays unchanged.

- **Implementation**: `event_link::source/server/revival_marquee.py`
- **Implementation**: `marquee_rows::source/server/ffbe_banner.py`

#### Scenario: Return the home flag and carousel rows

- **GIVEN** a prepared iOS engine with active available replay art
- **WHEN** native GameSetting and home-marquee replies are projected
- **THEN** the enable flag and rows agree and every image URL resolves to bound bytes
- **AND** an explicit MARQUEE_FLAG override retains its effect.

### Requirement: VerifyAndDeliverHomeArtworkWithoutPreparation

`verify-home-banners` SHALL validate PNGs, hashes, lengths, dimensions, paths,
and freshness via `inspect` read-only without engine imports. Prepared engines
SHALL bind metadata-only `ImageArtifact` snapshots; GET/HEAD SHALL verify
contained regular files via `VerifiedBlobSource`, stream GET, omit HEAD bodies,
404 unknown URLs, and empty-500 damaged/escaping files.

#### Scenario: Change artwork after publication

- **GIVEN** a valid home snapshot and changed same-size source bytes or metadata
- **WHEN** verification runs or a prepared engine starts
- **THEN** stale inputs fail visibly without automatic preparation or save changes

- **Implementation**: `inspect::source/ios_server/home_banners.py`
- **Implementation**: `load::source/ios_server/home_banners.py`
- **Implementation**: `current::source/ios_server/home_banners.py`
- **Implementation**: `Banners::source/ios_server/home_banners.py`
- **Implementation**: `open_contained_blob::source/ios_server/verified_blob.py`
- **Implementation**: `serve::source/ios_server/banner_delivery.py`
- **AND** an existing bound engine retains its verified image generation.

#### Scenario: Corrupt or escape a bound home image after startup

- **GIVEN** an initialized engine or verified home snapshot binding
- **WHEN** a published home PNG is damaged, missing, replaced by a FIFO or escapes via symlink before GET or HEAD
- **THEN** delivery fails before success headers with an empty 500 response
- **AND** descriptors close cleanly without source fallback or writes.

### Requirement: PreparePinnedEnglishLabels

Preparation SHALL apply pinned English text rules across all 25 label families
(including all 13 added revival bundles), preserving existing text for append-only
rules, replacing missing/raw/TFA/Japanese placeholders via hook fills, and naming
products from English reward names or the 44-item fallback without altering
catalogue selection, payments, rewards, RNG, eligibility, or stock.

#### Scenario: Preserve usable English

- **GIVEN** shipped English names and missing or placeholder hook text
- **WHEN** native labels are prepared
- **THEN** existing usable English remains unless a declared override applies
- **AND** required additions retain native columns/padding and matching index checksums.

### Requirement: PrepareRecordedEconomyDisplays

Native preparation SHALL read the slot's recorded economy policy without loading
a player or repairing saves (marking env defaults provisional if absent), and
normalize Lapis fields in `F_CHALLENGE_MST`, `F_PANEL_QUEST_MST`,
`F_SP_CHALLENGE_MST`, `F_RB_SS_MST`, and `F_RB_SS_REWARD_MST` from original
source rows while leaving source rewards unchanged. Changed settings SHALL
require explicit re-preparation with higher versions.

#### Scenario: Rebuild after an economy edit

- **GIVEN** a snapshot prepared with a recorded multiplier of five
- **WHEN** that slot records three and prepare-data runs again
- **THEN** an original 20-Lapis master reward displays 60 in the new generation
- **AND** the previous 100-Lapis display remains in the old generation without any grant.

### Requirement: ContainCdnFallbackPaths

CDN exact lookups, version-token fallbacks, and indexed artwork fallbacks SHALL
validate resolved paths against permitted content roots before opening files.

#### Scenario: Reject a symlink fallback

- **GIVEN** a resource or artwork index pointing to a private file outside content
- **WHEN** the client requests that resource, including through a version fallback
- **THEN** the file is not returned
- **AND** valid public resources and artwork remain available.

### Requirement: HostConnectivityWithoutGameplay

The connectivity service SHALL serve public setup/profile and hello routes on
HTTP and HTTPS, without importing the engine, creating saves, or serving game
assets. Unknown paths SHALL return 404; gameplay POSTs SHALL return 503.

#### Scenario: Reach the Mac from Safari

- **GIVEN** the iPhone uses the Mac for home-Wi-Fi DNS and trusts the installed CA
- **WHEN** Safari opens the canonical HTTPS hello URL
- **THEN** the page loads without a certificate warning
- **AND** a distinct secure-connection confirmation replaces the HTTP setup steps
- **AND** the page identifies the connection-check scope.

### Requirement: ForwardOrdinaryDns

UDP and TCP DNS SHALL answer game-domain IPv4 queries with the selected Mac
address, return empty IPv6 game answers, and forward ordinary domains to the
Mac’s upstream IPv4 resolver. Domain suffix matching SHALL respect label
boundaries. Local upstream loops SHALL be rejected. Failed/mismatched upstream
responses SHALL return SERVFAIL. Malformed requests SHALL not stop listeners.

#### Scenario: Resolve game and ordinary domains

- **GIVEN** the DNS listener is running
- **WHEN** a client queries a game domain or an ordinary domain
- **THEN** game-domain IPv4 queries return the selected Mac address, IPv6 game queries return empty answers, and ordinary domains are forwarded to the upstream IPv4 resolver

### Requirement: RestrictHomeNetworkAccess

Public HTTP/HTTPS and DNS SHALL accept only loopback and the selected home
subnet. Certificates and private keys SHALL not be served through filesystem
paths. A private, user-owned control socket SHALL provide status and stop.

#### Scenario: Reject clients outside loopback and home subnet

- **GIVEN** public HTTP/HTTPS and DNS listeners are running
- **WHEN** a request arrives from outside loopback and the selected home subnet
- **THEN** the connection is rejected while the private control socket remains available for status and stop

### Requirement: BindBeforeReady

The service SHALL bind TCP/UDP DNS, HTTP, HTTPS, and control before announcing
readiness (initializing the prepared engine only after binding and before starting
listeners), releasing resources and locks on failure. Matching startups SHALL
reuse the instance; conflicts SHALL fail, and SIGINT/SIGTERM/stop SHALL wait for
the runtime lock to release.

#### Scenario: Bind listeners before announcing readiness

- **GIVEN** the service is starting in gameplay mode
- **WHEN** startup runs
- **THEN** TCP/UDP DNS, HTTP, HTTPS, and control sockets are bound and the prepared engine is initialized before readiness is announced

### Requirement: PreserveCertificateIdentity

Setup SHALL prepare a dedicated checksum-locked Python 3.12 environment and
private CA. The root identity and each leaf key/certificate pair SHALL be
atomic files. Repeated setup and leaf renewal SHALL retain the CA and profile
UUIDs. Root corruption/loss SHALL fail without implicit replacement. Leaf
renewal SHALL reload TLS without requiring listener restart. Diagnostic queries
SHALL not generate or repair certificates. Logs SHALL have bounded retention.

#### Scenario: Retain CA and profile UUIDs across repeated setup

- **GIVEN** an existing checksum-locked Python 3.12 environment and private CA
- **WHEN** setup is repeated or leaf certificates are renewed
- **THEN** the CA and profile UUIDs are retained and TLS reloads without restarting listeners

### Requirement: ReadLocalManagedPackManifest

Managed-pack commands SHALL validate a local schema-1 manifest, preserve its exact
bytes and Android application metadata, skip only client-assets, and retain pack
order. plan-data SHALL report missing-layer sizes without transfer or writes.

- **Implementation**: `read::source/ios_server/pack_manifest.py`, `plan::source/ios_server/pack_install.py`

#### Scenario: Preview the bundled release

- **GIVEN** the bundled manifest and an empty separate data directory
- **WHEN** plan-data runs
- **THEN** it reports 18 selected packs and their compressed and expanded sizes
- **AND** the manifest, data directory, campaign and runtime remain unchanged.

### Requirement: ResumeVerifiedPackTransfers

Explicit fetch-data SHALL resume partial ZIPs, restart when ranges are ignored,
and require exact length and SHA-256 before promotion. Invalid ranges, oversized
responses and unsafe redirects SHALL fail. Interrupted transfers SHALL remain
available for a later explicit retry.

- **Implementation**: `fetch::source/ios_server/pack_download.py`

#### Scenario: Resume an interrupted transfer

- **GIVEN** a partial archive and a server supporting HTTP ranges
- **WHEN** fetch-data is retried
- **THEN** the request starts at the saved byte offset
- **AND** only a complete checksum-verified archive is promoted.

#### Scenario: Use existing archives

- **GIVEN** archive-dir contains a ZIP named by digest, pack ID or published basename
- **WHEN** fetch-data needs that layer
- **THEN** it validates and extracts the ZIP without modifying it or transferring bytes.

### Requirement: ValidateManagedZipLayers

Extraction SHALL restrict paths to supported content and registry destinations,
reject traversal, links, special entries, duplicates and case/Unicode collisions,
and enforce expanded sizes. Android-only `static/client/game-assets.apk` entries
SHALL be skipped after regular-file checks while accounting for skipped bytes
against expanded size and keeping prior layers compatible. Verified layers SHALL
be reused by archive hash; saves and APK resources SHALL be excluded.

#### Scenario: Refuse an unsafe later pack

- **GIVEN** a valid first pack and a later unsafe ZIP
- **WHEN** fetch-data runs
- **THEN** the completed first layer is retained for retry
- **AND** no incomplete generation becomes active.

#### Scenario: Skip Android-only APK entries in managed delta packs

- **GIVEN** a managed release pack containing supported native/static content alongside `static/client/game-assets.apk`
- **WHEN** managed pack extraction and subsequent read-only layer verification run
- **THEN** `static/client/game-assets.apk` is not written into the extracted layer or merged generation
- **AND** the layer's extracted file sizes plus recorded skipped bytes equal the pack's declared expanded size
- **AND** previously extracted layers without skipped entries continue to verify unchanged.

### Requirement: RebuildOrderedManagedOverlay

Each managed generation SHALL rebuild the full overlay from verified immutable
layers in manifest order, with later exact paths winning. Removing or reordering
a pack SHALL restore the appropriate earlier file and omit removed-only files.
Unchanged layers SHALL require neither download nor extraction.

- **Implementation**: `merge::source/ios_server/pack_layers.py`

#### Scenario: Remove an override

- **GIVEN** a patch overrides a base file and adds another file
- **WHEN** a replacement manifest removes both patch entries
- **THEN** the new generation contains the base version and omits the patch-only file
- **AND** the old generation retains its original bytes.

### Requirement: ProjectFinalNativePackRegistry

The final overlay SHALL project validated registry.json versions into a sanitized
gamedata.xml before publication, matching the Android bootstrap's post-extraction
update. Source archives, immutable layer XML and previous generations SHALL retain
their original bytes.

- **Implementation**: `project_registry::source/ios_server/managed_content.py`

#### Scenario: Apply a later registry update

- **GIVEN** a base XML version of one and a later registry version of two
- **WHEN** the ordered installation is built
- **THEN** the active native XML reports two
- **AND** the base layer XML and previous generation still report one.

### Requirement: ActivateManagedInstallationAtomically

fetch-data SHALL hold private-runtime and shared-install locks, reject existing
prepared or flat managed trees, check free space, and verify the complete staged
payload before replacing its pointer. Failure SHALL preserve the previous active
generation. Previous layers and generations SHALL be retained.

- **Implementation**: `fetch::source/ios_server/pack_install.py`

#### Scenario: Retry a failed activation

- **GIVEN** a complete new generation whose pointer replacement failed
- **WHEN** fetch-data runs again
- **THEN** the old pointer remains authoritative until successful replacement
- **AND** completed layers and the matching unpublished generation can be reused.

### Requirement: PinManagedContentGeneration

Configuration SHALL resolve a managed pointer once, retain the logical data root
as its containment boundary, and bind engine paths to that physical generation.
Prepared host and flat managed inputs SHALL remain supported. New generations
SHALL invalidate earlier prepared provenance until explicit re-preparation.

- **Implementation**: `resolve::source/ios_server/managed_content.py`, `Configuration::source/ios_server/config.py`

#### Scenario: Update after preparing native assets

- **GIVEN** an engine configuration pinned to a prepared managed generation
- **WHEN** a new manifest becomes active
- **THEN** the old configuration retains its original content paths
- **AND** a fresh configuration detects stale assets until prepare-data runs.

### Requirement: VerifyManagedInstallationReadOnly

verify-packs SHALL check pointer, manifest and installation identities, exact file
inventory, payload lengths, hashes and native layout without engine imports or
writes. Missing, stale or corrupt installations SHALL fail without repair.
Successful raw installation SHALL continue reporting gameplay_ready false.

- **Implementation**: `verify::source/ios_server/pack_install.py`, `load::source/ios_server/managed_content.py`

#### Scenario: Detect a damaged payload

- **GIVEN** an active generation with missing or changed bytes
- **WHEN** verify-packs runs
- **THEN** it reports failure
- **AND** neither the installation nor the campaign is repaired or replaced.

### Requirement: StartPreparedNativeGameplayExplicitly

start SHALL require an initialized private campaign, current complete schema-5
tables with Vortex and sound bindings, and current summon/home snapshots before
state imports. It SHALL perform no download, preparation or campaign initialization.
serve SHALL retain its independent connection-only behavior.

- **Implementation**: `Gameplay::source/ios_server/hosting.py`

#### Scenario: Refuse missing prepared artwork

- **GIVEN** a campaign and coordinated tables but no home snapshot
- **WHEN** gameplay preflight runs
- **THEN** it reports the explicit preparation command without importing engine state
- **AND** no source, campaign or preparation record changes.

#### Scenario: Launch with prepared host assets and release metadata

- **GIVEN** checkout data/ contains only release metadata and source/out/browser-data/ has a native registry
- **WHEN** Play Exvius on iPhone.command runs without an explicit data selection
- **THEN** it selects the prepared host assets and retains the private iOS campaign
- **AND** explicit --data or FFBE_IOS_DATA selections take priority
- **AND** an existing repository installation, including an incomplete one, is never silently replaced by another data selection.

### Requirement: ShareHostingRuntimeLease

The prepared engine SHALL accept only a held InstanceLock for its own private
root when hosting supplies a lease. It SHALL retain standalone lock ownership
otherwise. Hosting SHALL keep that lease through active request drainage and
engine shutdown, avoiding a second lock acquisition.

- **Implementation**: `Engine::source/ios_server/engine.py`, `Service::source/ios_server/service.py`

#### Scenario: Share the transport lease

- **GIVEN** bound native listeners and one held private runtime lease
- **WHEN** the prepared engine initializes under hosting
- **THEN** initialization succeeds without reacquiring the lock
- **AND** a competing instance remains refused until all requests and engine resources close.

### Requirement: ComposeNativeGameplayTransport

Gameplay mode SHALL preserve canonical encrypted API, transaction and prepared
asset handling behind the existing restricted HTTP/HTTPS listeners. Public setup,
profile and hello GET/HEAD SHALL remain available. Native hosting SHALL refuse
engine debug/status/new-game routes. HEAD SHALL omit bodies.

- **Implementation**: `handler::source/ios_server/game_http.py`

#### Scenario: Initialize over TLS and fetch native content

- **GIVEN** a prepared host or managed corpus and a trusted local certificate
- **WHEN** encrypted InitializeRequest runs over HTTPS
- **THEN** its 364 native versions name the exact published table bytes
- **AND** GET/HEAD delivers tables, Vortex, sound and artwork with correct lengths.

#### Scenario: Damage a bound sound after startup

- **GIVEN** a running prepared host whose sound bank bytes change
- **WHEN** GET or HEAD requests that bank through HTTPS
- **THEN** it receives an empty 500 without stock fallback
- **AND** the private campaign remains unchanged.

#### Scenario: Stream a large bound sound

- **GIVEN** a prepared host with a multi-megabyte bound sound bank
- **WHEN** GET requests that bank
- **THEN** its size and SHA-256 are verified before response headers
- **AND** the same descriptor streams exactly the recorded length in bounded chunks
- **AND** request memory stays far below the bank size
- **AND** a non-regular file at the bank path is refused without blocking.

### Requirement: BoundNativePostFraming

Native POST SHALL require one nonnegative ASCII decimal `Content-Length` within
the route limit (4 MiB gameplay, 64 MiB reports, 64 KiB WebView) and reject
transfer encoding before dispatch, including `Expect: 100-continue`. Parsing
SHALL bound comparison before `int()` and canonicalize accepted headers.
Connections SHALL close with bounded socket timeouts.

- **Implementation**: `game_http.py`, `http.py`, `clash_delivery.py`, `rates_delivery.py`

#### Scenario: Reject oversized or ambiguous framing

- **GIVEN** missing, duplicate, negative, or non-ASCII-decimal `Content-Length`, `Transfer-Encoding`, or a syntactically valid decimal exceeding the route limit (including decimal text exceeding Python's 4,300-digit integer conversion limit)
- **WHEN** a native gameplay POST or HTTP/1.1 `Expect: 100-continue` POST arrives
- **THEN** syntactically invalid or ambiguous framing receives HTTP 400 and syntactically valid oversized decimals receive HTTP 413
- **AND** canonical action dispatch, report persistence, and Clash reward claims do not run
- **AND** the campaign, private reports, and save state remain unchanged

#### Scenario: Accept canonicalized leading-zero lengths within route limits

- **GIVEN** a native gameplay POST or bound report upload carrying a single nonnegative ASCII decimal `Content-Length` with leading zeroes (including more than 4,300 leading zeroes) whose value is at or below the route-specific limit
- **WHEN** the request arrives at the game HTTP framing adapter
- **THEN** the adapter parses the bounded length and canonicalizes `Content-Length` before downstream dispatch
- **AND** canonical dispatch or the WebView/report adapter receives the exact declared body without integer-conversion errors
- **AND** a value above 64 MiB for bound reports, 4 MiB for ordinary gameplay, or 64 KiB for native Clash/Drop Rates forms receives HTTP 413

### Requirement: ReuseOnlyMatchingHostingConfiguration

Repeated starts SHALL reuse only the same mode, logical data root, pinned content
generation, slot and network configuration. Changing those inputs SHALL require
explicit stop. status SHALL read actual service mode without loading the engine.
Foreground readiness SHALL remain one JSON document; request diagnostics SHALL use stderr.

- **Implementation**: `serve::source/ios_server/cli.py`, `Service::source/ios_server/service.py`

#### Scenario: Change mode or campaign while running

- **GIVEN** active gameplay hosting
- **WHEN** serve or a start with another data root or slot is requested
- **THEN** it reports a configuration conflict
- **AND** a matching start reports the current instance without another engine.

### Requirement: DrainNativeGameplayBeforeUnlocking

Shutdown SHALL stop accepts and wait for active game requests before unbinding
engine assets or releasing its runtime lease. Startup failure SHALL close bound
listeners and the application. Signal and control shutdown SHALL use this same
lifecycle; stop SHALL wait for socket and lock release before success.

- **Implementation**: `Service::source/ios_server/service.py`, `lifecycle::source/ios_server/commands.py`

#### Scenario: Stop during a response

- **GIVEN** an active game request is still running
- **WHEN** shutdown begins
- **THEN** the application and runtime lease remain held until the response completes
- **AND** the control socket and lease are released before a new instance can start.

### Requirement: BoundOwnedPrivateRequestRecords

Explicit gameplay startup and maintenance SHALL prune recognized canonical request
JSON records older than three days, then oldest-first above 300 MiB, under the
engine state lock. Other names and symlinks SHALL be excluded. Missing directories
SHALL remain absent. Queries SHALL not perform retention writes.

- **Implementation**: `prune::source/ios_server/request_retention.py`, `Gameplay::source/ios_server/hosting.py`

#### Scenario: Retain unrelated files

- **GIVEN** old and oversized canonical records alongside unrelated files and links
- **WHEN** maintenance runs
- **THEN** only eligible owned records are removed to meet the limits
- **AND** unrelated files and link targets retain their bytes.

### Requirement: InspectBoundStartupWithoutFalseReadiness

A control probe that times out while engine activation is pending SHALL report no
ready service and leave the held lease intact. A queued explicit stop SHALL set
shutdown intent even if its client disconnects before the response is written.
Neither condition SHALL permit a competing runtime instance.

- **Implementation**: `read_service::source/ios_server/runtime.py`, `ControlHandler::source/ios_server/http.py`

#### Scenario: Poll and stop during slow activation

- **GIVEN** the control socket is bound while engine activation waits
- **WHEN** status and stop probes time out before listeners start
- **THEN** readiness remains false and the runtime stays exclusively locked
- **AND** the queued stop is honored after activation even though its client disconnected.

### Requirement: PreserveGlobalVersionRowsInPreparedReplies

Prepared version projection SHALL retain existing F_MST_VERSION, F_RSC_VERSION,
F_APP_VERSION_IOS and F_APP_VERSION_AND rows unchanged. These bootstrap counters
SHALL not be treated as downloadable tables, inflated or synthesized. Only known
published native table identities SHALL receive prepared file versions.

- **Implementation**: `PreparedTables::source/ios_server/preparation.py`

#### Scenario: Project a mixed bootstrap version carrier

- **GIVEN** canonical global counters, known table rows and an unknown table row
- **WHEN** complete prepared versions are projected
- **THEN** global rows retain their original values and extra fields
- **AND** all 364 native tables advertise published versions while the unknown table is omitted
- **AND** the input reply and campaign remain unchanged.

<!-- manual -->
**Known Invariants**

- `revival_battle_updates.prepare` must initialize upgrade-only reward inputs
  independently of an existing base collection receipt when resuming a pending
  exploration after campaign upgrade. Preserve recorded collection RNG and
  previously initialized upgrade rewards, including empty rewards. Discovered
  November 17, 2026: base receipt placeholders suppressed first-clear Lapis and Gil.

- `revival_events.plan` must exclude pinned clone mission IDs independently of
  optional campaign upgrades, without writing save data. Discovered November 16,
  2026: clone filtering inside the update-policy branch exposed duplicate Mana
  Mystery difficulties in existing campaigns.

- The iPhone gameplay launcher must distinguish release metadata from installed
  content when selecting its default data directory. A metadata-only data/ folder
  must not hide existing prepared host assets; explicit selections and existing
  installations remain authoritative. Discovered November 12, 2026: unconditional
  selection of data/ failed on its missing client/shared_prefs/gamedata.xml.

- PreparedTables.project_versions must distinguish global bootstrap/version
  metadata from downloadable native table rows. A file-publication allowlist must
  not remove F_MST_VERSION or F_RSC_VERSION from canonical initialization replies.
  Discovered November 11, 2026 during physical-iPhone MST_LOAD_FAILED diagnosis:
  the complete-table filter dropped both original counters. Counter preservation
  is verified by regression tests; physical recovery requires an iPhone retry.

- iOS upfront resource sizes must describe the exact files selected by CDN overlay
  precedence. Repacked assets can retain their filename/version while changing
  length; trusting stale platform-size metadata then disagrees with downloaded
  bytes. Discovered November 11, 2026 during a physical 98%-download failure:
  three of 57 served upfront packs differed from their iOS size fields.

- Native diagnostic uploads must bypass gameplay commands, keep their bodies out
  of ordinary records, and be requested only on GameSetting while explicitly
  enabled. Periodic Home polling must never repeatedly request a whole device log.
  Discovered November 11, 2026 while porting the upstream 590d4fb diagnostic fix:
  the prior adapter neither acknowledged queued reports nor retained device errors.

- Synchronous summon detail dependencies must not remain solely in the bulk
  background queue. The native client loads gacha UI textures and the default
  monster preview immediately when entering detail. Discovered November 11, 2026:
  the crashed session reported missing gacha button textures and Ochu CSV/animation
  data while their intact packs were scheduled only as background downloads.

- cpk.encode_table must reuse string-pool offset zero for the native null
  sentinel. Comparing decoded text alone cannot distinguish a reserved null cell
  from an ordinary string containing the same characters. Discovered November
  11, 2026 while investigating Vortex GateScene's event_1115.png load failure:
  the original TOC used zero while the prepared TOC used offset 82. The encoding
  mismatch is reproduced by a binary-cell regression. The device later opened
  Vortex after a Home wait for background data; the encoding repair's causal
  contribution to that recovery was not isolated.

- The Drop Rates URL published in F_URL_MST must resolve the stock WebView's
  own gacha_id form request to the existing replay-aware rates renderer.
  Testing only an alternate browser/hook URL does not establish that contract.
  Discovered November 12, 2026: the advertised sg_summons_list.php route returned
  an empty 404 while the existing banner-specific HTML route returned valid rates.

- Unchanged native tables, sound banks, Vortex pack, and upfront CPKs must retain
  their previously published client versions across generations; unconditional
  per-generation re-versioning forces multi-gigabyte background cache invalidation
  and mid-download null master lookups (`EXC_BAD_ACCESS` at `0x60`/`0x90`).
  Discovered November 21, 2026 during generation 8 physical-iPhone crash
  diagnosis: re-versioning 239 unchanged tables (138 MB) and 735 sound banks
  (2.2 GB) triggered ~2.6 GB of background re-downloads.

- Upfront CPKs whose bytes drift from their advertised stock size (`size != advertised`)
  or prior generation SHA-256 must be published under a bumped managed native
  version from an immutable private blob store without mutating shared CDN data.
  Discovered November 21, 2026: upstream v0.1.35 modified four upfront CPKs in
  place without bumping their native version numbers.

- Native unit sprite/icon/illustration archives (`dir=unit`, matching
  `unit<N>[_sg][_common].cpk`) must be classified as upfront `TUTO` and measured
  by `upfront_resources.collect`, while keeping `LBMovie*` and `movie_sg*` video
  packs in the background queue. Unit List, Party, Equip, and Unit Detail scenes
  load unit icons/illustrations synchronously without triggering on-demand
  downloads. Discovered November 21, 2026: Global-original units such as Demon
  Rain, White Witch Fina, Elza, White Knight Noel, Santa Roselia
  (`unit1_sg_common.cpk`, index 520) and Dangerous Ariana (`unit2_sg_common.cpk`,
  index 521) sat behind ~4.5 GB of background movie packs with empty download
  class, and 16 JP-restored `unit*_common.cpk` packs (such as `unit4_common.cpk`
  for Hunter Lid/Lasswell/Jake) carried stale stock iOS size rows.
<!-- /manual -->

### Requirement: ReconcileUpfrontIosResourceSizes

Preparation SHALL measure audited CPKs from overlay-first CDN paths, recording
lengths/SHA-256s and updating only common/English iOS sizes. Audited CPKs with
positive versions absent from `F_RESOURCE_CHECKSUM_MST` SHALL record advertised
size `0` on collection and append one conforming checksum row per missing ID
with active locale iOS sizes during preparation, keeping verification strict.
Missing files SHALL be reported; escaping paths SHALL fail.

#### Scenario: Serve a patched upfront pack

- **GIVEN** a served pack has a different length than its original iOS size row
- **WHEN** native tables are prepared
- **THEN** the iOS size row matches the selected pack's actual bytes
- **AND** exact overlays take precedence without changing base or overlay files.

#### Scenario: Reconcile a new CPK absent from the source checksum table

- **GIVEN** an audited CPK registered in `F_RESOURCE_MST` and `F_RESOURCE_VERSION_MST_LOCALIZE` with a positive version and present on disk, but absent from `F_RESOURCE_CHECKSUM_MST`
- **WHEN** native tables are prepared and verified
- **THEN** collection records advertised size `0`, preparation bumps its served version and appends one schema-conforming `F_RESOURCE_CHECKSUM_MST` row with its measured iOS byte size, and read-only verification succeeds strictly.

### Requirement: BindUpfrontCpkFactsToPreparedGeneration

Upfront CPK provenance and coverage SHALL participate in the preparation identity.
Published size rows SHALL agree with recorded facts. Source edits, including
same-length changes, SHALL make verification stale until explicit preparation.
Failed collection/publication SHALL preserve the active pointer and campaign.

- **Implementation**: `prepare_data::source/ios_server/preparation.py`, `coverage::source/ios_server/upfront_resources.py`

#### Scenario: Change an upfront source after preparation

- **GIVEN** a current prepared size table and its source inventory
- **WHEN** the selected source changes bytes without changing length
- **THEN** read-only verification reports stale preparation
- **AND** a failed preparation never replaces the prior snapshot or repairs shared inputs.

### Requirement: CollectNativeReportsWithoutGameplayWrites

The prepared iOS engine SHALL bind a private diagnostic adapter; `EXVIUS_CLIENT_REPORTS=1`
SHALL request logs on `GameSetting` only. Uploads SHALL bypass gameplay commands
and return encrypted acknowledgments without saving when disabled or failing on
invalid/unsaved uploads when enabled. Closing SHALL unbind the adapter.

#### Scenario: Receive a queued log with diagnostics disabled

- **GIVEN** a native campaign and disabled diagnostic storage
- **WHEN** an encrypted queued report arrives
- **THEN** the reply acknowledges it without saving its body or changing campaign bytes
- **AND** periodic home replies never request another log.

#### Scenario: Accept a report with native manual padding

- **GIVEN** opt-in diagnostics and a valid report whose decrypted request ends with the client's complete manual PKCS#7 padding
- **WHEN** the report is uploaded through the native encrypted request path
- **THEN** the report is saved and acknowledged without a campaign write.

#### Scenario: Reject arbitrary data after a report document

- **GIVEN** opt-in diagnostics and a report document followed by bytes that are not its complete native manual PKCS#7 padding
- **WHEN** the decrypted upload is parsed
- **THEN** it fails without saving a report or returning a successful encrypted acknowledgment
- **AND** campaign state remains unchanged.

#### Scenario: Reject a deeply nested malformed report without dropping the request

- **GIVEN** opt-in diagnostics and an encrypted report whose JSON nesting exceeds the parser's supported depth
- **WHEN** the native report upload is decrypted and parsed
- **THEN** the response contains no successful encrypted acknowledgment
- **AND** no report is saved and campaign state remains unchanged
- **AND** a following valid report can still be received by the running service.

- **Implementation**: `ClientReports::source/ios_server/client_reports.py`, `project::source/ios_server/client_reports.py`, `parse_report_payload::source/ios_server/client_reports.py`

### Requirement: BoundAndKeepNativeReportsPrivate

Native report storage SHALL be atomic in the private runtime (`0600` under `0700`),
bounded to 3 reports and 128 MiB while ignoring symlinks/unrelated files. Bodies
SHALL be omitted from request records/logs, a read-only decoder SHALL decrypt
lines without gameplay state, and public routes SHALL never serve reports.

- **Implementation**: `save::source/ios_server/client_reports.py`, `prune::source/ios_server/client_reports.py`, `decode::source/ios_server/client_reports.py`

#### Scenario: Save a report larger than an ordinary gameplay request

- **GIVEN** opt-in diagnostics and a valid encrypted report larger than 4 MiB
- **WHEN** it arrives on the dedicated report route within its 64 MiB bound
- **THEN** it is saved privately and acknowledged without a campaign write
- **AND** its body is absent from ordinary records and cannot be fetched as an asset.

### Requirement: PreloadSynchronousSummonDependencies

Under `LEGACY_MENU_AND_UNITS` (superseded by `ALL_CPKS` at `PIPELINE_VERSION >= 7`),
preparation SHALL classify `gacha1_common.cpk`, `gacha1.cpk`, `monster3_common.cpk`,
and non-movie unit CPKs as upfront `TUTO`, keeping existing `TUTO`/`PRE_TUTO`,
omitting unversioned rows, and binding iOS sizes read-only.

- **Implementation**: `build::source/ios_server/native_tables.py`, `is_upfront_pack::source/ios_server/cpk_foreground_policy.py`, `collect::source/ios_server/upfront_resources.py`

#### Scenario: Open summon detail before the bulk movie queue finishes

- **GIVEN** the summon UI and default preview packs have background classifications
- **WHEN** native tables are prepared
- **THEN** those three dependencies are advertised for upfront download with exact iOS sizes
- **AND** source files and campaign remain unchanged.

#### Scenario: Open unit list or party before the bulk movie queue finishes

- **GIVEN** unit sprite/icon/illustration archives (`unit1_sg_common.cpk`, `unit4_common.cpk`, `unit22.cpk`) have empty background classifications
- **WHEN** native tables are prepared
- **THEN** the unit artwork packs are advertised as upfront TUTO with exact iOS sizes and managed versions when drifted
- **AND** under `cpk_foreground_policy.LEGACY_MENU_AND_UNITS`, movie packs remain background without entering upfront provenance.

### Requirement: PromoteAllVersionedCpksToForegroundDownload

Under `PIPELINE_VERSION = 10` (`cpk_foreground_policy.BOUNDED_FOREGROUND_CPKS`), preparation SHALL promote only synchronous upfront CPKs (`EARLY_PACKS`, `MENU_PACKS` including `spdungeon1_common.cpk`, `UNIT_ART_PACK`, `DEFINE` banners, and `spdungeon1.cpk`) to `TUTO` so `F_RESOURCE_MST` stays within iOS lasting-bind FD limits, while leaving other empty-phase CPKs background and still auditing/bumping all non-Vortex `.cpk` drift via `upfront_resources`.

#### Scenario: Bound foreground TUTO promotion while retaining full CPK drift auditing

- **GIVEN** `F_RESOURCE_MST` contains `PRE_TUTO`, `TUTO`, `tuto`, `DEFINE` banner CPKs, synchronous menu/unit/Vortex CPKs (`gacha1_common.cpk`, `unit1_sg_common.cpk`, `spdungeon1_common.cpk`), bulk empty-phase CPKs (`monster1_common.cpk`, `LBMovie100000225_common.cpk`), and `.acb` audio rows
- **WHEN** native tables are prepared under `PIPELINE_VERSION = 10` (`DEFAULT_POLICY`)
- **THEN** `DEFINE` banners, `EARLY_PACKS`, `MENU_PACKS` (including `spdungeon1_common.cpk`), and `UNIT_ART_PACK` rows are promoted to `TUTO`
- **AND** bulk empty-phase CPKs (`monster*`, `battlebg*`, `area*`, `LBMovie*`, `beastMovie*`) remain empty-phase `''` so `CriUtilFileLoader::loadLastingBindCpk` does not exhaust iOS open-FD/binder limits
- **AND** `PRE_TUTO`, `TUTO`, `tuto`, and `.acb` phase tags remain unchanged
- **AND** every non-Vortex `.cpk` row (including unpromoted bulk CPKs) is still audited by `upfront_resources.collect` and bumped into `upfront_packs` when drifted.

#### Scenario: Promote empty-phase and DEFINE CPKs including movies while preserving PRE_TUTO, TUTO, and audio rows

- **GIVEN** `F_RESOURCE_MST` contains `PRE_TUTO`, `TUTO`, `tuto`, `DEFINE` banner CPKs, empty-phase CPKs including `LBMovie*` / `movie_sg*`, and `.acb` audio rows
- **WHEN** native tables are prepared with explicit `cpk_foreground_policy.ALL_CPKS` (or `ALL_EMPTY_CPKS` / `LEGACY_MENU_AND_UNITS`)
- **THEN** `ALL_CPKS` promotes every empty-phase and `DEFINE` `.cpk` row to `TUTO` while preserving `PRE_TUTO`, `TUTO`, `tuto`, and `.acb` phase tags
- **AND** `ALL_EMPTY_CPKS` and `LEGACY_MENU_AND_UNITS` preserve their documented `DEFINE` and audit boundaries.

#### Scenario: Upgrade from prior pipeline 7 or 8 ALL_CPKS snapshot reuses unchanged artifacts

- **GIVEN** a schema-6 snapshot prepared under `PIPELINE_VERSION = 8` (`ALL_CPKS`) with bumped drifted CPKs, sound banks, and `spdungeon1.cpk`
- **WHEN** `prepare-data` runs under `PIPELINE_VERSION = 10` (`BOUNDED_FOREGROUND_CPKS`)
- **THEN** only `F_RESOURCE_MST` bumps to restore empty phase on bulk non-menu CPKs
- **AND** unchanged tables, sound banks, `spdungeon1.cpk`, and prior bumped `upfront_packs` retain their versions and `version_generation`.

- **Implementation**: `ForegroundCpkPolicy::source/ios_server/cpk_foreground_policy.py`, `BOUNDED_FOREGROUND_CPKS::source/ios_server/cpk_foreground_policy.py`, `DEFAULT_POLICY::source/ios_server/cpk_foreground_policy.py`, `target_phase::source/ios_server/cpk_foreground_policy.py`, `should_audit_upfront::source/ios_server/cpk_foreground_policy.py`, `build_masters::source/ios_server/native_tables.py`, `build::source/ios_server/native_tables.py`, `collect::source/ios_server/upfront_resources.py`, `prepare_data::source/ios_server/preparation.py`

### Requirement: ServeNativeDropRatesWebView

The iOS handler SHALL serve the published `GACHA_RATE_URL` for GET/HEAD/URL-encoded
POST under the state lock (bounded to 64 KiB and 128 fields; 400 invalid, 413
oversized, 404 unknown), rendering banner rates for `gacha_id` or the replay
catalogue without ID. It SHALL return UTF-8 HTML with exact `Content-Length` and
`no-store` (omitting HEAD body), bypassing command dispatch, saves, RNG, and logs.

#### Scenario: Open native banner rates

- **GIVEN** a prepared native Drop Rates URL and a replay-eligible summon
- **WHEN** the stock WebView posts its gacha_id and localization fields
- **THEN** the response matches the existing banner-specific rates HTML
- **AND** a later request can select another banner without retained form fields
- **AND** GET/HEAD query requests agree without commands, saves or RNG changes.

#### Scenario: Recover a request without a banner ID

- **GIVEN** the WebView requests the native rates path without gacha_id
- **WHEN** the page is served
- **THEN** it lists eligible replay summons with local rates links
- **AND** future summons and unescaped catalogue text are absent.

- **Implementation**: `owns::source/ios_server/rates_delivery.py`, `banner_id::source/ios_server/rates_delivery.py`, `serve::source/ios_server/rates_delivery.py`
- **Implementation**: `index_page::source/server/gacha_rates.py`

### Requirement: UpgradeRevivalCampaignExplicitly

The update planner SHALL inspect an iOS save and masters read-only; application
SHALL verify the planned save digest, lock the runtime, keep a backup, and
atomically replace the save. It SHALL preserve identity/anchor, repair confirmed
switches, invalid forms, and excessive carry counts, and report unknown rewards
without backpay or full-parity claims.

#### Scenario: Refuse an intervening campaign change

- **GIVEN** a read-only upgrade preview and a subsequently changed save
- **WHEN** application supplies the old digest
- **THEN** no campaign replacement or backup occurs.

#### Scenario: Preserve a save on publication failure

- **GIVEN** a matching digest and a confirmed repair
- **WHEN** publishing the candidate fails
- **THEN** the original campaign and its exact private backup remain available.

- **Implementation**: `build::source/ios_server/campaign_upgrade.py`, `plan::source/ios_server/campaign_upgrade.py`, `apply::source/ios_server/campaign_upgrade.py`
- **Implementation**: `document::source/server/revival_update.py`, `settings::source/server/revival_update.py`

### Requirement: SeparateUpdatedRosterCommands

iOS conversion SHALL resolve prism/fragment eligibility via native mode and
awakened-NV flag, validating the batch before consuming units and granting only
that mode's reward. Roster/map commands SHALL publish only after save; bulk fusion
SHALL be atomic, and awakening refusals SHALL use request-local message state
without charging or reporting success.

#### Scenario: Convert to prism without fragments

- **GIVEN** a unit eligible for both conversion menus
- **WHEN** an encrypted prism conversion succeeds
- **THEN** only its prism is saved and returned
- **AND** repeating the consumed-unit request grants nothing.

#### Scenario: Roll back a failed conversion save

- **GIVEN** a valid conversion
- **WHEN** persistence fails
- **THEN** both the roster and inventory retain their prior state.

- **Implementation**: `ConversionRules::source/server/revival_unit_rules.py`, `summon_unit::source/server/revival_unit_rules.py`
- **Implementation**: `convert::source/server/revival_unit_commands.py`, `mix::source/server/revival_unit_commands.py`, `awaken::source/server/revival_unit_commands.py`
- **Implementation**: `refuse::source/server/revival_messages.py`, `take::source/server/revival_messages.py`

### Requirement: ProjectUpdatedReplayAndNativeCatalogues

The recorded update policy SHALL select full historical banner runs, corrected
Global unit dates, supported late banners, and held-ticket offers read-only
(excluding unconfirmed late banners). One pure 5-star Select catalogue SHALL
govern purchases and preparation, preserving CBC/ECB ciphers, padding, and
original lines when appending records.

#### Scenario: Keep a long-running banner across replay weeks

- **GIVEN** an updated campaign and a banner spanning two historical slices
- **WHEN** either week's catalogue is queried
- **THEN** the banner remains available without changing the campaign.

- **Implementation**: `plan::source/server/revival_summons.py`, `event_runs::source/server/revival_history.py`, `plan::source/server/revival_events.py`
- **Implementation**: `extra_rows::source/server/revival_select.py`, `prepare::source/ios_server/update_tables.py`, `append_master::source/ios_server/table_codec.py`

### Requirement: RecordNativeBootstrapAndCarryFacts

Login/home commands SHALL record bounded hashed per-device function-table
receipts. Early projection SHALL require campaign identity and a returning
receipt without saving (`F_FUNCTION_MST` emitted only on exact version match;
resource catalog per `AdvertiseResourceCatalogEarlyForReturningDevices`). Carried
items SHALL be excluded from bags, bounded by ownership, and consumed once per
attempt (empty reports consume nothing).

#### Scenario: Match the returning phone's table generation

- **GIVEN** a phone that reached Home after downloading the function table
- **WHEN** its next cold launch requests early versions
- **THEN** the recorded function-table version is advertised
- **AND** a later prepared generation invalidates the `F_FUNCTION_MST` receipt until another login.

#### Scenario: Retry after refilling the item set

- **GIVEN** a battle whose carry consumption was settled and a subsequently refilled set
- **WHEN** the old result is repeated
- **THEN** no additional stock is consumed.

- **Implementation**: `next_receipt_ledger::source/server/revival_boot.py`, `record_receipt::source/server/revival_boot.py`, `synchronize::source/server/revival_boot.py`, `project_for_reply::source/server/revival_boot.py`, `project_early_versions::source/server/revival_boot.py`, `step::source/server/revival_boot.py`
- **Implementation**: `fit::source/server/revival_carry.py`, `settle::source/server/revival_carry.py`, `report::source/server/revival_quests.py`

### Requirement: AdvertiseResourceCatalogEarlyForReturningDevices

On `GetBackgroundDownloadInfoRequest` (`lEHBdOEf`), `project_for_reply` and
`project_early_versions` SHALL remain read-only, resolving `EarlyCatalogPolicy`
and delegating to `build_early_version_rows`. For returning `ios-revival` devices
with `EARLY_RESOURCE_CATALOG` enabled, it SHALL merge `F_RESOURCE_MST`,
`F_RESOURCE_VERSION_MST_LOCALIZE`, and `F_RESOURCE_CHECKSUM_MST` alongside
matched `F_FUNCTION_MST` into `c1qYg84Q`, segregated from `synchronize_revival_boot`.

#### Scenario: Returning device after a new prepared generation

- **GIVEN** a device recorded in `ios_native_boot.held` and a new prepared generation that bumped `F_FUNCTION_MST` and `F_RESOURCE_*`
- **WHEN** `lEHBdOEf` is handled
- **THEN** `F_FUNCTION_MST` is omitted from `c1qYg84Q`
- **AND** `F_RESOURCE_MST`, `F_RESOURCE_VERSION_MST_LOCALIZE`, and `F_RESOURCE_CHECKSUM_MST` are advertised at their new prepared versions without mutating `player.data` or `dirty`.

- **Implementation**: `EarlyCatalogPolicy::source/server/revival_boot.py`, `resolve_early_catalog_policy::source/server/revival_boot.py`, `build_early_version_rows::source/server/revival_boot.py`, `project_early_versions::source/server/revival_boot.py`, `project_for_reply::source/server/revival_boot.py`, `next_receipt_ledger::source/server/revival_boot.py`, `record_receipt::source/server/revival_boot.py`, `synchronize::source/server/revival_boot.py`, `step::source/server/revival_boot.py`
- **Implementation**: `validate_pipeline::source/server/ffbe_pipeline.py`

### Requirement: SettleRecordedUpdateQuestRewards

Exploration battle loads SHALL record collection RNG and project `vM21k0do` for
all campaigns without requiring `ios_revival_update` or creating `ios_reward_claims`;
updated loads SHALL record first-clear inputs independently. Completed attempts
with normal receipts SHALL grant bounded collection rewards (even `cleared=False`),
first-clear rewards, quest Gil, and LB EXP once without duplicating Riches/mission
bonuses; Guide projections SHALL be read-only.

#### Scenario: Bound collection payment to the recorded roll

- **GIVEN** a recorded three-item collection reward
- **WHEN** a successful result reports a larger quantity
- **THEN** at most three items are granted
- **AND** a repeated settlement grants nothing.

#### Scenario: Settle exploration collection points without the upgrade marker

- **GIVEN** a campaign without `ios_revival_update`
- **WHEN** an exploration battle is loaded and exited with `cleared=False` after collecting a harvest point
- **THEN** `vM21k0do` projects the rolled collection points at load without creating `ios_reward_claims`
- **AND** settlement credits the bounded harvested items once and re-projects `EWmQy52k` on retried results.

#### Scenario: Upgrade and resume a pending exploration

- **GIVEN** a pending exploration with a base collection receipt, including saved empty upgrade-reward placeholders
- **WHEN** the campaign is upgraded and the attempt is loaded again
- **THEN** first-clear and Gil inputs are recorded without changing its collection roll
- **AND** successful completion pays the recorded rewards once across retries and reloads.

- **Implementation**: `collection_enabled::source/server/revival_battle_updates.py`, `prepare::source/server/revival_battle_updates.py`, `settle::source/server/revival_battle_updates.py`
- **Implementation**: `plan::source/server/revival_lb.py`, `apply::source/server/revival_lb.py`
- **Implementation**: `register_holdings::source/server/revival_guide.py`, `rows::source/server/revival_guide.py`, `record_battle::source/server/revival_guide.py`

### Requirement: ComposeSupplementalIosPacks

The default iOS manifest SHALL preserve destination packs/metadata and add the
pinned summon-art pack (explicit manifests remain complete overrides). Install
SHALL keep ZIP containment/collision checks, allow only documented summon-art
dirs, and not claim completed image projection.

- **Implementation**: `read::source/ios_server/pack_manifest.py`, `destination::source/ios_server/pack_manifest.py`

#### Scenario: Preserve the destination release

- **GIVEN** the destination release manifest
- **WHEN** the iOS default manifest is queried
- **THEN** all destination pack definitions and application metadata remain intact
- **AND** the source manifest file is unchanged.

### Requirement: PreserveUnchangedNativeVersionsAcrossGenerations

Schema 6 preparation (`PIPELINE_VERSION >= 6`) SHALL resolve leaf artifacts
before master tables and carry forward prior `version` and `version_generation`
for unchanged SHA-256 artifacts meeting floor/offset bounds (`>= max(source_version,
version_floor)` and `>= 210000`). Only changed or floor-bumped artifacts SHALL
advance; overflow checks SHALL fail pre-build, schema 1–5 manifests remain
readable, and verification/loading stays read-only.

#### Scenario: Modify only one master table across generations

- **GIVEN** a prepared schema-6 generation
- **WHEN** only one master table's source bytes change and native preparation runs
- **THEN** only that table receives a higher version and current `version_generation`
- **AND** all other 363 tables, sound banks, Vortex pack, and unchanged upfront CPKs retain their prior versions
- **AND** read-only verification succeeds without writing files.

- **Implementation**: `next_generation::source/ios_server/version_policy.py`, `resolve_managed::source/ios_server/version_policy.py`, `validate_version::source/ios_server/version_policy.py`, `prepare_data::source/ios_server/preparation.py`

### Requirement: ReversionAndDeliverDriftedUpfrontCpks

Schema 6 preparation SHALL bump an upfront CPK's managed version when `size != advertised`,
`sha256` changes, or a prior bump fell below `source_version` (carrying forward
unchanged hashes; excluding `6108101` when Vortex art is enabled). Bumped CPKs
SHALL stage atomically via `O_NOFOLLOW` into `assets/upfront/blobs/<sha256>.cpk`.
`table_delivery.serve` SHALL verify containment/SHA-256 (200 GET/HEAD, 404
superseded/stock, 500 corrupt/escaping) and pass unbumped stock CPKs to `capture_server.py`.

#### Scenario: Upgrade a schema-5 snapshot containing a stock-drifted upfront CPK

- **GIVEN** a schema-5 generation containing a stock-drifted upfront CPK (`size != advertised`) alongside unchanged tables, sound banks, and Vortex pack
- **WHEN** schema-6 `prepare-data` runs
- **THEN** the drifted upfront CPK is bumped into the managed version namespace, staged under `assets/upfront/blobs/`, and advertised in `F_RESOURCE_VERSION_MST_LOCALIZE` and `F_RESOURCE_CHECKSUM_MST`
- **AND** unchanged tables, sound banks, and Vortex pack retain their prior versions
- **AND** GET/HEAD for the bumped path returns 200 while the stock version returns 404.

- **Implementation**: `resolve_upfront::source/ios_server/version_policy.py`, `resolve::source/ios_server/upfront_resources.py`, `BlobStore::source/ios_server/upfront_store.py`, `UpfrontDelivery::source/ios_server/upfront_store.py`, `serve::source/ios_server/table_delivery.py`

### Requirement: ManagePartyEditAndEquipPersistence

Under `ios-revival`, `PartyDeckEditRequest` (`TS5Dx9aZ`) and `UnitEquipRequest`
(`pB3st6Tg`) SHALL run atomically via `revival_battle_commands.settle`, keeping
`legacy` and symmetric exit projections (`mRPo5n2j` -> `TS5Dx9aZ` -> `pB3st6Tg`).
`TS5Dx9aZ` SHALL persist `party.arena_active_deck` (`8PEB5o7G`); `pB3st6Tg` SHALL
persist `deck_loadouts`/`arena_deck_loadouts`, sync `active_deck` to `roster`,
protect worn gear, and project `IqkX0gV1`/`TJ9eL80N` read-only.

#### Scenario: Multi-deck Manage Party exit saves Party 2 equipment across reload without dropping Party 1

- **GIVEN** an initialized `ios-revival` save with units across Party 1, Party 2, and Party 3
- **WHEN** `mRPo5n2j`, `TS5Dx9aZ` (switching `active_deck` to `"2"`), and `pB3st6Tg` (carrying `"xBi3L6yR": "1"`, `"r21y0YzS": "1;2"`, and `;`-delimited equipment, materia, vision card, and skin segments) run in sequence
- **THEN** `TS5Dx9aZ` omits `TJ9eL80N` and `B71MekS8`, `pB3st6Tg` omits `5Eb0Rig6`, `49rQB3fP`, and `8PEB5o7G`, `TJ9eL80N` preserves `r21y0YzS="0"` rows for Party 1 alongside `r21y0YzS="1"`/`"2"` rows for Party 2 and Party 3, same-unit distinct gear across Party 1 and Party 2 persists in `party.deck_loadouts` and `X07iYtp5` after reload, pre-existing Track A saves migrate without losing Party 1 gear, and `state_coherence_issues()` remains empty.

#### Scenario: Mixed party types and failed save preserve valid updates and atomic invariants

- **GIVEN** an `Er92Kdhm` batch mixing a valid `xBi3L6yR="1"` row with an unsupported `xBi3L6yR` row (such as `"99"`), or an unowned item / simulated save `OSError`
- **WHEN** `UnitEquipRequest` executes under `ios-revival`
- **THEN** unsupported rows are logged without dropping the valid Normal Party row, while invalid/unowned items or persistence failures leave `player.data` and save bytes unchanged.

#### Scenario: Arena equipment edits persist independently per deck and are protected from sale

- **GIVEN** an initialized `ios-revival` save with units in Party 1 (deck `"0"`) and Party 2 (deck `"1"`) wearing Normal Party equipment
- **WHEN** `UnitEquipRequest` (`pB3st6Tg`) submits `Er92Kdhm` with `"xBi3L6yR": "2"`, `"r21y0YzS": "0;1"`, and distinct equipment/materia/vision card loadouts for Arena Party 1 and Arena Party 2
- **THEN** the Arena loadouts persist under `party.arena_deck_loadouts` without altering `party.deck_loadouts` or Normal Party `roster` gear, `IqkX0gV1` in `pB3st6Tg`, login `X07iYtp5`, and `RbEntryRequest` projects the per-deck Arena rows across reload, `owned_equipment_counts` and shop sale validation protect the Arena-equipped items, and `state_coherence_issues()` remains empty.

#### Scenario: Selecting Arena Party 2 persists across matching and battle start

- **GIVEN** an initialized `ios-revival` save with Normal Party `active_deck` on Party 1 (`"0"`) and distinct units in Party 2 (`"1"`)
- **WHEN** `PartyDeckEditRequest` (`TS5Dx9aZ`) sends `CN92arJK` with `"xBi3L6yR": "2"`, `"r21y0YzS": "0"`, and `"igrz05CY": "1"`, followed by `RbMatchingRequest`, `RbStartRequest`, and `RbEndRequest`
- **THEN** `party.arena_active_deck` persists `"1"` while `party.active_deck` remains `"0"`, `8PEB5o7G` emits `"igrz05CY": "1"`, `RbMatchingRequest` and `RbStartRequest` do not revert the Arena party to Party 1, and `RbStartRequest` / `RbEndRequest` validate the battle against Party 2's units.

- **Implementation**: `owned_equipment_counts::source/server/revival_party_domain.py`, `sync_active_deck_to_roster::source/server/revival_party_domain.py`, `MultiDeckWireLoadoutParser::source/server/revival_party_commands.py`, `OwnershipValidator::source/server/revival_party_commands.py`, `PerDeckLoadoutStore::source/server/revival_party_commands.py`, `apply_unit_equip::source/server/revival_party_commands.py`, `apply_party_deck_edit::source/server/revival_party_commands.py`, `filter_reply_groups::source/server/revival_party_projections.py`, `PerDeckEquipmentStrategy::source/server/revival_party_projections.py`, `reconcile_equipped_counts::source/server/revival_party_projections.py`, `reconcile_materia_counts::source/server/revival_party_projections.py`, `project_equip_rows::source/server/revival_party_projections.py`, `arena_equip_rows::source/server/player_state.py`, `party_load::source/server/exvius_actions_expedition.py`, `item_sell::source/server/exvius_actions_shops.py`, `reply_pipeline::source/server/ffbe_pipeline.py`, `_party::source/server/exvius_arena.py`

### Requirement: HashUpfrontCpksConcurrentlyWithinBounds
Upfront CPK collection SHALL hash selected contained CPK files concurrently using at most four active workers, four open file descriptors, and 1 MiB streaming read buffers per worker without caching results across calls. Every selected CPK byte SHALL be streamed and counted from actual reads rather than file metadata, and assembled provenance records SHALL match the sequential oracle in original resource-row and locale order.

#### Scenario: Produce sequential-equivalent provenance under out-of-order completion
- **GIVEN** multiple contained CPK files including content larger than 1 MiB and a short final chunk
- **WHEN** upfront CPK collection hashes them concurrently and workers complete out of input order
- **THEN** every provenance record matches the sequential result in key, path, relative path, source version, byte count, SHA-256, advertised size, and input order
- **AND** concurrent active workers, open descriptors, and in-flight tasks never exceed four.

#### Scenario: Detect same-size and same-mtime CPK edits without caching
- **GIVEN** a contained CPK whose bytes are modified between two collection calls while preserving file length and modification time
- **WHEN** the second upfront CPK collection or read-only verification runs
- **THEN** the full file is re-read and re-hashed
- **AND** the resulting provenance digest changes and marks a previously current snapshot stale.

#### Scenario: Preserve overlay precedence and missing-asset reporting
- **GIVEN** an asset present in both the CDN overlay and base root alongside a missing declared CPK asset
- **WHEN** upfront CPK collection runs concurrently
- **THEN** the overlay file is selected and hashed while the base file remains untouched
- **AND** the missing resource key is reported in sorted `missing` without inventing a size.

### Requirement: RevalidateUpfrontCpkContainmentBeforeHashing
Each upfront CPK hash operation SHALL revalidate that the selected source path resolves within the configured shared data root immediately before opening while retaining the original selected relative path in provenance records. Escaping symlinks, zero-byte CPK files, missing advertised sizes, and duplicate resource identities SHALL fail without producing provenance.

#### Scenario: Reject escaping symlink and zero-byte CPK inputs
- **GIVEN** a selected CPK path that resolves outside the shared data root via symlink or contains zero bytes
- **WHEN** upfront CPK collection runs
- **THEN** collection raises a validation error before returning provenance
- **AND** existing prepared snapshots and external target files remain unchanged.

### Requirement: AbortUpfrontCollectionCleanlyOnHashFailure
When hashing any upfront CPK fails, collection SHALL stop scheduling additional files, cancel pending work, await worker cleanup, and propagate the error without returning partial provenance. Preparation hash failures SHALL leave the active snapshot pointer and campaign bytes unchanged so a corrected retry succeeds. Read-only verification and gameplay startup SHALL hash concurrently without writes, network I/O, nested runtime locks, or premature engine imports.

#### Scenario: Preserve active snapshot on preparation hash failure and publish on retry
- **GIVEN** a valid prepared snapshot and a subsequent explicit preparation whose CPK hashing fails on one file
- **WHEN** `prepare-data` runs and fails, then runs again after the hashing fault is resolved
- **THEN** the failed run publishes no blob or snapshot pointer and leaves the prior snapshot byte-identical
- **AND** the corrected retry re-hashes all selected inputs and publishes cleanly once.

#### Scenario: Keep read-only verification and startup lease isolated during concurrent hashing
- **GIVEN** a prepared disposable snapshot and synthetic campaign configuration
- **WHEN** `verify-data` runs or prepared gameplay startup validates inputs under its existing runtime lease
- **THEN** `verify-data` performs no filesystem writes, network sockets, writer-lock acquisition, or engine-module imports
- **AND** gameplay startup acquires no nested runtime lock and closes startup resources on validation failure.

### Requirement: DifferentiateHandlerErrorsInConnectivityLog
The iOS HTTP/HTTPS server error handler SHALL distinguish TLS and socket transport errors from uncaught application exceptions, logging the exception type and safe summary/location for application exceptions without recording request bodies, headers, or credentials.

#### Scenario: Log TLS or socket failure as a transport error
- **GIVEN** an incoming iOS client connection whose handler fails with `ssl.SSLError` or a socket `OSError`
- **WHEN** the server invokes `handle_error`
- **THEN** the connectivity log records the TLS/client connection failure message without leaking request data.

#### Scenario: Log uncaught application exception with exception details
- **GIVEN** an incoming iOS request whose handler raises a non-transport Python exception such as `KeyError` or `ValueError`
- **WHEN** the server invokes `handle_error`
- **THEN** the connectivity log records that a request handler exception occurred along with the exception class, message, and failing frame location
- **AND** does not attribute the failure to certificate trust or hostname configuration, and does not log request bodies or headers.

### Requirement: GateWholeStateStagingOnStageableRequestInput
The per-request pipeline SHALL snapshot the whole campaign for field-treasure settlement, and enter the full-player staged candidate for party deck edits, only when the decoded request carries input those commands act on. A request carrying neither SHALL leave campaign data, dirty flag, player identity, and saved bytes untouched without cloning the campaign. Requests that carry such input SHALL keep their existing rollback and atomicity.

#### Scenario: Skip campaign cloning for requests without treasure or deck-edit input
- **GIVEN** an initialized live `ios-revival` campaign with a roster, inventory, and saved bytes recorded
- **WHEN** a request carrying neither a town-chest group, a mission chest group, nor a deck-edit group passes through the treasure and deck-edit steps
- **THEN** no whole-campaign snapshot and no staged player candidate is created
- **AND** `player.data`, the dirty flag, the `State.player` object identity, and the save file bytes equal their values before the request
- **AND** the reply equals the reply produced by always taking the snapshot.

#### Scenario: Match the always-stage oracle across request shapes
- **GIVEN** an always-stage serial oracle and the gated implementation, each on its own copy of the same campaign
- **WHEN** both process the same table of bodies: absent, empty, malformed JSON, a non-object JSON value, an object without the groups, a group that is not a list, a group list with only non-object rows, a group naming unknown towns or decks, and valid settlement or deck-edit bodies
- **THEN** replies, final `player.data`, dirty flag, and recorded diagnostic notes are equal for every shape
- **AND** the snapshot or staged candidate is created exactly when the body carries stageable input.

#### Scenario: Keep rollback for treasure settlement that fails midway
- **GIVEN** a request whose town-chest or mission-chest rows reach a reward grant that raises before completion
- **WHEN** the treasure step runs
- **THEN** the snapshot is taken before any mutation, the campaign data and dirty flag are restored, and the exception propagates
- **AND** a retried identical request after the fault is cleared credits each chest once.

#### Scenario: Keep staged deck edit, malformed-body diagnostic, and frozen policy
- **GIVEN** a deck-edit request group, a malformed non-empty body, and a campaign in frozen mode
- **WHEN** the deck-edit step runs for each
- **THEN** a valid group is applied through the staged candidate and committed only when it changed data
- **AND** the malformed body still records the unparseable-body note without changing the campaign
- **AND** the frozen campaign still records the frozen-state note without applying the edit.

#### Scenario: Preserve profile isolation and request ordering under the state lock
- **GIVEN** concurrent requests, some with treasure or deck-edit input and some without, on the same engine
- **WHEN** they execute under the canonical state lock
- **THEN** each request's snapshot decision depends only on its own body and reply, with no state retained between requests
- **AND** `legacy` profile treasure settlement and its saves behave exactly as before.

### Requirement: InspectNativeTableInputsWithoutFullCorpusRetention

Read-only native table input inspection (`verify-data`, `check-update`, and prepared engine startup) SHALL verify containment, positive versions, full-byte SHA-256 digests, and English index checksums across all 364 registered source tables without retaining non-requested raw table bodies, decoding non-label localized tables, or populating the full summon-catalogue cache. Its provenance, fingerprint, context, and label plan SHALL match full-corpus collection.

#### Scenario: Verify and open prepared tables without retaining the full table corpus or summon cache

- **GIVEN** a valid prepared native-table snapshot and a fresh process with an empty summon-catalogue cache
- **WHEN** read-only native input inspection runs for `verify-data`, `check-update`, or prepared engine startup
- **THEN** only the downstream resource tables requested by the caller are retained in memory
- **AND** the full summon-catalogue cache remains empty after inspection completes
- **AND** no files, directories, runtime locks, or engine imports are created or triggered.

#### Scenario: Match the full-corpus serial oracle for provenance, fingerprint, context, and labels

- **GIVEN** both an encrypted synthetic 364-table corpus and a plaintext prepared-host corpus with identical logical records
- **WHEN** lean native input inspection and the full-catalogue / full-text serial oracle each evaluate the same configuration and slot
- **THEN** the returned provenance records, SHA-256 fingerprint, preparation context, and English label plan are strictly equal
- **AND** every banner name, override, selection, step count, and draw count produces the identical `F_TEXT_GACHA` entries without invoking printed-bonus deep-copy merging.

#### Scenario: Detect same-size source edits and escaping paths on every inspection

- **GIVEN** an existing valid prepared snapshot and a non-label localized table or master table whose bytes are modified in place without changing file size or mtime, or replaced by a symlink escaping the shared data root
- **WHEN** read-only native input inspection runs without restarting or clearing any cache
- **THEN** the modified file produces a different SHA-256 digest and fails freshness verification or English MD5 validation
- **AND** any escaping path or symlink is rejected before reading outside the shared data root without modifying the snapshot or save.

#### Scenario: Preserve full-corpus structural validation and atomic failure on preparation

- **GIVEN** an active valid native-table snapshot and a changed or corrupt non-label source table whose index checksum matches its corrupt bytes
- **WHEN** explicit `prepare-data` runs against that corpus
- **THEN** full table publication still structurally decodes and validates every registered table before publishing
- **AND** preparation fails visibly while leaving the previously active snapshot pointer and bytes unchanged.

### Requirement: DecodeNativeTablePayloadsWithoutPlaintextReencryption

Read-only native master and localized-text payload readers SHALL validate and decode both encrypted and plaintext native tables using the same padding, Base64, JSON-object, UTF-8, and caret-delimited record rules as the write codecs, without re-encrypting plaintext inputs into discarded ciphertext.

#### Scenario: Match serial write-codec records on encrypted and plaintext inputs

- **GIVEN** encrypted CBC/ECB master tables, encrypted ECB localized text tables, and equivalent plaintext UTF-8 master and localized text tables
- **WHEN** read-only payload readers and the serial write codecs decode each table
- **THEN** both yield the exact same ordered record payloads
- **AND** invalid Base64, bad padding, empty tables, non-object JSON rows, or malformed caret records raise `ValueError` in both readers.

### Requirement: InspectVortexArtInputsWithoutFullPayloadRetention

Read-only Vortex artwork inspection (`verify-data`, `check-update`, and prepared startup) SHALL verify containment, resource-table identities, source CPK size/SHA-256/header/TOC layout, and loose/CPK image integrity without retaining raw CPK or image buffers, re-encrypting plaintext resource tables, or hashing non-matching resource CPKs. Its version, provenance, and coverage SHALL match full collection.

#### Scenario: Match full-collection provenance, coverage, and version

- **GIVEN** a valid synthetic or prepared-host corpus containing a source Vortex CPK, loose area images, and raid-background resource CPKs
- **WHEN** read-only Vortex inspection and full-bytes Vortex collection each evaluate the same configuration and retained resource tables
- **THEN** the returned source version, provenance records (including pack SHA-256, loose image SHA-256s, matched CPK SHA-256s, and member SHA-256s), and coverage summary are strictly equal
- **AND** neither path mutates shared data, initializes a campaign, or imports the game engine.

#### Scenario: Inspect source CPK and loose images without retaining payload buffers

- **GIVEN** a read-only freshness check (`verify-data`, `check-update`, or prepared engine startup) against a valid Vortex corpus
- **WHEN** Vortex input inspection executes
- **THEN** the source Vortex CPK is hashed in bounded chunks and structurally checked from its header and TOC without allocating a whole-pack buffer
- **AND** each loose image is validated, hashed, and released before returning, leaving zero raw CPK or image bytes attached to the returned inspection metadata.

#### Scenario: Scan non-matching resource CPKs by header and TOC while detecting matched-CPK edits

- **GIVEN** multiple candidate area resource CPKs where only one archive contains missing raid-background entries
- **WHEN** Vortex inspection or collection scans candidate resource CPKs in deterministic locale and filename order
- **THEN** non-matching candidate archives are checked for containment and valid CPK header/TOC layout without reading or hashing their full payload bytes
- **AND** any archive supplying a matched member is still full-byte SHA-256 hashed alongside each matched member's validated bytes and digest, so same-size edits to either a matched member or an unrelated entry in that matched archive invalidate snapshot verification.

#### Scenario: Reject escaping paths, dangling links, and corrupt resource CPKs

- **GIVEN** a Vortex corpus containing a symlink escaping the shared data root, a dangling source symlink, a corrupt PNG chunk, or a malformed candidate resource CPK header or TOC
- **WHEN** read-only Vortex inspection or explicit preparation runs
- **THEN** the operation raises a validation error before publishing or reporting freshness
- **AND** any existing active snapshot pointer and campaign save remain unchanged.

### Requirement: RebindManagedConfigurationDuringUpdate

Explicit `update` orchestration SHALL rebind a fresh immutable configuration to the active managed generation after pack activation or mutating compatibility normalization before running post-pack inspection, snapshot preparation, and final verification gates. Single-pinned query and engine configurations SHALL remain immutable and read-only.

#### Scenario: Install a fresh managed data directory via update

- **GIVEN** an empty disposable data directory with no active managed pointer and a valid release manifest with local synthetic pack archives
- **WHEN** the explicit `update` command installs the managed packs and prepares stale snapshots
- **THEN** post-pack compatibility inspection, snapshot preparation, and final verification target the newly activated managed generation instead of the empty parent data root
- **AND** an immediate read-only `check-update` in a fresh process reports `ok` true and `update_needed` false without mutating files or locks.

#### Scenario: Upgrade an existing managed installation across generations via update

- **GIVEN** a managed data directory pinned to generation 1 whose prepared native snapshots are valid for generation 1, and a newer release manifest that produces generation 2
- **WHEN** the explicit `update` command runs from an initial configuration pinned to generation 1
- **THEN** pack activation publishes generation 2 and atomically replaces the managed pointer
- **AND** subsequent compatibility inspection, snapshot staleness checks, snapshot preparation, and final verification run against generation 2 rather than generation 1
- **AND** `update` never reports `ok` true while leaving snapshots verified only against generation 1
- **AND** an immediate fresh read-only `check-update` against generation 2 reports `ok` true and `update_needed` false.

#### Scenario: Rebind when pack activation observes an already-published target generation

- **GIVEN** an initial configuration pinned to generation 1 when another completed installation has already advanced the active managed pointer to generation 2 before pack application acquires its locks
- **WHEN** the explicit `update` command runs
- **THEN** pack application preserves the active generation 2 pointer and the updater rebinds to generation 2 before checking, preparing, and verifying snapshots
- **AND** previously constructed external configurations remain immutably pinned to generation 1.

#### Scenario: Fail visibly if the managed pointer becomes corrupt or escapes containment

- **GIVEN** a managed data directory whose active pointer is corrupted or points to a symlink or path escaping the shared data root after pack application
- **WHEN** the explicit `update` command rebinds configuration
- **THEN** rebinding raises a validation error and fails visibly without silent repair or fallback to the stale generation
- **AND** any previously valid prepared snapshots and campaign save remain intact.

#### Scenario: Preserve flat data layout updates and read-only query isolation

- **GIVEN** a flat prepared data directory and a separate read-only `check-update` query
- **WHEN** `update` updates flat packs or `check-update` inspects either layout
- **THEN** flat updates retain the flat content root, incremental pack skipping, and idempotent reruns
- **AND** `check-update` performs zero writes, locks, network requests, or engine imports.

### Requirement: ServeLateJpSummonCatalogue

The iOS summon catalogue, banner snapshot preparation, native text preparation, and CDN banner serving SHALL include all 175 active additive banners from `source/server/summon/full/` (the 63 `v0.1.92` banners plus the 112 active non-`_list_only` `r40`–`r57` banners), hydrate missing `art` on `9655001` and `9656001` from `source/server/summon/full/`, and resolve `area`/`summon_art` artwork without changing the legacy catalogue, `gacha_authored.json`, or pinned upstream revision compatibility.

#### Scenario: Historical-window late JP banner appears in its replay week

- **WHEN** the iOS replay calendar window reaches the release date of an additive banner dated on or before `2024-10-30` (including the 63 `v0.1.92` banners, Global 2022 Step-Ups `9100376`–`9100378`, and 2023–2024 `9400xxx` banners)
- **THEN** the iOS rotation query, encrypted summon catalogue, drop-rate page, and summon commands include that banner
- **AND** all existing replay weeks before `2024-10-30` keep their original dates.

#### Scenario: Christmas Domino joins 2021 holiday slot without shifting holiday years

- **WHEN** the iOS summon catalogue plans holiday sets with `9400194` and `9400203` (`2021-12-17`) and the 112 active `r40`–`r57` banners included
- **THEN** both banners join the existing `2021` Christmas holiday group alongside `2021-12-23`
- **AND** the set of Christmas holiday years remains unchanged.

#### Scenario: Post-EOS late JP banner enters post-replay rotation

- **GIVEN** an initialized iOS campaign whose replay window has passed `2024-10-30` (or with `summon_mode='all'` or held tickets/coins matching a post-EOS banner)
- **WHEN** the summon catalogue selects banners
- **THEN** the post-`2024-10-30` active additive banners from `source/server/summon/full/` (including the 15 `v0.1.92` banners and active `r40`–`r57` Daily Free 10, Season 5, and Box Summon banners) are eligible for selection
- **AND** the 244 `_list_only` banners remain excluded
- **AND** the replay end date remains `2024-10-30`.

#### Scenario: Authored Box Summons 9655001 and 9656001 resolve English artwork without editing gacha_authored.json

- **GIVEN** `gacha_authored.json` defines `9655001` and `9656001` with `art: null` while `source/server/summon/full/9655001.json` and `9656001.json` provide their English banner artwork
- **WHEN** the iOS summon catalogue, `banner_inputs`, or `native_inputs` loads banners
- **THEN** `9655001` and `9656001` carry `spd_20241120_bn_list_VoM_01.png` and `spd_20241130_bn_list_FF8_01.png` instead of falling back to the default Black Friday placeholder
- **AND** `gacha_authored.json` remains unmodified.

#### Scenario: Banner snapshot validation accepts legacy and extended document inventories

- **WHEN** `banner_snapshots` loads or verifies a manifest recorded with the base 6 `gacha_*.json` documents, the prior 69-document inventory, or the expanded `ALL_DOCUMENTS` inventory including all 175 additive `summon/full/*.json` documents plus the `9655001`/`9656001` art source documents
- **THEN** source inventory validation succeeds while continuing to reject unexpected document keys or escaping symlinks.

#### Scenario: Area and summon-art banner assets resolve without symlink escapes

- **WHEN** `banner_inputs` prepares detail artwork from `native/{en,common_lang}/sd/area` or `summon_art/{sub,main,base}`, or CDN requests fetch `/banner/en/sd/static_banner/gacha/main/<file>` from `summon_art`
- **THEN** valid images inside the shared content tree resolve and serve `200`
- **AND** symlinks escaping the content tree are rejected.

### Requirement: GateLateJpUnitReleaseDates

Every non-material unit referenced in the 175 active additive banners (63 `v0.1.92` banners plus 112 active `r40`–`r57` banners) SHALL have pinned unit-release metadata visible to iOS summon-pool filtering, historical exchange filtering, and simulated friends, while keeping the replay end dates capped (`2024-10-30` for updated summons, `2024-08-22` otherwise).

#### Scenario: Late JP unit does not leak into earlier pools or exchanges

- **GIVEN** a historical replay window before an additive unit's pinned release date (including the 30 `v0.1.92` units plus `100043707`, `210003107`, `339001007`, and `810004607`–`810005007`)
- **WHEN** a non-featured summon pool, historical exchange, or simulated friend directory is evaluated
- **THEN** the unit is excluded from the summon pool, the exchange, and simulated friends.

#### Scenario: Post-EOS unit dates do not extend replay end dates

- **GIVEN** unit-release metadata containing dates after `2024-10-30` for late JP and Season 5 units
- **WHEN** the iOS replay state, daily economy, or simulated friend directory computes its replay end date
- **THEN** updated summons end at `2024-10-30` and un-updated summons, economy bundles, and simulated friends end at `2024-08-22`.

### Requirement: KeepNativeClashRewardPageReadsReadOnly

The iOS gameplay server SHALL serve Clash reward and ranking pages as read-only projections for GET and HEAD (including when a valid claim token is present), and SHALL keep the ranking page read-only for POST as well.

#### Scenario: Read a claimable rewards page with GET

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards
- **WHEN** the iOS server receives a GET request for the rewards page, including a valid claim token in the query string
- **THEN** the page is returned with a POST collection form carrying the token
- **AND** no rewards are granted and campaign state and save bytes remain unchanged

#### Scenario: Inspect a claimable rewards page with HEAD

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards
- **WHEN** the iOS server receives a HEAD request for the rewards page, including a valid claim token
- **THEN** the response has the GET representation's content length and no body
- **AND** campaign state and save bytes remain unchanged

#### Scenario: Keep the ranking page read-only across methods

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards
- **WHEN** the iOS server receives GET, HEAD, or POST for the Clash ranking page with a valid claim token in the query string or body
- **THEN** the ranking page is served without granting rewards
- **AND** campaign state and save bytes remain unchanged

### Requirement: CollectNativeClashRewardsAtomicallyByPost

Native Clash reward collection SHALL accept only POST requests to the rewards page carrying a valid claim token in a bounded form body, staging and saving campaign state atomically before publishing or reporting collection, while legacy GET collection remains unchanged.

#### Scenario: Collect rewards through the explicit POST form

- **GIVEN** an initialized iOS campaign with selected rewards and a valid claim token
- **WHEN** the generated native form submits that token in the POST body to the rewards page
- **THEN** the claim is applied and persisted once and the response reflects the collected state
- **AND** repeating the same POST does not grant the rewards again or rewrite the save

#### Scenario: Reject query-only, invalid, or malformed POST claims

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards
- **WHEN** the iOS server receives a POST to the rewards page with the token only in the query string, an invalid/missing body token, or a malformed/oversized body
- **THEN** no rewards are granted and campaign state and save bytes remain unchanged
- **AND** malformed or oversized bodies receive a 400 or 413 error response

#### Scenario: Preserve prior state when campaign persistence fails

- **GIVEN** an initialized iOS campaign with selected, claimable Clash rewards and a failing save target
- **WHEN** a valid POST claim is submitted to the rewards page
- **THEN** the server returns a 500 error without reporting collected rewards
- **AND** the in-memory campaign state and prior on-disk save bytes remain unchanged

#### Scenario: Preserve legacy reward-page collection

- **GIVEN** a legacy-profile campaign with selected rewards and a valid claim token
- **WHEN** its existing GET collection link is followed
- **THEN** the legacy page and single-claim behavior remain unchanged

### Requirement: DeliverRaidPresentDropsToMailbox

When settling a cleared raid mission configured with `clear_drops`, the server
SHALL roll `clear_drops` once per accepted attempt receipt, roll the matching
`present_opening` table for each awarded Present, and deliver each rolled reward
bundle to the player's Mailbox with the event/Present title and reward label.
Rolling and delivery SHALL share raid settlement's atomic rollback and
idempotent receipt protection.

#### Scenario: Clear Twinkling Treant and receive auto-opened Present mail

- **GIVEN** an accepted cleared attempt on Twinkling Treant mission `69980104`
- **WHEN** raid progress settles the clear
- **THEN** weighted `clear_drops` selects a Present item and count, each Present rolls one weighted outcome from `present_opening`, and each rolled outcome's rewards (items, equipment, materia, units, or Lapis) are delivered to the player's Mailbox with the Present name and outcome label
- **AND** retrying the same completed attempt receipt returns the settled reply without delivering duplicate Present mail.

#### Scenario: Roll back atomically if Present delivery cannot be projected

- **GIVEN** an accepted cleared attempt on a raid with `clear_drops` where Mailbox delivery or reward projection fails
- **WHEN** raid progress attempts to settle the clear
- **THEN** player data, mailbox, raid points, and dirty flag roll back to their pre-settlement state.

### Requirement: PreserveCollidingPromoUnitsSummon

When `updated=True` profiles load both `gacha_authored.json` and checksum-pinned
`late_banners.json`, `revival_summons.catalogue(updated=True)` and
`native_inputs.SlimBannerLabelLoader(updated=True)` SHALL relocate
`offline:promo-units` (`Promo Units Summon`) from `9700001` to `9700999`
(`detail_id: '97009991'`) so both banners and their `F_TEXT_GACHA` labels stay
distinct and visible.

#### Scenario: Keep both Promo Units Summon and late banner 9700001 visible with accurate labels

- **GIVEN** an updated iOS profile with `late_banners` enabled
- **WHEN** the summon catalogue and native English banner labels are generated
- **THEN** banner `9700001` retains `Cloud Strife, Avalanche's Barret Featured Summon`
- **AND** `Promo Units Summon` is served at `9700999` with `MST_GACHA_NAME_9700999` and explain text entries
- **AND** Duran (`312000505`) and Angela (`312000605`) remain pullable on day 1.

### Requirement: ContainCampaignSaveStaging

Canonical iOS campaign saves SHALL stage serialized state in a unique regular
file inside the validated private save directory, sync staged bytes before
atomic replacement, and never follow symlinks. Stale sibling `.tmp` symlinks
SHALL be ignored without outside writes, while symlinked targets, escaping
parents, out-of-root paths, or pre-publication failures SHALL fail closed and
keep prior save bytes and in-memory state authoritative.

#### Scenario: Ignore a stale legacy staging symlink

- **GIVEN** an initialized iOS campaign and a symlink at the legacy `<save>.tmp`
  sibling path pointing outside the private runtime
- **WHEN** initialization or a gameplay transaction saves
- **THEN** the save SHALL NOT open, follow, or modify the outside target
- **AND** the save SHALL succeed via a unique regular staging file
- **AND** the campaign path SHALL remain a regular file containing the new state.

#### Scenario: Reject a symlinked save target or escaping parent

- **GIVEN** an initialized iOS campaign where the save path itself is a symlink,
  its save directory resolves via symlink outside the private runtime, or its
  target lies outside the private runtime root
- **WHEN** initialization or a gameplay transaction attempts to save
- **THEN** no outside file SHALL be created or modified
- **AND** the save SHALL report persistence failure with previous campaign bytes
  and in-memory state authoritative.

#### Scenario: Preserve previous save on pre-publication failure

- **GIVEN** an initialized iOS campaign with an existing regular save file
- **WHEN** staging creation, writing, file sync, or atomic replacement fails
  before publication
- **THEN** the save SHALL report persistence failure
- **AND** the previous campaign bytes and in-memory state SHALL remain
  authoritative with no leftover staging file.

### Requirement: VerifyNativeInputsAgainstSnapshotProvenance

Read-only native freshness checks SHALL verify containment and full-byte digests for all registered tables, metadata documents, and banner sources on every call. When all digests, registry checks, pipeline version, and saved settings match the already-verified snapshot manifest, inspection SHALL skip re-parsing unchanged catalogues and text tables; any mismatch SHALL fall back to full validation.

#### Scenario: Confirm fresh prepared snapshot via full-byte provenance without re-parsing catalogues

- **GIVEN** a verified prepared native-table snapshot whose manifest records full-byte digests for all 364 tables, metadata documents, and banner catalogue sources
- **WHEN** `verify-data`, `check-update`, or prepared startup checks freshness against unchanged inputs
- **THEN** every registered table, metadata document, and banner source file is containment-checked and full-byte hashed using bounded streaming buffers
- **AND** inspection confirms freshness without parsing unchanged banner JSON catalogues, decoding unrequested shipped text tables, populating the summon-catalogue cache, or mutating files, locks, or saves
- **AND** the returned provenance, fingerprint, and preparation context strictly equal full-corpus collection.

#### Scenario: Fall back to full validation on any source edit, malformed document, policy change, or legacy snapshot

- **GIVEN** a prepared native-table snapshot and any input change: a same-size restored-mtime edit to a `.dat` table, metadata document, primary banner file, or supplemental banner file; malformed banner JSON; a changed saved economy or update setting; or an older snapshot missing banner document digests or on a prior pipeline version
- **WHEN** read-only native freshness inspection runs without restarting or clearing any cache
- **THEN** the provenance check detects the discrepancy and falls back to full validation rather than trusting the snapshot
- **AND** same-size edits, malformed JSON, stale policy settings, and `updated=True` banner remapping produce the exact same failure or provenance result as full-corpus inspection.

#### Scenario: Abort concurrent hashing cleanly on escaping links or read failures without side effects

- **GIVEN** a dangling source symlink, a symlink resolving outside the allowed shared or server content tree, or an unreadable/corrupt table or banner source during concurrent read-only hashing
- **WHEN** read-only native input inspection runs
- **THEN** pending hashing work is cancelled and worker threads drain cleanly before propagating the error without returning partial freshness
- **AND** no files, directories, runtime locks, network connections, campaign mutations, or engine imports occur.

### Requirement: DeliverAdventurerStoryMaterialMilestones

On `ios-revival`, the server SHALL deliver each of the 40 awakening-material milestone bundles from `content/adventurer_story.json` once to the Mailbox when its story mission appears in `progress.cleared_missions`, using deterministic `960000000000 + int(mission_id)` IDs and durable `exvius_adventurer_story_rewards` receipts, leaving `adventurer_story.json` and `legacy` unchanged.

#### Scenario: Newly cleared story milestone delivers awakening materials atomically to Mailbox

- **GIVEN** a live `ios-revival` campaign with `adventurer_story_rewards` enabled that has not yet cleared story mission `1110103` (*Earth Shrine - Exit*)
- **WHEN** the player completes mission `1110103` (recording it in `progress.cleared_missions`) and settles the mission or synchronizes on home refresh
- **THEN** a single Mailbox entry titled `"Adventurer Story: Earth Shrine - Exit"` with `mail_id` `"960001110103"` and the milestone's `materials` attachments (`20:290010000:56`) is delivered atomically
- **AND** `exvius_adventurer_story_rewards["1110103"]` is recorded as `true` in the same save.

#### Scenario: Retroactive delivery on login or home refresh for already-cleared story missions

- **GIVEN** an existing live `ios-revival` save (including a v1 save lacking the `adventurer_story_rewards` setting key) whose `progress.cleared_missions` already includes multiple Adventurer Story material milestones (e.g. `1110103` and `1110201`) with no `exvius_adventurer_story_rewards` receipts yet
- **WHEN** `InitializeRequest` or `RoutineHomeUpdateRequest` synchronizes mail
- **THEN** all undelivered cleared milestone bundles are mailed once in a single atomic save with their deterministic `960000000000 + int(mission_id)` IDs and recorded in `exvius_adventurer_story_rewards`
- **AND** uncleared milestones are not delivered.

#### Scenario: Refuse Adventurer Story delivery when disabled or non-live

- **GIVEN** an `ios-revival` campaign initialized with `EXVIUS_ADVENTURER_STORY_REWARDS=0`, or running in `frozen` or `ephemeral` mode
- **WHEN** `InitializeRequest`, `RoutineHomeUpdateRequest`, or mission completion runs
- **THEN** no Adventurer Story milestone mails or `exvius_adventurer_story_rewards` receipts are written and the save file remains unchanged.

### Requirement: ServeIosMonthlyLoginRotation

On `ios-revival`, `LoginBonusRequest` (`vw9RP3i4`) SHALL build the 28-day daily login calendar for the current month in the campaign's saved timezone by merging `rotation.shared_days` and `rotation.monthly_days[MM]` from `login_calendar.json`. Daily-login mail delivery SHALL track rotation receipts under `rotation:YYYY-MM`, use a disjoint `951000000000` mail ID band, and deliver all unissued reached rotation days once while leaving `legacy` profile behavior unchanged.

#### Scenario: Serve current month's 28-day rotation board on ios-revival

- **GIVEN** a live `ios-revival` campaign logging in during a calendar month `MM` (`01`–`12`) in the campaign's saved timezone
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled
- **THEN** the reply returns 28 daily rows combining `rotation.shared_days` with `rotation.monthly_days[MM]`
- **AND** advancing the daily counter delivers that day's rotation reward once to the Mailbox as a native daily-login mail with `mail_id` `951000000000 + YYYYMM * 100 + day` and records `login_bonus.issued_rewards["rotation:YYYY-MM"]` without duplicating on repeat logins or after deleting the mail.

#### Scenario: Upgrade an existing pre-rotation save mid-month without suppressing mail or colliding IDs

- **GIVEN** a live `ios-revival` save that already logged in during the current calendar month under a legacy schedule (`month: "2019-Jul"`, `day: 5`, `issued_rewards: {"2026-12": 5}`) and still retains an older `900020261201` daily-login mail in its Mailbox
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled in `2026-12`
- **THEN** the calendar resets to Day 1 of the `2026-Dec` rotation board
- **AND** Day 1's rotation reward is delivered as a new unread Mailbox entry with `mail_id` `951020261201` alongside the existing legacy mail
- **AND** `login_bonus.issued_rewards["rotation:2026-12"]` is recorded as `1` while leaving `issued_rewards["2026-12"]` intact.

#### Scenario: Catch up unissued reached rotation days for saves already past day 1

- **GIVEN** a live `ios-revival` save already on `month: "2026-Dec"` at `day: 2` on `2026-12-30` with `issued_rewards: {"2026-12": 5}` and no `rotation:2026-12` receipt yet
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled on `2026-12-30`
- **THEN** every unissued reached rotation day (`1` and `2`) is delivered once to the Mailbox using `951020261201` and `951020261202`
- **AND** `login_bonus.issued_rewards["rotation:2026-12"]` advances to `2`
- **AND** repeating `LoginBonusRequest` on the same day or after deleting those mails delivers no duplicates.

#### Scenario: Legacy profile keeps historical months login calendar

- **GIVEN** a session running on the `legacy` profile
- **WHEN** `LoginBonusRequest` (`vw9RP3i4`) is handled
- **THEN** the reply continues selecting the historical `login_calendar.json['months']` entry for the active season (or `LOGIN_MONTH` fallback), records receipts under `issued_rewards["YYYY-MM"]`, and uses the `900000000000` mail ID band without switching to `rotation`.

#### Scenario: Fail visibly on malformed login_calendar.json rotation metadata

- **GIVEN** a `login_calendar.json` whose `rotation` section is missing required days, contains invalid month keys, or has malformed `[kind, id, count]` triples
- **WHEN** the rotation calendar is loaded or inspected by `doctor`
- **THEN** validation raises a clear error without fabricating fallback rewards or mutating files.

### Requirement: PersistNativeOrbRechargeAtomically

On `ios-revival`, a `ShopUseRequest` (orb-family recharge or esper board reset)
SHALL stage its mutation and persist the complete candidate before publishing
the change or returning a reply that represents it. Non-live, uninitialized,
non-persisting, or no-op requests SHALL not write; a save failure SHALL retain
the prior campaign, return an unchanged-state reply, and report diagnostics.
Legacy behavior SHALL remain unchanged.

#### Scenario: Commit an orb recharge before publishing it

- **GIVEN** an initialized live iOS campaign and a valid local shop row for an orb recharge
- **WHEN** the native client sends an encrypted `ShopUseRequest` and persistence succeeds
- **THEN** the charge and orb refill are saved together before the updated state is published
- **AND** the protocol-compatible reply reflects the saved campaign and a reload retains the same result

#### Scenario: Preserve campaign when an orb recharge cannot be saved

- **GIVEN** an initialized live iOS campaign with a valid orb-recharge request and a durable save
- **WHEN** persistence fails while processing the encrypted `ShopUseRequest`
- **THEN** the live campaign and durable save remain unchanged
- **AND** the protocol-compatible reply projects the unchanged campaign rather than the uncommitted charge or refill
- **AND** server diagnostics report the persistence failure

#### Scenario: Preserve campaign when an esper board reset cannot be saved

- **GIVEN** an initialized live iOS campaign with an owned esper that has learned board pieces and a durable save
- **WHEN** persistence fails while processing an encrypted `ShopUseRequest` for `shopId` `60`
- **THEN** the live campaign, esper board, reset count, Lapis balance, and durable save remain unchanged
- **AND** server diagnostics report the persistence failure

#### Scenario: Skip writes for non-live, uninitialized, non-persisting, or refused ShopUse requests

- **GIVEN** an `ios-revival` engine whose campaign is `ephemeral`, `frozen`, uninitialized, or running with persistence disabled, or a live campaign receiving a refused/no-op `ShopUseRequest`
- **WHEN** the encrypted `ShopUseRequest` is processed
- **THEN** no campaign mutation or save write occurs
- **AND** the reply projects the unchanged campaign without reporting a spurious persistence failure

#### Scenario: Keep legacy ShopUse handling

- **GIVEN** the canonical engine is running with the legacy profile
- **WHEN** it processes a `ShopUseRequest`
- **THEN** its existing reply and persistence behavior remain unchanged.
