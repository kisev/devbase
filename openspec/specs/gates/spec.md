# gates Specification

## Purpose

Defines the shared verification tiers and commit-hook rules so projects move heavy checks out of the inner loop without
weakening the checks required before merge.

## Requirements

### Requirement: Verification is partitioned into three tiers

The three-tier layout MUST be optional. Tier placements across components apply when
`core.gates` is selected. Then `fast`, `pre-push` and `full` MUST preserve required coverage
and `full` MUST include every pre-merge check. Only pre-push and full schedule the selected
license report. Without tiers it remains directly callable. Findings and scanner errors
MUST NOT block verification or publication.

#### Scenario: Heavy check moves to full tier

- **WHEN** a tiered project moves browser E2E, site build or the heavy license policy check into `pre-push`/`full`
- **THEN** `fast` stays shorter and `full` still runs every previously required check

#### Scenario: Dropping a required check is rejected

- **WHEN** an adopted tier mapping omits a check that existed in the project's pre-adoption full gate or omits
  a selected
  component check from `full`
- **THEN** validation fails and names the missing check

#### Scenario: License policy is not in fast

- **WHEN** `core.license-policy` is selected with tiers and the gate mapping is inspected
- **THEN** `dev:check-core-license-policy` appears in `pre-push` and `full` and does not appear in `fast`

#### Scenario: License policy prerequisites and security reuse stay scoped

- **WHEN** `.venv` or cargo metadata prerequisites for the license policy are missing, during a scheduled
  audit via `dev:check-core-license-policy`
- **THEN** the report shows unavailable evidence without failing the task or preventing subsequent checks
- **AND** later CI invocations retain the same reporting behavior

### Requirement: Commit hooks are deterministic and file-scoped

`pre-commit` MUST run only deterministic checks scoped to staged files. Generative LLM or OCR review
MUST NOT run in `pre-commit` or `pre-push` as a blocking hook; such review belongs to a separate
review stage. The advisory license audit MUST NOT have a `pre-commit` hook snippet;
`templates/hooks/core.license-policy.yml` MUST be absent and deleted, and commit hooks MUST NOT
invoke the license pack or scan dependency manifests.

#### Scenario: No generative review blocks a commit

- **WHEN** a repository using DevBase hooks commits a staged change
- **THEN** no LLM or OCR review process is invoked by the commit hook

#### Scenario: Staged-file scoping is preserved

- **WHEN** only Python files are staged
- **THEN** file-scoped hook jobs for other languages do not run on the staged set

#### Scenario: License policy is not a commit hook

- **WHEN** DevBase or a consuming project renders hooks with `core.license-policy` selected
- **THEN** no `license-policy` hook job exists and committing dependency manifests does not run the
  advisory license audit

### Requirement: Full gate remains mandatory

In DevBase and projects adopting its tiers, `full` MUST be enforced before merge. Local `fast` and `pre-push`
tiers MUST NOT be treated as a substitute for `full`. When `core.license-policy` is selected, its mapped
`dev:check-core-license-policy` report MUST remain scheduled in `full` and gate validation MUST fail if the mapping or
task is missing from `full`. A favorable license verdict MUST NOT be required.

#### Scenario: Merge requires the full tier

- **WHEN** a change is proposed for merge in a project using the tiers
- **THEN** the integration path runs the `full` tier including every selected required component check and refuses
  merge when it fails

#### Scenario: Selected license check cannot disappear from full

- **WHEN** a tiered project mapping omits the selected license policy mapping or removes its task from `full`
- **THEN** gate validation fails non-zero and names the missing license profile check

### Requirement: Gate evidence includes executed checks and outcomes

A green baseline MUST be based on the actual execution of required lint, format, type, validation and test commands, not
only on unit tests or configuration validation. Any failing required command MUST fail the corresponding tier and MUST be
fixed or explicitly recorded before adoption.

#### Scenario: Formatting failure blocks the baseline

- **WHEN** `ruff format --check` reports an unformatted file in DevBase
- **THEN** the relevant gate is not recorded as green until the finding is fixed and the command is rerun successfully

