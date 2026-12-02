# Tasks

## 1. Targeted Rates Lookup

- [x] 1.1 Add the one-method `RatesBannerLookup` protocol and profile-aware selected-banner resolver; keep `gacha_rates.page(banner_id)` compatible, build only the requested iOS banner from the current replay plan, and retain `all_banners()` for legacy and no-ID index paths. Add focused BDD coverage comparing the resolved mapping and rendered HTML with the full-list serial oracle. Verify in this order:
  ```sh
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_server.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_rates.py
  ```
- [x] 1.2 Cover permanent and replay-selected banners, multi-step and secondary offers, selection banners, aliases and unknown IDs, holiday and update-policy selection, and a replay-clock change between calls. Assert no cross-request result reuse and unchanged player state, save bytes, RNG state, and request history. Also issue concurrent native detail reads and verify they serialize under the existing `STATE_LOCK`, return per-ID oracle bytes, and share no configured banner object. Verify:
  ```sh
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_rates.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_summons.py
  ```

## 2. Native Contract and Shared Engine Coverage

- [x] 2.1 Extend the native route scenarios for GET, HEAD, and form POST to compare detail-page bytes, status, headers, and Content-Length with the serial oracle; preserve missing/ineligible-banner results, no-ID index behavior, the existing `STATE_LOCK`, and query immutability. Verify:
  ```sh
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_server.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_rates.py
  ```
- [x] 2.2 Preserve `source/server/ffbe_gacha.py` CRLF line endings and verify shared legacy summon and local-game behavior remains unchanged. Verified `test_summon_transactions.py` (22/22) and `test_mission_repeat.py` (2/2) with `FFBE_DATA=source/out/browser-data`; `test_local_game.py` skipped (requires populated legacy `data/overlay/en/sd/area` absent on this checkout and does not touch `gacha_rates`). Verify:
  ```sh
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_summon_transactions.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_mission_repeat.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_local_game.py
  ```

## 3. Integration, Performance, and Hygiene

- [x] 3.1 Run the complete affected iOS and shared-engine regression suites after all implementation groups (`test_ios_server.py` 25/25, `test_ios_rates.py` 8/8, `test_ios_summons.py` 22/22, `test_ios_deals.py` 16/16, plus `test_summon_transactions.py` 22/22 and `test_mission_repeat.py` 2/2 with `FFBE_DATA=source/out/browser-data`; `test_local_game.py` unavailable without legacy `data/overlay/en/sd/area`). Verify:
  ```sh
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_server.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_rates.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_summons.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_summon_transactions.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_mission_repeat.py
  PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_local_game.py
  ```
  No CLI, stdout JSON, or stderr diagnostics code changes are in scope.
- [x] 3.2 Repeat the exact synthetic native-request benchmark in `design.md` before and after the implementation with `.venv-ios/bin/python -B`, the same replay offset and generated master rows, seven fresh workers, and 15 uninstrumented warm requests per worker. Run measurements without concurrent test or benchmark load; keep cProfile and `tracemalloc` in their separate probes. Verify exact status, headers, response bytes, save/player/RNG invariance, warm median at most 19.5 ms and at least 20% below the paired baseline, cold median at most 1.05× baseline, and warm-request peak traced allocation at most 75% of baseline. The `all_banners()` attribution field may be empty after the targeted lookup removes that call; report new profile attribution without treating it as uninstrumented latency.
- [x] 3.3 Run `git diff --check` (or `git -c core.whitespace=cr-at-eol diff --check` for preserved CRLF files), verify the touched shared module retains CRLF, inspect `git status --short`, and confirm no generated runtime, save, benchmark, or unrelated files were added.

## Workflow follow-up

- After implementation passes host verification, manually repeat native Drop Rates rendering on a physical iPhone; host measurements do not establish device acceptance.
- Archive only after implementation, required verification, and review pass: `openspec archive "bolt-ios-targeted-rates-banner-lookup"`.
