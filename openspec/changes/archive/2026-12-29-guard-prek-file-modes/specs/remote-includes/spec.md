# Spec Delta

## MODIFIED Requirements

### Requirement: Native Git hook delivery

On a supporting revision after 0.3.0, a selected hook set MUST use the root
`.pre-commit-config.yaml` accepted by prek and pre-commit. Git MUST invoke the native
installation. For POSIX installations upgrading from DevBase 0.4.0 with prek 0.6.2,
`task dev:setup` MUST include the temporary file mode check before prek can hide local edits
during a commit. Supplied hooks MUST work offline with prepared tools and MUST NOT
require a DevBase hook dispatcher, remote hook cache or secondary manager.

#### Scenario: Selected hooks in a prepared checkout

- **WHEN** the project installs with prek and stages matching files without a file mode risk
- **THEN** selected checks run without fetching code, unselected jobs stay absent and failures block Git
- **AND** ordinary staged linting works with the root config and tools alone

#### Scenario: A previous manager is active

- **WHEN** a project upgrades from a DevBase wrapper, stock Lefthook or a custom hook
- **THEN** the guide requires reviewing active hooks and preserving project checks before switching
- **AND** the installation instructions require a prepared checkout before invoking the native installer
- **AND** they warn that installing over existing hooks may move or chain them and duplicate execution
- **AND** DevBase supplies no forced install, custom migration or hook repair

#### Scenario: Optional hook types

- **WHEN** a project chooses commit-msg or pre-push alongside pre-commit
- **THEN** the declared event types are installed through the native manager
- **AND** projects without these choices gain no mandatory extra events

#### Scenario: Activate protection through setup

- **WHEN** a prepared POSIX checkout with selected hooks runs setup for the first time or repeats it
  after updating from 0.4.0
- **THEN** the installed pre-commit and any selected commit-msg hook check file mode safety before prek
- **AND** each safe event reaches prek once with the original arguments, input and active Git index
- **AND** the project hook configuration and event selection are preserved on repeat setup

#### Scenario: Limits of activation

- **WHEN** the project only updates its pin, runs sync or check, uses CI or selects no hooks
- **THEN** these actions do not install or replace hooks
- **AND** the guide explains that existing installations and direct `prek run` commands remain unprotected

#### Scenario: Unrelated events remain independent

- **WHEN** a configured pre-push hook receives ref updates while the worktree has unstaged edits
- **THEN** the commit-specific refusal does not block the event or consume its input
- **AND** the existing push check runs once and its failure still blocks the push
