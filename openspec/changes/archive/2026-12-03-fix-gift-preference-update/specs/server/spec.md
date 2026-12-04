# Spec Delta

## ADDED Requirements

### Requirement: PersistPlayerGiftPreferenceOnProfileUpdate
The server SHALL persist a valid preferred gift master ID (`Utx8P1Qo`) submitted in `UpdateUserInfoRequest` (`ey8mupb4`) to the player's profile and project it in `UserTeamInfoResponse` (`3oU9Ktb7`), while leaving the existing preference unchanged when `Utx8P1Qo` is omitted, invalid, or player state is frozen.

#### Scenario: Selecting a valid preferred gift persists and projects in reply
- **GIVEN** a live player whose preferred gift defaults to `10` (20 Gil)
- **WHEN** the client sends `UpdateUserInfoRequest` with `MZzST52W.Utx8P1Qo` set to a valid gift master ID such as `20` (10 Friend Points) or `"40"` (an elemental cryst)
- **THEN** the server persists `profile.gift_id` as that integer gift ID
- **AND** the reply's `3oU9Ktb7` row reflects the updated `Utx8P1Qo` value and survives reload

#### Scenario: Omitting or sending an invalid gift ID preserves the existing preference
- **GIVEN** a live player whose preferred gift is already set to `20` (10 Friend Points)
- **WHEN** the client sends `UpdateUserInfoRequest` without `Utx8P1Qo` or with an unknown/non-catalogue value (e.g. `0`, `"999"`, or a boolean)
- **THEN** the server leaves `profile.gift_id` unchanged at `20`
- **AND** handle name and profile message edits in the same request still apply normally

#### Scenario: Frozen player state rejects gift preference mutation
- **GIVEN** a player in `frozen` mode whose preferred gift is `10`
- **WHEN** the client sends `UpdateUserInfoRequest` with `MZzST52W.Utx8P1Qo` set to `20`
- **THEN** `profile.gift_id` remains unchanged
