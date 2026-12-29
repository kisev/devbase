# Spec Delta

## ADDED Requirements

### Requirement: Private hooks in a prepared linked worktree

On revisions after DevBase 0.4.1, explicit setup with selected hooks MUST support a linked
worktree whose worktree-specific Git configuration selects its own private hooks directory.
It MUST preserve the 0.4.1 POSIX file mode protection and project event selection.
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
- **THEN** a risky unstaged edit stops the protected commit events before prek can alter permissions
- **AND** safe partial commits check the active index, invalid messages fail and a push with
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
