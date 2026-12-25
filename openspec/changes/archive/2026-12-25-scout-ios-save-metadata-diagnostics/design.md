# Design

## Context

See `proposal.md` for the reproduced failure and scope. In the current source, `ios_server.queries._saved()` accepts any JSON object after checking iOS-specific records; it does not validate canonical `meta.overlay`. Later, `capture_server` calls `ffbe_state.load_state()`, which calls `PlayerState.load()`. `PlayerState.__init__()` applies `dict.fromkeys()` to the persisted overlay value, so a numeric value raises `TypeError` before the engine can start. `PlayerState.load()` does not replace the source file in this case, but the diagnostic falsely presents the save as usable.

The probe below used only synthetic prepared directories and a disposable private save under `$TMPDIR`; it invoked the real `ios_server.queries.status()` and `ios_server.engine.Engine.initialize()` paths. It did not bind listeners or contact the active campaign.

```sh
.venv-ios/bin/python -B - <<'PY'
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path[:0] = [str(Path('source').resolve()), str(Path('source/server').resolve()),
                str(Path('source/exvius').resolve())]
with tempfile.TemporaryDirectory(prefix='scout-save-metadata-', dir=os.environ['TMPDIR']) as raw:
    from test_ios_server import IosServerBehavior
    from ios_server.config import Configuration
    from ios_server.engine import Engine
    from ios_server.queries import status
    fixture = IosServerBehavior()
    root = Path(raw)
    fixture.root = root
    fixture.config = Configuration(root / 'private', root / 'content')
    static, _native = fixture.prepared_data()
    fixture.write_masters(static / 'mst_decoded')
    save = fixture.config.state_file
    save.parent.mkdir(parents=True)
    save.write_text(json.dumps({'version': 2, 'meta': {'overlay': 42}}), encoding='utf-8')
    original = save.read_bytes()
    report = status(fixture.config)
    try:
        Engine(fixture.config).initialize()
    except Exception as exc:
        failure = f'{type(exc).__name__}: {exc}'
    else:
        failure = 'none'
    print(f"status_error={report.get('error')}")
    print(f"status_has_save={report.get('has_save')}")
    print(f'engine_exception={failure}')
    print(f'save_unchanged={save.read_bytes() == original}')
    print(f"save_files={sorted(p.name for p in save.parent.iterdir())}")
PY
```

Observed output:

```text
status_error=None
status_has_save=True
engine_exception=TypeError: 'int' object is not iterable
save_unchanged=True
save_files=['campaign.json']
```

The expected diagnostic result is an invalid-save error before reporting a usable save; engine loading should reject the same shape with a clear validation error and leave the save unchanged. The relevant source modules (`source/ios_server/queries.py`, `source/server/player_state.py`) and iOS test modules (`source/exvius/test_ios_server.py`, `source/exvius/test_ios_hosting.py`) use LF line endings. `source/exvius/test_local_game.py` (a planned test edit) and `source/server/capture_server.py` (call-path reference only) use CRLF and must preserve CRLF.

### CQRS Boundaries

Keep save inspection on the query side: it reads the existing save only, uses no state-loader or engine import, creates no directories, performs no save/repair/quarantine, acquires no lock, and makes no network I/O. Because `ios_server.queries._saved()` is shared across read-only queries (`status`, `doctor`, `rotation`, `campaign_upgrade.plan`) and `Gameplay.preflight()`, wiring validation there rejects malformed metadata before any engine import. `status` may continue its existing read-only Unix-domain control-socket request to obtain service status; the new validator does not use that channel. Startup remains a command: its existing runtime lease and state lock are unchanged, and validation must finish before state is published.

## Goals / Non-Goals

**Goals:**

- Make diagnostics and canonical loading agree on the supported persisted metadata shape.
- Convert the demonstrated shape failure into an explicit validation error before publishing player state.
- Keep valid saves and their serialized bytes, gameplay projections, and legacy behavior unchanged.

**Non-Goals:**

- Validate or migrate every field in the canonical save; this change addresses metadata and its overlay-label field only.
- Repair malformed metadata, rewrite saves, quarantine files, or change the save schema.
- Alter HTTP/encrypted contracts, campaign policy, prepared assets, runtime locking, or physical-device behavior.

## Decisions

