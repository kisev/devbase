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

### Requirement: Remote lefthook entrypoint respects selected components

DevBase MUST supply shared Lefthook jobs through native `remotes` with automatic acquisition disabled.
The installed Git hook MUST verify required runtime and remote inputs before launching Lefthook and
propagate failures. Project jobs and linked worktrees MUST remain supported.

#### Scenario: Selected component hooks run and unselected hooks skip

- **WHEN** staged files match selected and unselected components
- **THEN** only selected jobs run and any configuration, launcher or selected tool error blocks commit

#### Scenario: Core lefthook exclusion is respected

- **WHEN** `core.lefthook` is excluded
- **THEN** core hook jobs skip and independent selected jobs still run

#### Scenario: Remote input loss

- **WHEN** a required remote is missing or changed in a linked worktree, even on an empty commit
- **THEN** the installed hook blocks before Lefthook without attempting a fetch or running changed jobs

### Requirement: Setup task acquires the base on demand without persistent checkout

`dev:setup` MUST obtain the selected ref temporarily for new projects, initialize missing inputs, sync,
populate the external runtime and install shared Git hooks. Existing thin projects MUST restore the exact
manifest commit without changing project bytes. No checkout, symlink or source path is required.

#### Scenario: Fresh project setup works without local checkout

- **WHEN** a project with native Task and Lefthook entrypoints runs setup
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

Repository guidance MUST document the native Task include, local offline Lefthook entrypoint, explicit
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
repository, worktree, common directory, index and object store bindings. Shared staged hooks MUST
retain their original index and remain offline.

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
- **THEN** it fails without downloading the include or disturbing the ordinary offline hook cache

### Requirement: Offline dispatch is revision-bound

After setup, `task --offline` MUST support selected checks, gates, measurement and tiers without a
DevBase fetch, including nested invocations. CI MUST select the verified Taskfile before Task parses
its includes. Project-owned tier overrides MUST retain precedence.

#### Scenario: Missing include cache

- **WHEN** an installed shared hook lacks the required Task include
- **THEN** it exits non-zero without attempting any network access

### Requirement: Private Task caches preserve runtime access

An isolated Linux online check MUST read the same private external runtime as ordinary setup,
verify it against the synced revision and digest before execution, and leave the ordinary Task
caches untouched. Both adoption guides MUST explain the risk of mixed ordinary loads.

#### Scenario: Cold check alongside a warm hook

- **WHEN** an isolated online `dev:check` and ordinary `task --offline dev:hook-check` run
  concurrently after ordinary setup with a reviewed include
- **THEN** both succeed repeatedly and the hook performs no remote Git operation

#### Scenario: Invalid external runtime

- **WHEN** the runtime is missing, unsafe or modified after setup
- **THEN** the isolated check fails before execution without fetching or repairing the runtime

### Requirement: Git wrapper inventory matches effective Lefthook configuration

`dev:setup` MUST install executable pre-commit and each configured commit-msg and pre-push
wrapper. Offline `dev:hook-check` MUST verify the actual Git paths, exact contents and executable
status without writing, using the runtime bound to the synced `base_source.commit`.

#### Scenario: Clean clone

- **WHEN** a clone with all three groups runs setup twice
- **THEN** Git can invoke all three and the second installation preserves their contents

#### Scenario: Invalid installation

- **WHEN** a required wrapper is absent, changed, linked or non-executable
- **THEN** offline verification fails and identifies the path without repairing it

### Requirement: Native hook execution preserves Git inputs

Installed hooks MUST verify offline prerequisites before project execution, preserve Git arguments,
stdin and active index, run each eligible project and personal job once and propagate failure.
Recursive entry and disabled launchers MUST fail explicitly.

#### Scenario: Commit checks

- **WHEN** Git runs pre-commit with an empty or alternate index
- **THEN** preflight blocks missing runtime and staged jobs use the active index when ready

