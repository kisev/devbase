# remote-includes Specification

## Purpose

Define how consuming projects attach DevBase through remote GitHub `Taskfile` and `lefthook`
includes, acquire the selected base on demand for setup, and remain self-describing without a
mandatory local checkout or skill.

## Requirements

### Requirement: Remote Taskfile entrypoint is consumable from GitHub

DevBase MUST publish a remote Taskfile usable through a reviewed GitHub include with flatten:
true. A consumer MUST NOT need a prior DevBase checkout, a .devbase directory or a manifest.

#### Scenario: Consumer includes remote Taskfile from main

- **WHEN** a root Taskfile binds the public DevBase source, exact revision and include checksum
- **THEN** dev:setup, dev:sync, dev:check, dev:gates and dev:measure are available to the project

#### Scenario: Release tag and commit refs are usable

- **WHEN** a maintainer chooses a release tag or branch
- **THEN** adoption uses its reviewed exact commit before remote execution

### Requirement: Setup task acquires the base on demand without persistent checkout

dev:setup MUST use the reviewed source, provision missing defaults at standard paths and support
offline execution without a persistent DevBase checkout. It MUST preserve existing project
settings and invoke native prek installation for selected hooks on prepared checkouts. Setup MUST NOT infer migration
from old project files.

#### Scenario: Clone after main advances

- **WHEN** a fresh clone provisions a previously reviewed commit after main advances
- **THEN** setup uses the original revision without advancing the pin

#### Scenario: Bare and existing projects run gates

- **WHEN** setup finishes for a fresh or existing project using core.gates
- **THEN** project tasks and selected defaults support all three native tiers

#### Scenario: Fresh project setup works without local checkout

- **WHEN** a project has only the required native Task inputs
- **THEN** setup prepares the selected checks and hooks without private project state and removes
  temporary sources

#### Scenario: Repeat setup

- **WHEN** a project has customized native settings and an empty tool cache
- **THEN** setup restores verified inputs at the reviewed revision without replacing those settings

#### Scenario: Network failure fails closed

- **WHEN** the approved source cannot be obtained
- **THEN** setup fails without substituting a different revision

### Requirement: Repository and skill are self-describing

Repository guidance MUST document the native Task include, root pre-commit configuration and prek installation, explicit
setup, restoration and update independently of optional skills.

#### Scenario: Agent given only repository URL can integrate

- **WHEN** an agent reads the repository README and guides
- **THEN** it can adopt main, a release tag or a full commit and install hooks without a local checkout

### Requirement: Temporary acquisition respects upstream object format

Remote tasks MUST obtain SHA-1 and SHA-256 sources without configuring Git defaults or changing the consumer
repository format. Setup MUST verify the reviewed exact commit and remove temporary sources.

#### Scenario: Clean consumer resolves a named ref

- **WHEN** a SHA-1 consumer requests a reviewed commit from a SHA-256 upstream
- **THEN** setup verifies the selected revision, check passes and the consumer remains SHA-1

#### Scenario: Explicit commit stays exact

- **WHEN** the raw include requests an older 40- or 64-character commit
- **THEN** acquisition verifies that exact commit before executing its engine or fails without falling back to main

### Requirement: Remote task source access is independent of hook repository bindings

After include resolution, remote tasks MUST isolate DevBase Git operations from inherited consumer
repository, worktree, common directory, index and object store bindings. Staged input handling MUST
remain with the native hook manager, and selected hooks MUST work offline.

#### Scenario: Hook environment targets the consumer

- **WHEN** a loaded remote task runs setup with Git bindings pointing to a different repository
- **THEN** the reviewed Taskfile identifies the selected DevBase revision and the consumer HEAD and index stay intact

#### Scenario: Project launches Task from a hook

- **WHEN** a project needs to resolve a native Git include from its own hook
- **THEN** both adoption guides MUST show how to isolate the Task invocation before include resolution
  without clearing bindings globally or adding any shared network hook

### Requirement: Integration guidance preserves trust decisions

English and Russian guides MUST identify tool limitations without weakening required gates.

#### Scenario: Task loads a floating include

- **WHEN** callers share a Git cache or pin a checksum on `main`
- **THEN** guidance covers serial invocation and explicit review of changed include bytes independently of sync

#### Scenario: Full SHA-256 reference triggers a finding

- **WHEN** zizmor flags the full 64-character commit in an external `uses:` reference
- **THEN** guidance keeps the complete revision and the finding visible without suppression

### Requirement: Optional isolated Task invocations on Linux

DevBase MUST offer an optional Linux launcher that isolates Git checkout and remote Taskfile caches
before Task reads includes. It MUST preserve Task verification, exit status and the reviewed
source revision, and clean up private caches on success and failure.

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

After setup, `task --offline` MUST support selected checks and any selected tiers and measurements without a
DevBase fetch, including nested invocations. CI MUST select the verified Taskfile before Task parses
its includes. Project-owned tier overrides MUST retain precedence.

#### Scenario: Missing include cache

- **WHEN** a project check invoking Task lacks the required cached include
- **THEN** it exits non-zero without attempting any network access

### Requirement: Private Task caches preserve runtime access

An isolated Linux online check MUST read the same private external runtime as ordinary setup,
verify it against the reviewed revision and digest before execution, and leave the ordinary Task
caches untouched. Both adoption guides MUST explain the risk of mixed ordinary loads.

#### Scenario: Cold check alongside a warm hook

- **WHEN** an isolated online `dev:check` and an offline Task check invoked by a hook run
  concurrently after ordinary setup with a reviewed include
- **THEN** both succeed repeatedly and the offline check performs no remote Git operation

#### Scenario: Invalid external runtime

