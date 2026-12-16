# Design

## Context

See [proposal.md](proposal.md) for the measured opportunity. The relevant code is `source/server/revival_summons.py`: `plan()` already caches canonical offer identities for one immutable catalogue tuple, then uses those identities to distinguish banners sharing the same family/name or artwork/release selector key. The native GachaEntry path needs the full replay-selected list; unlike a rates-detail lookup, it cannot avoid current catalogue selection.

The verified path is `macos_ios_server.py start` → `ios_server.cli` → `Service.start()` → `Gameplay.start()` → `Engine.initialize(prepared=True)` → `game_http.handler()` → canonical `capture_server.Handler.do_POST()` / `_handle()` under `STATE_LOCK` → `ffbe_pipeline.reply_pipeline()` → `serve_gacha_info()` → `ffbe_gacha.all_banners()` → `revival_summons.plan()`. `revival_events.plan_for_gate()` already has a separate narrow calendar-facts path, and the archived targeted-rates change still resolves a full replay plan before selecting one eligible banner. This change only narrows static offer-identity work for callers that still require the full plan.

The baseline used the existing `.venv-ios/bin/python -B` (Python 3.12.13), the checked-in summon catalogue, and an in-memory synthetic campaign built with the existing replay-calendar helper. Seven sequential child processes each timed one first `ffbe_gacha.all_banners()` call plus JSON encoding and seven warm repeats; imports and profile binding were outside the timer. The fixed workload returned 13 selected banners encoded as 94,537 bytes. Cold was 698.238 ms median (687.564–705.849); warm per-worker medians were 5.911 ms (5.852–5.960). The OS file cache was not flushed, so cold means no process-local catalogue/signature cache, not cold storage or process startup. A separate cold cProfile run took 772.188 ms under instrumentation and attributed 436.027 ms to `catalogue()` and 307.088 ms to `_catalogue_offer_identities()` / 1,342 `_offer_identity()` calls. Profile time is attribution only. Warm traced Python allocation peak was 649,660 bytes median (648,083–651,052); this is not process RSS.

An earlier paired, isolated sparse-identity prototype measured 608.155 ms cold (604.353–615.246) and 5.548 ms warm median (5.517–5.998) in seven fresh workers, with byte-identical output. Those figures are not from this reproduced baseline run and are a selection probe only, not a production after-run or measured end-to-end gain. A recursive Python structural key took 1,675.975 ms for identity construction versus 305.954 ms for JSON identities; compact JSON separators measured 302.636 ms versus 305.954 ms. The chosen design therefore reduces the number of identities constructed rather than replacing the canonical equality representation.

Target source and test files use LF line endings. OpenSpec's auto-detected project context labels the stack Rust, which conflicts with the verified Python entrypoint, implementation, and interpreter; this design follows current source.

### Reproduce the baseline

Run from the repository root. The command creates an automatically cleaned temporary runtime beneath the platform temporary directory (normally `$TMPDIR`); the read-only query uses only an in-memory campaign and writes no save. Each timing worker is a fresh process. The cProfile worker is separate from timed samples.