#### Scenario: Message validation

- **WHEN** Git passes a message path containing spaces
- **THEN** the configured job sees that path and a rejected message blocks the commit

#### Scenario: Push verification

- **WHEN** Git supplies remote arguments and ref updates to pre-push
- **THEN** the project receives those inputs and a failing verification task blocks after one run

### Requirement: Shared hook migration protects existing installations

Setup MUST support preview and explicit approval for migrating proven stock Lefthook wrappers.
It MUST preserve unknown hooks, unrelated files and conflicting launchers, diagnose conflicts
and protect incompatible sibling worktrees.

#### Scenario: Reviewed transition

- **WHEN** compatible linked worktrees share stock wrappers
- **THEN** preview leaves them intact and approved setup yields working hooks in both worktrees

#### Scenario: Unsafe transition

- **WHEN** a hook is customized, a launcher conflicts or a sibling cannot use the new entrypoints
- **THEN** setup reports the conflict without replacing shared hooks or the conflicting launcher

### Requirement: Actionable shared setup refusals

After sync, setup MUST identify the conflicting path, preserve unknown wrappers even with approval,
and recommend owner review or an independent clone without printing hook contents.

#### Scenario: Unknown wrapper

- **WHEN** a configured executable differs from both reviewed variants during preview or approval
- **THEN** setup explains that approval cannot replace it and preserves all wrappers

#### Scenario: Incompatible linked trees

- **WHEN** a shared input is missing, different or linked on either side or an old remote checkout exists
- **THEN** setup refuses migration and identifies the incompatible input or checkout

### Requirement: Pre-commit checks the active index before file filtering

The installed pre-commit launcher and `dev:staged` MUST inspect non-deleted staged
destinations before Lefthook filters them. They MUST fail with each missing path.
They MUST preserve offline preflight, alternate indexes, project jobs, explicit
`stage_fixed` behavior and linked worktree identity. Read-only validation MUST leave
the user's index and working files intact on success and failure.

#### Scenario: Mixed destinations

- **WHEN** an index includes a rename with spaces, missing working copies and a deletion
- **THEN** each missing destination is reported and the deletion needs no working copy

#### Scenario: Empty or unborn branch

- **WHEN** an unborn repository stages a file before its first commit
- **THEN** shared and project readers receive indexed content without a stash
- **AND** an empty commit still requires the synced runtime

#### Scenario: Linked worktree and recovery

- **WHEN** a linked worktree uses a separate active index and a job fails
- **THEN** both indexes and the original edits survive and a corrected retry succeeds

### Requirement: Verbose hook inspection

After sync, DevBase MUST isolate `LEFTHOOK_VERBOSE` only for machine-readable configuration
inspection. It MUST preserve job diagnostics, staged checks and failure propagation.

#### Scenario: Verbose and ordinary hooks

- **WHEN** running the installed hook with verbosity enabled or absent on empty and valid indexes
- **THEN** inspection succeeds and project jobs inherit the requested verbosity

#### Scenario: Invalid staged input

- **WHEN** a staged file fails a shared check with verbosity enabled
- **THEN** Git rejects the hook and the check diagnostic remains visible

#### Scenario: Invalid configuration output

- **WHEN** dump fails or returns malformed or non-object JSON
- **THEN** inspection fails before jobs, identifies Lefthook and never echoes the raw dump

### Requirement: Shared setup requires a single link for each input

After sync from `9953931`, setup MUST require regular files with exactly one
link for `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml` and
`.devbase/manifest.json` in both the initiating and adjacent worktrees.

#### Scenario: An alias has matching bytes

- **WHEN** either side contains a hard-linked input
- **THEN** ordinary setup, preview and approval MUST name the path and refuse
  before recommending migration, moving hooks or changing their bytes or modes

#### Scenario: Independent files

- **WHEN** both sides have identical single-link files and reviewed stock wrappers
- **THEN** preview and authorized migration MUST still succeed