#### Scenario: Type or lint failure cannot be hidden by unit tests

- **WHEN** unit tests pass but a required type or lint command fails
- **THEN** the baseline remains non-green and names the failed command rather than claiming that all checks passed

### Requirement: Tier timings are measurable

Projects using the tiers MUST be able to measure each tier and report per-task durations in a machine-readable
form, so moving a check
between tiers is based on observed time.

#### Scenario: Measurement reports tier totals

- **WHEN** the measurement command runs a project's tiers
- **THEN** it outputs each tier's total duration and each task's duration without changing source files

### Requirement: Self-hosted public tier order

DevBase MUST preserve the order, failure behavior and independent offline invocation of its
public tiers in the root Taskfile. Equivalent prefixes MAY share evidence only under the existing
verification rule.

#### Scenario: Equal measurement boundaries

- **WHEN** pre-push and full execute the same sequence on identical inputs
- **THEN** evidence may reuse the verified sequence while identifying which tier actually ran

#### Scenario: Independent public and mapped commands

- **WHEN** the public DevBase tiers run independently
- **THEN** fast completes through ty and both longer tiers then run the advisory report, tests and
  OpenSpec validation

#### Scenario: Failure and diagnosis

- **WHEN** a required check fails
- **THEN** the tier fails at that check and direct dev:check remains available for diagnosis

### Requirement: Equivalent local verification in DevBase

From the 0.3.0 self-hosted baseline, DevBase MUST run public full on final inputs. Success MAY cover
a local tier only for an identical ordered prefix with equal commands, environment, inputs and failure
semantics. Evidence MUST name synced base, candidate, checks run, skips and covered tiers. Missing
required checks never pass. This rule MUST NOT suppress hooks, CI jobs or consumer gates.

#### Scenario: Equal long tiers

- **WHEN** both local tiers resolve to the same 16 tasks on unchanged inputs and full passes all required checks
- **THEN** one execution of the suite suffices for both and the report labels pre-push as covered
- **AND** the report does not claim that a separate pre-push command ran

#### Scenario: Different paths or uncertain equivalence

- **WHEN** a wrapper changes, a project overrides a task, inputs change or equivalence is uncertain
- **THEN** each affected public entrypoint is exercised and the final full gate must pass on current inputs
- **AND** a failure unique to pre-push blocks acceptance even after a green full

#### Scenario: Interrupted or stale execution

- **WHEN** full was interrupted, failed, used a different checkout or skipped a required check
- **THEN** it provides no successful final coverage and a fresh complete result is required

### Requirement: Advisory scope stays local to the audit

DevBase MUST preserve the exit behavior of unrelated required commands on supporting synced
revisions after 0.3.0. Incomplete license analysis MUST remain visible when a public tier succeeds.
This exception applies to license reporting only.

#### Scenario: Regression for the three affected paths

- **WHEN** a disposable project runs check, pre-push and full with a reported conflict or a failed scanner
- **THEN** all three reach the product tests and record the license warning
- **AND** changing only a product test to fail makes each applicable command fail

### Requirement: Native hook outcomes are observable through Git

DevBase MUST demonstrate native hooks through Git in disposable repositories. Tests MUST
observe actual outcomes and identify missed or duplicate runs, unexpected file selection,
failure propagation and restoration of local edits. Consuming projects MUST NOT require
additional instrumentation. Existing project checks MUST remain separate from this test setup.

#### Scenario: Isolated hooks and real commands

- **WHEN** tests exercise installed hooks with project-specific configuration
- **THEN** host Git settings, hooks and worktrees are untouched
- **AND** the selected commands run on the intended inputs and an actual command failure blocks Git

#### Scenario: Opted-in push gate

- **WHEN** a project configures one unconditional push check and pushes an empty commit to a local remote
- **THEN** the configured task runs once, a failure rejects the push and no unrelated gate is added

#### Scenario: Optional message check

- **WHEN** an opted-in message check rejects the commit message
- **THEN** Git refuses the commit and the error remains visible

