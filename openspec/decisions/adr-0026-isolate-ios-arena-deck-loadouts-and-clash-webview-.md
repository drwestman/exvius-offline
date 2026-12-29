# ADR-0026: Isolate iOS Arena deck loadouts and Clash WebView staged POST claims under ios-revival seams

## Status

accepted

**Domains**: server, gacha, battle

## Context

Live iOS logs show UnitEquipRequest sends xBi3L6yR=2 and PartyDeckEditRequest sends CN92arJK.igrz05CY on shared 5-slot decks; persisting iOS Arena equipment per-deck in party.arena_deck_loadouts and active deck in igrz05CY under ios-revival preserves legacy behavior (ADR-0001) and protects Arena gear in shop sales. In parallel, isolating iOS Clash WebView pages in ios_server.clash_delivery separates read-only GET/HEAD rewards and GET/HEAD/POST ranking projections from an explicit bounded POST form-body claim command staged on a deepcopy candidate and persisted atomically before publishing State.player, preserving legacy GET collection behind the ios-revival seam in capture_server._cdn_fetch (ADR-0001).

## Decision

The system SHALL isolate iOS Arena per-deck equipment loadouts and Clash WebView staged POST claim mutations behind ios-revival seams without altering legacy server behavior.

## Consequences

Arena equipment loadouts stay isolated per-deck and protected from shop sales on ios-revival without altering legacy party behavior, and Clash WebView claim mutations occur only via bounded staged POST commands scoped to ios-server while openspec/specs/server/spec.md legacy behavior remains unchanged.

> Recorded by openlore decisions on 2026-12-29
> Decision ID: f4bb3de7


