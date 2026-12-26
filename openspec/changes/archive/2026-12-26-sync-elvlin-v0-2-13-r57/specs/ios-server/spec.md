# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
