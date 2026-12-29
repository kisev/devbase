# Spec Delta

## MODIFIED Requirements

### Requirement: Template selects current foundation profiles and preserves gate integrity

The template MUST select `core`, `ci`, `rust` and `typescript` without a local source and retain license holder/year
and overrides. Map every selected check under `[profile_checks]` to mandatory `full`, CI tasks to all tiers
and `required`, and the advisory license task to `pre-push` and `full` only. Taskfile, mise and CI workflows MUST
align. Sync and check MUST pass offline with schema v3 provenance.

#### Scenario: Config selects profiles and license placeholders without spdx

- **WHEN** rendered `.devbase/config.toml` is inspected
- **THEN** profiles are `["core", "ci", "rust", "typescript"]`, `source` is absent,
  `[license]` has `copyright_holder`/`copyright_year` only with no `spdx`, and project overrides remain present
- **AND** the remote Task include supports initial `dev:setup` with a reviewed full target commit
- **AND** new templates no longer configure license allow or deny tables

#### Scenario: Selected component checks map under profile_checks and full

- **WHEN** rendered `.devbase/gates.toml` is inspected
- **THEN** `[profile_checks]` maps `core.sync-check`, `core.prek-validate`, `core.license-policy`, `ci.actionlint`,
  `ci.zizmor`, `rust.rustfmt`, `rust.clippy`, `rust.nextest`, `rust.deny`, `typescript.oxlint`,
  `typescript.oxfmt-format`, `typescript.tsc` and `typescript.vitest` to tasks in `full`, every required task appears in
  `full`, and `core.license-policy` has no hook

#### Scenario: Gates and taskfile match selected profiles without stale contracts

- **WHEN** the template gates/Taskfile/mise are parsed and compared with the selected profile checks
- **THEN** every selected check maps to a task in `full`, `ci.actionlint`/`ci.zizmor` tasks appear in
  `required`/`fast`/`pre-push`/`full`, `dev:check-core-license-policy` is absent from `fast` and present in
  `pre-push`/`full`, no `license-policy` hook or `core.secrets`/`core.vulnerabilities` task exists, actionlint/zizmor
  pins match canonical versions, and the template claims no `spdx` field or legacy manifest schema

#### Scenario: Rendered project syncs and checks offline with schema v3 provenance

- **WHEN** the rendered project runs `dev:sync`, repeated `dev:sync`, `dev:check`, gates validation and sync dry-run
  against the local checkout with network disabled
- **THEN** the first sync materializes only selected core/ci/rust/typescript managed files including managed
  `devbase-*.yml` workflows and the setup action plus a `schema_version = 3` manifest with `base_source` exact commit
  and `base_fingerprint`, repeated sync reports `No changes`, check and gates pass, dry-run leaves files unchanged,
  generated tasks/hooks cover only selected components, and project-owned files (including `.github/workflows/ci.yml`)
  remain unchanged

### Requirement: Tool pins are exact permissive and Tauri crate constraints stay on the Tauri 2 line

DevBase MUST add canonical pin `"npm:@tauri-apps/cli" = "2.13.1"` (Apache-2.0 OR MIT, npm backend) to `core/tools.toml`
and mirror it in `mise.toml`, toolchain tests and template `mise.toml`, without Bun, Electron or VitePress pins. Tauri
crate constraints MUST stay on the Tauri 2 major line with permissive licenses and clean-install/metadata verification.
After the 0.3.0 baseline unsupported manifests MUST be advisory.

#### Scenario: Canonical and template pins match and are Bun/Electron/VitePress-free

- **WHEN** `core/tools.toml`, `mise.toml`, `tests/test_toolchain.py` and the template `mise.toml` are inspected
- **THEN** `"npm:@tauri-apps/cli" = "2.13.1"` is present consistently with binary `tauri`, existing canonical pins
  including actionlint `1.7.12` and zizmor `1.33.1` match, no `bun`/Electron/VitePress pin is added, and the template
  pins parse as TOML

#### Scenario: Template mise mirrors all canonical pins

- **WHEN** template `mise.toml` is inspected
- **THEN** it pins `"npm:@tauri-apps/cli" = "2.13.1"` alongside canonical `task`, `prek`, `python`, `gitleaks`,
  `trivy`, `aqua:rhysd/actionlint`, `aqua:zizmorcore/zizmor`, `node`, `rust`, `cargo-nextest`, `cargo-deny`,
  `npm:oxlint`, `npm:oxfmt`, `npm:typescript` and `npm:vitest` pins and contains no `bun`, Electron or VitePress key

#### Scenario: License policy remains authoritative and Bun manifests fail closed

The scenario name identifies the retired 0.3.0 behavior. The current audit is advisory.

- **WHEN** migrating a 0.3.0 template that blocked on an unsupported Bun manifest
- **THEN** the project uses the synced audit and `dev:check-core-license-policy` remains
  only in `pre-push`/`full` with no hook, `bun.lock`/`bun.lockb`/lockfile-less `package.json` produce warnings, and
  `deny.toml` contains only `bans`/`sources` without license or advisory rules
