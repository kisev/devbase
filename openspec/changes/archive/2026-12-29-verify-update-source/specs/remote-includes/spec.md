# remote-includes

## ADDED Requirements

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
