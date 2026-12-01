# Design

## Context

See [proposal.md](proposal.md) for the measured opportunity. The request path is `macos_ios_server.py start` → `ios_server` hosting → `capture_server.Handler.do_POST` under `STATE_LOCK` → `ffbe_pipeline`'s `apply_to_reply` step → `PlayerState.apply_to_reply()` in `source/server/player_state.py`. The target file is LF (6,103 LF, no CRLF). `openspec context --json` selected the repository root and `spec-driven` schema; its auto-detected Rust stack conflicts with the verified Python implementation and is ignored.

### Baseline environment and command

The baseline used `.venv-ios/bin/python -B` on Python 3.12.13, macOS 27.2.1, arm64. Reproduction command from the repository root:

```sh
.venv-ios/bin/python -B /tmp/bolt-ios-reply-baseline.py
```

The temporary runner is deliberately outside the repository so its synthetic request body and save fixture remain outside the worktree. It starts seven fresh child processes. In each process it selects `ios-revival` before importing the engine, creates and loads a synthetic live-mode save with full NRG under `TemporaryDirectory`, reads the shared `source/out/browser-data/mst_decoded/F_UNIT_MST.ndjson` (5,041,735 bytes) as input, and builds a 100-unit roster with ten decks of five members. The untagged synthetic dictionary has 40 rows and a 1,733-byte compact JSON serialization. It clears `player_state._TABLES` and `_GROWTH_TABLE` immediately before one timed call, then records 15 warm repeated calls. Python imports and the OS page cache are not cold; this is an application-cache-cold first call, not a disk-cold startup. A synthetic `threading.RLock` wraps projection plus JSON serialization, without contention; the native `STATE_LOCK` or an HTTP listener is not started.

The runner's audit hook denies filesystem writes, network operations, and subprocess creation during the measured window, and checks that the input, player state, RNG state, and disposable save bytes remain unchanged. Temporary files are removed when each child exits. It uses only the prepared interpreter and standard-library timing, profiling, and allocation tools.

| Measurement | Baseline |
|---|---:|
| Application-cache-cold `apply_to_reply` + compact JSON, 7 samples | median 24.624 ms; min–max 24.193–25.383 ms |
| Warm `apply_to_reply` + compact JSON, 105 samples | median 0.841 ms; min–max 0.819–0.929 ms; per-process medians 0.829–0.848 ms |
| Warm-call traced Python allocation peak, 7 fresh processes | 146,045 bytes in each process; this is not RSS |
| Warm cProfile sample | 21,790 calls and 3.532 ms under profiler instrumentation; `groups()` 1, `_unit_rows()` 1, `unit_stats()` 100, `_equip_rows()` 1, `project_equip_rows()` 1, `format_equip_row()` 145 |
| Cold master reads during the no-group reply | `F_UNIT_MST`, `F_UNIT_GROW_MST`, `F_TEAM_LV_MST`, `F_RECIPE_BOOK_MST` |
| Read-only side-effect floor probe (`settle_nrg` + JSON only) | cold median 0.602 ms (0.571–0.614); warm median 0.0062 ms (0.0059–0.0131); cold read was `F_TEAM_LV_MST` |

The `settle_nrg` probe used the same synthetic live-mode, full-NRG state as the main workload and is evidence for the existing rank-table lookup cost, not a simulated post-change result. A live, below-cap state can also update in-memory state and must be covered by the implementation tests. These measurements establish a host-side projection hotspot; they do not measure an end-to-end encrypted request, lock contention, process RSS, or physical-iPhone latency.

### CQRS Boundaries

