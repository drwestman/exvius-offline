# Tasks

## 1. Exact-source freshness optimization

- [x] 1.1 Add a narrow injected PNG-inspector protocol, `banner_fit.inspect_dimensions()` using Pillow verification without pixel decompression, and the snapshot-bound freshness path in `source/ios_server/home_banners.py`; use the fast validator only when the selected path and complete SHA-256 match. Retain full `banner_fit.inspect()` for preparation, standalone inspection, and changed/new images. Add a BDD case proving all sources are still hashed, actual dimensions are checked, and unchanged pixels avoid decode with identical metadata. Verify with `.venv-ios/bin/python -B source/exvius/test_ios_home_banners.py && .venv-ios/bin/python -B source/exvius/test_ios_banner_fitting.py`.
- [x] 1.2 Extend home-art scenarios for same-size/restored-mtime edits, changed overlay selection, newly available and missing images, malformed changed PNGs, bad dimensions/metadata, and source/output symlink or corruption failures. Assert stale/error behavior, exact GET/HEAD bytes and lengths, no writes, and no loss of full validation. Verify with `.venv-ios/bin/python -B source/exvius/test_ios_home_banners.py`.
- [x] 1.3 Add prepared-engine startup coverage proving `Engine.initialize(prepared=True)` binds the exact same home-art generation and carousel projection while preserving campaign/save bytes and startup failure cleanup. Keep `serve` and diagnostics independent of the engine. Verify with `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py`.

## 2. Cross-cutting regression and paired performance verification

- [x] 2.1 Run the foundation suite first and confirm request/query immutability, transport, save, and persistence invariants remain unchanged: `.venv-ios/bin/python -B source/exvius/test_ios_server.py`.
- [x] 2.2 Run startup/transport regressions and confirm existing readiness, shutdown, stdout JSON, stderr diagnostics, and launcher contracts: `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py && .venv-ios/bin/python -B source/exvius/test_ios_connectivity.py && .venv-ios/bin/python -B source/exvius/test_ios_launcher.py`.
- [x] 2.3 Run prepared-content and delivery regressions, including home-art audit/read-only CLI coverage and relevant table/art/sound consumers: `.venv-ios/bin/python -B source/exvius/test_ios_home_banners.py && .venv-ios/bin/python -B source/exvius/test_ios_preparation.py && .venv-ios/bin/python -B source/exvius/test_ios_full_tables.py && .venv-ios/bin/python -B source/exvius/test_ios_sound_delivery.py && .venv-ios/bin/python -B source/exvius/test_ios_banner_fitting.py`.
- [x] 2.4 Run the full native iOS regression suites sequentially in fresh Python processes: `for test in source/exvius/test_ios_*.py; do .venv-ios/bin/python -B "$test" || exit; done`. Do not change or reset the active campaign or prepared shared inputs.
- [x] 2.5 Repeat the design's paired before/after `home_banners.current()` benchmark using the same interpreter, shared input tree, temporary snapshot setup, worker/repetition counts, and cache conditions. Report first-process and warm medians/ranges separately, profile/tracemalloc in separate runs, confirm matching fingerprints/artifact metadata and read-only audit, and compare against the **500 ms / 60% latency** target without presenting targets as measured results.
- [x] 2.6 Run `openspec validate "bolt-ios-home-banner-freshness" --strict`, `git diff --check`, and inspect all new change files for trailing whitespace and conflict markers; verify worktree changes remain confined to the change directory and the scoped production/test files (`source/ios_server/home_banners.py`, `source/ios_server/banner_fit.py`, `source/exvius/test_ios_home_banners.py`, `source/exvius/test_ios_banner_fitting.py`, `source/exvius/test_ios_hosting.py`).

## Workflow follow-up

- After implementation and verification pass, manually validate physical-iPhone gameplay startup, home-carousel display/taps, and relaunch; host tests and benchmarks are not device acceptance.
- Archive only after implementation, review, and verification succeed: `openspec archive "bolt-ios-home-banner-freshness"`.
