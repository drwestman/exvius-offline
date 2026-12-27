# Proposal

## Why

Running the synthetic iOS test suite (`.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_*.py'`) reports 3 failures out of 808 tests:

1. `test_ios_hosting.NativeGameplayWire.test_given_prepared_engine_when_initialized_then_bind_same_home_generation_without_source_pixel_decode` fails during `Engine.initialize(prepared=True)` because commit `ca5b946` added banners `9655001` and `9656001` with `art: None` in `source/server/gacha_authored.json`, making `banner_inputs.DEFAULT` (`generalpu_bn_gacha1_blackfriday.png`) requested for the first time. That exposed `banner_snapshots.current(config)` to the test's pixel-decode guard at two sites: `banner_snapshots._load_image()` (`source/ios_server/banner_snapshots.py:201`) and `banner_inputs._collect_images()` (`source/ios_server/banner_inputs.py:142`), both of which still run full pixel-decoding `banner_fit.inspect()` even when sources and outputs match the validated snapshot.
2. `test_ios_mail_rewards.MailRewardIntegration.test_given_native_login_when_gift_arrives_then_inbox_queries_do_not_issue_or_credit` fails because `ffbe_player.serve_mail()` lets `MailListRequest` (`KQHpi0D7`) on the `ios-revival` profile fall through to `_serve_mail()`, which calls `State.player.deliver_free_event_units()` (introduced in `3e1d6cf` / `v0.1.35`). In production, that mutates `player.data` during a mailbox read — violating the existing `DeliverIosRewardMailExplicitly` requirement in `openspec/specs/ios-server/spec.md` (`MailListRequest`, diagnostics, and previews SHALL be read-only) — and against starter-only synthetic `F_UNIT_MST.ndjson` fixtures it raises `ValueError('invalid free event unit definition')`.
3. `test_ios_mail_rewards.LegacyMailCompatibility.test_given_legacy_profile_when_listing_claiming_and_deleting_mail_then_keep_existing_contract` fails because the `legacy` profile intentionally runs `deliver_free_event_units()` on `KQHpi0D7`, while the test's starter-only `F_UNIT_MST.ndjson` fixture omits the 88 units in `source/server/content/free_event_units.json` and expects `KQHpi0D7` not to mutate `player.data`.

## What Changes

- **Add digest-matched non-decoding PNG validation to `banner_snapshots.current()` and `banner_inputs`**:
  - Match `home_banners.current()`'s design: open and validate the summon snapshot header first, pass its recorded source inventory into `banner_inputs` so unchanged `(path, sha256)` source PNGs use `banner_fit.inspect_dimensions()`, and validate published output PNGs in `banner_snapshots.current()` using `banner_fit.inspect_dimensions()` after exact size and SHA-256 verification.
  - Keep full pixel-decoding `banner_fit.inspect()` for changed/new sources, explicit preparation (`banner_snapshots.prepare()` / `banner_inputs.collect()`), standalone `banner_inputs.inspect()`, and standalone `banner_snapshots.load()`.
- **Enforce read-only `MailListRequest` (`KQHpi0D7`) on `ios-revival`**:
  - Update `ffbe_player.serve_mail()` so `KQHpi0D7` under `current_profile().replay is not None` returns paginated `State.player.mail_rows()` and `State.player.mail_counters()` directly without calling `State.player.deliver_free_event_units()`.
  - Keep `legacy` profile `_serve_mail()` behavior unchanged (preserving `CommitIosMailReceiptsAtomically`). Explicit iOS free event unit delivery on login/home synchronization is tracked in a separate change (`deliver-ios-free-event-units`).
- **Isolate `LegacyMailCompatibility` in `source/exvius/test_ios_mail_rewards.py`**:
  - Isolate `LegacyMailCompatibility` from the production 88-unit `free_event_units.json` catalogue so it verifies legacy listing/claiming/deleting behavior against its starter-only synthetic `F_UNIT_MST.ndjson` fixture without altering production `deliver_free_event_units()`.

## Capabilities

### New Capabilities

<!-- None: restores compliance with existing requirements and repairs test/startup parity (`skip_specs: true` in `.openspec.yaml`). -->

### Modified Capabilities

<!-- None: `DeliverIosRewardMailExplicitly`, `CommitIosMailReceiptsAtomically`, and `VerifySummonSnapshotsWithoutRendering` requirements in `openspec/specs/ios-server/spec.md` are unchanged. -->

## Impact

- `source/ios_server/banner_inputs.py`: digest-matched `inspect_dimensions()` option on freshness inventory inspection while keeping `collect()` and standalone `inspect()` on full `banner_fit.inspect()`.
- `source/ios_server/banner_snapshots.py`: `_open_snapshot_header()`, `_load_images()`, and `current()` fast path matching `home_banners.py`, keeping standalone `load()` on full `banner_fit.inspect()`.
- `source/server/ffbe_player.py`: read-only `KQHpi0D7` branch in `serve_mail()` for `ios-revival`.
- `source/exvius/test_ios_banner_fitting.py`: unit tests verifying `banner_snapshots.current()` uses `inspect_dimensions()` for unchanged sources/outputs while standalone `load()`, standalone `inspect()`, and changed/stale sources still use full `banner_fit.inspect()`.
- `source/exvius/test_ios_mail_rewards.py`: isolate `LegacyMailCompatibility` from `free_event_units.json` while leaving `MailRewardIntegration` unpatched to enforce real read-only `MailListRequest` behavior on `ios-revival`.
- Restores the full synthetic `test_ios_*.py` suite to **808 / 808** passing (when socket tests run outside restricted sandboxes).