`ios_server.queries` (`doctor`, `status`, `rotation`) remain read-only application queries and do not import the engine. This change touches only the gameplay reply projection inside the canonical engine request pipeline. That projection runs after request handlers and under the existing `STATE_LOCK`; `save_state` stays after `apply_to_reply`, with the existing save-before-publish sequence intact. On the warm fast path, eligible replies retain `settle_nrg()` (and its rank-table lookup and dirty save when NRG settles), synchronize owned-beast switches via `_sync_beast_switches()` when `beasts` is non-empty, and validate `revival_update.settings(self.data)` when `ios_revival_update` is present. The gate falls back to `groups()` when any base or active feature-conditional master cache is still cold, when `inventory.items` is missing or non-list (which `_items()` materializes), or when `reply_id` enters an action-specific branch (`Q7jV6pno` is where `special_party_groups()` can initialize a missing `party.special` slot). The gate adds no filesystem writes, network calls, subprocesses, engine imports, caches, or locks. Existing state saves caused by NRG settlement or beast-switch synchronization remain part of the gameplay command pipeline.

## Goals / Non-Goals

**Goals:**

- Skip constructing player output groups that an ordinary iOS reply will discard, while returning the same reply object and compact JSON bytes.
- Keep progressed iOS campaigns (with owned beasts, accepted map quests, `ios_revival_update` / Guide, NV EX units, Brave-Shift loadouts, and existing special parties) eligible on the warm path while preserving NRG settlement, beast switch synchronization, update-policy validation, and cold-cache / inventory-materialization fallbacks.
- Target, in paired runs of both the base 100-unit workload and a progressed 100-unit workload, a warm median at or below 0.15 ms, a warm traced Python allocation peak at or below 8 KiB, and paired application-cache-cold parity (unchanged cold path and cold master reads within normal paired run variance).
- Keep the legacy engine path, campaign state, request lock, transport contract, and all prepared-content behavior unchanged.

**Non-Goals:**

- No change to reply contents, HTTP/encryption contracts, save formats, gameplay rules, RNG, campaign timing, or mutation ordering.
- No new cross-request cache, generic optimization framework, dependency, or physical-device performance claim.
- No optimization to preparation, asset delivery, admin queries, or unrelated `groups()` callers.

## Decisions

### Eligibility and state-effect preservation

Add an immutable `PLAYER_REPLY_TAGS: frozenset[str]` adjacent to `PlayerState.groups()` in `player_state.py`. The set covers all 38 current `groups()` keys across all eight output families (the 12 unconditional base groups, the nine special-party `7`/`8`/`11` groups, vision cards/materia/recipes/medal exchange, the six iOS Guide groups, the three map-quest groups, party-register slots, the two EX-bonus groups, and sublimation skills); a regression scenario checks its coverage against populated group fixtures. Use `PLAYER_REPLY_TAGS` strictly as the pre-`groups()` fast-exit guard (`"LhVz6aD2" not in spec and not any(tag in PLAYER_REPLY_TAGS for tag in spec)`), keeping the existing `not any(tag in spec for tag in groups)` check on the fallback path so a reply carrying an unpopulated conditional tag retains current semantics. For an iOS dictionary reply, the fast gate also excludes action-specific `reply_id` branches before `groups()` (`4uCSA3ko`, class-up `zf49XKg8`/`Pf5C8xjJ`/`V8GtMQ2q`, enhancement `68RQ9GwN`/`HaJp14F6`, and party-register load `Q7jV6pno`, which is the only `apply_to_reply()` branch where `special_party_groups()` can initialize a missing `party.special[kind]` slot; an untagged `mRPo5n2j` reply already returns `spec` without copying, while a tagged `mRPo5n2j` reply is excluded by the tag check).

Instead of permanently disqualifying progressed campaigns, enable the gate once the process-local master caches required by the save's active `groups()` branches are warm and `inventory.items` is already a `list`:

