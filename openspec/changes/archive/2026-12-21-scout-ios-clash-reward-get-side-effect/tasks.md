# Tasks

## 1. RED — Reproduce iOS read-side mutation and ranking/atomicity gaps

- [x] 1.1 Add `source/exvius/test_ios_clash_pages.py` using the real `Engine`, `ios_server.game_http.handler`, and canonical handler with a disposable campaign and minimal synthetic Clash masters; assert that `GET /exvius/clash-rewards.html?claim=<token>` renders a POST form (`action="/exvius/clash-rewards.html"`, hidden `claim` input) without granting rewards or changing save bytes, and that `GET`/`HEAD`/`POST` to `/exvius/clash-ranking.html?claim=<token>` leave state and save bytes unchanged. Run `.venv-ios/bin/python -B source/exvius/test_ios_clash_pages.py` and confirm the GET cases fail (RED).
- [x] 1.2 Extend `source/exvius/test_ios_clash_pages.py` to assert: `HEAD /exvius/clash-rewards.html?claim=<token>` matches GET `Content-Length` with no body and no writes; `POST /exvius/clash-rewards.html` with form body `claim=<token>` collects once and repeats without granting again or rewriting the save; query-only, missing, or invalid POST tokens do not mutate state; malformed/oversized POST bodies return `400`/`413` without mutation; and a failing `PlayerState.save` returns `500` while preserving prior in-memory state and save bytes. Run `.venv-ios/bin/python -B source/exvius/test_ios_clash_pages.py` and confirm RED before implementation.

## 2. GREEN — Isolate iOS Clash delivery and atomic POST command

- [x] 2.1 Add an optional `render_claim=None` callback to `exvius_fortuna.rewards_page()` (defaulting to the legacy GET anchor) and create `source/ios_server/clash_delivery.py` owning `/exvius/clash-rewards.html` and `/exvius/clash-ranking.html` for `ios-revival` (read-only GET/HEAD and ranking POST, bounded form-body parser, POST form renderer, and staged `deepcopy` + checked `candidate.save(STATE_FILE)` command execution returning `500` on save failure), wired via a thin `ios-revival` delegation seam in `source/server/capture_server.py`. Verify all tests in `.venv-ios/bin/python -B source/exvius/test_ios_clash_pages.py` pass.
- [x] 2.2 Preserve the legacy profile's existing GET collection link, ranking page, and single-claim behavior (verified via the disposable `source/out/browser-data` legacy Clash probe; `test_local_game.py` is optional here because this checkout lacks `data/client/files/en/sd/static_banner/gacha`).

## 3. Integration and hygiene

- [x] 3.1 Run the foundation and affected iOS suites: `.venv-ios/bin/python -B source/exvius/test_ios_server.py && .venv-ios/bin/python -B source/exvius/test_ios_hosting.py && .venv-ios/bin/python -B source/exvius/test_ios_clash_pages.py && .venv-ios/bin/python -B source/exvius/test_ios_rates.py` (all passed: 36, 18, 6, 8).
- [x] 3.2 Validate the OpenSpec change with `openspec validate "scout-ios-clash-reward-get-side-effect" --strict`; run `git -c core.whitespace=cr-at-eol diff --check` and inspect `git status` / `git diff` to confirm CRLF/LF endings are preserved and no unrelated or generated files changed.

## Workflow follow-up

- Stock iOS `F_URL_MST` does not currently rewrite Clash WebView URLs to `/exvius/clash-rewards.html`; host tests verify the exposed iOS HTTP/HTTPS routes directly, and physical-iPhone WebView verification applies only if a separate change wires Clash URLs or when manually opening the route on the running iOS host.
- Archive only after implementation and verification pass: `openspec archive "scout-ios-clash-reward-get-side-effect"`.
