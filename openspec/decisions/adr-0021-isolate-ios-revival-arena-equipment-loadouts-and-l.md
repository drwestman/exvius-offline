# ADR-0021: Isolate ios-revival Arena equipment loadouts and late JP summon content from legacy state

## Status

accepted

**Domains**: server, gacha

## Context

Live iOS logs show UnitEquipRequest sends xBi3L6yR=2 and PartyDeckEditRequest sends CN92arJK.igrz05CY on shared 5-slot decks; persisting per-deck Arena equipment in party.arena_deck_loadouts and active deck in igrz05CY keeps Arena loadouts independent under ios-revival, preserves legacy behavior (ADR-0001), and protects Arena gear in shop sales. Similarly, loading the 63 v0.1.92 late JP 9400xxx summons via an iOS-only additive layer with release dates for 30 undated units and capping replay end date at 2024-10-30 prevents pool/exchange leaks without modifying legacy gacha_named.json or checksum-pinned content/upstream/*.

## Decision

The system SHALL isolate ios-revival per-deck Arena equipment loadouts and late JP 9400xxx summon content from legacy player state, shop sales, and upstream data files.

## Consequences

ios-revival exposes independent per-deck Arena gear protection and late JP 9400xxx banners up to 2024-10-30 while legacy saves, gacha_named.json, and upstream pinned content remain unchanged.

> Recorded by openlore decisions on 2026-12-28
> Decision ID: 3ae1581c


