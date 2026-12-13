# Design

## Context

See [proposal.md](proposal.md) for the problem statement and affected execution path. This design records the verified baseline, CQRS boundaries, SOLID structure, and invariants for gating the two whole-campaign snapshots that every gameplay reply currently takes inside `reply_pipeline()`.

`openspec/config.yaml` auto-detected context lists the stack as Rust. That is stale. The verified stack is Python 3.12 (`.venv-ios/bin/python -B`), and this design follows the source.

### Current behavior (verified against source)

- `ffbe_pipeline.PIPELINE` runs `serve_field_treasures` (`exvius_field_treasures.serve`) and `apply_party_edit` (`ffbe_player.apply_party_edit`) on every reply. Under `ios-revival`, `apply_party_edit()` delegates to `revival_party_commands.handle_party_deck_edit()`, which runs `_run_staged_command()`.
- `exvius_field_treasures.serve()` decodes the body, then unconditionally executes `before, dirty_before = deepcopy(State.player.data), State.player.dirty`. It then runs `_settle()` and restores on exception. `_settle()` only mutates when the body carries town-chest rows (`JcxS6A8N`) or, through `_mission_treasures()`, when it carries both `jQsE54Iz` and `09HRWXDf` rows and the reply already holds `09HRWXDf`. Otherwise it returns `out` untouched.
- `revival_party_commands._run_staged_command()` runs `candidate = copy.deepcopy(player)` before invoking `apply_party_deck_edit()`. That function returns `False` without mutation unless the body is a JSON object whose `5Eb0Rig6` value is a list. Its only side effects before that check are the two `note_fn` diagnostics (frozen player, unparseable body).
- The step runs under `capture_server.Handler.do_POST()`'s `with STATE_LOCK:`, so snapshot time is lock-hold time for every other request.

### Baseline environment and workload

- **Interpreter:** `.venv-ios/bin/python -B` (Python 3.12.13, macOS arm64). All state lives in a `tempfile.TemporaryDirectory()` private runtime root inside `$TMPDIR`, auto-cleaned by the interpreter. Shared data is read-only input from `source/out/browser-data`. Nothing is written to the repository, and the active campaign is never touched.
- **Workload:** disposable initialized `ios-revival` campaign with the replay anchor at `2024-06-01T00:00:00Z` and the summon clock pinned to `2026-12-10T12:00:00Z`. Synthetic clones of the first roster unit grow the roster to 2 / 102 / 302 / 602 units, with `units - 1` ordinary inventory items and `units / 2` equipment and materia rows. These are synthetic homogeneous rows, so absolute costs for a real save will differ, but both snapshots scale with the same `deepcopy` of `player.data`. Request body `PLAIN` is a synthetic object with one unrelated group, so it carries neither stageable input.
- **Cache conditions:** all pipeline and step operations use a primed process (one unmeasured call, then 15 warm repetitions per roster size × 5 fresh processes = 75 samples per operation and size). The first call per operation in each fresh process is recorded separately as cold: 0.23 ms for the no-input two-step operation (equal to warm), 19.6 ms for the settlement- and deck-edit-bearing operation (first-use master loads), and 6.4 / 784 / 132 ms for the `aQm3zP2c` / `X07iYtp5` / `6H1R9WID` pipelines. This change does not target cold costs. `tracemalloc` and `cProfile` run in separate passes so instrumentation does not inflate wall time.

### Measured baseline

Median is the median of the five worker medians. Range columns are worker-median range and all-sample min–max. Units are milliseconds per call.