### Requirement: Simple unconditional pre-push entries run on every push

DevBase MUST force a pre-push group only when the effective merged Lefthook dump shows that the whole group consists
of simple unconditional `commands` and/or `jobs` using only allowlisted non-filtering options and no file templates.
Any filter, condition, unknown option or personal addition outside that shape MUST keep native selection.

#### Scenario: Equivalent commands and jobs on empty and real pushes

- **WHEN** a project configures an equivalent simple unconditional `commands` or `jobs` pre-push group and pushes
  with empty stdin, matching upstream, a new branch, an empty commit ahead, multiple refs or a deletion
- **THEN** the configured entry runs exactly once per push, receives the original arguments and stdin with its final
  line feed, preserves order and multiplicity, and a body exit code 42 rejects the push while 0 allows it

#### Scenario: Native filters and exclusions are preserved

- **WHEN** the effective pre-push group contains a filtered or personal filtered entry, or `LEFTHOOK_EXCLUDE` matches
  an entry name or tag
- **THEN** the group is not forced when filtered, the unmatched `glob` runs zero times, the matching `glob` runs
  once, exclusions remain honored, and no group or LFS invocation is repeated

#### Scenario: Boundaries stay fail-closed on the effective dump

- **WHEN** the effective merged dump contains a conditional option, one of the four Lefthook file-template substrings
  `{files}`, `{all_files}`, `{staged_files}` or `{push_files}`, group-level tag selection or another visible key
  outside the allowlist
- **THEN** DevBase keeps native Lefthook selection instead of widening `--force`, and wrapper bytes and installation
  checks remain unchanged
- **WHEN** a field is absent from the effective merged dump because Lefthook itself drops it
- **THEN** that field is not a classification boundary; the decision and actual dispatch are verified independently

### Requirement: Shared setup verifies every affected worktree before writing

DevBase MUST verify all affected worktrees before writing a shared launcher or wrapper and MUST repeat verification
under the shared setup lock. It MUST refuse incompatible or unresolved state with exact path, origin/scope and reason
without changing shared files.

#### Scenario: Personal group mismatch

- **WHEN** one worktree's personal Lefthook configuration adds a pre-push group and another worktree does not
- **THEN** setup refuses before creating or replacing the shared launcher or wrapper, names the tree and group
  difference, and leaves all shared files unchanged

#### Scenario: Shared relative hooks path in linked tree

- **WHEN** a shared relative `core.hooksPath` resolves to the initiating tree's hooks but fails or resolves elsewhere
  in a linked worktree
- **THEN** setup refuses before shared writes, names the linked tree, actual path or resolution error and the
  `core.hooksPath` origin/scope, and hook-check does not report success

#### Scenario: Extra known wrapper and user events

- **WHEN** a known DevBase or stock wrapper exists for a group no affected tree configures, or a user hook exists for
  an unmanaged event
- **THEN** setup and hook-check refuse the extra known wrapper with its path and reason, never delete foreign files,
  and compatible setup preserves user hooks and repeated shared bytes

#### Scenario: Race and compatible singles

- **WHEN** compatibility changes between early verification and lock acquisition, or a single compatible project
  runs setup twice
- **THEN** the under-lock check refuses with zero shared changes for the race, while the compatible repeat preserves
  bytes and modes

#### Scenario: Inventory isolation and mandatory dispatchers

- **WHEN** inventory runs with empty/relative `PATH` or ambient `LEFTHOOK_CONFIG`, or personal/shared settings use
  `exclude_tags` to suppress `devbase-guard`, `devbase-staged`, `devbase-runtime` or a selected nested staged job
- **THEN** no sibling tool directory or job is used, overrides and suppression are refused before shared writes and
  from staged/check paths, while project-only exclusions still allow real mandatory dispatch

#### Scenario: Verified staged snapshots and unique object identities

