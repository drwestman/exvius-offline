# Spec Delta

## ADDED Requirements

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
