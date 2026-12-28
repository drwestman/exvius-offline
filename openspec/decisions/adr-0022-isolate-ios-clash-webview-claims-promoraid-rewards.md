# ADR-0022: Isolate iOS Clash WebView claims, promo/raid rewards, and free event unit delivery with atomic staged persistence

## Status

accepted

**Domains**: server, exvius

## Context

Separate read-only Clash WebView GET/HEAD rewards and GET/HEAD/POST ranking projections in ios_server.clash_delivery from an explicit bounded POST form-body claim command staged on a deepcopy candidate and persisted atomically before publishing State.player, preserving legacy GET collection behind the ios-revival seam in capture_server._cdn_fetch (ADR-0001). Relocate Promo Units Summon from 9700001 to 9700999 on updated profiles to avoid collision with checksum-pinned late_banners.json while keeping Duran and Angela playable on day 1, mirror the remap in SlimBannerLabelLoader for F_TEXT_GACHA labels, and deliver Twinkling Treant Present rewards atomically to Mailbox on personal raid clear. Isolate iOS free event unit policy in stdlib-only revival_free_event_units and stage via MailChannel to preserve ADR-0001 legacy isolation, read-only MailListRequest/diagnostics without engine imports, and single-transaction atomic staging with injectable dependencies and undelivered-only ID collision checks, while aliasing env = os.environ if environ is None else environ in revival_mail_rewards.initialize for DIP unit testing without mutating os.environ.

## Decision

The system SHALL isolate iOS-revival Clash WebView claims, relocated promo summons, raid present rewards, and free event unit mail policies behind atomic staged persistence without altering legacy behavior or checksum-pinned upstream data.

## Consequences

iOS-revival Clash WebView claims, promo summon remaps, personal raid present deliveries, and free event unit mail rewards commit atomically while remaining isolated from legacy server GET/mail/summon behavior and checksum-pinned upstream data, and read-only mail and Clash queries stay free of engine imports.

> Recorded by openlore decisions on 2026-12-28
> Decision ID: d975fd07