| Operation (warm) | Roster | Median | Worker-median range | All samples |
|---|---:|---:|---:|---:|
| `exvius_field_treasures.serve` (no input) | 2 | 0.112 | 0.110–0.113 | 0.108–0.132 |
| | 102 | 0.563 | 0.554–0.565 | 0.545–0.590 |
| | 302 | 1.488 | 1.465–1.501 | 1.453–1.552 |
| | 602 | 2.856 | 2.811–2.879 | 2.783–2.928 |
| `handle_party_deck_edit` (no input) | 302 | 1.554 | 1.529–1.559 | 1.514–1.686 |
| Both steps (no input) | 2 | 0.230 | 0.227–0.236 | 0.225–0.273 |
| | 102 | 1.157 | 1.133–1.159 | 1.122–1.203 |
| | 302 | 3.034 | 2.988–3.042 | 2.961–3.094 |
| | 602 | 5.819 | 5.765–5.876 | 5.714–5.955 |
| Both steps, settlement- and deck-edit-bearing (credits nothing, edits nothing) | 302 | 3.037 | 3.010–3.052 | 2.977–3.147 |
| `reply_pipeline` `aQm3zP2c` | 302 | 6.689 | 6.595–6.727 | 6.547–6.800 |
| `reply_pipeline` `X07iYtp5` | 302 | 13.217 | 13.066–13.414 | 12.936–15.179 |
| `reply_pipeline` `6H1R9WID` | 302 | 17.841 | 17.622–19.875 | 17.491–24.078 |

Pipeline medians at 2 / 602 units: `aQm3zP2c` 0.665 / 12.667 ms, `X07iYtp5` 7.122 / 19.312 ms, `6H1R9WID` 11.742 / 24.121 ms.

Traced Python allocations of one warm call at 302 units, as peak above baseline: both steps 362,874 B (field treasures alone 352,580 B, deck edit alone 353,640 B). Those are Python heap allocations, not process RSS.

`cProfile` attribution (10 warm calls at 302 units): the two top-level `copy.deepcopy` callers (`exvius_field_treasures.serve` and `revival_party_commands._run_staged_command`) account for about 54% of the profiled `aQm3zP2c` time, 36% of `X07iYtp5`, and 26% of `6H1R9WID`. Profile inflates call-heavy code, so the unprofiled medians above are the evidence for latency.

A no-op oracle ran after every operation at every roster size and reported `player.data`, dirty flag, `State.player` identity, and save-file bytes unchanged for all five operations, including the two settlement- and deck-edit-bearing ones that name nothing real.

**What this does and does not prove:** it measures host-side Python time inside the state lock for synthetic clones of one unit. It excludes HTTP parsing, AES, TLS, Wi-Fi, and iPhone rendering. A lower lock-hold time lowers server CPU and queueing but is not an equal end-to-end iPhone speedup. It does not measure requests that really settle a chest or edit a deck, which this change deliberately leaves unchanged.

### Reproducible baseline command

Run from the repository root. Add `memory 1` or `profile 1` in place of `timing 5` for the separate allocation and profile passes.

