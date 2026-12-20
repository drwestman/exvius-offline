# Proposal

## Why

On the native iOS client (`ios-revival` profile), the `5★ Select Summon` banner (`9200030`) displays the player's held 5★ Select Summon Tickets (`23:260`) and the `Ticket Summon` button, but tapping `Ticket Summon` does nothing and sends no server request. The shipped `F_TICKET_MST` table defines ticket group `10040` for 5★ Select Summon Tickets (`23:260`), and upstream `source/server/summon/index.json` carries `"ticket_group_id": 10040` on `9200030`, but `source/server/gacha_named.json` (which `revival_summons` loads) omits `ticket_group_id` and `with_global_buttons` only supplies group `10020` for 500-Lapis normal banners—so `GachaDetailMst` never emits `RZ6z12Dt: "10040"`.

## What Changes

- Supply `ticket_group_id = 10040` in `ffbe_gacha.with_global_buttons` for select-summon banners (`type == "select"` or `selection` truthy) when `ticket_group_id` is unset, so `_gacha_detail_row` emits `RZ6z12Dt: "10040"` on `GachaDetailMst` (`IC0ueV5s`).
- Revert the prior exploratory `_gacha_master_row` `layout = 0` change so `9200030` retains `7xBNR2MH = "1"` (`GachaPayDetailScene`), matching upstream `summon/index.json` and native `GachaPayDetailScene` handling of `type == 6`.
- Update regression tests in `source/exvius/test_ios_summons.py` to assert `RZ6z12Dt == "10040"`, `sx4kyW0i == "6"`, `7xBNR2MH == "1"`, `0GgK6ytT == "23:260:10:1"`, and `XFLm4Mx6 == "gacha_btn_r_ticket"` for `5★ Select Summon`, and replace the inaccurate `Known Invariants` note in `openspec/specs/server/spec.md`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `server`: `MapBannerCostsToGlobalButtons` must attach shipped ticket group `10040` (`RZ6z12Dt`) to select-summon banners (`type == "select"` or `selection` truthy) when `ticket_group_id` is not explicitly set, while keeping paid detail layout (`7xBNR2MH="1"`).

## Impact

- `source/server/ffbe_gacha.py`: `with_global_buttons` and `_gacha_master_row`
- `source/exvius/test_ios_summons.py`: select-summon serialization regression test
- `openspec/specs/server/spec.md`: `MapBannerCostsToGlobalButtons` and `Known Invariants`
- No changes required to the 81 MB `source/server/gacha_named.json` corpus or prepared iOS banner artwork snapshots.
