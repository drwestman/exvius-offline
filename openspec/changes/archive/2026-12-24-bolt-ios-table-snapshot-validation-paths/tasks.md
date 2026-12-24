# Tasks

## 1. Keep generation-path validation load-local

- [x] 1.1 Add or extend BDD coverage in `source/exvius/test_ios_preparation.py` for unchanged table bytes, corrupt output rejection, and symlinks escaping the selected table generation; verify with `.venv-ios/bin/python -B source/exvius/test_ios_server.py && .venv-ios/bin/python -B source/exvius/test_ios_preparation.py`.
- [x] 1.2 Reuse the canonical table-generation directory path once per `preparation.load_prepared()` call while retaining each table's runtime-root check, resolved generation-containment check, size/SHA-256/MD5 validation, and native decoding; verify with `.venv-ios/bin/python -B source/exvius/test_ios_server.py && .venv-ios/bin/python -B source/exvius/test_ios_preparation.py && .venv-ios/bin/python -B source/exvius/test_ios_full_tables.py`.

## 2. Verify prepared-engine compatibility

- [x] 2.1 Confirm the loaded `PreparedTables` still advertises and returns every exact table version, preserves GET/HEAD lengths and bodies, and rejects unknown, corrupt, and escaping paths without filesystem writes or save changes; verify with `.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py && .venv-ios/bin/python -B source/exvius/test_ios_hosting.py`.
- [x] 2.2 Verify startup, transport, and launcher integration retain their current lifecycle, readiness and output behavior; run `.venv-ios/bin/python -B source/exvius/test_ios_server.py`, `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py`, `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py`, and `.venv-ios/bin/python -B source/exvius/test_ios_launcher.py` in that order. No CLI JSON or stderr contract changes are planned.

## 3. Paired performance and regression verification

- [x] 3.1 Run the exact benchmark harness in `design.md` before and after the implementation on the same Python 3.12.13 host, synthetic fixture, table inputs and cache protocol (five sequential fresh workers, five warm repeats per worker; imports outside the timed interval; OS cache condition recorded). Keep `cProfile` in a separate pass. Confirm the implementation targets of at most 55.8 ms warm median and 252 ms fresh-worker first-load median, exact result parity, and unchanged containment/integrity checks; report any miss rather than claiming an unmeasured gain.
- [x] 3.2 Run the ordered regression gate: `.venv-ios/bin/python -B source/exvius/test_ios_server.py`, `.venv-ios/bin/python -B source/exvius/test_ios_preparation.py`, `.venv-ios/bin/python -B source/exvius/test_ios_full_tables.py`, `.venv-ios/bin/python -B source/exvius/test_ios_hosting.py`, `.venv-ios/bin/python -B source/exvius/test_ios_connectivity.py`, and `.venv-ios/bin/python -B source/exvius/test_ios_launcher.py`.
- [x] 3.3 Check implementation diff hygiene and scope with `git diff --check -- source/ios_server/preparation.py source/exvius/test_ios_preparation.py source/exvius/test_ios_full_tables.py source/exvius/test_ios_hosting.py`; verify no manifest, save, prepared asset, or unrelated file changed.

## Workflow follow-up

- Perform a manual physical-iPhone startup/gameplay smoke check after implementation; host fixtures and benchmarks do not establish device acceptance.
- Archive with `openspec archive "bolt-ios-table-snapshot-validation-paths"` only after implementation, paired measurement, regression suites, and required manual validation pass.
