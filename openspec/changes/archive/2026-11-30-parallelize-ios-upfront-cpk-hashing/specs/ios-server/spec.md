# Spec Delta

## ADDED Requirements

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