1. **Share a pure, injectable validator outside the engine loader.** Put a stdlib-only canonical metadata validator in `source/server/state_validation.py` (no `data_paths`, `player_state`, or filesystem imports). Expose a frozen `SaveMetadataResult(valid: bool, error: str | None)` dataclass (enforcing `valid == (error is None)` and a non-empty `error` when invalid) behind a narrow `SaveMetadataValidator` protocol whose `validate(data: object) -> SaveMetadataResult` method is pure, non-mutating, and non-throwing. Accept an optional `metadata_validator: SaveMetadataValidator | None = None` parameter on `ios_server.queries._saved()` and `PlayerState.load()` (defaulting to the shared concrete validator), and translate `not result.valid` into `ValueError(result.error)` at the caller boundary (or via a thin `require_valid_metadata(data, validator=...)` helper). This avoids duplicated rules, makes the protocol a real dependency-inversion seam rather than an unused abstraction, and lets diagnostics validate without importing `player_state`.
2. **Reject instead of normalize, before `_upgrade()` and in `PlayerState.__init__()`.** Require a mapping top-level save, require `meta` (when present) to be a mapping (rejecting `None`, scalars, and sequences), and require `meta.overlay` (when present) to be a `list` of `str` (explicitly rejecting `None`, strings such as `"foo"`, mappings, scalars, and lists containing non-`str` entries; missing `meta` and missing `meta.overlay` remain valid). Validate `raw` in `PlayerState.load()` **before** `_upgrade(raw)` so v1 and v2 saves agree with `ios_server.queries._saved()`, and enforce the same check in `PlayerState.__init__()` so direct construction and `state_coherence_issues()` cannot hit an uncaught `TypeError`. Raise a clear `ValueError` before state publication (allowing `ios_server.cli.main()` to emit structured JSON error output rather than an unhandled `TypeError` traceback). Do not silently substitute an empty list or quarantine the save, because either would hide damaged persisted facts; unreadable/non-JSON syntax corruption retains its existing `.corrupt-*` preservation path.
3. **Keep the profile boundary stable.** Apply the same structural rule in the shared loader for `legacy` and `ios-revival`, while preserving all valid saves and existing profile-specific behavior. Do not add a dependency or alter protocol output.

```mermaid
flowchart LR
    Save["Private campaign JSON"] --> Validator["Pure SaveMetadataValidator"]
    Validator -->|"SaveMetadataResult(valid=True)"| Query["status / doctor / rotation / preflight"]
    Validator -->|"SaveMetadataResult(valid=False, error)"| QueryErr["Query raises ValueError -> error report"]
    Validator -->|"SaveMetadataResult(valid=True)"| Loader["PlayerState.load (pre-_upgrade) & __init__"]
    Validator -->|"SaveMetadataResult(valid=False, error)"| LoaderErr["Loader raises ValueError; no publish/save"]
    Query --> ReadOnly["Structured diagnostic; no mutation"]
    Loader --> State["Canonical player state"]
```

### SOLID Mapping

- **Single Responsibility (S):** `source/server/state_validation.py` owns canonical metadata shape checks; `ios_server.queries` owns read-only diagnostic aggregation; `player_state.PlayerState` owns state load/normalization, mutations, and projection.
- **Open/Closed (O):** Future canonical metadata constraints can be added inside the validator without changing the query/reporting flow or the engine entrypoint.
- **Liskov Substitution (L):** Any `SaveMetadataValidator` implementation is substitutable under a uniform contract: `validate(data: object)` is pure, non-mutating, non-throwing, and returns a `SaveMetadataResult` satisfying `valid == (error is None)`; valid iOS and legacy saves retain their existing values and loading behavior.
- **Interface Segregation (I):** Consumers receive only `validate(data: object) -> SaveMetadataResult`; the validator exposes no filesystem, persistence, or repair operations.
- **Dependency Inversion (D):** `ios_server.queries._saved()` and `PlayerState.load()` depend on the narrow `SaveMetadataValidator` protocol via optional `metadata_validator` injection (defaulting to the concrete pure implementation), not on one another or on the engine state loader.

### Concurrency, Persistence & Compatibility Invariants

- Diagnostics take no campaign/runtime lock and never call save, initialize, migrate, quarantine, or publish.
- The engine's existing exclusive runtime lease and request-state lock remain unchanged. Reject malformed metadata before assigning the candidate to shared state.
- No caches are introduced; validation depends only on the current parsed save.
- Valid save bytes, encrypted requests/replies, CLI fields, prepared-content bytes, and gameplay RNG remain unchanged. Both engine profiles retain valid-save parity; only the malformed state gains an explicit rejection.

## Risks / Trade-offs

- **Existing hand-edited metadata may be malformed but unused** → Reject only metadata shapes the current loader cannot consume, and include a clear error while preserving the original file.
- **Validator drift between diagnostics and engine loading** → Use one pure implementation in both paths and test each profile against the same valid/invalid fixtures.
- **Partial validation could be mistaken for full save validation** → Name and document the validator narrowly; do not report other canonical fields as validated.
- No physical-iPhone retest is required to establish this host-side diagnostic contract because no wire or UI behavior changes. Host tests do not establish device acceptance.

## Migration Plan

No save migration is needed. Valid existing saves continue loading. An invalid metadata shape is reported and left untouched for explicit user/operator recovery.