- **WHEN** the runtime is missing, unsafe or modified after setup
- **THEN** the isolated check fails before execution without fetching or repairing the runtime

### Requirement: Reviewed include digest binds remote entrypoint execution

The trusted root Taskfile MUST bind one reviewed SHA-256 value, `taskfile` and `flatten: true` to the direct
`includes.devbase` entry whose loaded bytes execute the entrypoint. Task verifies the native `checksum` before
include code runs; the entrypoint MUST match that entry's canonical `taskfile` to native `.TASKFILE` and refuse
ambiguous or unproven association, missing/mismatched checksum, fetched include byte mismatch or target mismatch
before candidate execution.

#### Scenario: Task checksum protects the loaded include before commands

- **WHEN** a checked-in root Taskfile uses one anchor digest as `checksum` and the loaded include changes bytes
- **THEN** Task exits with checksum mismatch before any include command runs

#### Scenario: Declared variable without native checksum is insufficient

- **WHEN** a root Taskfile declares an expected digest but omits or mismatches the include checksum
- **THEN** the remote entrypoint refuses before launching the fetched engine and leaves project files unchanged

#### Scenario: Neighbor include cannot lend its checksum to another taskfile

- **WHEN** root `includes.devbase` has a checksum for one source without `flatten: true` while another include
  executes `dev:sync` from a different taskfile, or two includes resolve to the executed taskfile
- **THEN** the entrypoint refuses before candidate execution with no project writes; distinct project includes stay valid

#### Scenario: Fetch mismatch executes no candidate code

- **WHEN** a fetched candidate checkout has a different commit or include digest from the agreed target
- **THEN** the entrypoint exits non-zero without running candidate `scripts/devbase.py` or writing project files

### Requirement: Moving refs use an explicit exact commit for apply

Remote setup and sync MUST take an exact reviewed commit from the root Taskfile. They MUST use
that same target and include checksum throughout acquisition, preview and execution. Local
verified source pairs remain supported.

#### Scenario: Verified temporary local input still works with main

- **WHEN** a local checkout supplies the verified source and matching Taskfile
- **THEN** the exact target is used even when the upstream main branch advances

#### Scenario: Raw SHA binds Task inputs independently of hooks

- **WHEN** a raw SHA URL conflicts with the exact source pin despite a valid include checksum
- **THEN** remote execution fails before any candidate code runs

#### Scenario: Raw SHA requires matching Lefthook ref and checksum

- **WHEN** a raw commit is selected after retiring the old Lefthook remote
- **THEN** the native Task include checksum and exact commit suffice without a second hook binding

#### Scenario: Tag or main moves between plan and apply

- **WHEN** a previously reviewed tag or branch points elsewhere when apply starts
- **THEN** only the reviewed exact commit can be used

#### Scenario: Fresh preview or setup without a target refuses

- **WHEN** a moving reference has no approved full target or the supplied target conflicts with the
  pinned URL
- **THEN** the operation refuses before candidate execution or writes

### Requirement: Old loaders do not receive the new guarantee

Existing pins MUST retain their original contract. Current remote writes MUST refuse an old
unverified loader or incomplete transition. Adopting the new layout MUST require explicit
migration of project choices and review of the new pin, checksum and entrypoints.

#### Scenario: Old cached include invokes new engine

- **WHEN** an old cached loader calls a new runtime without the reviewed binding
- **THEN** the operation fails before writes with transition guidance

#### Scenario: Existing manifest restore remains compatible

- **WHEN** the project stays on its original pinned loader and matching runtime
- **THEN** the old inputs remain untouched and new behavior is not claimed

### Requirement: CI engine tasks require a verified local source pair

When `CI` is set, DevBase Taskfile tasks that invoke the engine MUST require both `DEVBASE_SOURCE` and
`DEVBASE_TASKFILE` as local paths resolving to `<DEVBASE_SOURCE>/remote/taskfile.yml` and to the executed include,
and MUST fail before ref acquisition, runtime cache access, engine launch or writes when the pair is missing,
incomplete or mismatched. Task include loading and project tasks that do not invoke the engine remain outside this
guard.

#### Scenario: Missing, incomplete or mismatched pair fails before engine access

- **WHEN** a DevBase task runs with `CI=true` and either pair variable is absent or the local taskfile path does not
  resolve to the executed include and `<DEVBASE_SOURCE>/remote/taskfile.yml`
- **THEN** the task exits non-zero before fetching a ref, reading the runtime cache, launching the engine or writing
  project files

#### Scenario: E71 sync without a pair cannot rewrite the manifest

- **WHEN** a project pins an earlier revision and upstream advances before `CI=true`
  `dev:sync` runs without the verified pair
- **THEN** sync fails before acquisition and the Taskfile, project settings and working tree remain byte-for-byte
  unchanged

#### Scenario: Verified self-hosted pair keeps pinned behavior

- **WHEN** CI runs with an exact local checkout, `DEVBASE_TASKFILE` pointing to its `remote/taskfile.yml` and the
  existing include checksum checks
- **THEN** a clean `dev:sync` reports `No changes`, `dev:check` remains usable, source mismatch fails without writes,
  and `dev:setup` remains rejected in CI

#### Scenario: Project tasks remain outside the engine guard

- **WHEN** `CI=true` without a verified pair runs a project-owned task that does not invoke DevBase tasks
- **THEN** the project task executes without being blocked by the engine guard, while Task's own include loading is
  not altered by DevBase

#### Scenario: Local non-CI behavior is preserved

- **WHEN** `CI` is unset and a developer runs the normal remote include setup/sync/check flow
- **THEN** explicit setup and sync use the reviewed target and offline checks leave project files untouched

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
