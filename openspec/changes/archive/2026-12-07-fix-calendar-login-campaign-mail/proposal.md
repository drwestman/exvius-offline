# Proposal

## Why

Clicking the Calendar icon on the home screen sends `LoginBonusRequest` (`vw9RP3i4`), which triggers `deliver_jp_campaign_login_mail` in `source/server/ffbe_player.py`. After `thanksgiving_rains_turkey_2026` was added to `source/server/raid_archive.json` using a multi-item `"items"` array rather than top-level `kind`/`id`/`count` fields, `deliver_jp_campaign_login_mail` raises an uncaught `KeyError: 'kind'`. On the iOS server, `Server.handle_error` in `source/ios_server/http.py` swallows the traceback, writes only a generic certificate/hostname error to `connectivity.log`, and drops the connection—surfacing a silent "Connection error" on the device.

## What Changes

- Update `deliver_jp_campaign_login_mail` in `source/server/ffbe_player.py` to support both single-item (`kind`, `id`, `count`) and multi-item (`items: [{kind, id, count}, ...]`) entries in `raid_archive.json["jp_login_campaign_rewards"]`, validating every item via `_can_credit` before delivering a single mail containing all attachments.
- Update `Server.handle_error` in `source/ios_server/http.py` to distinguish TLS/socket transport errors (`ssl.SSLError`, `OSError`) from uncaught Python application exceptions, logging the exception type and safe summary/location (without request bodies, headers, or credentials) instead of attributing application crashes to certificate trust or hostname issues.
- Add regression tests covering multi-item campaign login mail delivery on `vw9RP3i4` and differentiated error logging in `ios_server/http.py`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `server`: Deliver both single-item and multi-item login campaign reward entries from `raid_archive.json` on `LoginBonusRequest` (`vw9RP3i4`) without raising `KeyError`.
- `ios-server`: Differentiate application exceptions from TLS/socket failures in `Server.handle_error` logging without leaking request bodies or headers.

## Impact

- `source/server/ffbe_player.py` (`deliver_jp_campaign_login_mail`)
- `source/ios_server/http.py` (`Server.handle_error`)
- Unit tests under `source/exvius/` covering `deliver_jp_campaign_login_mail` / `vw9RP3i4` and `ios_server.http.Server.handle_error`