- **WHEN** hook-check runs from an internal staged snapshot or alternate index, an ordinary copied `.git` tree exists,
  or two registered worktrees share an actual Git directory or index by path or existing device/inode
- **THEN** only the privately marked internal snapshot performs real single/linked checks preserving the original
  index and wrappers, while unregistered copies and duplicate actual identities are refused even with missing indexes
  before the first commit

#### Scenario: Managed hook files and foreign events

- **WHEN** a managed event path is a symlink, an extra known managed wrapper is large, or foreign files and a configured
  stock `post-commit` wrapper exist
- **THEN** reads stay bounded to managed events without following links, foreign events and files are preserved, and
  stock `post-commit` configured in effective dumps is not rejected

### Requirement: Active stock hooks have verified backups before replacement

Before replacing an active stock Lefthook wrapper, DevBase MUST save a separate copy of every old wrapper with
its exact bytes and permission mode, verify each copy, and keep those backups after success or failure. It MUST NOT
move or remove the active path to create a backup.

#### Scenario: Backups complete before the first switch

- **WHEN** approved migration starts with stock `pre-commit`, `commit-msg` and `pre-push` wrappers
- **THEN** three verified backup files retain each old wrapper's bytes and mode before any wrapper path changes,
  and every old wrapper path remains executable at its original location

#### Scenario: Interruption during switching

- **WHEN** the process exits with status 79 immediately before or after each wrapper replacement
- **THEN** every previously active hook path still exists and is executable with exact old or verified new bytes,
  and the backup files retain the exact original bytes and modes

### Requirement: Replacement preserves a continuous active hook path

Approved migration MUST publish a fully written and verified new wrapper from the same hooks directory using one
atomic replacement of the active path. It MUST require a regular executable target and hooks directory owned by the
current user without group or other write permission, plus the existing shared setup lock. It MUST refuse before
replacement when ownership, mode, target identity or platform guarantees are absent.

#### Scenario: Approved migration with safe target

- **WHEN** preview has been reviewed, cooperating setup owns the shared lock, and the target still has the verified
  stock bytes, ownership and owner-only write modes
- **THEN** the active wrapper changes atomically to the verified DevBase bytes without a missing-path interval

#### Scenario: Unsafe target or platform

- **WHEN** the hook or hooks directory is linked, writable by group or other users or has another owner, the hook is
  multiply linked, or Linux x86-64 is not the current platform
- **THEN** setup refuses before replacing or backing up wrappers, leaves all paths, bytes and modes intact and
  changes no file modes

#### Scenario: Ordinary setup without replacement

- **WHEN** setup only checks current wrappers or installs missing hooks and no active stock wrapper is replaced
- **THEN** it does not require maintenance confirmation and preserves existing wrapper bytes and modes

### Requirement: Replacement requires a verified local filesystem

Before backup or replacement, DevBase MUST inspect the actual filesystem of the hooks directory and accept only the
tested local filesystem types on Linux x86-64. It MUST refuse network, overlay, unknown or ambiguous filesystems
before changing hooks.

#### Scenario: Verified tmpfs or ext4-family hooks directory

- **WHEN** the hooks directory is on tested local tmpfs or ext4-family storage with safe ownership and modes
- **THEN** replacement performs one complete same-directory atomic wrapper switch on that filesystem

#### Scenario: Network, overlay or unknown filesystem

- **WHEN** the actual hooks directory is on a network, overlay, unknown or ambiguous filesystem
- **THEN** setup refuses before backup or replacement and leaves hooks, modes and lock unchanged

### Requirement: Approved replacement requires a stopped-Git maintenance window

Approved migration MUST require explicit operator confirmation, in addition to preview and approval, that every
affected worktree owner stopped all Git operations for the maintenance window.

#### Scenario: Confirmed window replaces active hooks

- **WHEN** preview has been reviewed and approval includes explicit confirmation that all owners stopped Git
  operations