```sh
.venv-ios/bin/python -B - timing 5 <<'PY'
import json, statistics, subprocess, sys

WORKER = r'''
import copy, json, statistics, sys, tempfile, time, tracemalloc, cProfile, pstats
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = ['source', 'source/server']
from ios_server.config import Configuration
from ios_server.engine import Engine

FIXED_NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
PLAIN = json.dumps({'T1jQ8vNx': [{'mK2pL9sD': '1'}]})  # carries neither treasure nor deck-edit group
TOWN = json.dumps({'JcxS6A8N': [{'Gh92V3Tx': '999', 'NiG2wL3A': '999'}]})  # settlement-bearing, credits nothing
DECK = json.dumps({'5Eb0Rig6': [{'r21y0YzS': '999'}]})  # deck-edit-bearing, names no existing deck
mode = sys.argv[1]
SIZES = (2, 102, 302, 602)

def grow(p, units):
    base = dict(p.data['roster'][0])
    roster = p.data['roster']
    n = len(roster)
    for i in range(units - n):
        u = dict(base); u['uid'] = 900000 + n + i; u['instance_id'] = str(900000 + n + i); u['level'] = 80
        roster.append(u)
    inv = p.data.setdefault('inventory', {})
    inv['items'] = [{'item_type': 20, 'item_id': str(106200000 + i), 'count': 5} for i in range(units - 1)]
    inv['equipment'] = [{'item_id': str(301000100 + i), 'count': 2} for i in range(units // 2)]
    inv['materia'] = [{'item_id': str(504000100 + i), 'count': 2} for i in range(units // 2)]

with tempfile.TemporaryDirectory(prefix='bolt-treasure-worker-') as tmp:
    cfg = Configuration(Path(tmp), Path('source/out/browser-data').resolve())
    eng = Engine(cfg, prepared=False)
    srv = eng.initialize()
    eng.initialize_campaign()
    State = srv.State
    p = State.player
    p.data['ios_revival']['anchor_utc'] = '2024-06-01T00:00:00Z'
    import revival_summons, exvius_field_treasures, revival_party_commands
    from ffbe_pipeline import reply_pipeline
    spec = State.replies['aQm3zP2c']
    ops = {
        'field_treasures.serve': lambda: exvius_field_treasures.serve(spec, PLAIN, 'aQm3zP2c'),
        'party_deck_edit': lambda: revival_party_commands.handle_party_deck_edit(PLAIN),
        'both_steps': lambda: (exvius_field_treasures.serve(spec, PLAIN, 'aQm3zP2c'),
                               revival_party_commands.handle_party_deck_edit(PLAIN)),
        'work_bearing_both_steps': lambda: (exvius_field_treasures.serve(spec, TOWN, 'aQm3zP2c'),
                                            revival_party_commands.handle_party_deck_edit(DECK)),
        'pipeline_aQm3zP2c': lambda: reply_pipeline(State.replies['aQm3zP2c'], 'aQm3zP2c', PLAIN, None, 'aQm3zP2c'),
        'pipeline_X07iYtp5': lambda: reply_pipeline(State.replies['X07iYtp5'], 'X07iYtp5', PLAIN, None, 'X07iYtp5'),
        'pipeline_6H1R9WID': lambda: reply_pipeline(State.replies['6H1R9WID'], '6H1R9WID', PLAIN, None, '6H1R9WID'),
    }
    result = {}
    with patch.object(revival_summons, 'clock', return_value=FIXED_NOW):
        for size in SIZES:
            grow(p, size)
            p.save(str(cfg.state_file))
            saved = cfg.state_file.read_bytes()
            snapshot = copy.deepcopy(p.data); dirty = p.dirty
            for name, fn in ops.items():
                if mode == 'timing':
                    cold = None
                    if size == SIZES[0]:
                        t0 = time.perf_counter(); fn(); cold = (time.perf_counter() - t0) * 1000.0
                    fn()
                    ts = []
                    for _ in range(15):
                        t0 = time.perf_counter(); fn(); ts.append((time.perf_counter() - t0) * 1000.0)
                    result.setdefault(name, {})[size] = {'median': statistics.median(ts), 'min': min(ts), 'max': max(ts), 'cold': cold}
                elif mode == 'memory' and size == 302:
                    fn(); tracemalloc.start(); tracemalloc.reset_peak()
                    base = tracemalloc.get_traced_memory()[0]
                    fn()
                    cur, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
                    result[name] = {'peak_bytes': peak - base, 'retained_bytes': cur - base}
                elif mode == 'profile' and size == 302 and name.startswith('pipeline_'):
                    fn()
                    pr = cProfile.Profile(); pr.enable()
                    for _ in range(10): fn()
                    pr.disable()
                    ps = pstats.Stats(pr)
                    top = {}  # top-level deepcopy callers: callers that are not copy.py itself
                    for k, v in ps.stats.items():
                        if k[2] == 'deepcopy' and k[0].endswith('copy.py'):
                            for ck, cv in v[4].items():
                                if not ck[0].endswith('copy.py'):
                                    top[ck[0].split('/')[-1] + ':' + ck[2]] = (round(cv[3] * 100.0, 1), cv[0])
                    result[name] = {'total_ms_per_call': ps.total_tt * 100.0, 'deepcopy_callers_ms_per_call_and_calls': top}
            # no-op oracle: these operations must leave state, dirty flag, player identity and save bytes untouched
            same = (p.data == snapshot and p.dirty == dirty
                    and State.player is p and cfg.state_file.read_bytes() == saved)
            result.setdefault('state_unchanged', {})[size] = same
print(json.dumps(result))
'''

def run(mode):
    out = subprocess.run([sys.executable, '-B', '-c', WORKER, mode], capture_output=True, text=True)
    if out.returncode:
        sys.stderr.write(out.stderr[-3000:]); raise SystemExit(1)
    return json.loads(out.stdout.strip().splitlines()[-1])

mode = sys.argv[1]
workers = int(sys.argv[2]) if len(sys.argv) > 2 else 5
runs = [run(mode) for _ in range(workers)]
if mode == 'timing':
    print('warm median ms (median of worker medians; worker-median range; all-sample min-max); cold = first call at roster 2')
    for name in runs[0]:
        if name == 'state_unchanged':
            print('state_unchanged', {s: all(r[name][s] for r in runs) for s in runs[0][name]})
            continue
        for size in runs[0][name]:
            meds = [r[name][size]['median'] for r in runs]
            lo = min(r[name][size]['min'] for r in runs); hi = max(r[name][size]['max'] for r in runs)
            cold = [r[name][size]['cold'] for r in runs if r[name][size]['cold'] is not None]
            print('%-24s roster=%3s median=%7.3f  workers %7.3f-%7.3f  all %7.3f-%7.3f %s' % (
                name, size, statistics.median(meds), min(meds), max(meds), lo, hi,
                ('cold median %.2f (%.2f-%.2f)' % (statistics.median(cold), min(cold), max(cold))) if cold else ''))
else:
    print(json.dumps(runs[0], indent=1))
PY
```

