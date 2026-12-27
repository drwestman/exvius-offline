# Tasks

## 1. Summon Banner Digest-Matched Non-Decoding Startup Check

- [x] 1.1 Update `source/ios_server/banner_inputs.py` (`_collect_images()`, `_build_inventory()`, `inspect()`) to accept optional `snapshot_sources` and call `banner_fit.inspect_dimensions(raw)` only when `(path, sha256)` matches the snapshot while keeping `collect()`, standalone `inspect()`, and changed/new sources on full `banner_fit.inspect(raw)`. Update `source/ios_server/banner_snapshots.py` (`_open_snapshot_header()`, `_load_image()`, `_load_images()`, `load()`, `current()`) so `current()` uses digest-matched source inspection and `inspect_dimensions()` on size+SHA-256-verified outputs while standalone `load()` keeps full `banner_fit.inspect()`. Verify with `.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_hosting.py' -k test_given_prepared_engine_when_initialized_then_bind_same_home_generation_without_source_pixel_decode`.
- [x] 1.2 Add unit tests in `source/exvius/test_ios_banner_fitting.py` verifying that `banner_snapshots.current()` validates unchanged sources and outputs via `banner_fit.inspect_dimensions()` with zero `banner_fit.inspect()` calls, while standalone `banner_snapshots.load()`, standalone `banner_inputs.inspect()`, and changed/stale sources still invoke full `banner_fit.inspect()`, and tampered outputs still fail closed on checksum before Pillow runs. Verify `.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_banner_fitting.py'` passes.

## 2. Read-Only iOS `MailListRequest` and Legacy Mail Test Isolation

- [x] 2.1 Update `source/server/ffbe_player.py` (`serve_mail()` / `_serve_mail()`) so `KQHpi0D7` (`MailListRequest`) under `ios-revival` (`current_profile().replay is not None`) returns paginated `mail_rows()` and `mail_counters()` read-only without calling `State.player.deliver_free_event_units()`, while leaving `legacy` `_serve_mail()` unchanged. Verify `MailRewardIntegration.test_given_native_login_when_gift_arrives_then_inbox_queries_do_not_issue_or_credit` passes unmodified via `.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_mail_rewards.py' -k MailRewardIntegration`.
- [x] 2.2 Update `LegacyMailCompatibility.test_given_legacy_profile_when_listing_claiming_and_deleting_mail_then_keep_existing_contract` in `source/exvius/test_ios_mail_rewards.py` to isolate `deliver_free_event_units` from the production 88-unit `free_event_units.json` catalogue against its starter-only synthetic `F_UNIT_MST.ndjson`, and verify `.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_mail_rewards.py'` passes 21/21.

## 3. Verification

- [x] 3.1 Run the full synthetic iOS test suite (`.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_*.py'`) outside the sandbox and confirm all tests pass without requiring `source/exvius/test_local_game.py`.
- [x] 3.2 Run `openspec validate "fix-ios-test-failures" --strict` and confirm strict validation passes.
