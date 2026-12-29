# sync

## ADDED Requirements

### Requirement: Remote apply uses one verified target and refuses mismatches

Remote apply MUST use one verified target commit and include digest and MUST fetch exactly that commit. It MUST refuse
missing or mismatched binding before launching candidate code or writing project files or runtime.

#### Scenario: Remote apply uses exactly the selected target

- **WHEN** a project applies a verified update target commit that differs from the manifest commit
- **THEN** the manifest records that target commit and the runtime contains that commit's verified include bytes

#### Scenario: Mismatched target or include refuses with no writes

- **WHEN** remote apply receives a target whose fetched commit or include digest differs from the verified target
- **THEN** it exits non-zero before launching candidate code or writing project files and runtime

### Requirement: Locked check and pinned CI sync stay separate from apply

Locked offline `dev:check` MUST remain valid from the verified manifest runtime while `main` advances and the
reviewed include checksum stays unchanged. Pinned CI `sync --devbase` without remote semantics MUST remain a clean
no-op only.

#### Scenario: Upstream main advancement does not invalidate a correct locked check

- **WHEN** upstream main advances while the project retains its reviewed include/checksum and verified runtime
- **THEN** offline check of the unchanged project still succeeds without fetching or comparing to the new main

#### Scenario: Pinned CI sync remains separate from apply

- **WHEN** CI runs `sync --devbase <checkout>` without `--remote`
- **THEN** a matching clean no-op prints `No changes`; any planned project or manifest write fails closed