1. **Unconditional base caches:** `("F_UNIT_MST.ndjson", UNIT_KEY)`, `("F_UNIT_GROW_MST.ndjson", None)`, `("F_TEAM_LV_MST.ndjson", TEAM_LEVEL_KEY)`, and `("F_RECIPE_BOOK_MST.ndjson", "staFu8U1")` in `_TABLES`, plus `_GROWTH_TABLE is not None`.
2. **Normalized inventory container:** `isinstance(self.data.get("inventory"), dict)` and `isinstance(self.data["inventory"].get("items"), list)` (otherwise fall back to `groups()` so `_items()` materializes `inventory.items` or surfaces malformed container errors identically).
3. **Owned beasts (`self.data.get("beasts")`):** if present and not a `list`, fall back; if non-empty, require `("F_BEAST_STATUS_MST.ndjson", None)`, `("F_BEAST_GROW_MST.ndjson", None)`, `("F_BEAST_EXP_PATTERN_MST.ndjson", None)`, `("F_BEAST_CP_MST.ndjson", None)`, and `("F_SWITCH_MST.ndjson", SWITCH_KEY)` in `_TABLES`.
4. **Map quests (`exvius_map.quests is not None`, checked with `is not None` so `{}` is included):** if `exvius_map` is non-`dict`, fall back; when `quests is not None`, require `("F_QUEST_SUB_MST.ndjson", "7Svg2kdT")` in `_TABLES`.
5. **Revival update / Guide (`self.data.get("ios_revival_update") is not None`):** validate `revival_update.settings(self.data)` (preserving `ValueError` on malformed policy/settings), ensure `revival_guide` is already loaded in `sys.modules`, and verify `revival_guide.caches_warm(self.data)` confirms both `_families` is warm and every required key in `SECTIONS` (`("F_UNIT_MST.ndjson", "3HriTp6B")`, `("F_ITEM_MST.ndjson", "tL6G9egd")`, `("F_EQUIP_ITEM_MST.ndjson", "J1YX9kmM")`, `("F_MATERIA_MST.ndjson", "H5jBL0Vf")`, `("F_VISION_CARD_MST.ndjson", "5giCMUd2")`) — plus `("F_MONSTER_DICTIONARY_MST.ndjson", "V9j8wJcC")` when `guide.monsters` or `guide.libra` is non-empty — is present in `revival_guide._INDEX_CACHE`.
6. **NV EX & Brave-Shift materia slots:** require `("F_NV_EX_CLASS_UP_MST.ndjson", None)` in `_TABLES` when any roster unit has `int(u.get("nv_ex_level") or 0) > 0`, and require `("F_UNIT_MST.ndjson", None)` in `_TABLES` when any roster unit or saved loadout (`party.deck_loadouts` or supported `party.special` `'7'`/`'8'`/`'11'` `loadouts`) has truthy `shift_equipment`, `shift_materia`, or `shift_vision_card`. Existing `party.special` entries remain eligible once warm because `groups()` iterates only keys already present in `party.get("special", {})` and never initializes a slot there.

An application-cache-cold request (or the first request after a save activates a new conditional master family) therefore follows the original full path and preserves its current missing/corrupt-master behavior; repeated untagged requests after normal login/user-state projection hit the warm gate even on late-game saves. The engine already binds profile and data root before imports and requires a fresh process to switch either, so this readiness check does not introduce cross-root or cross-profile reuse.

Before returning the original `spec` on this warm safe path, validate `revival_update.settings(self.data)` when `ios_revival_update` is present, call `settle_nrg()`, and call `_sync_beast_switches(b)` for each entry in `beasts` when owned beasts are present so team-row NRG recovery, beast switch synchronization, `self.dirty`, and subsequent `save_state` persistence behave identically to `groups()`. Full group projection remains the source of truth for every tagged, cold-cache, unnormalized-inventory, or action-specific reply, and the profile guard keeps `legacy` on the existing code path.

The group-tag list is a small explicit contract seam: use `any(tag in PLAYER_REPLY_TAGS for tag in spec)` so an untagged response checks its top-level keys without allocating a copy or building groups. Alternatives were retaining the current dynamic `groups()`-then-check sequence (no saved work), permanently falling back whenever beasts/quests/Guide/NV EX/special parties exist (collapses eligibility to ~0% on real 100-unit campaigns), or adding a state-dependent response cache (stale state/time/root risk); active-feature cache readiness with inline NRG/beast-switch settlement addresses warm CPU and allocation cost directly on real saves. The first application-cache-cold call is intentionally not optimized.

### SOLID Mapping

