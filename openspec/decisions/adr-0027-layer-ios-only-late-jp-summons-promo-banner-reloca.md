# ADR-0027: Layer iOS-only late JP summons, promo banner relocation, raid mailbox rewards, and free event unit delivery

## Status

accepted

**Domains**: server, battle, gacha

## Context

Keep legacy gacha_named.json and checksum-pinned content/upstream/* and late_banners.json unchanged while extending ios-revival content: load the 63 v0.1.92 late JP 9400xxx summons via an iOS-only additive layer, add release dates for the 30 undated units to prevent pool/exchange leaks, and cap replay last at 2024-10-30. Relocate Promo Units Summon to 9700999 on updated profiles (mirrored in SlimBannerLabelLoader for F_TEXT_GACHA labels) to avoid ID 9700001 collision while keeping Duran and Angela playable on day 1, and auto-open Twinkling Treant Present rewards atomically to Mailbox on personal raid clear. Isolate iOS free event unit policy in stdlib-only revival_free_event_units staged via MailChannel with single-transaction atomic staging, undelivered-only ID collision checks, injectable dependencies, and env aliasing in revival_mail_rewards.initialize (os.environ if environ is None else environ) to preserve ADR-0001 legacy isolation and read-only MailListRequest/diagnostics without engine imports.

## Decision

The system SHALL deliver iOS-only late JP summons, relocated promo banners, personal raid present rewards, and free event unit mail through additive revival layers and atomic Mailbox staging without mutating checksum-pinned upstream data.

## Consequences

Exposes late JP 9400xxx banners, relocated promo summon 9700999, atomic raid present Mailbox delivery, and testable free event unit mail staging exclusively on ios-revival without mutating checksum-pinned upstream data or leaking engine imports into read-only diagnostics.

> Recorded by openlore decisions on 2026-12-29
> Decision ID: 8cce0257


