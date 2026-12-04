# Tasks

## 1. Bounded standings snapshot

- [x] 1.1 Add a frozen `_StandingsSnapshot` to `source/server/revival_arena.py` with one replaceable exact-`int` score-keyed entry per `Ladder` (rejecting `bool` while allowing negative `int` scores such as `-1` for `candidate_entries()`); preserve `standings()` list behavior, add the `if __name__ == '__main__': unittest.main()` entrypoint to `source/exvius/test_ios_arena.py`, and cover parity, score-key replacement, `bool` rejection, negative-score support, tuple immutability, and the one-entry memory bound in `source/exvius/test_ios_arena.py`. Verify with `PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B -m unittest test_ios_arena`.
- [x] 1.2 Route `rank_of()` and `ranking_entries()` through the same snapshot builder while preserving tie ordering and row formatting; add BDD assertions against a fresh uncached `Ladder` serial oracle. Verify with `PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B -m unittest test_ios_arena`.

## 2. Reuse one ladder within native ranking

- [x] 2.1 Add the narrow `ArenaLadderFactory(Protocol)` and optional lazy factory seam to `source/server/exvius_actions_arena.py::_arena_rows`; have `source/server/revival_arena_commands.py::ranking` provide one request-local lazy factory for both `rank_of()` and `ranking_entries()`. Cover single construction, missing-season laziness, and unchanged default/legacy callers in `source/exvius/test_ios_arena.py`. Verify with `PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B -m unittest test_ios_arena`.
- [x] 2.2 Add BDD cases for identical decrypted reply rows, read-only player/save/dirty/RNG behavior, invalid season/term and corrupt-state refusal, request isolation across changed scores and replay times, and concurrent requests under the existing handler lock. Verify with `PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B -m unittest test_ios_arena`.

## 3. Native and legacy integration

- [x] 3.1 Run the foundation suite first: `PYTHONPATH=source:source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_ios_server.py`; confirm query diagnostics still avoid engine imports and writes.
- [x] 3.2 Run the Arena action suite with shipped read-only content and a disposable `<=100`-friend slice of `source/server/friends.yaml` (because the 102-entry default `friends.yaml` exceeds `AUTHORED_FRIEND_CAPACITY = 100` in legacy friend-request tests): `.venv-ios/bin/python -B -c 'import os, subprocess, sys, tempfile, yaml; from pathlib import Path; doc = yaml.safe_load(Path("source/server/friends.yaml").read_text()); doc["friends"] = doc["friends"][:10]; tmp = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False); yaml.safe_dump(doc, tmp); tmp.close(); env = dict(os.environ, FFBE_DATA=str(Path("source/out/browser-data").resolve()), FRIENDS_FILE=tmp.name); rc = subprocess.call([sys.executable, "-B", "-I", "-c", "import sys; sys.path[:0]=[\"source/server\",\"source/exvius\"]; import test_actions_arena"], env=env); os.unlink(tmp.name); raise SystemExit(rc)'`; verify all 23 legacy ranking, arena, board, colosseum, and friend tests pass.
- [x] 3.3 When a full legacy `data/client/files` and `data/overlay/en/sd/area` tree is installed under `data/`, run `PYTHONPATH=source/server:source/exvius .venv-ios/bin/python -B source/exvius/test_local_game.py`; otherwise record it as skipped for absent `data/` fixtures and rely on `test_ios_server.py` (3.1) and `test_ios_arena` (3.4) to verify encrypted `LocalGame.request` routing and save behavior against `source/out/browser-data`.
- [x] 3.4 Verify the native `InitializeRequest` → `RbEntryRequest` → `RbRankingRequest` path returns the unchanged encrypted JSON contract and packed rows; compare full decrypted objects against the serial oracle, and assert the ranking request does not change campaign data, save bytes, dirty state, or RNG. No CLI stdout/stderr contract changes are expected because no CLI is touched.

## 4. Paired performance and hygiene gate

- [x] 4.1 Run a paired before/after benchmark with `.venv-ios/bin/python -B`, the same 200-peer synthetic campaign and read-only `source/out/browser-data`, fixed replay time, interpreter, request payloads, and environment. Use fresh processes for each arm, seven workers per side, one first post-entry request and ten warm repeats per worker; alternate worker order, leave OS file-cache conditions alike, and exclude profile/tracemalloc runs from latency samples. Require ≥20% lower median than the recorded 14.48 ms first-post-entry and 14.30 ms warm baselines (targets ≤11.5 ms and ≤11.4 ms), exact decrypted reply parity, unchanged player/save/dirty/RNG state, and a separate profile showing one peer-score/target build per request. Report median and min–max; do not present the earlier runtime monkeypatch probe as an implementation gain.
- [x] 4.2 Check whitespace and scope with `git diff --check`, inspect `git status --short`, and confirm only the approved implementation files and this change's OpenSpec artifacts are modified; use `git -c core.whitespace=cr-at-eol diff --check` for any existing CRLF file that is intentionally changed.

## Workflow follow-up

- Perform manual physical-iPhone Arena validation when the campaign makes that story available; host request timing does not establish device acceptance.
- Archive with `openspec archive "bolt-ios-arena-ranking-standings-reuse"` only after implementation, BDD coverage, regression verification, paired benchmark, diff hygiene, and required manual validation are complete.
