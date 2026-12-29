# Spec Delta

## ADDED Requirements

### Requirement: Native Git hook delivery

On a supporting revision after 0.3.0, a selected hook set MUST use the root
`.pre-commit-config.yaml` accepted by prek and pre-commit. Git MUST invoke the chosen
native installation directly. Supplied hooks MUST work offline with prepared tools and
MUST NOT require a DevBase hook dispatcher, remote hook cache or secondary manager.

#### Scenario: Selected hooks in a prepared checkout

- **WHEN** the project installs with prek and stages matching files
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

## MODIFIED Requirements

### Requirement: Setup task acquires the base on demand without persistent checkout

`dev:setup` MUST obtain the selected ref temporarily for new projects, initialize missing inputs, sync,
populate the external runtime and use native prek installation for selected hooks on prepared checkouts.
Existing thin projects MUST
restore the exact manifest commit without changing project bytes. No checkout, symlink or source path is required.

#### Scenario: Fresh project setup works without local checkout

- **WHEN** a project with a Task include and selected hooks runs setup
- **THEN** checks and installed hooks work offline and the temporary checkout is removed

#### Scenario: Network failure fails closed

- **WHEN** the required revision cannot be obtained
- **THEN** setup fails explicitly without substituting another revision

#### Scenario: Bare and existing projects run gates

- **WHEN** setup completes
- **THEN** gates and all three tiers work with project tasks, mappings and overrides preserved

#### Scenario: Clone after main advances

- **WHEN** setup runs with an empty cache and a manifest pinned to a previous main revision
- **THEN** it restores that revision and only explicit sync follows main

### Requirement: Repository and skill are self-describing

Repository guidance MUST document the native Task include, root pre-commit configuration and prek installation, explicit
setup, restoration and update independently of optional skills.

#### Scenario: Agent given only repository URL can integrate

- **WHEN** an agent reads the repository README and guides
- **THEN** it can adopt main, a release tag or a full commit and install hooks without a local checkout

### Requirement: Remote task source access is independent of hook repository bindings

After include resolution, remote tasks MUST isolate DevBase Git operations from inherited consumer
repository, worktree, common directory, index and object store bindings. Staged input handling MUST
remain with the native hook manager.

#### Scenario: Hook environment targets the consumer

- **WHEN** a loaded remote task runs setup with Git bindings pointing to a different repository
- **THEN** `base_source.commit` records the selected DevBase revision and the consumer HEAD and index stay intact

#### Scenario: Project launches Task from a hook

- **WHEN** a project needs to resolve a native Git include from its own hook
- **THEN** both adoption guides MUST show how to isolate the Task invocation before include resolution
  without clearing bindings globally or adding any shared network hook

### Requirement: Optional isolated Task invocations on Linux

DevBase MUST offer an optional Linux launcher that isolates Git checkout and remote Taskfile caches
before Task reads includes. It MUST preserve Task verification, exit status and the synced
`base_source.commit`, and clean up private caches on success and failure.

#### Scenario: Parallel discovery

- **WHEN** concurrent launcher calls list tasks using the same valid Git include
- **THEN** each lists the included tasks without modifying shared caches or leaving private caches

#### Scenario: Rejected include

- **WHEN** downloaded bytes differ from the pinned checksum
- **THEN** Task fails before executing commands and the launcher returns the failure and removes its caches

#### Scenario: Offline invocation

- **WHEN** the launcher receives `--offline` with an empty private cache and a required remote include
- **THEN** it fails without downloading the include or disturbing the ordinary Task cache

### Requirement: Offline dispatch is revision-bound

After setup, `task --offline` MUST support selected checks, gates, measurement and tiers without a
DevBase fetch, including nested invocations. CI MUST select the verified Taskfile before Task parses
its includes. Project-owned tier overrides MUST retain precedence.

#### Scenario: Missing include cache

- **WHEN** a configured push task lacks its required offline Task include
- **THEN** it exits non-zero without attempting any network access

### Requirement: Private Task caches preserve runtime access

An isolated Linux online check MUST read the same private external runtime as ordinary setup,
verify it against the synced revision and digest before execution, and leave the ordinary Task
caches untouched. Both adoption guides MUST explain the risk of mixed ordinary loads.

#### Scenario: Cold check alongside a warm hook

- **WHEN** an isolated online `dev:check` and a normal offline push task run
  concurrently after ordinary setup with a reviewed include
- **THEN** both succeed repeatedly and the hook performs no remote Git operation

#### Scenario: Invalid external runtime

- **WHEN** the runtime is missing, unsafe or modified after setup
- **THEN** the isolated check fails before execution without fetching or repairing the runtime

### Requirement: Moving refs use an explicit exact commit for apply

Remote apply and fresh adoption through a moving Git ref MUST use an explicitly supplied full target commit, and
MUST NOT resolve the moving ref again for preview, setup or apply. Raw SHA includes MUST use the exact URL commit
and a verified Task include checksum. Verified local
checkout pairs remain accepted without a persistent checkout.

#### Scenario: Tag or main moves between plan and apply

