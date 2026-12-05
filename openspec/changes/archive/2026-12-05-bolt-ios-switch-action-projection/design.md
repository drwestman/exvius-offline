# Design

## Context

See [proposal.md](proposal.md) for the measured opportunity. OpenSpec's detected context names Rust, but the active native iOS host and this request path are Python; source inspection is authoritative.

The baseline ran on macOS with `.venv-ios/bin/python -B` (Python 3.12.13), read-only input from `source/out/browser-data`, and a fresh disposable private root/save per worker. Each of seven workers initialized the iOS engine, anchored a synthetic campaign with 100 roster rows, made one application-cache-cold encrypted `UpdateSwitchInfoRequest`, then measured eight warm baseline/probe pairs with alternating order. The full `PlayerState.groups()` pass warmed master data before paired warm timing. No tests or other workloads ran concurrently; OS file caches were not flushed. "Cold" here means the first target request after engine/campaign setup, not process startup or cold storage.

| Measurement | Baseline | Effects-only probe |
|---|---:|---:|
| First application-cache-cold request, median (min–max) | 48.138 ms (47.414–48.180) | Not sampled |
| Warm request median (range of worker medians) | 5.044 ms (5.030–5.086) | 3.917 ms (3.893–3.968) |
| Warm paired reduction | — | 22.35% |
| Peak traced Python allocations, median (min–max) | 250,607 bytes (250,502–250,766) | 250,719 bytes (250,502–250,981) |

The native decrypted response was 19,012 bytes. A separate warm cProfile sample recorded one `PlayerState.groups()` call, including one each to `_unit_rows()` and `_equip_rows()`; the instrumented cumulative time for `groups()` was 4.289 ms and is attribution only. The temporary probe replaced group materialization with the existing update-settings validation, NRG settlement, and beast-switch synchronization. It matched the decrypted response bytes/object, player data, saved campaign bytes, dirty flags, and global RNG. It is not an implementation result or a measured iPhone gain. `tracemalloc` measures Python allocations, not RSS; this profile found no memory reduction.

Exact reproduction command from the repository root (all worker roots and saves are created under the system temporary directory):

```sh
.venv-ios/bin/python -B /tmp/bolt-ios-mrpo-paired.py /Users/david/Projects/exvius-offline
```

The runner rejects write opens, filesystem mutations, sockets, and subprocesses outside its disposable runtime during requests. Target source files and the adjacent BDD suites use LF line endings.

### CQRS Boundaries

- `UpdateSwitchInfoRequest` is a state-changing command. `serve_switches` and the other command-side pipeline steps remain in their present order, and `capture_server.Handler.do_POST` keeps the existing `STATE_LOCK`.
- Only the reply projection changes its work on the eligible warm path. It continues applying the existing `UserInfo`/favourite transformation and the projection effects that `groups()` currently supplies: saved update-settings validation, `settle_nrg()`, and `_sync_beast_switches()` for owned beasts. The command is still saved by the existing later `save_state` step before the encrypted reply is published.
- When eligibility is uncertain, the complete `groups()` projection remains the serial fallback, retaining its current validation and failures. No application query or diagnostic gains state mutation, engine imports, downloads, disk caches, locks, network I/O, campaign initialization, or repair.
- The benchmark sends requests only to `LocalGame` in the disposable process. Its save/request-log writes stay under the private temporary root; the shared content corpus is read-only.

## Goals / Non-Goals

**Goals:**

- Skip warm materialization of player groups for `mRPo5n2j` only when its action policy discards refreshed groups and the existing player/master-data safety checks pass.
- Preserve byte-exact decrypted replies, state/effect behavior, save ordering, failure behavior, serialized access, and the cold fallback.
- Target a paired warm median at or below 4.0 ms and at least 20% below a freshly measured baseline. Keep the first application-cache-cold request within 1.05× its paired baseline.

**Non-Goals:**

- A memory optimization, a cross-request cache, a shared or legacy profile fast path, or a change to another reply ID.
- Changing action semantics, switch grants, static reply payloads, user identity fields, response ordering, encryption, persistence, or the server lifecycle.
- A claim about TLS throughput, end-to-end iPhone interaction time, or physical-device acceptance from this host benchmark.

## Decisions

### Reuse the existing action projection boundary

Keep the rule in `source/server/revival_party_projections.py`, which already owns the immutable `ActionProjectionPolicy` and `filter_reply_groups()`. Add a narrow policy lookup that exposes whether an action suppresses all projected player groups and whether it may skip group materialization. Set the skip flag only for the existing `mRPo5n2j` policy. `PlayerState.apply_to_reply()` consults this policy before constructing `groups()`; its ordinary and legacy paths retain their current routing.

For an eligible `mRPo5n2j` reply, reuse a focused `PlayerState` helper for the side effects that full group construction currently performs, apply the same user/favourite reply transformation, and pass the unchanged reply through the existing action filter with no freshly built groups. If the warm/cache/state predicate fails, call `groups()` and use the current path. The safety predicate must not catch or mask errors; it decides whether the existing projection can be skipped, not whether malformed state is acceptable.

