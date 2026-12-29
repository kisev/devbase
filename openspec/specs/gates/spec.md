# gates Specification

## Purpose

Defines the shared verification tiers and commit-hook rules so projects move heavy checks out of the inner loop without
weakening the checks required before merge.

## Requirements

### Requirement: Verification is partitioned into three tiers

Every consuming project MUST map its checks into `fast`, `pre-push` and `full` tiers. Every check required before
adoption MUST remain in at least one tier, and `full` MUST contain the complete pre-merge gate. Selected
`core.license-policy` MUST run for reporting in `pre-push` and `full` only. From supporting revisions
after 0.3.0 its findings and scanner errors MUST NOT block any tier or publication.

#### Scenario: Heavy check moves to full tier

- **WHEN** a project moves browser E2E, site build or the heavy license policy check into `pre-push`/`full`
- **THEN** `fast` stays shorter and `full` still runs every previously required check

#### Scenario: Dropping a required check is rejected

- **WHEN** a tier mapping omits a check that existed in the project's pre-adoption full gate or omits a selected
  component check from `full`
- **THEN** validation fails and names the missing check

#### Scenario: License policy is not in fast

- **WHEN** `core.license-policy` is selected and the generated gate mapping is inspected
- **THEN** `dev:check-core-license-policy` appears in `pre-push` and `full` and does not appear in `fast`

#### Scenario: License policy prerequisites and security reuse stay scoped

- **WHEN** `.venv` or cargo metadata prerequisites for the license policy are missing, during a scheduled audit via `dev:check-core-license-policy`
- **THEN** the report shows unavailable evidence without failing the task or preventing subsequent checks
- **AND** later CI invocations retain the same reporting behavior

### Requirement: Commit hooks are deterministic and file-scoped

`pre-commit` MUST run only deterministic checks scoped to staged files. Generative LLM or OCR review
MUST NOT run in `pre-commit` or `pre-push` as a blocking hook; such review belongs to a separate
review stage. The heavy license policy check MUST NOT have a `pre-commit` hook snippet;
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
  heavy license scan

### Requirement: Full gate remains mandatory

The `full` tier MUST be the gate enforced before merging in CI or the integration queue. Local `fast` and `pre-push`
tiers MUST NOT be treated as a substitute for `full`. When `core.license-policy` is selected, its mapped
`dev:check-core-license-policy` report MUST remain scheduled in `full` and gate validation MUST fail if the mapping or
task is missing from `full`. A favorable license verdict MUST NOT be required.

#### Scenario: Merge requires the full tier

- **WHEN** a change is proposed for merge
- **THEN** the integration path runs the `full` tier including every selected required component check and refuses
  merge when it fails

#### Scenario: Selected license check cannot disappear from full

- **WHEN** a project mapping omits the selected license policy mapping or removes its task from `full`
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

Projects MUST be able to measure each tier and report per-task durations in a machine-readable form, so moving a check
between tiers is based on observed time.

#### Scenario: Measurement reports tier totals

- **WHEN** the measurement command runs a project's tiers
- **THEN** it outputs each tier's total duration and each task's duration without changing source files

### Requirement: Compact declarations describe exact prefixes

A supporting synced DevBase revision MUST accept an ordered `required` list with `[tier_end]` naming
the inclusive final tasks of `fast` and `pre-push`. `full` MUST use the complete list. Validation,
checking, tier execution and measurement MUST agree on the expansion. Explicit arrays MUST retain
their existing semantics.

#### Scenario: Preserve the full sequence

- **WHEN** a project declares 16 distinct required tasks and names tasks 6 and 10
- **THEN** the tiers execute the first 6, first 10 and all 16 tasks in order, one process per task
- **AND** tier execution stops on failure while measurement records each outcome and continues

#### Scenario: Reject ambiguous input

- **WHEN** compact input mixes tier arrays, has invalid or duplicate tasks, or has missing, extra,
  unknown or reversed boundaries
