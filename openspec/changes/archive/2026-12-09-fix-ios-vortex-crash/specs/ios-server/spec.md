# Spec Delta

## MODIFIED Requirements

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
