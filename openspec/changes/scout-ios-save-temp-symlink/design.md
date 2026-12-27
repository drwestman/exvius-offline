# Design

## Context

`PlayerState.save()` in `source/server/player_state.py` serializes the
canonical persist view to `path + ".tmp"` and calls `os.replace(tmp, path)`.
The fixed path is opened with `open(..., "w")`, which follows an existing
symlink. It is therefore possible for a staging symlink inside the private
runtime to redirect JSON outside the private save directory before replacement
publishes that symlink as the campaign path.

A disposable production-code probe used the real `PlayerState.save()` method
with the iOS revival profile selected. The probe created `campaign.json.tmp`
as a symlink to an outside fixture and loaded a synthetic live player. It
observed `saved=True`, outside JSON of 5905 bytes beginning with `{`, and
`campaign.json` reported as a symlink. The probe and temporary hierarchy were
under a `tempfile.TemporaryDirectory()` and were removed on exit.

Exact reproduction command:

```sh
.venv-ios/bin/python -B - <<'PY'
import os, sys, tempfile
from pathlib import Path

source = Path.cwd()
sys.path[:0] = [str(source), str(source / 'source/server')]
os.environ['EXVIUS_ENGINE_PROFILE'] = 'ios-revival'
from engine_profile import select_profile
select_profile('ios-revival')
import player_state

with tempfile.TemporaryDirectory(prefix='scout-save-link-', dir=os.environ['TMPDIR']) as td:
    player = object.__new__(player_state.PlayerState)
    player.mode = 'live'
    player.dirty = True
    player.data = {
        'progress': {
            'switches': {},
            'cleared_challenges': {},
            'paid_challenges': {},
        },
        'meta': {'overlay': []},
    }
    player._overlay_undo = {}
    player._overlay_labels = []
    player._volatile_switches = set()
    player._base_overlay_labels = []

    base = Path(td)
    outside = base / 'outside.txt'
    outside.write_text('sentinel', encoding='utf-8')
    state = base / 'private/state/campaign.json'
    state.parent.mkdir(parents=True)
    tmp = Path(str(state) + '.tmp')
    tmp.symlink_to(outside)

    print('saved=', player.save(str(state)))
    print('state_is_symlink=', state.is_symlink())
    print('outside_started_with=', outside.read_text(encoding='utf-8').startswith('{'))
    print('outside_readlink=', os.readlink(state) if state.is_symlink() else None)
PY
```

### CQRS Boundaries

The save writer is a command/persistence concern. It SHALL remain outside
doctor, status, rotation, and verify-only paths. Query implementations SHALL
continue to read or validate save metadata without opening staging files,
importing `player_state`, repairing disk state, or creating directories.
Gameplay save calls remain under the canonical state lock and acquire persistence
only after staging succeeds.

## Goals / Non-Goals

**Goals:**

- Keep every staging and publication operation inside the resolved save
  directory.
- Return persistence failure instead of following symlinks or publishing a link.
- Preserve an existing save as authoritative if staging, serialization, flush,
  replacement, or directory-sync fails.
- Keep canonical JSON serialization and legacy behavior unchanged.

**Non-Goals:**

- Changing save JSON schema, overlay semantics, transaction receipts, or
  profile selection.
- Introducing a new external dependency or framework.
- Changing CQRS read-only diagnostics or asset/cache behavior.
- Replacing all transaction implementations; the fix targets the canonical
  shared save primitive.

## Decisions

### 1. Use a unique, O_NOFOLLOW staging file in the final save directory

Create a staging file with `tempfile.mkstemp(prefix=<save.name>+'.tmp-', dir=<save.parent>)`
and open the descriptor through `os.fdopen(..., "w", encoding="utf-8")`.
Reject or fail if the save parent or final path resolves outside the expected
private runtime root. Do not reuse the fixed `<save>.tmp` name.

Rationale: `mkstemp` avoids both symlink following and cross-request/stale-temp
collisions. The staging file remains on the same filesystem, so `os.replace`
is atomic.

Alternatives considered:

- Reject only symlinks at the fixed temp path: narrower but leaves stale
  collisions and does not establish a general staging invariant.
- Serialize to memory before opening any file: prevents outside writes but
  leaves publication/replace weaknesses and is less contained.

### 2. Flush and sync before replace

Write JSON, flush the stream, call `os.fsync()`, close the descriptor, and call
`os.replace()`. After replacement, sync the save directory when supported and
only as a post-publication durability step.

Rationale: `open(..., "w")` plus `os.replace` is atomic for readers but does
not establish data durability. This also provides a real failure boundary:
failure before replace preserves the old save; failure after replace can report
durability uncertainty without rewriting.

### 3. Add narrow persistence seams

Keep `PlayerState.save()` responsible for canonical serialization and save policy,
but isolate filesystem staging in a small helper (or `SaveFileStager` protocol)
that can accept injected filesystem operations in tests. The save method remains
the command-side publish boundary and continues to return `bool`, with I/O
details logged through the existing behavior.

### SOLID Mapping

- **S — Single Responsibility:** `PlayerState.save()` owns canonical persist-view
  serialization; a small staging helper owns secure file creation and atomic
  replacement. It does not own HTTP, profile, or engine initialization.
- **O — Open/Closed:** Staging policy can be replaced or tested behind a narrow
  protocol without changing transaction callers or save JSON semantics.
- **L — Liskov Substitution:** Existing filesystem implementations and test fakes
  preserve the staging contract: staged file, fsync, replace, or explicit failure.
- **I — Interface Segregation:** The seam exposes only staging/replacement operations,
  not network, engine, or save-payload interfaces.
- **D — Dependency Inversion:** `PlayerState.save()` depends on a narrow
  `typing.Protocol` abstraction when injection is needed, while default concrete
  staging uses `tempfile`/`os` and no external package.

### Concurrency, Persistence & Compatibility Invariants

- Save staging SHALL occur only under the canonical state lock for gameplay
  transactions.
- A new staging name SHALL prevent stale/temp symlink reuse and concurrent save
  writes from targeting the same staging file.
- The old save SHALL remain at the final path until `os.replace` succeeds.
- The staging file SHALL be regular, in the save directory, and removed on
  serialization/publication failure.
- `legacy` and `ios-revival` SHALL keep the canonical JSON and overlay behavior;
  only staging safety and durability change.
- Save failure SHALL leave `player.data` and `dirty` semantics unchanged for
  callers that stage candidates.

## Risks / Trade-offs

- **Risk:** Directory `fsync` is platform-dependent. → Treat unsupported
  `EINVAL/ENOTSUP` as platform limitation, still require file `fsync` and
  atomic replace.
- **Risk:** A malicious actor can replace the final directory or staging
  directory between checks. → Resolve and validate the private root/parent,
  use descriptor-relative operations where practical, and keep save paths under
  the instance lock.
- **Risk:** A replacement may succeed but a later directory sync report fails.
  → Do not restore the old bytes after a successful replace; report persistence
  uncertainty through the existing save-failure boundary and preserve candidate
  authority rules consistently.
- **Risk:** Legacy suites rely on fixed temp filenames or monkeypatch
  `path + ".tmp"`. → Regression coverage and minimal helper change preserve
  legacy JSON behavior; tests should assert behavior, not temporary names.
