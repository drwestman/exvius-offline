# Design

## Context

See `proposal.md` for the verified behavior and affected route. In the current iOS host, `ios_server.hosting.Gameplay.start()` wraps the canonical `capture_server.Handler` with `ios_server.game_http.handler`. Non-public GET, HEAD, and POST paths reach `capture_server.Handler._cdn_fetch()`, which handles both `/exvius/clash-rewards.html` and `/exvius/clash-ranking.html` in a single `clash_page` branch:

- It parses `claim` from the URL query string for both pages.
- For any non-HEAD request (`GET` or `POST`), it calls `exvius_fortuna.claim_selected()` — which mutates the global `ffbe_state.State.player` in place via `exvius_actions_modes.tfa_fix()` — and then calls `st.save_state()`, which ignores `PlayerState.save()` write failures and still returns `200 OK`.
- `exvius_fortuna.rewards_page()` renders an ordinary GET anchor (`<a class="claim" href="/exvius/clash-rewards.html?claim=...">`).
- Stock iOS `F_URL_MST` (`ios_server/native_tables.py`) currently rewrites only `GACHA_RATE_URL`; `/exvius/clash-rewards.html` is injected on Android by `source/exvius/summon_menu.js`, while on iOS the routes are exposed directly by the shared HTTP/HTTPS server.

The read-only probe below used a real `ios_server.engine.Engine`, the production iOS handler wrapper, the canonical local request dispatcher and repository game data as read-only input. `TemporaryDirectory()` placed the campaign under the interpreter's disposable temp root; no running host or active campaign was involved. Observed result: GET returned 200, marked the selection claimed, granted it, and changed the temporary save. Expected result: a GET page projection leaves the claim and save unchanged.

```sh
.venv-ios/bin/python -B - <<'PY'
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

repo = Path.cwd()
sys.path[:0] = [str(repo / 'source'), str(repo / 'source/server'), str(repo / 'source/exvius')]
with tempfile.TemporaryDirectory(prefix='scout-clash-get-') as tmp:
    os.environ['EXVIUS_ENGINE_PROFILE'] = 'ios-revival'
    from ios_server.config import Configuration
    from ios_server.engine import Engine
    from ios_server.game_http import handler as ios_handler
    from server.local_game import LocalGame
    config = Configuration(Path(tmp) / 'private', repo / 'source/out/browser-data')
    engine = Engine(config)
    try:
        server = engine.initialize()
        engine.initialize_campaign()
        player = server.State.player
        import exvius_fortuna as fortuna
        reward = next(row['reward'] for row in fortuna.policy()['tiers']['1']
                      if row['reward'].startswith('20:'))
        kind, iid, count = map(int, reward.split(':'))
        feature = {'slots': reward + '-0', 'selection': True,
                   'pending': False, 'claimed': False}
        fortuna.ensure(feature, '710001')
        player.data['exvius_tfa'] = feature
        player.save(str(config.state_file))
        before_count = player.item_count(kind, iid)
        before_save = config.state_file.read_bytes()
        token = fortuna.claim_token(player)
        native = SimpleNamespace(server=SimpleNamespace(
            Handler=ios_handler(server.Handler), STATE_LOCK=server.STATE_LOCK))
        reply = LocalGame.request(
            native, 'GET', '/exvius/clash-rewards.html?claim=' + token)
        print('profile=ios-revival method=GET status=' + str(reply.status))
        print('claim_changed=' + str(player.data['exvius_tfa'].get('claimed')))
        print('campaign_save_changed=' +
              str(config.state_file.read_bytes() != before_save))
        assert reply.status == 200
        assert player.item_count(kind, iid) == before_count + count
        assert config.state_file.read_bytes() != before_save
    finally:
        engine.close()
PY
```

`capture_server.py` uses CRLF line endings; `test_local_game.py` also uses CRLF. `game_http.py`, `exvius_fortuna.py`, and new `ios_server/` modules use LF. Preserve existing endings and use `git -c core.whitespace=cr-at-eol diff --check` if a CRLF file changes.

### CQRS Boundaries

- **Queries (read-only projections):** `GET`/`HEAD /exvius/clash-rewards.html` and `GET`/`HEAD`/`POST /exvius/clash-ranking.html` only project HTML from current campaign state. They never parse mutation tokens, never invoke `claim_selected()` / `tfa_fix()`, never mutate `State.player`, and never touch disk. CLI diagnostics (`doctor`, `status`, `rotation`, verifiers) remain unchanged and engine-free.
- **Command (explicit, staged, atomic):** `POST /exvius/clash-rewards.html` is the sole native collection command. It reads a bounded form body (`claim=<token>`), validates eligibility against live state, stages `claim_selected()` on a `deepcopy` candidate, verifies `candidate.save(STATE_FILE)` succeeds, and only then publishes `candidate.data` to `State.player`.
- **Serialization & lifecycle:** Access to `State.player` remains serialized under the canonical `STATE_LOCK` (`threading.RLock`), with no new locks, no page caching, and no implicit campaign initialization.