- **THEN** setup may replace verified stock wrappers using verified backups and atomic per-path switches

#### Scenario: Approval without confirmation

- **WHEN** approval would replace an active stock hook but confirmation that all owners stopped Git operations is
  absent or incorrect
- **THEN** setup refuses before backup or replacement and leaves every hook path, byte and mode unchanged

### Requirement: Migration accepts only the verified trusted stock binary path

DevBase MUST migrate only exact stock wrapper bytes whose two embedded binary paths equal the independently resolved
path of the trusted pinned Lefthook 2.3.3 binary verified by version. It MUST NOT execute, open or resolve a binary
path taken from the inspected wrapper. Unconfirmed paths MUST be preserved and refused with a reason.

#### Scenario: Custom embedded binary path

- **WHEN** a stock-looking wrapper replaces both embedded binary paths with another path that preserves the
  normalized stock digest
- **THEN** migration refuses with the wrapper path, leaves its bytes and mode unchanged and creates no backup or
  lock, while ordinary pinned stock migration still succeeds

#### Scenario: Unconfigured extra known wrapper detection

- **WHEN** an extra known stock or DevBase wrapper exists for an unconfigured managed event
- **THEN** shared compatibility still diagnoses and refuses it without deleting the foreign file

### Requirement: Concurrent or foreign files are never overwritten

DevBase MUST preserve a foreign file that appears where an expected hook was missing or changed during migration.
Initial publication of a missing hook MUST NOT replace an existing path, and replacement MUST stop when the target
identity or bytes no longer match the verified stock wrapper.

#### Scenario: Foreign hook appears before initial publication

- **WHEN** another file appears at a missing expected hook path before DevBase publishes its wrapper
- **THEN** DevBase refuses with that path and preserves the foreign bytes and mode

#### Scenario: Target changes before replacement

- **WHEN** the stock hook is changed or replaced after its backup and before its switch
- **THEN** DevBase does not replace or delete that path and reports its state for owner review

### Requirement: Failed switching preserves decisions for safe retry

A failure after backup or replacement begins, including an ordinary exception, MUST retain the shared setup lock and
report its path and owner verification procedure. Preflight refusal before migration begins MUST leave no new lock.
Repeat MUST refuse while the lock remains and MUST NOT reclaim it by PID, age or automatic recovery.

#### Scenario: I/O error after first wrapper switch

- **WHEN** the second replacement fails with an I/O error after the first wrapper changed and backups exist
- **THEN** the lock remains with its path and owner review steps, wrappers retain exact new, old, old bytes and modes,
  backups stay intact, and repeat refuses until an owner verifies no installer or Git operation is active and removes
  the empty lock explicitly

#### Scenario: Retry after owner verification

- **WHEN** an interrupted migration leaves mixed exact old and new wrappers plus the existing lock, and an owner
  later removes that lock without removing other files
- **THEN** repeat approval refuses under the lock, then after lock removal completes only remaining stock switches
  or refuses any unknown target while retaining every backup and foreign file

### Requirement: Replacement guarantees are limited to one path and cooperating writers

DevBase MUST NOT claim atomicity for a multi-hook set, protection from arbitrary non-cooperating writers, or
support for unverified platforms and filesystems. A mixed old/new set during recovery MUST remain explicitly allowed
until whole-install recovery is designed separately.

#### Scenario: Crashing between wrapper switches

- **WHEN** an interrupted migration has switched one hook but not the others
- **THEN** each hook path remains independently executable with old or new verified bytes while DevBase reports no
  whole-set atomicity guarantee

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
MUST NOT resolve the moving ref again for preview, setup or apply. Raw SHA includes MUST use the exact URL commit,
verified checksum and exactly one matching Lefthook remote with canonical URL, ref and configs. Verified local
checkout pairs remain accepted without a persistent checkout.

#### Scenario: Tag or main moves between plan and apply

