# Spec Delta

## MODIFIED Requirements

### Requirement: Project skeleton preserves current config, gates and task contract

The template MUST provide project-owned `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml`, `mise.toml`,
`README.md` and `.gitignore`. Select `core`, `docs` and `ci`, license holder/year and overrides without policy lists.
Gates MUST map selected checks under `[profile_checks]` to `full`. The README MUST explain setup with a reviewed
remote Task include and exact commit. The `fast` tier MUST check the synced state without updating it.

#### Scenario: Rendered config and gates validate offline

- **WHEN** the rendered project is synced and checked with the local DevBase engine and `ci` profile contract
- **THEN** sync succeeds, gates validate with `ok`, the manifest uses `schema_version = 3`, selected profiles are
  `core`, `docs` and `ci`, and every selected component check maps to a task in `full`

#### Scenario: Fast, pre-push and full mappings stay consistent

- **WHEN** `.devbase/gates.toml` and root `taskfile.yml` are compared
- **THEN** `full` includes every selected check plus the static-build `test` task, `pre-push` includes `test` and
  `dev:check-core-license-policy`, `fast` excludes both, and root tasks include the flattened DevBase Task include
  and matching `hooks`, `test`, `devbase-check`, `prek-validate`, `fast`, `pre-push` and `full` entries

#### Scenario: Fresh-render quick start syncs from the source CLI first

The legacy scenario name identifies the workflow replaced by remote setup.

- **WHEN** the developer reviews the include checksum and runs `task dev:setup -- --target-commit <full-sha>`
  from the rendered README in a prepared repository
- **THEN** setup records the verified commit, initializes the runtime and materializes selected files and CI workflows
- **AND** the project retains its root Taskfile and passes offline `dev:check` and `dev:gates` without a local source

#### Scenario: No stale WIP configuration or network include appears

- **WHEN** replacing the legacy template that prohibited network includes
- **THEN** the root Taskfile uses the DevBase HTTPS Git include and supports the verified local CI override
- **AND** no persistent local source, `[license] spdx` requirement,
  `core.secrets`, `core.vulnerabilities`, security-profile task,
  declarative profile/component manifest or secret value appears
