# remote-includes Specification

## Purpose

Define how consuming projects attach DevBase through remote GitHub `Taskfile` and `lefthook`
includes, acquire the selected base on demand for setup, and remain self-describing without a
mandatory local checkout or skill.

## Requirements

### Requirement: Remote Taskfile entrypoint is consumable from GitHub

DevBase MUST publish a remote Taskfile entrypoint that consuming projects can include from the
GitHub repository with `flatten: true`, exposing DevBase setup and maintenance tasks without
requiring a prior local DevBase checkout.

#### Scenario: Consumer includes remote Taskfile from main

- **WHEN** a project root Taskfile includes the documented DevBase remote Taskfile URL on `main`
- **THEN** DevBase tasks such as `dev:setup`, `dev:sync`, `dev:check`, `dev:gates`, and
  `dev:measure` are available in the project task namespace

#### Scenario: Release tag and commit refs are usable

- **WHEN** a consumer uses a release tag or a full commit SHA in the remote include ref instead of
  `main`
- **THEN** the same remote entrypoint is loaded and the setup task resolves that ref for temporary
  base acquisition; commit pinning is not required for adoption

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

### Requirement: Floating main ref updates do not fail checks only because upstream advanced

`dev:check` MUST detect actual managed-file drift while treating updates from the floating `main`
ref as normal pending sync rather than an unconditional lock failure. Provenance may record the
resolved commit/fingerprint diagnostically.

#### Scenario: Upstream advanced on main

- **WHEN** DevBase `main` advances after a project synced from an earlier `main` commit
- **THEN** `dev:check` does not fail solely because the upstream commit advanced; explicit
  `dev:sync` applies new managed content

#### Scenario: Consumer inputs changed while main advanced

- **WHEN** a consumer changes `license.copyright_holder` after sync
- **THEN** `dev:check` MUST report configuration drift even if upstream also changed

### Requirement: Repository and skill are self-describing

Repository guidance MUST document the native Task include, root pre-commit configuration and prek installation, explicit
setup, restoration and update independently of optional skills.

#### Scenario: Agent given only repository URL can integrate

- **WHEN** an agent reads the repository README and guides
- **THEN** it can adopt main, a release tag or a full commit and install hooks without a local checkout

### Requirement: Temporary acquisition respects upstream object format

Remote tasks MUST obtain SHA-1 and SHA-256 sources without configuring Git defaults or changing the consumer
repository format. Setup MUST record the resolved commit in `base_source.commit` and remove temporary sources.

#### Scenario: Clean consumer resolves a named ref

- **WHEN** a SHA-1 consumer requests `main` or a tag from a SHA-256 upstream
- **THEN** setup records the selected revision, check passes and the consumer remains SHA-1

#### Scenario: Explicit commit stays exact

- **WHEN** the raw include requests an older 40- or 64-character commit
- **THEN** acquisition verifies that exact commit before executing its engine or fails without falling back to main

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

### Requirement: Old loaders do not receive the new guarantee

The new protection MUST apply only to entrypoint bytes that carry this contract. An old cached loader invoking a new
runtime MUST NOT be advertised as protected; remote writes from it MUST be refused with migration guidance until
reviewed include bytes, checksum and Task cache are updated.

#### Scenario: Old cached include invokes new engine

- **WHEN** cached old include bytes launch a new engine for remote sync or setup without verified target binding
- **THEN** the engine refuses before writes and directs the operator to the reviewed transition

#### Scenario: Existing manifest restore remains compatible

- **WHEN** an existing manifest is restored with verified include bytes matching its manifest commit, including an
  old 0.2.0 CLI restored by the old loader or a verified local input
- **THEN** restore uses exact manifest provenance, passes no unsupported new flags to the old CLI and writes no tracked
  project files; explicit transition uses a reviewed new sync and locked check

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

- **WHEN** a project has an existing manifest from an earlier revision and upstream advances before `CI=true`
  `dev:sync` runs without the verified pair
- **THEN** sync fails before acquisition and the manifest, managed files and working tree remain byte-for-byte
  unchanged

#### Scenario: Verified self-hosted pair keeps pinned behavior

- **WHEN** CI runs with an exact local checkout, `DEVBASE_TASKFILE` pointing to its `remote/taskfile.yml` and the
  existing include checksum checks
- **THEN** a clean `dev:sync` reports `No changes`, `dev:check` remains usable, drifted `dev:sync` fails without writes,
  and `dev:setup` remains rejected in CI

#### Scenario: Project tasks remain outside the engine guard

- **WHEN** `CI=true` without a verified pair runs a project-owned task that does not invoke DevBase tasks
- **THEN** the project task executes without being blocked by the engine guard, while Task's own include loading is
  not altered by DevBase

#### Scenario: Local non-CI behavior is preserved

- **WHEN** `CI` is unset and a developer runs the normal remote include setup/sync/check flow
- **THEN** the existing local behavior, including explicit setup acquisition and pinned sync semantics supplied by the
  caller, remains unchanged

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
