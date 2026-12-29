# Spec Delta

## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: Hook execution expectations are complete and observable

**Reason**: The old test oracle models the retired launcher, marker protocol and index dispatcher.

**Migration**: Retain isolation and failure controls through the native Git integration tests below.

## ADDED Requirements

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