### Target file line endings

All planned edits are **LF**: `source/server/exvius_field_treasures.py`, `source/server/revival_party_commands.py`, and the new `source/exvius/test_ios_request_staging.py`. `source/server/ffbe_player.py` and `source/server/capture_server.py` are CRLF and are intentionally not edited.

### CQRS boundaries

- **Query side (read-only, pure):** `exvius_field_treasures.read_intent()` / `TreasureIntent.pending()` and `revival_party_commands.deck_edit_rows()` / `needs_deck_edit_stage()`. They read only the decoded request, the reply `out`, and `player.mode`. They perform no disk write, network I/O, lock acquisition, `State` mutation, cache creation, or engine import. They are imported only by the engine's gameplay pipeline. `ios_server.queries`, `cli` diagnostics, `verify-*`, `serve`, and `status` never import them, so the diagnostic and connection-check paths stay engine-import-free.
- **Command side (unchanged semantics):** `exvius_field_treasures._settle()` / `_credit()` and `revival_party_commands._run_staged_command()` / `apply_party_deck_edit()` keep their mutation, snapshot, rollback, staged-candidate, and commit behavior under the existing `STATE_LOCK`. The save-before-publish step (`save_state`) is later in `PIPELINE` and is untouched.
- **Preparation versus gameplay:** prepared-artifact validation, `start` versus `serve`, and explicit `prepare-*` commands are not touched.

## Goals / Non-Goals

**Goals** (falsifiable targets for the implementation phase; see proposal Impact):

- A request with neither input spends ≤ 0.10 ms in both steps combined at every roster size, with roster-size growth ≤ 0.05 ms between 2 and 602 units, and ≤ 32 KiB traced peak at 302 units.
- Warm `aQm3zP2c`, `X07iYtp5`, and `6H1R9WID` pipelines are each ≥ 2.5 ms faster at 302 units than the paired baseline.
- Zero behavioral difference from the always-stage oracle for every request shape in the parity table, and zero regression (> +5%) for requests that do carry input.

