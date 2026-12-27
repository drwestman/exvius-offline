# Design

## Context

See `proposal.md` for the 3 pre-existing failures identified during `fix-vortex-cpk-header` verification.

- `source/ios_server/banner_snapshots.py:201` calls `banner_fit.inspect(image)` after verifying exact byte length and SHA-256 against the manifest. Meanwhile, `source/ios_server/home_banners.py` already uses `banner_fit.inspect_dimensions(image)` to validate PNG format, frame count, chunk CRCs, and dimensions without decoding pixels.
- `source/server/ffbe_player.py:1085` calls `State.player.deliver_free_event_units()` on every `MailListRequest` (`KQHpi0D7`). `deliver_free_event_units()` ([player_state.py](file:///Users/david/Projects/exvius-offline/source/server/player_state.py#L4215-L4228)) loads `source/server/content/free_event_units.json` and raises `ValueError('invalid free event unit definition')` when any unit ID is missing from `F_UNIT_MST.ndjson`. `source/exvius/test_ios_mail_rewards.py` relies on the starter-only `F_UNIT_MST.ndjson` fixtures in `test_ios_server.py` and `test_ios_summons.py`.

## Goals / Non-Goals

**Goals:**
- Avoid unnecessary full-pixel PNG decoding in `banner_snapshots._load_image()` while preserving PNG integrity and dimension checks.
- Keep `test_ios_mail_rewards.py` isolated from changes to `source/server/content/free_event_units.json` without weakening `deliver_free_event_units()` validation in production code.

**Non-Goals:**
- Changing `deliver_free_event_units()` behavior or `source/server/content/free_event_units.json`.
- Modifying `test_ios_server.py` or `test_ios_summons.py` shared fixture helpers unless needed (preferring a minimal fixture fix local to `test_ios_mail_rewards.py`).

## Decisions

### 1. Switch `banner_snapshots._load_image()` to `banner_fit.inspect_dimensions(image)`
- **Decision**: Replace `banner_fit.inspect(image)` at `source/ios_server/banner_snapshots.py:201` with `banner_fit.inspect_dimensions(image)`.
- **Rationale**: `banner_fit.inspect_dimensions()` already validates PNG signature, frame count, chunk CRCs, and `(width, height)` in memory while skipping full zlib/pixel decode — matching `home_banners.py` and satisfying `test_ios_hosting.py`'s no-source-pixel-decode assertion.

### 2. Isolate `test_ios_mail_rewards.py` from real `free_event_units.json`
- **Decision**: In `LegacyMailCompatibility` and `MailRewardIntegration` in `source/exvius/test_ios_mail_rewards.py`, patch `player.deliver_free_event_units` (or `open` / `F_UNIT_MST.ndjson` fixture) — wait: patching `deliver_free_event_units` to a no-op **only** inside those two mail-contract tests? Even better: populate the synthetic `F_UNIT_MST.ndjson` with the IDs/roots from `free_event_units.json` OR patch `player_state.PlayerState.deliver_free_event_units` in `LegacyMailCompatibility` / `MailRewardIntegration` so those tests verify the mail-listing/claiming/deleting contract without coupling to the 88-unit JSON catalogue.
- **Note**: Actually, if `MailRewardIntegration` asserts `assert player.data == before` after `MailListRequest`, patching `deliver_free_event_units` to a no-op keeps `player.data` strictly about weekly mail rewards rather than injecting 88 free event unit mails into the inbox assertion!
- **Rationale**: Minimal, surgical, and doesn't touch production code or unrelated shared fixtures.

## Risks / Trade-offs

- **[Risk] `banner_fit.inspect_dimensions()` might miss a corrupt PNG pixel payload** → **Mitigation**: `_load_image()` verifies exact `size` and `sha256` against the immutable manifest immediately before calling `inspect_dimensions()`, and `inspect_dimensions()` still verifies every PNG chunk CRC.
