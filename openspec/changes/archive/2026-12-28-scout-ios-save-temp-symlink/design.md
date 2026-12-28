# Design

## Context

See [proposal.md](proposal.md) for motivation. Currently `PlayerState.save()` in
`source/server/player_state.py` runs `os.makedirs(os.path.dirname(path), exist_ok=True)`,
opens the fixed sibling `path + ".tmp"` with `open(..., "w")`, and calls
`os.replace(tmp, path)`. Because `open(..., "w")` follows symlinks, a symlink at
`<save>.tmp` redirects JSON outside the private save directory and `os.replace`
publishes that symlink as the campaign file. Also, `os.makedirs("")` fails if a
bare relative filename is passed.

Verified reproduction against `PlayerState.save()` with `ios-revival`:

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

with tempfile.TemporaryDirectory(prefix='scout-save-link-') as td:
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
    print('outside_len=', len(outside.read_text(encoding='utf-8')))
    print('outside_started_with=', outside.read_text(encoding='utf-8').startswith('{'))
    print('outside_readlink=', os.readlink(state) if state.is_symlink() else None)
PY
```

Observed before fix: `saved=True`, `state_is_symlink=True`, `outside_len=122`,
`outside_started_with=True`, and `campaign.json` symlinked to `outside.txt`.

### CQRS Boundaries

Save staging and publication are strictly **command-side** persistence concerns:

- Read-only queries (`source/ios_server/queries.py`: `status`, `doctor`,
  `rotation`, plus `verify-*` and `plan-*`) SHALL NOT import `save_staging` or
  `player_state`, open staging files, create directories, or repair saves.
- Non-live player modes (`ephemeral`, `frozen`) with `force=False` return
  `False` before invoking the stager, performing zero filesystem operations.
- iOS command boundaries (`revival_campaign.py`, `revival_*_commands.py`)
  continue to clone a candidate `PlayerState`, call `candidate.save(...)` under
  `STATE_LOCK`, and publish `candidate.data` into memory **only** when `save()`
  returns `True`.

## Goals / Non-Goals

**Goals:**

- Bypass stale `<save>.tmp` symlinks safely via unique regular staging files in
  the validated save directory.
- Fail closed before staging if the target path is a symlink, any ancestor
  escapes containment via symlink, or the path resolves outside an injected
  `allowed_root`.
- Sync staged bytes before `os.replace`, clean up staging files on pre-replace
  errors, and keep `os.replace` as the commit boundary so memory and disk never
  diverge.
- Isolate filesystem staging behind a narrow stdlib-only `SaveFileStager`
  protocol and concrete `AtomicSaveStager` following SOLID principles.

**Non-Goals:**

- Changing save JSON schema, overlay semantics, transaction receipts, or
  profile selection.
- Refactoring unrelated standalone `.tmp` writers (`exvius_events.py`,
  `exvius_raid_progress.py`, `battle_content.py`) in this change.
- Introducing any external dependency or modifying CQRS query modules.

## Decisions

### 1. Unique `mkstemp` staging with explicit target/parent/root containment

Create a unique staging file with `tempfile.mkstemp(prefix=f".{target.name}.tmp-", dir=str(parent))`
(which uses `O_RDWR | O_CREAT | O_EXCL` and mode `0o600` on POSIX, so it never
follows a symlink at the new staging name and ignores any pre-existing
`<save>.tmp` symlink without opening or unlinking it).

Before creating directories or staging:

1. Resolve the target path cleanly without breaking bare relative filenames
   (`target = Path(path)` resolved against `Path.cwd()` if relative, keeping the
   final component unevaluated so `target.is_symlink()` is checked directly).
2. Reject immediately with `ValueError` if `target.is_symlink()` is `True`.
3. If `allowed_root` is configured, resolve `allowed = allowed_root.resolve()`,
   inspect existing ancestor components from `allowed` down to `target.parent`
   to reject any symlinked parent/ancestor, and verify both `target.parent.resolve()`
   and `(target.parent.resolve() / target.name)` remain `is_relative_to(allowed)`.
4. Even when `allowed_root` is `None` (e.g., legacy mode or direct standalone
   calls), reject `target.is_symlink()` and reject `target.parent.is_symlink()`
   so saves never silently publish through a symlinked save file or symlinked
   leaf save directory.

Rationale: Bypassing stale `<save>.tmp` avoids both symlink redirection and
denial-of-service from leftover files, while explicit target/parent/root checks
close the symlinked-directory and symlinked-target gaps that `mkstemp` alone
does not catch.

Alternatives considered:

- Fail closed whenever `<save>.tmp` exists as a symlink: hardcodes knowledge of
  the obsolete `.tmp` filename and lets a stray symlink DoS saves.
- Unlink `<save>.tmp` before saving: adds unnecessary side-effect mutation of an
  unrelated path.
- Call `data_paths.validate_state_path()` directly inside `PlayerState.save()`:
  creates a hidden global dependency on `data_paths.RUNTIME_ROOT` and breaks
  tests or explicit `--state-save` paths targeting disposable temp directories.

### 2. `os.replace` as the commit boundary with pre-replace `fsync` and best-effort dir `fsync`

Write the serialized UTF-8 payload through `os.fdopen(fd, "w", encoding="utf-8")`,
call `stream.flush()` and `os.fsync(stream.fileno())`, close the stream, and
publish via `os.replace(tmp_path, target)`.

- **Pre-replace failures** (containment error, `mkstemp`, write, `flush`,
  `fsync`, or `os.replace` raising): remove `tmp_path` in a `finally`/cleanup
  guard (ignoring `FileNotFoundError`), re-raise the error so `PlayerState.save()`
  logs it and returns `False` without clearing `self.dirty`. The previous file
  at `target` remains untouched.
- **Post-replace durability**: after `os.replace` succeeds, attempt to `fsync`
  `target.parent` (opening with `os.O_RDONLY` / `os.O_DIRECTORY` when
  available). Ignore unsupported `errno` values (`EINVAL`, `ENOTSUP`, `EBADF`,
  `EACCES`); log any unexpected `OSError` as a warning, and **still return
  normally** so `PlayerState.save()` clears `self.dirty` and returns `True`.

Rationale: Every iOS command boundary discards `candidate.data` in memory if
`candidate.save()` returns `False`. Returning `False` *after* `os.replace` has
already overwritten disk would create split-brain state (new state on disk, old
state in memory). Treating `os.replace` as the commit boundary preserves strict
command/query consistency while still giving full file durability and best-effort
directory metadata durability.

Alternatives considered:

- Return `False` on post-replace directory `fsync` failure: rejected because it
  breaks candidate-rollback atomicity across all iOS command handlers.

### 3. Extract stdlib-only `source/server/save_staging.py` with SOLID seams

Mirror the existing [state_validation.py](../../../source/server/state_validation.py)
pattern with a dedicated stdlib-only module `source/server/save_staging.py`:

- **`SaveFileStager(Protocol)`** (`@runtime_checkable`): single narrow method
  `write_text_atomic(self, path: str | os.PathLike[str], content: str) -> None`.
- **`AtomicSaveStager`**: concrete implementation accepting:
  - `allowed_root: str | os.PathLike[str] | None = None`
  - Optional injectable low-level filesystem callables (`mkstemp`, `fsync`,
    `replace`, `sync_dir`) defaulting to stdlib `tempfile`/`os` operations so
    unit tests deterministically exercise write, `fsync`, `replace`, cleanup,
    and post-replace `sync_dir` failures without monkeypatching module globals.
- **`DEFAULT_SAVE_STAGER = AtomicSaveStager()`**: used by `PlayerState` when no
  custom stager is supplied.
- **`PlayerState` integration**:
  - `PlayerState.__init__` and `PlayerState.load` accept optional
    `stager: SaveFileStager | None = None` (stored on `self._stager`, preserved
    across `copy.deepcopy(player)` — or cleanly copyable when `AtomicSaveStager`
    holds only immutable paths/callables — with `save()` also accepting an
    optional `stager: SaveFileStager | None = None` override).
  - `PlayerState.save(self, path: str, force: bool = False, *, stager: SaveFileStager | None = None) -> bool`
    checks `if self.mode != "live" and not force: return False`, builds
    `payload = json.dumps(_serialise(self._persist_view(force=force)), indent=1)`,
    and delegates disk I/O to `(stager or self._stager or DEFAULT_SAVE_STAGER).write_text_atomic(path, payload)`.
  - At the iOS composition boundary (`ffbe_state.load_state()` when
    `current_profile().name == "ios-revival"` and `data_paths.STATE_DIR` is
    active), construct `AtomicSaveStager(allowed_root=data_paths.STATE_DIR)` and
    pass it to `PlayerState.load(...)`. This keeps `player_state.py` free of
    `ios_server` imports and keeps standalone unit tests with temp paths working
    out of the box.

### SOLID Mapping

- **S — Single Responsibility:** `PlayerState.save()` owns save policy
  (`mode`/`force`), canonical `_persist_view()`/`_serialise()`, `dirty` flag
  bookkeeping, and `bool` failure logging; `save_staging.py` owns path/symlink
  containment, unique staging, `fsync`, atomic replace, and error cleanup.
- **O — Open/Closed:** New containment rules or test fault-injection stagers
  plug in via `SaveFileStager` without editing `PlayerState.save()` or command
  callers.
- **L — Liskov Substitution:** Every `SaveFileStager` implementation honors the
  same contract: raise `OSError`/`ValueError` on pre-replace failure (leaving
  target untouched and no staging file behind), and return `None` once
  publication via replace succeeds.
- **I — Interface Segregation:** `SaveFileStager` exposes only
  `write_text_atomic(path, content) -> None`, keeping POSIX details (`mkstemp`,
  `fsync`, `sync_dir`) encapsulated inside `AtomicSaveStager`.
- **D — Dependency Inversion:** `PlayerState` depends on the `SaveFileStager`
  protocol, not on `ios_server` or global runtime-root lookups; containment root
  is injected from the composition root.

### Concurrency, Persistence & Compatibility Invariants

- Gameplay saves remain under `capture_server.STATE_LOCK`; CLI commands hold
  `InstanceLock`.
- Unique staging filenames prevent cross-request temp collisions and ignore
  stale `<save>.tmp` symlinks.
- `copy.deepcopy(player)` (used by every iOS candidate-staging command) MUST
  preserve `player._stager` (including `allowed_root`) without failing on
  protocol/callable references.
- Legacy and `ios-revival` keep identical canonical JSON formatting (`indent=1`),
  overlay rollback (`force=False`) vs bake-in (`force=True`), and `bool` return
  with unchanged `dirty` on failure.

## Risks / Trade-offs

- **Risk:** `copy.deepcopy(candidate)` fails if `AtomicSaveStager` holds
  un-deepcopyable state. → Keep `AtomicSaveStager` holding only `Path | None`
  and top-level/bound callables (or implement `__deepcopy__` returning `self`
  for immutable stager instances) and verify with a `copy.deepcopy(player)` test.
- **Risk:** Directory `fsync` is unsupported on some filesystems/platforms. →
  Treat `EINVAL`/`ENOTSUP`/`EBADF`/`EACCES` as no-op and log unexpected
  post-replace directory sync errors without returning `False`.
- **Risk:** `mkstemp` uses mode `0o600` (stricter than legacy umask `0o644`). →
  Matches private save permissions already used by `campaign_upgrade.py` and
  `InstanceLock`; all same-user legacy and iOS readers retain full access.
- **Risk:** TOCTOU between path validation and `mkstemp`/`os.replace` by a
  concurrent same-UID attacker. → Holding `InstanceLock`/`STATE_LOCK`, keeping
  private runtime directories `0o700`, validating target/parent symlinks before
  staging, and using `O_CREAT | O_EXCL` staging reduce exposure to the standard
  single-user local-runtime threat model.
