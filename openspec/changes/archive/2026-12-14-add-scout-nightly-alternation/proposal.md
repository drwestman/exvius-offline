# Proposal

## Why

The unattended nightly automation currently runs only Bolt (`docs/bolt-prompt.md`), which focuses exclusively on performance optimizations. Adding a dedicated bug-hunting counterpart (**Scout 🧭**, `docs/scout-prompt.md`) and alternating Bolt and Scout daily across both nightly LaunchAgents gives the native iOS server and shared Python engine continuous, evidence-first correctness coverage alongside performance coverage—without editing source code unattended.

## What Changes

- Add `docs/scout-prompt.md`, an OpenSpec-only autonomous bug-hunting prompt modeled on `docs/bolt-prompt.md` and scoped to the native iOS experience hosted on this Mac (`source/ios_server/`, `source/exvius/macos_ios_server.py`, and relevant shared `source/server/`).
  - Requires proving **one** real behavioral/correctness defect per run with a read-only reproducible failing probe/command in an auto-cleaned `$TMPDIR` root before scaffolding an uncommitted `openspec/changes/scout-<topic>/` change (and optional critical learning in `docs/journals/scout.md`).
  - Preserves all SOLID/CQRS, campaign-correctness, native-compatibility, profile-isolation, and playing-installation safety invariants; excludes style nits, speculative refactors, and low-signal typing noise.
- Update both nightly runner scripts (`scripts/run_bolt_agy_nightly.sh` and `scripts/run_bolt_nightly.sh`) to select the prompt deterministically in sync by local `America/New_York` calendar date ordinal (`ordinal % 2`: even = Bolt, odd = Scout) when invoked in alternating mode, while preserving explicit stdin/override prompt support for manual testing and recording `persona=bolt|scout` in start/end run banners.
- Update the tracked `launchd` plist templates (`scripts/launchd/com.exvius-offline.bolt-agy-nightly.plist` and `scripts/launchd/com.exvius-offline.bolt-nightly.plist`) to configure alternating Bolt/Scout prompt selection without hardcoding `StandardInPath` to `docs/bolt-prompt.md`, keeping existing LaunchAgent labels, schedules (01:00 Agy / 02:00 Codex), reload scripts, and isolated log directories intact.
- Extend the nightly runner test suites (`source/exvius/test_bolt_agy_nightly_runner.py` and `source/exvius/test_bolt_nightly_runner.py`) to verify deterministic even/odd date alternation, stdin/env overrides, banner logging, and `docs/scout-prompt.md` hygiene invariants.

## Capabilities

### New Capabilities

### Modified Capabilities
- `nightly-automation`: Extend the scheduled Agy and Codex runner contracts to alternate in sync between `docs/bolt-prompt.md` and `docs/scout-prompt.md` by `America/New_York` calendar day parity, log the selected persona, and enforce `$TMPDIR`/read-only hygiene in `docs/scout-prompt.md`.

## Impact

- **New files:** `docs/scout-prompt.md`
- **Modified files:**
  - `scripts/run_bolt_agy_nightly.sh`
  - `scripts/run_bolt_nightly.sh`
  - `scripts/launchd/com.exvius-offline.bolt-agy-nightly.plist`
  - `scripts/launchd/com.exvius-offline.bolt-nightly.plist`
  - `source/exvius/test_bolt_agy_nightly_runner.py`
  - `source/exvius/test_bolt_nightly_runner.py`
- **Installed LaunchAgents (reloaded during implementation):**
  - `~/Library/LaunchAgents/com.exvius-offline.bolt-agy-nightly.plist`
  - `~/Library/LaunchAgents/com.exvius-offline.bolt-nightly.plist`
- **Non-goals:** No changes to `source/ios_server/` or `source/server/` runtime code, no renaming of LaunchAgent labels or log directories, and no changes to `nightly_log_rotation` retention behavior.