## Goals / Non-Goals

**Goals:**

- Make iOS Clash `GET`/`HEAD` requests (and all `/exvius/clash-ranking.html` requests) strictly read-only even with a valid claim token.
- Move iOS collection to a dedicated `ios_server/clash_delivery.py` adapter accepting `POST /exvius/clash-rewards.html` with a bounded form body (`claim=<token>`).
- Enforce the repository's staged atomic persistence invariant on iOS claims so save or grant failures preserve prior memory and disk state.
- Preserve the legacy profile's existing GET collection link, single-claim behavior, and `capture_server.py` legacy path.

**Non-Goals:**

- Rewrite stock iOS `F_URL_MST` entries or add native client URL hooks for Clash WebViews.
- Change native encrypted request/reply framing, gameplay claim rules, reward contents, token derivation, or legacy browser/Android semantics.
- Change diagnostics, startup, asset preparation, lock ownership, or campaign initialization.
- Introduce a new route framework, cache, database, external dependency, or public endpoint.

## Decisions

1. **Isolate iOS Clash delivery in a dedicated `source/ios_server/clash_delivery.py` adapter.** Follow the established `ios_server/rates_delivery.py` pattern: add a 4-line `ios-revival` delegation seam in `capture_server.Handler._cdn_fetch()` (`owns(path)` → `with STATE_LOCK: return serve(self)`), keeping all iOS HTTP method policy, form-body parsing, staged persistence, and HTML response writing inside `ios_server/clash_delivery.py`.
   - *Alternatives rejected:* Branching inline on `PROFILE.name == 'ios-revival'` inside `capture_server.py`'s `clash_page` block would further bloat `_cdn_fetch()`, conflate read-only pages with command execution, and keep legacy `save_state()` error swallowing on the iOS path. Migrating all profiles to POST was rejected because it breaks established legacy behavior (`test_local_game.py`).

2. **Separate read routes from the POST form-body command and keep `exvius_fortuna` transport-agnostic.**
   - `/exvius/clash-ranking.html` is handled as a pure read projection for `GET`, `HEAD`, and `POST` — it never inspects `claim` or invokes command logic.
   - `/exvius/clash-rewards.html` ignores query parameters on iOS. `GET` and `HEAD` render the read-only projection. `POST` parses a bounded `application/x-www-form-urlencoded` body (`MAX_FORM = 64 * 1024`, validating `Content-Length`, rejecting `Transfer-Encoding`, truncated bodies, invalid UTF-8, or conflicting `claim` fields with `400`/`413`, mirroring `ios_server/rates_delivery.py`).
   - Add an optional narrow `render_claim=None` callable parameter to `exvius_fortuna.rewards_page(player, ranking=False, *, render_claim=None)`, defaulting to the existing legacy GET anchor. `ios_server/clash_delivery.py` supplies a small POST-form renderer (`<form method="post" action="/exvius/clash-rewards.html"><input type="hidden" name="claim" value="..."><button type="submit" class="claim">Collect selected Fortuna rewards</button></form>`).
   - *Alternatives rejected:* Keeping `?claim=<token>` in the POST action URL leaves command tokens in URLs/history/logs and skips body validation. Adding a `claim_method` or profile flag inside `exvius_fortuna.py` couples the shared domain/HTML helper to HTTP verb and profile selection.

   ```mermaid
   flowchart LR
       RANK["iOS GET/HEAD/POST clash-ranking.html"] --> RPROJ["Read-only ranking projection"]
       GET["iOS GET/HEAD clash-rewards.html"] --> QPROJ["Read-only rewards projection"]
       QPROJ --> FORM["POST form with hidden claim input"]
       POST["iOS POST clash-rewards.html (form body)"] --> PARSE["Bounded form parser"]
       PARSE --> STAGE["Stage candidate deepcopy + claim_selected"]
       STAGE --> SAVE{"candidate.save(STATE_FILE)"}
       SAVE -- "ok" --> PUB["Publish State.player + render collected HTML"]
       SAVE -- "fail" --> ERR["Preserve State.player + return 500"]
       LEGACY["Legacy GET clash-rewards.html?claim=..."] --> LEG["Unchanged capture_server legacy path"]
   ```

