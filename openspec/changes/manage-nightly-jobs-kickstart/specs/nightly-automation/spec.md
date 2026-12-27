## ADDED Requirements

### Requirement: Interactive Nightly Job Kickstart
The interactive nightly job manager SHALL allow the user to trigger an immediate `launchctl kickstart` for a focused LaunchAgent job that is currently installed, enabled, and loaded in `launchd`, gated by an inline `[y/N]` confirmation prompt and without terminating an already-running instance.

#### Scenario: Confirming kickstart on a loaded job invokes launchctl kickstart and stays in the TUI
- **GIVEN** a tracked LaunchAgent job is installed, enabled, and loaded in `gui/<uid>`
- **WHEN** the user focuses that job in the TUI, initiates kickstart (`r`), and confirms with `y` (or `Y`)
- **THEN** the manager executes `launchctl kickstart gui/<uid>/<Label>` without `-k`
- **AND** remains in the TUI displaying a confirmation status notice while preserving any unsaved toggle or schedule edits

#### Scenario: Declining confirmation cancels kickstart without invoking launchctl
- **GIVEN** a tracked LaunchAgent job is installed, enabled, and loaded in `gui/<uid>`
- **WHEN** the user initiates kickstart (`r`) and presses any key other than `y` or `Y` (such as `n`, `Enter`, or `Esc`)
- **THEN** the confirmation prompt closes without invoking `launchctl kickstart`
- **AND** the job list and any unsaved edits remain unchanged

#### Scenario: Kickstarting a non-ready job is refused with a status notice
- **GIVEN** a tracked LaunchAgent job is not installed, disabled, unloaded, or `disabled, loaded` in `launchd`
- **WHEN** the user focuses that job and attempts to initiate kickstart (`r`)
- **THEN** the manager displays a non-destructive status notice explaining that the job must be enabled and saved first
- **AND** does not install, enable, bootstrap, or invoke `launchctl kickstart` for that job

#### Scenario: Launchctl kickstart failure is surfaced in the TUI status line
- **GIVEN** a tracked LaunchAgent job is installed, enabled, and loaded in `gui/<uid>`
- **WHEN** the user confirms kickstart and `launchctl kickstart gui/<uid>/<Label>` exits non-zero
- **THEN** the manager remains in the TUI and displays the `launchctl` error detail in the status line without crashing or discarding unsaved edits
