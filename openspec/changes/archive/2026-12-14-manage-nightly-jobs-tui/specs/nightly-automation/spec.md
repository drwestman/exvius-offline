# Spec Delta

## ADDED Requirements

### Requirement: Dynamic Nightly Job Discovery and TUI Management
The system SHALL provide an interactive terminal UI entrypoint at `scripts/manage_nightly_jobs.sh` that dynamically discovers all `.plist` files in `scripts/launchd/`, displays each job's label, schedule, live `launchd` status, and toggleable checkbox, and offers explicit `Save` and `Cancel` actions.

#### Scenario: TUI lists all tracked plists dynamically with live state
- **GIVEN** `scripts/launchd/` contains one or more valid `.plist` files (such as `com.exvius-offline.bolt-agy-nightly.plist` and `com.exvius-offline.bolt-nightly.plist`)
- **WHEN** the user runs `scripts/manage_nightly_jobs.sh` in an interactive terminal
- **THEN** the TUI displays one row per tracked `.plist` sorted deterministically by label
- **AND** each row shows its checkbox (`[x]` when loaded and not disabled in `gui/<uid>`, `[ ]` otherwise), `Label`, formatted schedule, and live status badge (`loaded`, `disabled`, `unloaded`, or `not installed`)
- **AND** the user can navigate rows, toggle checkboxes, and focus `Save` or `Cancel`

#### Scenario: Cancel exits without modifying launchd state
- **GIVEN** the user opens `scripts/manage_nightly_jobs.sh` and toggles one or more job checkboxes
- **WHEN** the user selects `Cancel` (or presses `q` or `Esc`)
- **THEN** the TUI exits with status 0 without invoking `launchctl enable`, `launchctl disable`, `launchctl bootstrap`, or `launchctl bootout`
- **AND** all existing `launchd` states and `~/Library/LaunchAgents/` files remain unchanged

#### Scenario: Directory with no plist files is handled gracefully
- **GIVEN** `scripts/launchd/` contains no `.plist` files
- **WHEN** the user runs `scripts/manage_nightly_jobs.sh`
- **THEN** the script reports that no nightly plists were found and exits cleanly without crashing

### Requirement: Diff-Based Save with Auto-Install and Summary
When the user selects `Save` in `scripts/manage_nightly_jobs.sh`, the system SHALL apply `launchd` operations only to jobs whose checked state changed, auto-validating and installing missing plists into `~/Library/LaunchAgents/` on enable, and printing a concise summary of applied actions and any errors after exiting the TUI.

#### Scenario: Enabling a disabled job enables and bootstraps it
- **GIVEN** a tracked job plist is installed at `~/Library/LaunchAgents/<Label>.plist` and is currently disabled
- **WHEN** the user checks the job and selects `Save`
- **THEN** the manager runs `launchctl enable gui/<uid>/<Label>` and `launchctl bootstrap gui/<uid> ~/Library/LaunchAgents/<Label>.plist`
- **AND** prints a summary line confirming the job was enabled

#### Scenario: Enabling an uninstalled job validates and installs its plist first
- **GIVEN** a tracked job plist exists in `scripts/launchd/<Label>.plist` but is not yet present in `~/Library/LaunchAgents/`
- **WHEN** the user checks the job and selects `Save`
- **THEN** the manager validates the source plist with `plutil -lint`, installs it to `~/Library/LaunchAgents/<Label>.plist` with mode `0600`, and runs `launchctl enable` and `launchctl bootstrap`
- **AND** if `plutil -lint` fails, the manager reports the validation error in the summary without installing or bootstrapping the invalid plist

#### Scenario: Disabling a loaded job disables and boots it out
- **GIVEN** a tracked job is currently loaded in `gui/<uid>`
- **WHEN** the user unchecks the job and selects `Save`
- **THEN** the manager runs `launchctl disable gui/<uid>/<Label>` and `launchctl bootout gui/<uid>/<Label>`
- **AND** prints a summary line confirming the job was disabled

#### Scenario: Unchanged jobs are not reloaded or modified on Save
- **GIVEN** two tracked jobs are displayed and the user toggles only one of them
- **WHEN** the user selects `Save`
- **THEN** `launchctl` mutation commands are executed only for the toggled job
- **AND** the unchanged job is left untouched

### Requirement: Consolidated Nightly Job Enable/Disable Entrypoint
The repository SHALL replace `scripts/enable_bolt_nightly.sh` and `scripts/disable_bolt_nightly.sh` with `scripts/manage_nightly_jobs.sh` and update helper script messages that referenced the removed scripts.

#### Scenario: Legacy enable and disable scripts are removed
- **GIVEN** `scripts/manage_nightly_jobs.sh` is present and executable
- **WHEN** the repository `scripts/` directory is inspected
- **THEN** `scripts/enable_bolt_nightly.sh` and `scripts/disable_bolt_nightly.sh` no longer exist

#### Scenario: Reload script references the consolidated manager when a job is disabled
- **GIVEN** `com.exvius-offline.bolt-nightly` is disabled in `launchd`
- **WHEN** `scripts/reload_bolt_nightly.sh` runs
- **THEN** its disabled-state guidance message instructs the user to run `./scripts/manage_nightly_jobs.sh` instead of `./scripts/enable_bolt_nightly.sh`
