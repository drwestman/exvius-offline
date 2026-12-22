# Proposal

## Why

The iOS gameplay HTTP/HTTPS server exposes `/exvius/clash-rewards.html` and `/exvius/clash-ranking.html` through the canonical engine handler, where a `GET` containing a valid `claim` query token calls `claim_selected()` and saves the campaign via an unchecked `save_state()`. A disposable iOS-profile probe reproduced a `200` response, reward grant, and modified save from a `GET` request; the native iOS server must strictly separate read-only projections from an explicit, atomically persisted collection command.

## What Changes

- Make iOS Clash reward-page (`clash-rewards.html`) `GET` and `HEAD` requests strictly read-only, ignoring any `claim` query parameter.
- Make iOS Clash ranking-page (`clash-ranking.html`) requests strictly read-only for `GET`, `HEAD`, and `POST`, even when a valid claim token is supplied.
- Expose iOS reward collection exclusively as an explicit `POST /exvius/clash-rewards.html` command carrying the existing claim token in a bounded `application/x-www-form-urlencoded` form body (rejecting query-only tokens on iOS), rendered via an iOS POST form while retaining single-claim semantics.
- Stage and atomically persist iOS reward collection before publishing campaign state so save or grant failures preserve the prior in-memory campaign and on-disk save and fail visibly instead of reporting success.
- Isolate the iOS Clash delivery and command logic in a dedicated `ios_server` adapter module, preserve the legacy profile's existing GET link and collection behavior, and add an iOS regression covering read isolation, ranking immutability, explicit POST collection, invalid/malformed inputs, retries, and save failure.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ios-server`: Native Clash reward and ranking page reads must never mutate a campaign; native reward collection must be an explicit, atomically persisted POST form command on the rewards route only.

## Impact

The end-to-end route is `source/exvius/macos_ios_server.py start` → `ios_server.cli` → `ios_server.hosting.Gameplay` → `ios_server.engine.Engine` → `ios_server.game_http.handler` → `source/server/capture_server.py` → new `source/ios_server/clash_delivery.py` → `source/server/exvius_fortuna.py` and `exvius_actions_modes.tfa_fix`. Planned tests cover this native route (`source/exvius/test_ios_clash_pages.py`) plus the existing legacy contract in `source/exvius/test_local_game.py`. Note that stock iOS `F_URL_MST` currently rewrites only `GACHA_RATE_URL` (unlike the Android Frida hook in `summon_menu.js`); this change secures the exposed iOS HTTP/HTTPS routes without altering encrypted game requests, gameplay rewards, campaign formats, content preparation, `F_URL_MST`, or Android/browser legacy behavior.
