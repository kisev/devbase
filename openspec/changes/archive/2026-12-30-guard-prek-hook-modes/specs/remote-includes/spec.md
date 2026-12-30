# Spec Delta

## MODIFIED Requirements

### Requirement: Native Git hook delivery

Selected hooks MUST use the root `.pre-commit-config.yaml` accepted by prek and pre-commit.
Git MUST invoke the native installation. After DevBase 0.4.2, POSIX `task dev:setup`
MUST protect every selected Git event before prek 0.6.2 can hide local edits.
Safe events MUST retain native triggers, input and status. Supplied hooks MUST work
offline with prepared tools without a DevBase dispatcher, remote hook cache or secondary manager.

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
  after updating from 0.4.2
- **THEN** all installed hook types check file mode safety before invoking prek
- **AND** each safe event reaches prek once with the original arguments, input and active Git index
- **AND** the project hook configuration and event selection are preserved on repeat setup

#### Scenario: Limits of activation

- **WHEN** the project only updates its pin, runs sync or check, uses CI or selects no hooks
- **THEN** these actions do not install or replace hooks
- **AND** the guide explains that existing installations need setup again and direct `prek run` bypasses protection

#### Scenario: Unrelated events remain independent

- **WHEN** a configured pre-push hook receives a branch update with an outgoing commit
  and the unstaged edits pass inspection
- **THEN** the guard leaves push input intact and invokes prek once
- **AND** an unconditional project check runs once and its failure blocks the push

#### Scenario: Push with outgoing commits

- **WHEN** a safe push to a named remote includes a new ordinary or empty commit,
  including a push that also deletes another branch
- **THEN** prek runs the configured unconditional verification job once for the push
- **AND** a failure leaves the remote refs unchanged

#### Scenario: Native skips and release checks

- **WHEN** a safe push to a named remote with current tracking refs only deletes branches
  or tags, creates a branch at a known published commit, or has no updates
- **THEN** no additional verification run is required and DevBase does not force one
- **AND** the guide distinguishes native skips from successful test results and requires
  a successful full check of the exact release revision before publication

### Requirement: Private hooks in a prepared linked worktree

On revisions after DevBase 0.4.1, explicit setup with selected hooks MUST support a linked
worktree whose worktree-specific Git configuration selects its own private hooks directory.
It MUST preserve the POSIX mode check for every installed event and project event selection.
Private installation MUST leave shared hooks, sibling worktrees and Git configuration intact.
A failed private installation MUST NOT fall back to shared hooks.

#### Scenario: Main and linked worktrees use different hooks

- **WHEN** a linked worktree has an absolute worktree-specific `core.hooksPath` pointing
  to the hooks directory inside its own Git directory and setup runs twice
- **THEN** the selected hooks run once per applicable event in that worktree on Git 2.53.0
  and on Git versions supporting native worktree registration
- **AND** the main checkout continues to run its original hooks and the project configuration
  and staged entries are preserved

#### Scenario: Private installation retains protection and project checks

- **WHEN** an isolated installation handles pre-commit, commit-msg and pre-push
- **THEN** a risky unstaged edit stops all three events before prek can alter permissions
- **AND** safe partial commits check the active index, invalid messages fail and a safe push with
  an outgoing commit passes through the existing push check with its input and failure status intact

#### Scenario: Unsafe or incompatible private destination

- **WHEN** a requested private destination redirects to a shared directory, conflicts with
  Git's effective path or is rejected by the native installer
- **THEN** setup fails visibly without forcing installation, redirecting to another destination
  or removing existing registrations

#### Scenario: Existing installation rules remain in force

- **WHEN** the current checkout is the main checkout, an independent clone or a linked
  worktree with no worktree-specific hook path
- **THEN** setup retains native installation behavior and reports unsupported configurations
  without retrying in shared scope
- **AND** sync, checks, CI and setup without selected hooks do not install hooks