- **THEN** validation fails before any check task starts

#### Scenario: Independent tiers remain valid

- **WHEN** explicit arrays place a fast-only task outside pre-push with a valid full gate
- **THEN** the original task order and explicit mapping requirements remain in effect

### Requirement: Compact mappings retain selected checks

Compact gates MUST infer an omitted mapping only for a selected check with its exact generated task
already in `required`. Explicit mappings MUST take precedence. Missing selected checks and invalid
explicit mappings MUST fail validation. The selected license policy MUST remain in `pre-push` and
`full` and outside `fast`.

#### Scenario: Explicit wrapper

- **WHEN** a selected check explicitly maps to a project task in `required`
- **THEN** its mapping survives expansion without adding a generated task

#### Scenario: Missing check

- **WHEN** neither a valid explicit mapping nor an exact generated task covers a selected check
- **THEN** validation names the missing check and fails

#### Scenario: License boundary

- **WHEN** a compact declaration places the selected license task before the end of fast or after pre-push
- **THEN** the declaration fails validation

### Requirement: Compact measurement observes one sequence

On a supporting synced revision, measurement MUST validate before dispatch and use one
offline Task process per full position for `[tier_end]` only. It MUST identify timing mode
and report each affected tier's first failure while continuing diagnostic collection.

#### Scenario: Inclusive boundaries

- **WHEN** compact endpoints are 6 and 10 of 16
- **THEN** 16 ordered launches yield three monotonic elapsed observations and task prefixes
- **AND** equal endpoints share the same observation

#### Scenario: Failure at position seven

- **WHEN** only the seventh task fails
- **THEN** pre-push and full retain the failure and its elapsed time, fast is unaffected
- **AND** measurement returns nonzero after all tasks while the real full gate stops at seven

#### Scenario: Independent lists

- **WHEN** explicit arrays include identical prefixes or repeated tasks
- **THEN** each occurrence runs independently in declared order

### Requirement: Self-hosted public tier order

DevBase MUST use one ordered compact list with the public order from `8b3f5cf`, preserving all
selected mappings and independent offline gates after syncing the compact measurement change.

#### Scenario: Independent public and mapped commands

- **WHEN** running either spelling of a root tier
- **THEN** fast runs 13 tasks through ty and both longer tiers append license policy, tests and OpenSpec

#### Scenario: Failure and diagnosis

- **WHEN** a leaf fails or project configuration is malformed
- **THEN** execution stops and direct `dev:check` remains available to diagnose configuration errors

#### Scenario: Equal measurement boundaries

- **WHEN** measuring the self-hosted tiers
- **THEN** 16 leaf invocations replace 45 and the last two measurements share results and duration

### Requirement: Explicit gate task names are validated before dispatch

Explicit `required`, `fast`, `pre-push` and `full` arrays and selected `[profile_checks]` mappings MUST be validated
before any task process starts. Validation MUST reject empty names, names containing a NUL byte, flags, assignments and
direct recursive gate entry points and report the gates file path, key and position or mapping key without echoing the
rejected value. Legal namespaced names, repeated entries, order, independent tiers and project mappings MUST stay valid.

#### Scenario: Invalid second entry rejects every entry point

- **WHEN** an explicit tier has a valid first task and an invalid second task such as a flag, assignment, NUL-containing
  name or recursive path and `gates`, `check`, `measure` or a tier runs
- **THEN** validation fails before any task starts, including `default`

#### Scenario: Unrequested tier is still validated

- **WHEN** `fast` is requested and another tier such as `pre-push` or `full` contains an invalid task name
- **THEN** validation refuses dispatch before the first `fast` task and names the other tier

#### Scenario: Selected mapping is validated

- **WHEN** a selected profile check maps to an empty, NUL-containing, flag, assignment or recursive task name
- **THEN** validation refuses dispatch and names the gates file and mapping key without echoing the value

#### Scenario: TOML-escaped NUL is rejected before argv