- **WHEN** a selected branch or tag moves after a plan, including to a commit with identical include bytes
- **THEN** apply fetches only the agreed commit (or fails if unavailable), and never silently applies the moved commit

#### Scenario: Fresh preview or setup without a target refuses

- **WHEN** a fresh project has no manifest and preview, sync or setup omits an explicit target commit
- **THEN** the entrypoint refuses before fetching or launching candidate code and writes no project files

#### Scenario: Raw SHA requires matching Lefthook ref and checksum

- **WHEN** a raw SHA URL has a verified include checksum but Lefthook points to another ref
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

### Requirement: Shared Lefthook remote cache uses native ref encoding

DevBase MUST place and verify its shared Lefthook remote launcher at the cache key computed by native Lefthook 2.3.3:
`<repository-base>-<ref with every '-' replaced by '-->`. The DevBase repository base is `devbase`. The check MUST use
the native key for setup, hook, hook-check, staged execution and shared-worktree compatibility, and MUST NOT rely on a
legacy single-hyphen path such as `devbase-test-ref` for a ref that natively encodes to `devbase-test--ref`.

#### Scenario: Hyphenated ref uses the native doubled-hyphen key

- **WHEN** a project installs or checks DevBase hooks for ref `test-ref`
- **THEN** the launcher is written and verified at `info/lefthook-remotes/devbase-test--ref/remote/lefthook.yml` and the
  legacy `devbase-test-ref` path is neither read nor written

#### Scenario: Existing ref forms keep their native path

- **WHEN** a project uses `main`, `0.2.0`, or a full 40- or 64-character commit SHA
- **THEN** its DevBase launcher path remains `devbase-main`, `devbase-0.2.0`, or `devbase-<sha>` respectively

#### Scenario: Dots, underscores and repeated hyphens are encoded natively

- **WHEN** a supported ref contains dots, underscores or repeated hyphens, for example `a-b_c.d` or `123--x`
- **THEN** each hyphen is doubled while other supported characters stay unchanged, producing `devbase-a--b_c.d` or
  `devbase-123----x`

### Requirement: Unsupported ref forms refuse before shared writes

DevBase MUST reject a non-empty ref outside its verified acceptable grammar (`[a-zA-Z0-9_][a-zA-Z0-9._-]*`) before
acquiring the setup lock or writing shared hook wrappers, backup directories, remote cache files or launcher bytes.
Existing hooks and foreign files at unrelated or legacy paths MUST remain untouched.

#### Scenario: Path-like and malformed refs fail closed

- **WHEN** hook setup, hook-check or staged execution receives an unsupported ref such as `../main`, `a/b`, `-main`,
  `.main` or a ref containing whitespace
- **THEN** the command fails with an invalid-ref diagnostic and leaves the hooks directory, shared Lefthook cache,
  launcher and lock state unchanged

#### Scenario: A wrong legacy cache path is ignored

- **WHEN** a decoy launcher exists at `devbase-test-ref` while the project uses `test-ref`
- **THEN** setup writes and verifies the native `devbase-test--ref` launcher, leaves the decoy unchanged, and native
  `lefthook dump` loads jobs only from the native path

### Requirement: Native-ref setup works through real Git hooks and staged execution

For a hyphenated ref such as `test-ref`, a disposable project using the real installed Git hooks MUST complete setup,
resolve the DevBase remote jobs in native `lefthook dump`, pass `dev:hook-check`, and run the staged hook path
successfully on a staged file.

#### Scenario: Real setup, dump, hook-check and staged succeed for test-ref

- **WHEN** a disposable project configured for `test-ref` runs `dev:setup`, native `lefthook dump --format json`,
  `task --offline dev:hook-check`, and `task --offline dev:staged` with a staged file
- **THEN** setup publishes the native launcher, dump shows the DevBase remote jobs, hook-check exits zero and staged
  exits zero after running the project hook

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
