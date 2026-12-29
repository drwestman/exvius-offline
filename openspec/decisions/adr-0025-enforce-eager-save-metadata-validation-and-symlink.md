# ADR-0025: Enforce eager save metadata validation and symlink-safe atomic save file staging

## Status

accepted

**Domains**: gacha, server

## Context

Validate canonical save meta and meta.overlay eagerly via stdlib-only state_validation in _saved, PlayerState.__init__, and PlayerState.load without mutating saves or importing engine modules into read-only queries. Using _MISSING instead of None prevents PlayerState.load from silently overwriting top-level JSON null saves and aligns Query/Command parity; threading keyword-only metadata_validator through status/doctor/rotation/preflight/plan completes DIP without breaking callers, and Mapping acceptance in CanonicalSaveMetadataValidator matches design.md. Isolate unique mkstemp staging, target/parent/root symlink containment, fsync, and os.replace commit boundary behind SaveFileStager and AtomicSaveStager in save_staging.py so PlayerState stays decoupled from ios_server and post-replace dir fsync never causes memory/disk split-brain, and forward the existing _stager in offline_menu.new_game to preserve allowed_root containment on /__exvius/new-game while keeping DEFAULT_SAVE_STAGER for legacy callers.

## Decision

The system SHALL eagerly validate canonical save metadata, reject top-level JSON null saves, and commit save files through a symlink-contained atomic staging boundary.

## Consequences

PlayerState.load rejects literal JSON null saves with ValueError instead of falling back to default_state(); _saved runs require_valid_metadata before its downstream dict guard; public iOS query functions accept optional metadata_validator without importing engine modules; and save writes/new-game resets enforce atomic symlink-safe containment.

> Recorded by openlore decisions on 2026-12-29
> Decision ID: 76501e40


