# Spec Delta

## ADDED Requirements

### Requirement: ServeLateJpSummonCatalogue
The iOS summon catalogue, banner snapshot preparation, native text preparation, and CDN banner serving SHALL include the 63 `9400xxx` summon banners from `source/server/summon/full/` and resolve `native/{en,common_lang}/sd/area` and `summon_art` artwork via an iOS-only additive layer, leaving the legacy catalogue and pinned upstream revision compatibility unchanged.

#### Scenario: Historical-window late JP banner appears in its replay week
- **WHEN** the iOS replay calendar window reaches the release date of a `9400xxx` banner dated on or before `2024-10-30`
- **THEN** the iOS rotation query, encrypted summon catalogue, drop-rate page, and summon commands include that banner
- **AND** all existing replay weeks before `2024-10-30` keep their original dates.

#### Scenario: Christmas Domino joins 2021 holiday slot without shifting holiday years
- **WHEN** the iOS summon catalogue plans holiday sets with `9400194` and `9400203` (`2021-12-17`) included
- **THEN** both banners join the existing `2021` Christmas holiday group alongside `2021-12-23`
- **AND** the set of Christmas holiday years remains unchanged.

#### Scenario: Post-EOS late JP banner enters post-replay rotation
- **GIVEN** an initialized iOS campaign whose replay window has passed `2024-10-30`
- **WHEN** the post-history weekly rotation selects banners
- **THEN** the 15 `9400xxx` banners dated `2024-11-20` through `2024-12-09` are eligible for selection
- **AND** the replay end date remains `2024-10-30`.

#### Scenario: Banner snapshot validation accepts legacy and extended document inventories
- **WHEN** `banner_snapshots` loads or verifies a manifest recorded with either the base 6 `gacha_*.json` documents or the extended `ALL_DOCUMENTS` inventory including the 63 `summon/full/*.json` documents
- **THEN** source inventory validation succeeds while continuing to reject unexpected document keys or escaping symlinks.

#### Scenario: Area and summon-art banner assets resolve without symlink escapes
- **WHEN** `banner_inputs` prepares detail artwork from `native/{en,common_lang}/sd/area` or `summon_art/{sub,main,base}`, or CDN requests fetch `/banner/en/sd/static_banner/gacha/main/<file>` from `summon_art`
- **THEN** valid images inside the shared content tree resolve and serve `200`
- **AND** symlinks escaping the content tree are rejected.

### Requirement: GateLateJpUnitReleaseDates
Every non-material unit referenced in the 63 `9400xxx` banners SHALL have pinned unit-release metadata visible to iOS summon-pool filtering, historical exchange filtering, and simulated friends, while keeping the replay end dates capped (`2024-10-30` for updated summons, `2024-08-22` otherwise).

#### Scenario: Late JP unit does not leak into earlier pools or exchanges
- **GIVEN** a historical replay window before a late JP unit's release date
- **WHEN** a non-featured summon pool or historical exchange is evaluated
- **THEN** the late JP unit is excluded from both the summon pool and the exchange.

#### Scenario: Post-EOS unit dates do not extend replay end dates
- **GIVEN** unit-release metadata containing dates after `2024-10-30` for late JP units
- **WHEN** the iOS replay state, daily economy, or simulated friend directory computes its replay end date
- **THEN** updated summons end at `2024-10-30` and un-updated summons, economy bundles, and simulated friends end at `2024-08-22`.