- **Single Responsibility (S):** `PlayerState.apply_to_reply()` owns eligibility for this state-derived reply projection. Transport and `ios_server` continue to own request lifecycle, TLS, and delivery; `ffbe_pipeline` retains ordering and persistence responsibilities.
- **Open/Closed (O):** `PLAYER_REPLY_TAGS` is an immutable, explicitly extended set when a group is added. Coverage scenarios fail if a populated `groups()` result contains an unrecognized tag.
- **Liskov Substitution (L):** No `PlayerState` subtype or call signature changes. Dict, non-dict, ordinary, and action-specific calls retain current result semantics; legacy profile uses the existing projection path.
- **Interface Segregation (I):** No new broad interface is needed. The existing narrow `EquipmentProjectionStrategy` protocol in `revival_party_projections.py` remains unchanged and continues to serve equipment projection only.
- **Dependency Inversion (D):** The fast gate depends only on the in-memory reply, selected engine profile, and `PlayerState` state operations. It adds no direct filesystem, process, clock, randomness, or network dependency and does not import the iOS adapter from the engine.

No new frozen dataclass or DTO is introduced: the wire dictionaries are the compatibility contract, and a `frozenset[str]` is enough to model the local eligibility list without adding object lifetimes or conversion work.

### Cache, Concurrency & Compatibility Invariants

- No new projection cache is introduced, so there is no new invalidation key or retained-memory budget. The gate checks readiness of the existing `_TABLES`/`_GROWTH_TABLE` entries and `revival_guide.caches_warm(data)` (`_families` plus exact required `SECTIONS`/monster index keys in `_INDEX_CACHE`, preserving `.cache_info()` and `.cache_clear()`) for the save's active features and stores no projection result. Existing master-table cache ownership remains process-local after profile and data-root selection; it is neither shared across roots/profiles nor changed by this gate. Campaign state, generation, and time continue to be read from the current `PlayerState` on every request.
- The native handler still holds `capture_server.STATE_LOCK` across request processing. Do not narrow it, add a lock, or move settlement/save work outside it. The benchmark's uncontended synthetic `RLock` covers only acquire/release overhead, not native contention.
- Preserve reply identity and JSON bytes for the no-group return, all action-specific projection behavior (`4uCSA3ko`, class-up, enhancement, `Q7jV6pno`, and tagged/untagged `mRPo5n2j`), encrypted request/reply framing, and the legacy profile. Keep `not any(tag in spec for tag in groups)` on the slow path so `PLAYER_REPLY_TAGS` never forces projection onto a reply carrying an unpopulated conditional tag. The gate must not alter native GET/HEAD, asset validation, path containment, missing/corrupt-asset behavior, or prepared-artifact lifecycle.
- Preserve natural NRG settlement, owned-beast switch synchronization, update-policy validation, and dirty-state persistence on the warm fast path; fall back to full `groups()` when required master caches are cold, `inventory.items` needs lazy normalization, or `Q7jV6pno` may initialize a special-party slot.

## Risks / Trade-offs

- **The immutable tag list can become incomplete** → add tests that populate all eight group families (38 tags) and assert every `groups()` key is covered; include new group keys in the same change that introduces them.
- **A state side effect or conditional master read can be missed** → verify due NRG, owned-beast switch sync, invalid `ios_revival_update` `ValueError`, `exvius_map.quests == {}` (`is not None`), NV EX, Brave-Shift unkeyed `F_UNIT_MST`, missing `inventory.items`, and `Q7jV6pno` special-party initialization against full `groups()`/`apply_to_reply()` as the serial oracle, and retain cold-cache fallback whenever an active feature's master table is not yet warm.
- **Microbenchmark improvement may not translate to device latency** → paired host measurements on both base and progressed 100-unit saves establish only projection cost; after implementation, manually validate an ordinary reply and a user-state refresh on the physical iPhone while observing visible state and save/restart behavior.
- **The cold rank-table lookup remains** → the safe path preserves `settle_nrg()` and its existing table read; paired cold checks verify unchanged cold-path behavior rather than claiming a zero-I/O cold request.

## Migration Plan

No data migration or runtime flag is needed. Rollback is removal of the local gate and tag set, leaving the existing projection path in place.