**Non-Goals:**

- Weakening, replacing, or narrowing the rollback or staged-candidate protocol, or changing what a settlement request snapshots.
- Optimizing `apply_to_reply`, `serve_actions`, battle `settle()` candidates, party-equip commands, or other `copy.deepcopy(player)` sites listed by `grep`; these are separate measured candidates.
- Sharing one request-body parse across steps, adding any cross-request cache, or reordering `PIPELINE`.

## Decisions

### Component and data flow

```mermaid
flowchart LR
    Req["decoded request body + reply out"] --> TI["read_intent / TreasureIntent.pending (pure)"]
    Req --> DG["deck_edit_rows / needs_deck_edit_stage (pure)"]
    TI -->|"pending"| Snap["snapshot (deepcopy, injected)"]
    Snap --> Settle["_settle (command, rollback on exception)"]
    TI -->|"not pending"| OutT["return out untouched"]
    DG -->|"needs stage"| Stage["_run_staged_command (injected)"]
    Stage --> Apply["apply_party_deck_edit (command)"]
    DG -->|"no stage"| OutD["return, no candidate, no note"]
```

### Decision 1: Gate each snapshot on a pure per-request intent query

- `exvius_field_treasures.py` adds `@dataclass(frozen=True) class TreasureIntent` with `towns`, `nodes`, and `results` tuples of dict rows. It also adds `read_intent(request: dict) -> TreasureIntent`, built with the existing `_rows()`, and `TreasureIntent.pending(out: dict) -> bool`, which is `bool(towns) or bool(nodes and results and RESULT in out)`. The condition mirrors `_settle()` exactly. `_settle()` and `_mission_treasures()` consume the same intent rows so the gate and the command cannot disagree on shape.
- `serve(spec, plaintext, reply_id=None, *, snapshot=deepcopy)` keeps today's order: decode, dict check, frozen check, then, **new**, `if not intent.pending(out): return out`, then snapshot, `_settle`, and restore on exception.
- `revival_party_commands.py` adds `deck_edit_rows(req) -> list | None` (the existing `req.get(PARTY_DECK_GROUP) if isinstance(req, dict) else None` plus the list check). `apply_party_deck_edit()` calls it instead of its inline expression. It also adds `needs_deck_edit_stage(plaintext, mode) -> bool`, which is `False` for an empty body and `True` for a frozen player or an unparseable body (so the command still emits its diagnostic notes). Otherwise it is `deck_edit_rows(decoded) is not None`. `handle_party_deck_edit(plaintext, *, stage=_run_staged_command)` returns immediately when the gate is `False`.
- **Rationale:** the step's contract is "settle what the request reports". A request that reports nothing has nothing to roll back. The predicate lives with the command that owns the request shape, so request-schema knowledge stays in one module.
- **Alternatives rejected:**
  - A journal or undo log inside `PlayerState` (lazy snapshot on first mutation): the 6,000-line `player_state.py` grants and switch writers would all need hooks, and it is a much larger correctness surface than this measured waste warrants.
  - Narrowing the snapshot to the keys a settlement touches: `_credit()` reaches inventory, switches, crafting books, roster, and `exvius_repeat`, so any key list would be a drift hazard.
  - A central pipeline-level request-intent registry and shared parse in `_Ctx`: it would touch `ffbe_pipeline.py` for every step. The saved parse cost is microseconds, so that is a separate change.
  - Always parsing the body in `ffbe_player.apply_party_edit()`: that file is CRLF, shared with the legacy branch, and not necessary.

### SOLID mapping

