# Spec Delta

## MODIFIED Requirements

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
