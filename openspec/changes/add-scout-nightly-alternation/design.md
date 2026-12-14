# Design

## Context

See `proposal.md` for motivation. Both existing nightly `launchd` jobs (`com.exvius-offline.bolt-agy-nightly` at 01:00 and `com.exvius-offline.bolt-nightly` at 02:00 `America/New_York`) delegate to git-tracked shell runners (`scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh`) that currently read a hardcoded `docs/bolt-prompt.md` from `StandardInPath`, rotate logs via `exvius.nightly_log_rotation`, and enforce per-run `$TMPDIR` isolation and OS watchdogs.

## Goals / Non-Goals

**Goals:**
- Author `docs/scout-prompt.md` as a rigorous, OpenSpec-only bug-hunting counterpart to `docs/bolt-prompt.md` for the native iOS host and shared engine.
- Alternate both nightly runners **in sync** by `America/New_York` calendar day (even day = Bolt, odd day = Scout) without introducing mutable state files or duplicating LaunchAgents.
- Keep manual runner invocations (piped stdin or explicit env overrides) backwards-compatible and easily testable with deterministic dates.
- Surface `persona=bolt|scout|custom` in start/end log banners while preserving existing log directories, rotation, and reload scripts.

**Non-Goals:**
- Renaming LaunchAgent labels (`com.exvius-offline.bolt-*`), runner script filenames, or log directories (`Bolt`, `Bolt-Agy`).
- Allowing Scout to edit `source/`, `tools/`, `tests/`, or create commits/PRs.
- Adding a separate state file or database to track which persona ran yesterday.

## Decisions

### 1. Deterministic Date-Ordinal Parity (`ordinal % 2`) for In-Sync Alternation
- **Choice:** Compute the local calendar date in `${TZ:-America/New_York}` (overridable via `NIGHTLY_DATE=YYYY-MM-DD` for tests) and select `bolt` when `date.toordinal() % 2 == 0` and `scout` when `date.toordinal() % 2 == 1`.
- **Implementation:** Use Python's standard library `datetime` + `zoneinfo` (via `.venv-ios/bin/python -B` with `python3` fallback, matching how the runners already invoke `exvius.nightly_log_rotation`) in a tiny inline one-liner or shared helper so DST transitions and 31-day month boundaries are handled identically on every run.
- **Alternatives considered:**
  - *`day_of_month % 2` (`date +%d`)*: Rejected because 31-day months produce two consecutive odd days (31st → 1st), running Scout twice in a row.
  - *State file toggling (`last-persona.txt`)*: Rejected because a failed, skipped, or manually re-run job can desynchronize the 01:00 Agy and 02:00 Codex jobs.
  - *Separate LaunchAgents per persona*: Rejected because macOS `launchd` `StartCalendarInterval` cannot express "every other day" natively without weekday hacks (which break parity on 7-day weeks).

### 2. Prompt Resolution Precedence & Backwards Compatibility
Both `scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh` resolve the prompt in this strict order:
1. **`NIGHTLY_PROMPT_FILE`** (if set): read prompt from that exact file path; infer persona (`bolt`, `scout`, or `custom`) from filename or `NIGHTLY_PERSONA`.
2. **`NIGHTLY_PERSONA`** (`bolt` or `scout`, if set): read `${REPO_ROOT}/docs/<persona>-prompt.md`.
3. **`NIGHTLY_PROMPT_MODE=alternate`**: compute local `America/New_York` date ordinal parity (`NIGHTLY_DATE` override supported for deterministic tests) and read `${REPO_ROOT}/docs/bolt-prompt.md` (even) or `${REPO_ROOT}/docs/scout-prompt.md` (odd).
4. **Default (unset `NIGHTLY_PROMPT_MODE`)**: read prompt from stdin (`cat`), preserving 100% backwards compatibility with existing unit tests and manual `runner.sh < prompt.md` invocations, with `persona=custom` (or `NIGHTLY_PERSONA` if provided).

Both tracked plist templates under `scripts/launchd/` remove `StandardInPath` and add `<key>NIGHTLY_PROMPT_MODE</key><string>alternate</string>` under `EnvironmentVariables`.

