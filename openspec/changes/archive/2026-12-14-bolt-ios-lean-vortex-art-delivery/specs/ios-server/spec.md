# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
