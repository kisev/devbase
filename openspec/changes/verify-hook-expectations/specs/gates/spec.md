# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