### Requirement: DevBase runs native pytest tests through the public test task

DevBase MUST run its full pytest suite with pytest-xdist by default via `task test`.
The same task MUST run once per invocation of each longer tier and stay out of fast
and commit hooks. Serial execution MUST remain available for diagnosis. Required
test failures MUST propagate to the caller.

#### Scenario: Equivalent serial and parallel coverage

- **WHEN** a prepared checkout runs the suite serially and with multiple workers offline
- **THEN** both runs execute the same cases exactly once and report the same outcomes
- **AND** concurrent tests cannot share mutable Git state, caches, ports or project files
- **AND** all DevBase test modules use native pytest tests without unittest discovery,
  TestCase inheritance or a custom runner

#### Scenario: A broken check fails the gate

- **WHEN** a test fails on one worker, collection fails, no tests are collected,
  or a required runner or plugin is missing
- **THEN** the test task and any tier invoking it fail with a visible cause
- **AND** a missing plugin cannot silently switch the suite to serial execution

#### Scenario: Integration coverage survives optimization

- **WHEN** repeated cases are consolidated
- **THEN** every distinct behavior and failure remains covered, including real Task
  ordering and failure, Git hooks, both supported Git object formats, offline
  restoration, source verification, and separation of advisory and blocking checks

### Requirement: Full gate timing includes all required work

DevBase MUST evaluate the local 60-second target against elapsed wall time of
the entire public `task full` on the reference machine with prepared dependencies.
This target MUST NOT impose a CI timeout or excuse a missing check.

#### Scenario: Compare a complete run

- **WHEN** the final candidate is verified
- **THEN** report the revision, environment, worker count, test and whole-gate durations,
  outcomes and skips alongside the 317.85-second baseline on the 24-logical-CPU host
- **AND** if the target is missed, report the gap and slowest remaining work explicitly
- **AND** failed, incomplete or reduced runs cannot establish a successful timing result

### Requirement: Native project tiers retain selected checks

Tier adopters MUST define fast, pre-push and full as native Task tasks. They MUST preserve
project-specific checks and the required placement of selected checks. Project tasks MAY wrap
checks. Another component’s check MUST NOT satisfy a missing requirement. Validation MUST
identify missing tasks or invalid bindings. Measurement MUST reflect actual task order and
outcomes.

#### Scenario: Project mapping

- **WHEN** a project calls its own wrapper for a selected check and repeats an unrelated task
- **THEN** execution retains the intended order, wrapper, repetition and failure propagation

#### Scenario: Missing required task

- **WHEN** a tier is selected and a required check is missing, recursive or replaced by another generated check
- **THEN** validation names the missing or invalid requirement and fails before dispatching that
  tier

#### Scenario: Advisory audit

- **WHEN** the license audit and tiers are selected
- **THEN** it runs for reporting in pre-push and full only, and its findings do not block later
  checks

#### Scenario: Measurement

- **WHEN** a maintainer measures native tiers
- **THEN** reports show actual timings and failures, distinguishing reused evidence from new
  executions

### Requirement: Component checks work independently of tiers

A consumer without `core.gates` MUST be able to install, update and use selected checks
without defining tier tasks or mappings. DevBase MUST preserve the project’s own verification,
CI and Git hooks. Selecting or removing a component MUST NOT silently bypass required checks.

#### Scenario: No tier tasks

- **WHEN** a project excludes core.gates and calls the selected Ruff checks directly
- **THEN** setup, sync and check require no tier definitions, measurement or generated wrappers
- **AND** a failing Ruff invocation still fails and a missing tool is reported

#### Scenario: Existing tasks and hooks

- **WHEN** an independent project uses its own verify task or a Git pre-push hook
- **THEN** DevBase leaves them intact without imposing fast, pre-push or full

#### Scenario: Missing dependency

- **WHEN** a selected workflow calls a missing full task or a tier adopter loses a required check
- **THEN** verification reports the broken dependency without inferring an opt-out or adding empty tasks