```sh
.venv-ios/bin/python -B - <<'PY'
import cProfile, io, json, os, pstats, statistics, subprocess, sys, tempfile

worker = r'''
import cProfile, io, json, os, pstats, sys, time, tracemalloc
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
sys.path[:0] = ["source", "source/server"]
from engine_profile import IOS_REVIVAL, select_profile
from replay_calendar import new_anchor
select_profile("ios-revival")
import ffbe_gacha, ffbe_state
from unittest.mock import patch
now = datetime(2026, 12, 16, 13, tzinfo=timezone.utc)
data = {"ios_revival": {"version": 1, "replay": new_anchor(now, IOS_REVIVAL.replay)}}
ffbe_state.State.player = SimpleNamespace(data=data)
def audit(event, args):
    if event.startswith("socket."):
        raise AssertionError("query attempted network activity: " + event)
    if event == "open" and len(args) > 2 and isinstance(args[2], int):
        if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            raise AssertionError("query attempted a file write: " + str(args[0]))
    if event in ("os.mkdir", "os.remove", "os.unlink", "os.rmdir", "os.rename", "os.replace"):
        raise AssertionError("query attempted filesystem mutation: " + event)
sys.addaudithook(audit)
assert Path(sys.argv[1]).is_dir()
def query():
    rows = ffbe_gacha.all_banners()
    body = json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode()
    return rows, body
mode = sys.argv[2]
if mode == "profile":
    profile = cProfile.Profile()
    profile.enable()
    rows, body = query()
    profile.disable()
    stats = pstats.Stats(profile, stream=io.StringIO()).sort_stats("cumtime")
    top = []
    for (filename, line, name), (_, calls, _, cumulative, _) in sorted(
            stats.stats.items(), key=lambda item: item[1][3], reverse=True)[:12]:
        top.append({"function": name, "calls": calls, "cumulative_ms": round(cumulative * 1000, 3),
                    "file": filename.rsplit("/", 1)[-1], "line": line})
    print(json.dumps({"rows": len(rows), "bytes": len(body), "profile": top}))
else:
    start = time.perf_counter()
    rows, body = query()
    cold_ms = (time.perf_counter() - start) * 1000
    warm_ms = []
    for _ in range(7):
        start = time.perf_counter()
        query()
        warm_ms.append((time.perf_counter() - start) * 1000)
    tracemalloc.start()
    query()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(json.dumps({"cold_ms": cold_ms, "warm_ms": warm_ms, "peak_bytes": peak,
                      "rows": len(rows), "bytes": len(body)}))
'''
with tempfile.TemporaryDirectory(prefix="bolt-summon-") as runtime:
    results = []
    for _ in range(7):
        run = subprocess.run([sys.executable, "-B", "-c", worker, runtime, "time"],
                             check=True, capture_output=True, text=True)
        results.append(json.loads(run.stdout))
    cold = [row["cold_ms"] for row in results]
    warm = [statistics.median(row["warm_ms"]) for row in results]
    peaks = [row["peak_bytes"] for row in results]
    print(json.dumps({
        "cold_ms_median_min_max": [statistics.median(cold), min(cold), max(cold)],
        "warm_worker_medians_ms_median_min_max": [statistics.median(warm), min(warm), max(warm)],
        "warm_tracemalloc_peak_bytes_median_min_max": [statistics.median(peaks), min(peaks), max(peaks)],
        "rows": results[0]["rows"], "serialized_bytes": results[0]["bytes"]
    }, indent=2))
    profile = subprocess.run([sys.executable, "-B", "-c", worker, runtime, "profile"],
                             check=True, capture_output=True, text=True)
    print("separate instrumented cProfile: " + profile.stdout.strip())
PY
```

### CQRS Boundaries

- The encrypted GachaEntry request uses POST transport, but `serve_gacha_info()` and `revival_summons.plan()` are application queries. They read the already loaded player data and static catalogue, construct response data, and do not initialize or repair a campaign, settle state, consume RNG, download content, or prepare assets.
- Keep the existing canonical request lock and request-record behavior unchanged. The optimization adds no lock and no file writes; the query still reads the source catalogue on its first process-local use. It adds no network activity or imports to diagnostics. `doctor`, `status`, and `rotation` remain on their existing engine-free query paths.
- Do not move catalogue work into gameplay startup or preparation. The profile is selected before engine imports, and changing a bound engine profile still requires a fresh process.

## Goals / Non-Goals

**Goals:**

- Avoid canonicalizing offer data for non-alias rows whose selector key is unique, while preserving duplicate-offer equality for collisions.
- Keep the existing one-catalogue identity cache so warm full-plan callers do not redo signature work.
- Prove exact response parity and a cold median at most 630 ms and at least 10% below the paired fresh-process baseline; keep warm median within 5% of its paired baseline.

**Non-Goals:**

- Do not change replay eligibility, catalogue contents, aliases, holiday selection, banner order, purchases, RNG, campaign facts, or the legacy profile.
- Do not add a persistent cache, prewarm step, dependency, parallelism, or data-format change.
- Do not optimize the event-gate facts provider, rates rendering, encryption, or full server startup as part of this change.

## Decisions

### Sparse offer identity construction

Compute each existing selector key first: standard-family rows use the standard/name key; other rows use the artwork/release key. Exclude aliases exactly as `plan()` does today. Only rows in selector-key buckets with more than one eligible row need `_offer_identity()` to distinguish duplicates. Unique buckets use a local non-colliding marker, or otherwise bypass offer identity in the `seen` lookup. Cache the resulting collision identities against the exact catalogue tuple using the existing single-entry `_catalogue_identity_cache`; replay selection and eligibility are still recomputed on every `plan()` call.

```mermaid
flowchart LR
  Request["Native GachaEntry POST"] --> Lock["Existing STATE_LOCK"]
  Lock --> Pipeline["reply_pipeline → serve_gacha_info"]
  Pipeline --> FullList["ffbe_gacha.all_banners"]
  FullList --> Plan["revival_summons.plan"]
  Plan --> Keys["Group non-alias rows by existing selector key"]
  Keys --> Sparse["Canonicalize offers only in collision groups"]
  Sparse --> Cache["One catalogue-tuple identity cache"]
  Cache --> Selection["Apply unchanged replay selection and order"]
  Selection --> Reply["Same native banner rows and JSON bytes"]
```

