# Spec Delta

## MODIFIED Requirements

### Requirement: MapBannerCostsToGlobalButtons

The system SHALL assign each banner cost to the matching global summon button artwork and attach the shipped ticket group `10040` (`RZ6z12Dt`) to select-summon banners (`type == "select"` or `selection` truthy) when `ticket_group_id` is unset.

- **Implementation**: `with_global_buttons::source/server/ffbe_gacha.py`

#### Scenario: MapSummonButtonArt
- **GIVEN** A banner has summon costs
- **WHEN** Global button mapping is applied
- **THEN** Each cost references its matching button artwork

#### Scenario: AttachSelectSummonTicketGroup
- **GIVEN** A select-summon banner (`type == "select"` or `selection` truthy) costing 5★ Select Summon Tickets (`23:260`) with no explicit `ticket_group_id`
- **WHEN** Global button mapping and gacha reply serialization are applied
- **THEN** The detail row emits `RZ6z12Dt` = `"10040"` alongside `0GgK6ytT` = `"23:260:10:1"` and `XFLm4Mx6` = `"gacha_btn_r_ticket"`
- **AND** The master row emits `sx4kyW0i` = `"6"` and `7xBNR2MH` = `"1"`

#### Scenario: PreserveExplicitTicketGroupOnSelectBanner
- **GIVEN** A select-summon banner that explicitly declares a `ticket_group_id`
- **WHEN** Global button mapping is applied
- **THEN** The explicitly declared `ticket_group_id` is preserved
