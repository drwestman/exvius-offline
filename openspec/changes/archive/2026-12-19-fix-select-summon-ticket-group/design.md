# Design

## Context

See `proposal.md` for motivation. `revival_summons.catalogue()` loads `source/server/gacha_named.json` rather than `source/server/summon/index.json`. Every banner entering `gacha_groups` passes through `ffbe_gacha.with_global_buttons(b)`, which already normalizes `ticket_group_id = 10020` for standard 500-Lapis banners whose source JSON omits `ticket_group_id`.

Meanwhile, `source/exvius/summon_menu.js` (`GachaPayDetailScene` layout hook) checks `mst.type !== 6 && usesTicket(single)`, confirming that `type == 6` (`5★ Select Summon`) runs in `GachaPayDetailScene` (`7xBNR2MH = "1"`) with `GachaDetailMst::isUseTicket()` enabled via `RZ6z12Dt = "10040"`.

## Goals / Non-Goals

**Goals:**
- Emit `RZ6z12Dt = "10040"` on `GachaDetailMst` (`IC0ueV5s`) for select-summon banners (`type == "select"` or `selection` truthy) when `ticket_group_id` is unset.
- Restore `7xBNR2MH = "1"` on `GachaMst` (`PcUrGH13`) for `9200030` by reverting the exploratory `layout = 0` branch in `_gacha_master_row`.
- Keep all non-select banners, explicit `ticket_group_id` overrides, and prepared iOS banner snapshots unchanged.

**Non-Goals:**
- Rewriting or regenerating the 81 MB `source/server/gacha_named.json` or `source/server/summon/full/9200030.json` data files.
- Changing `exvius_gacha_select.py` redemption logic or `F_GACHA_SELECT_UNIT_MST` / `F_GACHA_SELECT_PRISM_MST` table preparation.

## Decisions

1. **Inject `ticket_group_id = 10040` in `ffbe_gacha.with_global_buttons` (Option A) instead of editing `gacha_named.json` (Option B).**
   - *Rationale*: Matches the existing `ticket_group_id = 10020` normalization in `with_global_buttons`, covers any select-summon banner regardless of source document, and avoids a noisy diff in the 81 MB `gacha_named.json`.
   - *Alternative considered*: Editing `build_named_banners.py`, `gacha_named.json`, and `summon/full/9200030.json` directly (Option B). Deferred to avoid unnecessary churn in large generated JSON files.

2. **Restore `7xBNR2MH = "1"` (`GachaPayDetailScene`) in `_gacha_master_row`.**
   - *Rationale*: Upstream `summon/index.json` leaves `gacha_layout` unset for `9200030` (yielding `7xBNR2MH = "1"`), `summon_menu.js` confirms `GachaPayDetailScene` hosts `type == 6`, and on-device testing showed `layout = 0` did not fix the no-op button.

## Risks / Trade-offs

- **[Risk] `ticket_group_id = 10040` could affect `gacha_archive.wire_type` or `player_state.roll_gacha`?** → Mitigation: `wire_type` already checks `if banner.get('selection'): return 6` first, and `9200030` has a non-empty `cost` (`23:260 x10`) so `isTicketOnlyGacha` remains false; `select_unit`/`select_prism` handle redemptions via `exvius_gacha_select.py`.
- **[Risk] On-device verification still needed after implementation** → Mitigation: Unit tests verify the exact wire payload (`sx4kyW0i="6"`, `7xBNR2MH="1"`, `RZ6z12Dt="10040"`, `0GgK6ytT="23:260:10:1"`, `XFLm4Mx6="gacha_btn_r_ticket"`), followed by live iOS client confirmation after restarting `ios_server`.