The helper remains internal to `revival_summons.py`; `SummonPlan` remains the frozen result DTO. Both the explicitly supplied `banners=` path and any call overriding `families=` continue to use the current full offer comparison (`use_catalogue_cache = banners is None and families is None`) so test fixtures, alternate catalogue callers, and custom family overrides cannot read sparse buckets built against the default standard families. No public API or persistent cache is introduced.

Alternatives:

- Keep all 1,342 identities cached and only optimize JSON separators: rejected because the read-only probe reduced identity-build time by only about 1.1%.
- Replace canonical JSON identities with recursively frozen Python tuples: rejected because the probe was about 5.6 times slower and would introduce more type/equality edge cases.
- Precompute or warm the full plan during `start`: rejected because it transfers the measured work to startup rather than reducing total work, and can delay readiness.
- Remove the cache and build only collision identities on every request: rejected because it would trade a cold improvement for avoidable warm repeated work; retain the bounded cache.

### SOLID Mapping

- **Single Responsibility (S):** `revival_summons.plan()` continues to own replay selection; `_catalogue_offer_identities()` owns the catalogue-derived duplicate-comparison data. `ffbe_gacha.all_banners()` remains the native response adapter and `serve_gacha_info()` remains the reply composer.
- **Open/Closed (O):** The change is confined to the existing planner/helper seam and leaves response composition, event selection, rates rendering, and legacy catalogue logic untouched.
- **Liskov Substitution (L):** The sparse map is an internal equivalent of the current identity map for every collision that can affect deduplication. The resulting `SummonPlan.ids`, configured banners, and serialized native rows must equal the current full-identity oracle for any supplied campaign/catalogue.
- **Interface Segregation (I):** No new collaborator protocol is needed for a pure transformation. Keep the existing `GateCalendarFactsProvider` protocol scoped to event-gate facts; do not make summon identity construction depend on transport or storage interfaces.
- **Dependency Inversion (D):** The planner continues to receive campaign data, time, and optional banner/family inputs through its existing arguments. The helper receives the catalogue tuple rather than loading files itself; tests can inject synthetic banners without new filesystem/process abstractions.

### Cache, Concurrency & Compatibility Invariants

- Retain one process-local cache entry associated by object identity with the source catalogue tuple. Store only collision-group identities. The catalogue tuple is static source data owned by `revival_summons.catalogue()`; the selected profile and source root are already bound for the interpreter lifetime. A different tuple (including the updated catalogue variant) replaces the entry.
- Do not put replay time, saved campaign state, eligibility, selected IDs, or configured banner copies in the cache. Those are recalculated by `plan()` for each request. No managed-data generation participates in this static source-catalogue identity.
- Bound retained identity data to at most one catalogue tuple. Keep existing request serialization under `STATE_LOCK`; add no parallel access, second lock, or disk cache. Duplicate concurrent computation must not change results.
- Preserve alias filtering, permanent-family classification, offer identity key fields, duplicate ordering, holiday and post-history rules, and all existing error behavior. The full-list path remains the serial oracle. The legacy profile does not call `revival_summons.plan()` and must remain byte-compatible.
- Keep encrypted request/reply fields, advertised native versions and asset bytes untouched. There is no save migration, cache version, preparation change, or change to GET/HEAD or WebView contracts.

## Risks / Trade-offs

- A selector-key grouping mismatch could drop or retain a duplicate offer → use exactly the current key calculation and alias filtering, then compare full plans and serialized responses against the current oracle for current, historical, and synthetic duplicate-heavy catalogues.
- A future catalogue field may affect equality → retain `_offer_identity()` as the sole canonical comparison for collision rows and keep its existing `OFFER_KEYS` definition; do not invent a second semantic identity.
- The new sparse cache could become stale if its catalogue tuple changes → key the one-entry cache to the tuple object, replace it on tuple changes, and test updated/alternate tuples; never cache replay selection.
- Cold host savings may not improve perceived iPhone time → the benchmark excludes request encryption, TLS, transport, and client work. After implementation, manually observe native Summon-screen opening on a physical iPhone; do not treat host measurements as device acceptance.
- The cold first call remains dominated in part by catalogue loading and pruning offer identities only saves part of the end-to-end inner projection → keep the target tied to paired measurements and do not broaden into prewarming or source-data rewrites if the target is missed.

## Migration Plan

No campaign/save migration, installation step, dependency, asset preparation, or CLI change is required. Rollback restores the current full identity map construction; the serialized native contract remains unchanged.