```mermaid
flowchart LR
  A[Native encrypted POST] --> B[Handler under existing STATE_LOCK]
  B --> C[reply_pipeline: UpdateSwitchInfo command]
  C --> D[apply_to_reply]
  D --> E{mRPo policy and warm safety gate?}
  E -->|Yes| F[Preserve reply effects and identity fields]
  E -->|No| G[Build full PlayerState.groups]
  F --> H[Existing action reply filter]
  G --> H
  H --> I[Existing save_state position]
  I --> J[Encrypt and publish reply]
```

### Keep the fast path request-local and bounded

No projection result is retained. The decision uses the current player's profile, roster shape, campaign fields, and readiness of the master caches already required by the existing warm fast path. Current state and profile are examined on every request; the current `PlayerState` instance and existing engine binding provide root and profile ownership. Generation affects prepared engine startup, not this request-local calculation. No cache key, expiration or invalidation rule is added because nothing survives the current `apply_to_reply()` call. No lock, worker, file descriptor, response size, or retained-memory bound changes.

### Preserve action effects and fallback semantics

Factor the current fast-path side effects into one private `PlayerState` method and use it for both the existing untagged warm path and this new action path. The mRPo path still performs `revival_update.settings()` when that state is present, settles NRG, and synchronizes every owned beast's switches. Keep the existing identity/favourite transformation and original response rows byte-for-byte. Cold caches, missing normalized state, unsupported reply shapes, and other action policies continue through `groups()`.

Alternatives considered:

- **Leave the projection alone:** Lowest change risk, but keeps the measured warm work that the response policy discards.
- **Cache player groups between requests:** Rejected because roster, equipment, campaign state, replay time, profile and content-root bindings can change; a process cache could serve stale player data and retain large rows.
- **Skip groups for every tagged or command reply:** Rejected because other action replies consume selected groups and `groups()` may validate or initialize feature-specific state on cold paths.
- **Move the projection/filter into the transport or pipeline:** Rejected because action-specific response policy already belongs in `revival_party_projections.py` and moving it would broaden command/persistence boundaries.

### SOLID Mapping

- **Single Responsibility (S):** `revival_party_projections.py` remains responsible for action-specific reply policy/filtering. `PlayerState` in `player_state.py` owns player projection effects and materialization. `ffbe_pipeline.py` retains command ordering and persistence.
- **Open/Closed (O):** Extend the existing frozen `ActionProjectionPolicy` with a default-off skip-materialization flag; only the current mRPo policy opts in. New action policies remain table entries rather than new request-ID branches in the transport.
- **Liskov Substitution (L):** Type the narrow `PlayerReplyPolicy` `Protocol` around the suppression/skip decisions. The existing frozen `ActionProjectionPolicy` satisfies it structurally; a default-off policy preserves today's behavior. A policy that declines the fast path still uses the serial `groups()` implementation.
- **Interface Segregation (I):** `PlayerReplyPolicy` exposes only the two reply-projection decisions. It does not expose player state, persistence, engine lifecycle, filesystem, network, or campaign mutation APIs.
- **Dependency Inversion (D):** `PlayerState.apply_to_reply()` uses the small `policy_for(reply_id) -> PlayerReplyPolicy | None` lookup from `revival_party_projections.py`, rather than hard-coding `mRPo5n2j` policy logic. Tests can substitute the lookup at that boundary; the transport and command pipeline do not depend on projection internals.

### Cache, Concurrency & Compatibility Invariants

- No cache is added. The skip decision is recomputed for each request, and no player rows survive it. Existing master-cache readiness is checked before taking the warm path; a cache miss uses the full projector.
- No eligibility, replay, settings, save, reward, or switch validation is removed. The current campaign and user fields are still transformed as before, and errors from validation continue to propagate.
- Preserve the existing `STATE_LOCK`; add no parallel work or per-request lock. The command mutation, atomic player save, and response publication retain their order.
- Preserve exact decrypted JSON bytes, tag ordering, static reply rows, HTTP/encrypted request behavior, and `legacy` `PlayerState.apply_to_reply()` behavior. No API, save-format, asset-generation, dependency, or CLI contract changes.
- The implementation must keep the existing path-containment behavior untouched; this request does not serve files.

## Risks / Trade-offs

- **A missed side effect could alter a progressed campaign despite reply parity** → Use paired state/save/RNG comparisons and BDD cases with due NRG, beasts, and `ios_revival_update`; centralize the preserved effects so both fast paths share them.
- **Skipping projection could suppress a validation error on unusual state** → Keep the fast path behind the existing warm safety checks and use full `groups()` as fallback. Add cold-cache, malformed-shape, and legacy cases.
- **The measured request is synthetic and uses local dispatch without TLS** → Re-run a paired host benchmark after implementation, then manually verify the Manage Party exit/switch response on the physical iPhone. Host measurements and automated tests do not establish physical-device acceptance.
- **Savings are limited to the warm `mRPo5n2j` reply and do not reduce traced peak memory** → Keep the proposal scoped to this measured latency win; do not claim a broader startup, memory, or gameplay speedup.

## Migration Plan

No save or artifact migration is needed. Rollback is a code revert; current campaign files remain readable because the save format and command semantics do not change.