- **WHEN** an explicit array or selected mapping contains a TOML-escaped NUL in a task name at any position
- **THEN** every entry point rejects it before any task starts and names the file, key and position or mapping key

#### Scenario: Legal explicit declarations remain valid

- **WHEN** explicit arrays use namespaced names, repeated tasks, independent tiers and selected project wrappers
- **THEN** validation succeeds and execution keeps the declared order and mappings

#### Scenario: Check reports gates independently

- **WHEN** the manifest is missing and the gates file contains an invalid explicit task name
- **THEN** `check` fails with a `GATES:` diagnostic for the file, key and position without launching a task

#### Scenario: Diagnostics avoid rejected values

- **WHEN** validation rejects an array or mapping entry
- **THEN** the diagnostic identifies the file, key and position or mapping key and omits the rejected name

### Requirement: Selected check mappings reject foreign generated tasks

A selected check in `[profile_checks]` MUST NOT map to a generated `dev:check-*` task belonging to another check.
Validation MUST reject this in compact and explicit gate forms before any task starts, accept project wrappers and the
selected check's own generated task, and report the gates file and check key.

#### Scenario: Foreign generated mapping is rejected in both forms

- **WHEN** a selected check maps to another check's generated task in compact or explicit gates and `gates`, `check`,
  `measure` or a tier runs
- **THEN** validation fails naming the gates file and check key before any child task starts

#### Scenario: Foreign generated target is not hidden by tier placement

- **WHEN** the foreign generated target appears in valid tiers such as `pre-push` and `full`
- **THEN** identity validation still rejects the mapping

#### Scenario: Foreign generated mapping outside required keeps source and key

- **WHEN** compact `[profile_checks]` maps a selected check to a foreign `dev:check-*` task absent from `required`
- **THEN** validation rejects it naming the gates file and check key without echoing the rejected value

#### Scenario: Project wrapper and own task remain valid

- **WHEN** a selected check maps to a project wrapper or its own generated task and tier placement is valid
- **THEN** validation succeeds and execution uses the mapped task

### Requirement: Strict declared tiers gate selected checks in explicit arrays

A selected check declaration with `strict_tiers = true` MUST require its effective mapping target and any separately
scheduled own generated task to run in every declared tier and no undeclared tier. Other explicit arrays MUST keep
independent tiers, order and repetition.

#### Scenario: Strict mapped task placement is enforced

- **WHEN** a strict selected check's mapped task is missing from a declared tier or appears in an undeclared tier
- **THEN** validation rejects it before execution naming the check, mapped task and tiers

#### Scenario: Separately scheduled generated task is checked

- **WHEN** the strict check's own generated task is scheduled separately in an undeclared tier or misses a declared tier
- **THEN** validation rejects it naming the check, generated task and tiers

#### Scenario: Compact placement diagnostics list every violation in stable order

- **WHEN** compact gates misplace a wrapper, own generated task, or both for a strict check
- **THEN** diagnostics include the gates file, check key, mapped or generated task name and tiers, with mapped
  violations before generated violations and both present when both fail

#### Scenario: Unrelated explicit checks keep independent tiers

- **WHEN** another selected check uses independent explicit tiers, repetition or order while the strict check is valid
- **THEN** validation accepts the declaration

#### Scenario: Excluded strict component removes the requirement

- **WHEN** the strict check's component is excluded from the effective selection
- **THEN** no strict placement requirement is produced

### Requirement: Hook execution expectations are complete and observable

Hook test expectations MUST declare a hook group, ID, exact command, condition, and mandatory
status. Verification MUST distinguish exec failure, body failure, explicit allowed skip, missing
execution, duplicate execution, command mismatch, missing finish, and unknown ID. Empty declarations
MUST NOT claim complete coverage. The oracle MUST preserve existing hook output and MUST NOT add
mandatory project jobs.

#### Scenario: The synthetic Git environment is closed before the first Git operation

