# ADR-0023: Enforce eager save metadata validation and symlink-safe atomic save file staging

## Status

accepted

**Domains**: gacha, server

## Context

Validate canonical save meta and meta.overlay eagerly via stdlib-only state_validation in _saved, PlayerState.__init__, and PlayerState.load without mutating saves or importing engine modules into read-only queries, using _MISSING instead of None in PlayerState.load so top-level JSON null saves are rejected rather than silently overwritten and aligning Query/Command parity. Thread keyword-only metadata_validator through public iOS queries (status, doctor, rotation, preflight, plan) to complete DIP without breaking callers, and accept Mapping in CanonicalSaveMetadataValidator. Isolate unique mkstemp staging, target/parent/root symlink containment, fsync, and os.replace commit boundary behind a stdlib-only SaveFileStager protocol and AtomicSaveStager in save_staging.py so PlayerState stays decoupled from ios_server and post-replace dir fsync never causes memory/disk split-brain, and forward the existing _stager in offline_menu.new_game to preserve allowed_root save containment on /__exvius/new-game under ios-revival while keeping DEFAULT_SAVE_STAGER for legacy callers.

## Decision

The system SHALL eagerly validate save metadata including rejecting top-level JSON null saves and commit save files through a symlink-safe atomic stager decoupled from engine modules.

## Consequences

PlayerState.load rejects literal JSON null saves with ValueError instead of falling back to default_state(); _saved runs require_valid_metadata before its downstream dict guard; public iOS query functions accept optional metadata_validator without importing engine modules; and save file writes enforce symlink containment and atomic commit semantics across PlayerState and offline_menu.new_game.

> Recorded by openlore decisions on 2026-12-28
> Decision ID: 76501e40


