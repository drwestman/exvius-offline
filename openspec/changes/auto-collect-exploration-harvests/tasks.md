# Tasks

## 1. Exploration Collection Auto-Settlement

- [x] 1.1 Update `settle()` in `source/server/revival_battle_updates.py` so that when `attempt.get('cleared') is True` and collection has not yet settled, all pre-rolled `earned` items for `COLLECTION` kinds are granted and projected onto `09HRWXDf` regardless of client-reported collection channels, while preserving client-reported-only settlement when `cleared` is not `True`; verify by running `python3 -m unittest source/exvius/test_ios_update_commands.py`.
- [x] 1.2 Add unit tests in `source/exvius/test_ios_update_commands.py` covering: (a) clearing an exploration with no reported sparkles grants and projects all pre-rolled collection items, (b) clearing after reporting a subset of sparkles grants exact pre-rolled totals without double-counting, (c) exiting early with `cleared=False` only grants client-reported items, and (d) retrying `settle()` after an auto-collected clear reprojects the same result without double-crediting; verify all tests in `python3 -m unittest source/exvius/test_ios_update_commands.py` pass.