- **WHEN** a fixture starts with inherited local Git variables, including `GIT_CONFIG`, config
  count/key/value variables, path bindings, and object/index bindings
- **THEN** it removes every name reported by `git rev-parse --local-env-vars` before its first
  fixture Git command and proves the poisoned config, source repository, and host global config stay
  byte-identical through fixture cleanup

#### Scenario: Declared expectations require one successful execution

- **WHEN** a test declares a hook ID and command as mandatory
- **THEN** verification observes exactly one start and one finish for that ID and command, with exit
  code zero

#### Scenario: An undeclared run is reported incomplete without changing legacy execution

- **WHEN** a hook test has no expectation declaration
- **THEN** the hook keeps its prior execution behavior and the expectation result explicitly reports
  incomplete coverage

#### Scenario: Unsupported mandatory mixed group is refused before execution

- **WHEN** a hook group combines a mandatory supported condition with an unsupported optional
  condition
- **THEN** preflight rejects the group before launching any command

#### Scenario: Empty declarations are incomplete

- **WHEN** verification receives an empty list of declarations and no events
- **THEN** it reports incomplete coverage rather than a complete zero-command run

#### Scenario: Invalid event ordering and mixed skip are rejected

- **WHEN** a finish precedes a start, or a skip is combined with start, finish, or exec-failure
- **THEN** verification reports an invalid sequence rather than success or an allowed skip

#### Scenario: Failure classes remain distinguishable

- **WHEN** verification observes exec failure, nonzero body exit, explicit allowed skip, mandatory
  skip, missing start, missing finish, duplicate execution, command mismatch, or unknown ID
- **THEN** it reports the matching outcome and never counts a missing observation as an allowed skip

#### Scenario: Hook markers are independently refused

- **WHEN** four unique project commands run successfully, then each command is separately made to
  fail in turn
- **THEN** every run records exactly one start and finish for every marker, attributes exit code 31
  only to the selected ID, records successful zero exits for the other three, and reports no
  unrelated oracle error

#### Scenario: All managed hook groups are observed through Git

- **WHEN** synthetic `pre-commit`, configured `commit-msg`, and `pre-push` groups run using
  `git hook run`
- **THEN** each actual project command is matched by its declared group, ID, exact argv, start,
  finish, and exit status; pre-push arguments and stdin are preserved

#### Scenario: One project-task verify encloses full and nested Git

- **WHEN** the actual documented POSIX `project_task()` function invokes one external `verify` task,
  whose body invokes `full`, which reaches an included child Taskfile and nested Git
- **THEN** the observed lifecycle is exactly
  `verify start < full start < nested Git start < nested Git finish < full finish < verify finish`,
  and no separate external `full` hook job exists

#### Scenario: Every task-chain report is independently checked for every index variant

- **WHEN** ordinary, partially staged, second-clone, content-distinct alternate-index, and
  split-index cases run
- **THEN** one shared assertion checks every fresh hook-index, verify, full, and nested report
  against independent per-boundary expectations for root, HEAD, staged blob OID/bytes, disk bytes,
  and run ID; hook-index retains the selected alternate-index identity and contents while Task
  boundaries use the default project index
- **AND** mutations of the second clone's `nested.json` HEAD and the ordinary run's `full.json`
  staged OID are rejected
- **AND** omitting the `full` invocation from `verify` makes lifecycle verification incomplete

#### Scenario: Missing project-task isolation fails

- **WHEN** a negative-control hook invokes Task without the documented `project_task()`
  environment-clearing function
- **THEN** the Task command fails before producing a report and the test cannot count the chain as
  successful

#### Scenario: Hook output remains byte-compatible against an uninstrumented control

- **WHEN** pre-commit, configured commit-msg, and pre-push run through Git while equivalent controls
  run the raw project commands without the expectation wrapper, and `hook-check` runs without and
  with forced pre-push
- **THEN** each group's output bytes match after normalizing only elapsed-time fields, and
  `hook-check` emits exactly empty output or `--force` as appropriate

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
