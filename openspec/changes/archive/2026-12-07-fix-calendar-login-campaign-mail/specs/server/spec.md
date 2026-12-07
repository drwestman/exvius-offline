# Spec Delta

## ADDED Requirements

### Requirement: DeliverMultiItemLoginCampaignMail
The server SHALL deliver both single-item (`kind`, `id`, `count`) and multi-item (`items` list) campaign reward entries from `raid_archive.json` on `LoginBonusRequest` (`vw9RP3i4`) as one idempotent inbox mail per campaign key after verifying every item is creditable.

#### Scenario: Deliver a multi-item campaign reward entry on Calendar open
- **GIVEN** a live player save that has not yet received a multi-item campaign entry in `jp_login_campaign_rewards` whose `items` all pass master validation
- **WHEN** the client sends `LoginBonusRequest` (`vw9RP3i4`)
- **THEN** the server delivers one inbox mail carrying all `(kind, id, count)` attachments from `items`
- **AND** records the campaign key in `exvius_jp_login_campaigns` so subsequent requests do not duplicate the mail.

#### Scenario: Preserve single-item campaign reward delivery
- **GIVEN** a live player save that has not yet received a single-item campaign entry with top-level `kind`, `id`, and `count`
- **WHEN** the client sends `LoginBonusRequest` (`vw9RP3i4`)
- **THEN** the server validates the item and delivers one inbox mail with that attachment
- **AND** marks the campaign key as issued.

#### Scenario: Reject a multi-item campaign entry with an uncreditable item
- **GIVEN** a campaign entry containing at least one item whose master cannot be credited
- **WHEN** the server processes `LoginBonusRequest` (`vw9RP3i4`)
- **THEN** the server raises a validation error before delivering partial mail or marking the campaign key as issued.