- **Single Responsibility:** intent reading (`read_intent`, `deck_edit_rows`, `needs_deck_edit_stage`) is separate from settlement/credit (`_settle`, `_credit`) and from staging/commit (`_run_staged_command`). `handle_party_deck_edit` only composes gate and stage.
- **Open/Closed:** the guarded snapshot site is extended by a new predicate. `_settle`, `_credit`, `_run_staged_command`, and `apply_party_deck_edit` bodies change only where they read shared row helpers. A future stageable request group adds a clause to its owning predicate and does not touch the pipeline.
- **Liskov Substitution:** the injected `snapshot` and `stage` collaborators are substitutable. `copy.deepcopy` and a spy are interchangeable for `snapshot`; `_run_staged_command` and a spy for `stage`. The always-stage oracle (predicate forced to `True`) is a valid substitute whose observable results the gated path must equal.
- **Interface Segregation:** `Snapshot = Callable[[dict], dict]` and `Stage = Callable[[Callable[[object], bool]], None]` are single-call interfaces. The gates depend on the decoded request, reply, and `mode` string only. They are not given `State` or the player.
- **Dependency Inversion:** `serve()` and `handle_party_deck_edit()` receive keyword-only collaborators with production defaults, so call sites (`ffbe_pipeline`'s lambda and `ffbe_player.apply_party_edit`) stay source-compatible, and tests inject spies without monkey-patching module globals.

### Cache, concurrency, and compatibility invariants

- **No cache.** The only inputs to the decision are the request body, the reply `out`, and `player.mode`. Root, profile, generation, campaign state, and time cannot affect it, so no invalidation key is needed. Retained memory is unchanged (nothing is retained). Per-request transient allocation falls by about the player-data size.
- **Lock behavior:** runs under the existing `STATE_LOCK`. No new lock, thread, or lease. Lock-hold time falls by the removed copies.
- **Exactness:** reply bytes, notes, save bytes, dirty flag, and RNG consumption equal the oracle. `deepcopy` does not consume RNG and is not observed elsewhere. A no-input request previously restored data it never changed, so skipping it is unobservable.
- **Profile isolation:** `exvius_field_treasures.serve` is shared, so tests cover the `legacy` profile as well as `ios-revival`. `handle_party_deck_edit` is reached only under `ios-revival`.
- **Native compatibility:** encrypted request and reply envelopes, CLI JSON, advertised versions and checksums, and GET/HEAD and path containment are not touched.

## Risks / Trade-offs

- [Predicate drifts from what the command acts on] → Both predicates share row helpers with their command, and the oracle table asserts equality (including every key combination and wrong-typed value) between the gated and always-stage paths.
- [A real request carries `JcxS6A8N` on every town update, so those requests keep paying the snapshot] → Accepted. That is where the rollback guarantee is needed; a later change can narrow settlement snapshots separately with its own measurement.
- [Synthetic homogeneous roster under- or over-states real-save cost] → The scaling table (2 / 102 / 302 / 602 units) shows the cost is proportional to `deepcopy(player.data)`; targets are phrased as ratios and an absolute ceiling at fixed sizes, and the implementer re-measures with the same harness.
- [Pipeline-level numbers include unrelated variance (e.g. `6H1R9WID` worker range 17.6–19.9 ms)] → Use paired medians from fresh processes and compare worker ranges, not single samples.
- [Pre-existing red tests] → On the unmodified checkout, `test_ios_mail_rewards.py` has two failures (`invalid free event unit definition`), and `test_actions_shops.py` has two failures: `test_town_chest_unknown_wrong_town_and_frozen_do_not_credit` (the second loop pair writes `visited_towns` for a valid town and the stale assertion compares the whole player data) and `test_treasures_extend_beyond_original_three_locations` (`2683 != 2664` catalogue rows). The implementer must record these failure sets before editing and show they are unchanged afterward. This change must not hide or rewrite them.
- [Host tests and benchmarks do not establish physical-iPhone acceptance] → Manual iPhone checks are listed in `tasks.md`.

## Migration Plan

No data, save, manifest, or CLI migration. Roll back by reverting the two production edits; saves written under either version are interchangeable because command semantics are unchanged.