### 3. Structure of `docs/scout-prompt.md`
Mirror `docs/bolt-prompt.md`'s proven structure and guardrails, substituting bug-hunting mechanics for performance profiling:
- **Persona & mission:** `"Scout" 🧭` — correctness-focused architect finding **one** real, high-signal behavioral bug in the native iOS experience hosted on this Mac (`source/ios_server/`, `source/exvius/macos_ios_server.py`, relevant shared `source/server/`), proving it with a read-only reproducible failing probe/command, and producing **only** an uncommitted `openspec/changes/scout-<topic>/` change (and optional critical learning in `docs/journals/scout.md`).
- **Evidence & reproduction bar:**
  - Candidate defect areas: campaign/save corruption or partial writes, lock/concurrency races, CQRS read-only violations (queries mutating disk/state/imports), protocol/encryption/version metadata mismatches, asset delivery/path-containment/symlink bugs, crash/error-handling gaps, and profile-isolation regressions.
  - Explicit exclusions: style nits, cosmetic/lint issues, theoretical typing mismatches with no runtime impact, and speculative refactors.
  - Reproduction rule: must run a read-only failing probe/command (using `.venv-ios/bin/python -B` and auto-cleaned `$TMPDIR` roots, sequential execution) that demonstrates the wrong behavior vs. expected contract before scaffolding `openspec/changes/scout-<topic>/`. If no real bug is proven, report an honest no-change result without creating a change.
- **Architectural invariants & safety:** Same SOLID, CQRS, explicit preparation, campaign correctness, native compatibility, profile isolation, cache correctness, and playing-installation safety sections as `docs/bolt-prompt.md`.
- **OpenSpec artifacts (`proposal.md`, `specs/<capability-path>/spec.md`, `design.md`, `tasks.md`):**
  - `proposal.md` documents the verified bug, failing reproduction summary, and affected path.
  - `specs/` captures regression Given/When/Then scenarios (or `skip_specs: true` only if strictly internal with no observable spec delta).
  - `design.md` documents root cause, exact reproducible failing command, CQRS/SOLID fix design, and risks/manual iPhone checks.
  - `tasks.md` follows RED/GREEN ordering: add failing regression test(s) first, implement the minimal SOLID/CQRS fix, run targeted + foundation test suites, and verify diff hygiene.
- **Review summary format:** `🧭 Scout OpenSpec Change: [concrete bug fix]`, including `openspec status`, `openspec validate --strict`, reproduction command + observed failure, root cause, and planned verification.

## Risks / Trade-offs

- **Risk:** Both 01:00 Agy and 02:00 Codex run on the same day's persona and could inspect the same bug or bottleneck. → **Mitigation:** Both `bolt-prompt.md` and `scout-prompt.md` instruct the agent to inspect `git status --short` and active `openspec/changes/` first so the 02:00 Codex run avoids duplicating the 01:00 Agy change (and preserves unrelated uncommitted work).
- **Risk:** Missing `docs/scout-prompt.md` or unreadable prompt path in alternating mode could cause silent empty-prompt runs. → **Mitigation:** Both runners fail fast with a clear stderr diagnostic and non-zero exit if the resolved prompt file does not exist or is empty.
- **Risk:** Existing tests for `run_bolt_nightly.sh` and `run_bolt_agy_nightly.sh` pass prompts via stdin without setting `NIGHTLY_PROMPT_MODE`. → **Mitigation:** Stdin remains the default when `NIGHTLY_PROMPT_MODE` is unset, keeping existing tests green while new tests exercise `NIGHTLY_PROMPT_MODE=alternate` and `NIGHTLY_DATE`.

## Migration Plan

1. Author `docs/scout-prompt.md`.
2. Update `scripts/run_bolt_agy_nightly.sh`, `scripts/run_bolt_nightly.sh`, and both `scripts/launchd/*.plist` templates.
3. Run unit tests (`test_bolt_agy_nightly_runner.py`, `test_bolt_nightly_runner.py`, `test_nightly_log_rotation.py`) and `plutil -lint`.
4. Reload both LaunchAgents via `./scripts/reload_bolt_agy_nightly.sh` and `./scripts/reload_bolt_nightly.sh`.
5. **Rollback:** Restore `StandardInPath` to `docs/bolt-prompt.md` in both plists, remove `NIGHTLY_PROMPT_MODE=alternate`, and re-run the two reload scripts.
