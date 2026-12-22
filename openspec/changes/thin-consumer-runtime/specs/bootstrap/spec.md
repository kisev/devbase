# Spec Delta

## MODIFIED Requirements

### Requirement: Bootstrap renderer is a standard-library offline CLI with dynamic template discovery

`scripts/bootstrap.py` MUST run offline with only the Python 3.12+ standard library. `list` MUST discover and sort
directories under `templates/bootstrap/`, excluding `_common` and hidden names. `render TEMPLATE` MUST require
`--project`, `--holder`, `--year` and `--output`, render deterministically and allow overwrite only with `--force`.
Optional `--devbase-source` supplies `@@DEVBASE_SOURCE@@` for custom templates.

#### Scenario: List discovers shipped and future templates deterministically

- **WHEN** `python3 scripts/bootstrap.py list` runs twice against the repository or against a temporary source tree
  containing `_common`, `.hidden`, `extra-stack` and stack template directories
- **THEN** both runs print identical sorted names, omit `_common` and hidden directories, and include the discovered
  `extra-stack` template without editing the renderer

#### Scenario: Unknown template fails closed before writing

- **WHEN** `render` is called with a template name that is not a discovered directory
- **THEN** the command exits non-zero naming the unknown template and available templates, and creates no output files

#### Scenario: Rendering is deterministic and offline

- **WHEN** the same template and inputs are rendered twice into separate output directories with network proxies
  unreachable
- **THEN** both output trees are byte-identical and no network access occurs

#### Scenario: Render requires explicit inputs and force-only overwrite

- **WHEN** `render` is invoked without a required argument or with any overwrite option other than `--force`
- **THEN** it exits non-zero naming the missing or unsupported option and writes no files

#### Scenario: Source values are specific to custom templates

- **WHEN** a custom template uses `@@DEVBASE_SOURCE@@` without `--devbase-source`
- **THEN** rendering fails before writes, while shipped templates render without that option

### Requirement: Common skeleton implements current foundation contracts

The common skeleton MUST provide project-owned configuration, gates, Task and Lefthook entrypoints,
mise pins, agents, a CI caller and bilingual guidance. Rendering MUST work offline without a mandatory
checkout parameter. One setup MUST initialize the external runtime and install hooks.

#### Scenario: Common skeleton renders, parses and preserves gates

- **WHEN** the common skeleton is rendered
- **THEN** TOML and YAML parse deterministically, all required tasks map into full, and bilingual
  README pages link to each other and describe Conventional Commits 1.0.0

#### Scenario: CI caller stays project-owned and invokes managed reusable workflows

- **WHEN** a rendered project syncs CI
- **THEN** managed workflows and setup action are created without rewriting `.github/workflows/ci.yml`

#### Scenario: Stack templates extend the common skeleton

- **WHEN** a stack overlays the common skeleton
- **THEN** it adds its profile, mapped checks, tier wrappers and permissive tools to core and CI
- **AND** the renderer leaves managed destinations to sync

#### Scenario: Common config and tool pins follow foundation contracts

- **WHEN** config and mise are rendered
- **THEN** defaults select core and CI without a local source, provide license holder/year without SPDX,
  empty policy lists and overrides, and pin Task, Lefthook, Python, Gitleaks, Trivy, actionlint and zizmor without Bun

#### Scenario: Common gates and task wiring preserve tiers

- **WHEN** generated entrypoints and gates are inspected
- **THEN** Task flattens the native remote include with a verified local CI override and Lefthook runs offline
- **AND** sync, Lefthook validation, license and both CI checks map into full, CI runs in fast and
  license policy runs only in pre-push and full

#### Scenario: Common CI caller and docs keep boundaries

- **WHEN** the caller and bilingual guidance are rendered
- **THEN** the caller uses local fast, pre-push and full workflows with read-only contents and scoped
  self-repository exceptions, and linked pages retain Conventional Commits guidance without unresolved tokens

### Requirement: Rendered projects sync, check and validate gates offline with v3 provenance

Each stack MUST exercise an isolated local fixture, explicit initial sync and strict pinned verification
without requiring a source path in committed configuration. Hooks MUST remain deterministic and offline.

#### Scenario: Isolated project fixture is idempotent and drift-free

- **WHEN** a rendered fixture runs initial sync, repeated sync, dry run, check and gates
- **THEN** all succeed, repeated sync reports `No changes`, dry run and check write nothing, project files
  retain their bytes and only config, gates and manifest occupy `.devbase/`

#### Scenario: Required gates and license boundary are preserved

- **WHEN** rendered gates and runtime checks are inspected
- **THEN** required and mapped checks appear in full, CI runs in fast and full, license runs only in pre-push
  and full and no obsolete core security tasks appear

#### Scenario: Fixture verifies provenance components and license metadata

- **WHEN** the fixture checks manifest, tasks and license
- **THEN** schema 3 records canonical public URL, full SHA, content and runtime digests and core, CI and
  stack selection with Python pytest excluded where configured
- **AND** pinned sync is a clean no-op and MIT text contains configured holder and year
