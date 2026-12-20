# Tasks

## 1. Select Summon Ticket Group & Layout

- [x] 1.1 In `source/server/ffbe_gacha.py`, revert the exploratory `layout = 0` branch in `_gacha_master_row` so select-summon banners retain `7xBNR2MH="1"`, and in `with_global_buttons` default `ticket_group_id = 10040` for select-summon banners (`type == "select"` or `selection` truthy) when `ticket_group_id` is unset; update the select-summon serialization test in `source/exvius/test_ios_summons.py` to verify `sx4kyW0i == "6"`, `7xBNR2MH == "1"`, `RZ6z12Dt == "10040"`, `0GgK6ytT == "23:260:10:1"`, `XFLm4Mx6 == "gacha_btn_r_ticket"`, and explicit `ticket_group_id` preservation, then run `.venv-ios/bin/python -B source/exvius/test_ios_summons.py`.
- [x] 1.2 Update `### Known Invariants` in `openspec/specs/server/spec.md` to replace the superseded `layout = 0` note with the `ticket_group_id = 10040` (`RZ6z12Dt`) invariant and verify `.venv-ios/bin/python -B source/exvius/test_ios_banner_fitting.py` passes.

## 2. Verification

- [x] 2.1 Verify `openspec validate fix-select-summon-ticket-group --strict` passes and confirm on the iOS client (after restarting `ios_server`) that tapping `Ticket Summon` on `5★ Select Summon` (`9200030`) opens the 5★ Select unit/prism picker.