- **WHEN** a selected branch or tag moves after a plan, including to a commit with identical include bytes
- **THEN** apply fetches only the agreed commit (or fails if unavailable), and never silently applies the moved commit

#### Scenario: Fresh preview or setup without a target refuses

- **WHEN** a fresh project has no manifest and preview, sync or setup omits an explicit target commit
- **THEN** the entrypoint refuses before fetching or launching candidate code and writes no project files

#### Scenario: Raw SHA requires matching Lefthook ref and checksum

- **WHEN** a project migrates from a revision that coupled a raw SHA to a Lefthook remote
- **THEN** the Task source commit and checksum remain mandatory after removing that remote

#### Scenario: Raw SHA binds Task inputs independently of hooks

- **WHEN** a raw SHA URL differs from the requested commit despite a valid include checksum
- **THEN** remote apply refuses before candidate execution

#### Scenario: Verified temporary local input still works with main

- **WHEN** a project keeps the default main include and supplies a pre-verified local pair matching the reviewed digest
- **THEN** offline check and pinned CI input operate without requiring a persistent DevBase checkout

## REMOVED Requirements

### Requirement: Remote lefthook entrypoint respects selected components

**Reason**: Shared hook remotes and their cache no longer supply jobs.

**Migration**: Deliver the selected root configuration and use native prek installation.

### Requirement: Shared Lefthook remote cache uses native ref encoding

**Reason**: Shared hook remotes and their cache no longer supply jobs.

**Migration**: Deliver the selected root configuration and use native prek installation.

### Requirement: Unsupported ref forms refuse before shared writes

**Reason**: Shared hook remotes and their cache no longer supply jobs.

**Migration**: Deliver the selected root configuration and use native prek installation.

### Requirement: Native-ref setup works through real Git hooks and staged execution

**Reason**: Shared hook remotes and their cache no longer supply jobs.

**Migration**: Deliver the selected root configuration and use native prek installation.

### Requirement: Git wrapper inventory matches effective Lefthook configuration

**Reason**: Native Git events replace the DevBase launcher and its dispatcher.

**Migration**: Use declared stages, native diagnostics and explicit push settings.

### Requirement: Native hook execution preserves Git inputs

**Reason**: Native Git events replace the DevBase launcher and its dispatcher.

**Migration**: Use declared stages, native diagnostics and explicit push settings.

### Requirement: Verbose hook inspection

**Reason**: Native Git events replace the DevBase launcher and its dispatcher.

**Migration**: Use declared stages, native diagnostics and explicit push settings.

### Requirement: Simple unconditional pre-push entries run on every push

**Reason**: Native Git events replace the DevBase launcher and its dispatcher.

**Migration**: Use declared stages, native diagnostics and explicit push settings.

### Requirement: Shared hook migration protects existing installations

**Reason**: DevBase no longer coordinates shared hook installations.

**Migration**: Review existing hooks and choose a supported native installation scope.

### Requirement: Actionable shared setup refusals

**Reason**: DevBase no longer coordinates shared hook installations.

**Migration**: Review existing hooks and choose a supported native installation scope.

### Requirement: Shared setup requires a single link for each input

**Reason**: DevBase no longer coordinates shared hook installations.

**Migration**: Review existing hooks and choose a supported native installation scope.

### Requirement: Shared setup verifies every affected worktree before writing

**Reason**: DevBase no longer coordinates shared hook installations.

**Migration**: Review existing hooks and choose a supported native installation scope.

### Requirement: Pre-commit checks the active index before file filtering

**Reason**: The hook manager now handles partial staging.

**Migration**: Use native staging behavior and separate worktrees for concurrent edits.

### Requirement: Active stock hooks have verified backups before replacement

**Reason**: Automated replacement of stock hooks is retired.

**Migration**: Review and retire the prior installation explicitly before installing prek.

### Requirement: Replacement preserves a continuous active hook path

**Reason**: Automated replacement of stock hooks is retired.

**Migration**: Review and retire the prior installation explicitly before installing prek.

### Requirement: Replacement requires a verified local filesystem

**Reason**: Automated replacement of stock hooks is retired.

**Migration**: Review and retire the prior installation explicitly before installing prek.

### Requirement: Approved replacement requires a stopped-Git maintenance window

**Reason**: Automated replacement of stock hooks is retired.

**Migration**: Review and retire the prior installation explicitly before installing prek.

### Requirement: Migration accepts only the verified trusted stock binary path

**Reason**: Automated replacement of stock hooks is retired.

**Migration**: Review and retire the prior installation explicitly before installing prek.

### Requirement: Concurrent or foreign files are never overwritten

**Reason**: Automated replacement of stock hooks is retired.

**Migration**: Review and retire the prior installation explicitly before installing prek.

### Requirement: Failed switching preserves decisions for safe retry

**Reason**: Automated replacement of stock hooks is retired.

**Migration**: Review and retire the prior installation explicitly before installing prek.

### Requirement: Replacement guarantees are limited to one path and cooperating writers

**Reason**: Automated replacement of stock hooks is retired.

**Migration**: Review and retire the prior installation explicitly before installing prek.
