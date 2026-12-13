# Spec Delta

## ADDED Requirements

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