3. **Stage and atomically persist iOS claims before publication.** Mirror `revival_friend_commands.py`, `revival_bundle_commands.py`, and `revival_notice_commands.py`:
   - In `clash_delivery.py`, check `player is not None`, `player.mode == 'live'`, and `claim_token(player)` matching the submitted form token (constant-time `secrets.compare_digest`) before staging. An absent, mismatched, or already-claimed token performs no staging and no write, rendering the current page state.
   - When the token matches, require `STATE_PERSIST` (refusing silently dropped writes), deep-copy `candidate = copy.deepcopy(player)`, temporarily bind `State.player = candidate` inside `try/finally` while calling `exvius_fortuna.claim_selected(candidate, token)`, then call `candidate.save(STATE_FILE)`.
   - Only if `candidate.save(STATE_FILE)` returns truthy does `clash_delivery` commit `player.data, player.dirty = candidate.data, candidate.dirty` and render the collected `200 OK` page. On save or command failure, `State.player` remains unchanged and the handler returns `500` HTML with `Cache-Control: no-store`.
   - *Alternatives rejected:* Calling `st.save_state()` directly mutates `State.player` before persistence and silently ignores disk write errors, violating the repo's iOS CQRS atomicity invariant.

### SOLID Mapping

- **Single Responsibility (S):** `ios_server/game_http.py` owns native transport framing (`body_length`, public/private routing); `ios_server/clash_delivery.py` owns iOS Clash HTTP routing, bounded form parsing, POST-form control rendering, and staged claim persistence; `source/server/capture_server.py` retains only a thin `ios-revival` delegation seam and unchanged legacy routing; `source/server/exvius_fortuna.py` owns reward policy, token derivation, and transport-agnostic page markup; `exvius_actions_modes.tfa_fix()` owns reward-state transition rules.
- **Open/Closed (O):** Extending iOS behavior through a new `ios_server/clash_delivery.py` adapter and an optional `render_claim` callback avoids embedding profile-name or HTTP-verb branches into `exvius_fortuna.py` or expanding legacy logic in `capture_server.py`.
- **Liskov Substitution (L):** `ios_server.game_http.handler(base)` continues satisfying `BaseHTTPRequestHandler` for GET, HEAD, and POST (HEAD returns exact GET `Content-Length` with empty body; POST enforces `body_length()` before dispatch; `STATE_LOCK` serialization is preserved).
- **Interface Segregation (I):** Read projections (`clash-ranking.html`, GET/HEAD `clash-rewards.html`) depend only on `rewards_page` and `render_claim`, with zero dependency on `claim_selected`, `tfa_fix`, or persistence. Only the POST command path touches staging and `PlayerState.save`.
- **Dependency Inversion (D):** `rewards_page` depends on an injected `render_claim` callable rather than concrete profile/transport logic; `clash_delivery` isolates `claim_selected`'s global `State.player` coupling inside a narrow staged transaction boundary rather than leaking global mutation into HTTP dispatch.

### Concurrency, Persistence & Compatibility Invariants

- Keep the existing shared `STATE_LOCK` (`threading.RLock`) and single-claim token checks; add no second lock and no response caching.
- `GET`/`HEAD` on both Clash pages and `POST` on `clash-ranking.html` must never mutate `State.player`, grant rewards, or rewrite `STATE_FILE`.
- `POST` on `clash-rewards.html` must persist atomically before publishing in-memory state; failed grants or failed saves must leave both `State.player` and `STATE_FILE` unchanged and return `500`.
- Preserve the encrypted API, content bytes and URLs, legacy GET collection behavior, and separate runtime roots across profiles.

## Risks / Trade-offs

- **Previously rendered iOS GET links or query-only POSTs will no longer collect.** → Mitigation: the server renders the POST form with hidden input on every page response, and single-use token derivation is unchanged.
- **Stock iOS `F_URL_MST` does not currently point the native Clash WebView at `/exvius/clash-rewards.html`.** → Mitigation: this change secures the already-exposed HTTP/HTTPS routes and documents the boundary accurately; wiring a native Clash URL in `F_URL_MST` remains a separate explicit change if desired later.
- **Profile-specific delegation could drift from legacy table/markup.** → Mitigation: `clash_delivery.py` reuses `exvius_fortuna.rewards_page()` via `render_claim` so markup stays shared, while `test_local_game.py` guards legacy GET collection and `test_ios_clash_pages.py` guards all iOS GET/HEAD/POST/error paths.
