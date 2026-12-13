# ADR-0020: Wrap Codex nightly LaunchAgent with standalone 50m watchdog runner at 02:00

## Status

accepted

**Domains**: exvius

## Context

codex exec lacks a native timeout flag and previously overlapped bolt-agy-nightly at 01:00; standalone scripts/run_bolt_nightly.sh avoids modifying the verified Agy runner while bounding runs to 3000s+30s with 0700 TMPDIR cleanup

## Decision

Wrap Codex nightly LaunchAgent with standalone 50m watchdog runner at 02:00

## Consequences

com.exvius-offline.bolt-nightly runs daily at 02:00 America/New_York via scripts/run_bolt_nightly.sh; ~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist lives outside git

> Recorded by openlore decisions on 2026-12-13
> Decision ID: f53a46cb


