# Tasks

## 1. Banner Snapshot Dimension Check

- [ ] 1.1 Update `source/ios_server/banner_snapshots.py` line 201 in `_load_image()` to call `banner_fit.inspect_dimensions(image)` instead of `banner_fit.inspect(image)`, and verify with `test_ios_hosting.py` (`NativeGameplayWire.test_given_prepared_engine_when_initialized_then_bind_same_home_generation_without_source_pixel_decode`).

## 2. Mail Reward Test Fixture Isolation

- [ ] 2.1 Update `LegacyMailCompatibility` and `MailRewardIntegration` in `source/exvius/test_ios_mail_rewards.py` so `MailListRequest` (`KQHpi0D7`) does not fail on `deliver_free_event_units()` against starter-only synthetic `F_UNIT_MST.ndjson` fixtures, and verify `.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_mail_rewards.py'` passes 21/21.

## 3. Verification

- [ ] 3.1 Run the full synthetic iOS test suite (`.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_*.py'`) outside the sandbox and confirm all tests pass without requiring `source/exvius/test_local_game.py`.
- [ ] 3.2 Run `openspec validate "fix-ios-test-failures" --strict` and confirm strict validation passes.
