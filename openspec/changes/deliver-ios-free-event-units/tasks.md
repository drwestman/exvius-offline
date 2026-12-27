# Tasks

## 1. Policy, Settings, and Catalogue Validation

- [ ] 1.1 Update `source/server/revival_mail_rewards.py` to record `'free_event_units': os.environ.get('EXVIUS_FREE_EVENT_UNITS', '1') == '1'` in `initialize(data)`, accept both legacy v1 (`{'weekly_gift', 'replay_mails'}`) and updated v1 (`{'weekly_gift', 'replay_mails', 'free_event_units'}`) settings in `read_state(data)`, validate `data['exvius_free_event_units']` (root string -> bool) when present, and add pure `free_event_unit_catalogue()` and `plan_free_event_units(data)` helpers. Add policy unit tests in `source/exvius/test_ios_mail_rewards.py` (`MailRewardPolicyBehavior`) covering default/disabled settings, existing v1 save compatibility, malformed receipts/catalogue rejection, and read-only planning; verify `.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_mail_rewards.py' -k MailRewardPolicyBehavior` passes.

## 2. Explicit Atomic Delivery Command

- [ ] 2.1 Update `source/server/revival_mail_commands.py` (`synchronize()`) to validate every `free_event_unit_catalogue()` entry against `F_UNIT_MST.ndjson` (`unit_mst`, non-Brave Shift, matching root, `_can_credit`, `_mail_item_string`, and inbox/issued ID distinctness) and stage all undelivered free event unit mails plus `exvius_free_event_units` receipts onto the same deep-copied candidate transaction as weekly/replay rewards before a single atomic `candidate.save()`, refusing `frozen` and `ephemeral` campaigns while keeping `MailListRequest` (`KQHpi0D7`) and `ios_server/queries.py` (`status`, `doctor`, `rotation`) strictly read-only.
- [ ] 2.2 Add integration tests in `source/exvius/test_ios_mail_rewards.py` (`MailRewardIntegration`) with synthetic `F_UNIT_MST.ndjson` entries matching `free_event_units` covering initial login/home delivery, claiming + deleting + reloading without reissue, existing v1 save upgrade without resetting `ios_mail_rewards`, rollback on invalid unit definition / ID collision / save failure, `frozen`/`ephemeral` refusal, `EXVIUS_FREE_EVENT_UNITS=0` opt-out, read-only `MailListRequest`, and read-only diagnostics (`status`/`doctor`/`rotation`) on corrupt `exvius_free_event_units`; verify `.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_mail_rewards.py'` passes.

## 3. Synthetic Harness Alignment & Verification

- [ ] 3.1 Update starter-only synthetic iOS test harnesses (`source/exvius/test_ios_*.py` that invoke `InitializeRequest`/`RoutineHomeUpdateRequest` with minimal `F_UNIT_MST.ndjson` fixtures) to set `EXVIUS_FREE_EVENT_UNITS='0'` where starter-only masters are intentional, and verify the full synthetic iOS test suite (`.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_*.py'`) passes outside the sandbox without requiring `source/exvius/test_local_game.py`.
- [ ] 3.2 Run `openspec validate "deliver-ios-free-event-units" --strict` and confirm strict validation passes with zero errors or warnings.
