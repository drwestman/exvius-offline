# Tasks

## 1. CPK Header Emission & Validation (`source/ios_server/cpk.py`)

- [x] 1.1 Update `cpk.rebuild()` in `source/ios_server/cpk.py` to write explicit masked `CPK ` chunk flag `0` (`struct.pack('<IQ', 0, len(built_header))`), synchronize `TotalFiles` with `len(entries)` when present, and set `Sorted=1` (promoting non-zero constant `TotalFiles` or `Sorted != 1` columns to `0x50` if encountered), then verify with synthetic unmasked-source rebuild tests in `source/exvius/test_ios_vortex_art.py` via `.venv-ios/bin/python -B source/exvius/test_ios_vortex_art.py`.
- [x] 1.2 Tighten `cpk._inspect()`, `cpk.inspect()`, and `cpk.inspect_stream()` in `source/ios_server/cpk.py` with `allow_legacy_header: bool = False` so default strict inspection rejects unsupported `CPK `/`TOC ` chunk flags, chunk flag vs. `@UTF` masking contradictions (`0x00` vs. `0xff`), and nonzero `TotalFiles != Files`; add synthetic unit tests in `source/exvius/test_ios_vortex_art.py` covering both in-memory `inspect()` and streaming `inspect_stream()` and verify with `.venv-ios/bin/python -B source/exvius/test_ios_vortex_art.py`.

## 2. Vortex Pipeline Bump & Incremental Upgrade (`source/ios_server/vortex_art.py`)

- [x] 2.1 Bump `PIPELINE = 5` in `source/ios_server/vortex_art.py` and pass `allow_legacy_header=(source['pipeline'] < 5)` to `cpk.inspect_stream()` inside `vortex_art.load()`, keeping strict inspection on `pipeline >= 5`, `vortex_art.validate()`, and all source inspection/build paths; add synthetic upgrade regression tests in `source/exvius/test_ios_vortex_art.py` proving a pipeline-4 snapshot with a legacy mismatched `CPK ` header flag / stale `TotalFiles` fails `verify_data()` and `open_prepared()` as stale while upgrading cleanly via `prepare_data()` with carried-forward versions for unchanged tables/sounds/upfront CPKs, and verify with `.venv-ios/bin/python -B source/exvius/test_ios_vortex_art.py`.

## 3. Integration Verification

- [x] 3.1 Run the synthetic iOS server test suites (`.venv-ios/bin/python -B -m unittest discover -s source/exvius -p 'test_ios_*.py'`) and confirm all tests pass without requiring `source/exvius/test_local_game.py`.
- [x] 3.2 Run `openspec validate "fix-vortex-cpk-header" --strict` and confirm strict validation passes.
