# Spec Delta

## MODIFIED Requirements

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
