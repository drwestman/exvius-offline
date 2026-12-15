# Spec Delta

## ADDED Requirements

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
