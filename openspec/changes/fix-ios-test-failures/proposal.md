# Proposal

## Why

Running the synthetic iOS test suite (`.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_*.py'`) reports 3 pre-existing failures out of 808 tests unrelated to `fix-vortex-cpk-header`:

1. `test_ios_hosting.NativeGameplayWire.test_given_prepared_engine_when_initialized_then_bind_same_home_generation_without_source_pixel_decode` fails because `source/ios_server/banner_snapshots.py:201` still calls full pixel-decoding `banner_fit.inspect(image)` instead of `banner_fit.inspect_dimensions(image)`.
2. `test_ios_mail_rewards.LegacyMailCompatibility.test_given_legacy_profile_when_listing_claiming_and_deleting_mail_then_keep_existing_contract` and `test_ios_mail_rewards.MailRewardIntegration.test_given_native_login_when_gift_arrives_then_inbox_queries_do_not_issue_or_credit` fail because `ffbe_player._serve_mail()` calls `State.player.deliver_free_event_units()`, which validates every entry of `source/server/content/free_event_units.json` against `F_UNIT_MST.ndjson`, while the synthetic fixture written in `9c0fba4` predates the `v0.1.35` (`a96c8a1`) addition and omits those units.

## What Changes

- **Use header-only dimension validation in `source/ios_server/banner_snapshots.py`**:
  - Switch `_load_image()` line 201 from `banner_fit.inspect(image)` to `banner_fit.inspect_dimensions(image)` (matching `home_banners.py`) so startup/load validates PNG format, frame count, chunk CRCs, and dimensions without full pixel decoding.
- **Align synthetic mail-reward fixtures in `source/exvius/test_ios_mail_rewards.py`**:
  - Ensure `LegacyMailCompatibility` and `MailRewardIntegration` isolate `free_event_units.json` (or include its fixture units in synthetic `F_UNIT_MST.ndjson`) so `MailListRequest` (`KQHpi0D7`) tests the mail contract without failing on unrelated free-event unit definitions.

## Capabilities

### New Capabilities

<!-- None: pure bugfix and stale test-fixture repair; no spec-level behavior changes (`skip_specs: true` in `.openspec.yaml`). -->

### Modified Capabilities

<!-- None. -->

## Impact

- `source/ios_server/banner_snapshots.py`: `_load_image()`.
- `source/exvius/test_ios_mail_rewards.py`: `LegacyMailCompatibility`, `MailRewardIntegration`.
- Brings the full synthetic `test_ios_*.py` suite back to **808 / 808** passing (when socket tests run outside restricted sandboxes).
