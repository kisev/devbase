# typescript profile

`typescript` is a profile preset over four components: `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and
`typescript.vitest`. Selecting the profile is equivalent to selecting all four components; a project can add individual
components with `components = ["typescript.vitest"]` or remove non-mandatory components with
`exclude_components = ["typescript.vitest"]`. Unselected components materialize no configuration, generated check tasks
or hook jobs. The mandatory runtime components `core.sync` and `core.taskfile` cannot be excluded.

The legacy `node` profile (`node.oxlint` and `node.oxfmt`) is preserved unchanged for existing projects; new TypeScript
projects select the `typescript` profile and its components. Legacy `node` and `typescript` both materialize
`.oxlintrc.json` and `.oxfmtrc.json`, so a destination collision (`node` with `typescript`, `node.oxlint` with
`typescript.oxlint`, or `node.oxfmt` with `typescript.oxfmt`) fails closed before any write. The error names the
colliding destination and components; resolve the collision by selecting one profile or excluding the conflicting
component with `exclude_components`. A non-conflicting cross-selection such as `node.oxlint` with `typescript.oxfmt` is
allowed.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `typescript.oxlint` | `.oxlintrc.json` | `oxlint` | `templates/hooks/typescript.oxlint.yml` |
| `typescript.oxfmt` | `.oxfmtrc.json` | `oxfmt-format` | none |
| `typescript.tsc` | none | `tsc` | none |
| `typescript.vitest` | none | `vitest` | none |

The executable check contract lives in `stacks/typescript/checks.toml` (base input, not materialized). Each entry names
its `component`.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `oxlint` | `typescript.oxlint` | `oxlint` | `oxlint .` | `fast`, `full` |
| `oxfmt-format` | `typescript.oxfmt` | `oxfmt` | `oxfmt --check .` | `fast`, `full` |
| `tsc` | `typescript.tsc` | `tsc` | `tsc --noEmit` | `fast`, `full` |
| `vitest` | `typescript.vitest` | `vitest` | `vitest run` | `pre-push`, `full` |

Each selected component's checks are rendered as `dev:check-typescript-<id>` in `.devbase/taskfile.yml`, for example
`dev:check-typescript-oxlint`, `dev:check-typescript-oxfmt-format`, `dev:check-typescript-tsc` and
`dev:check-typescript-vitest`. Only selected components generate tasks. Every required check maps to at least one tier
and to `full`; projects map `<profile>.<id>` check keys under `[profile_checks]` in `.devbase/gates.toml`, and those
mapped tasks must appear in `full`. The `full` tier remains the mandatory merge gate; `vitest` stays out of `fast` and
out of commit hooks.

## Runtime, pins and preferred dependencies

Node LTS `22.24.0` with npm is the pinned and default runtime for DevBase TypeScript projects: use npm scripts and a
committed `package-lock.json`. The profile pins these tools in canonical `core/tools.toml` and mirrors them in the
project `mise.toml`:

| Tool key | Version | Backend | Role |
| --- | --- | --- | --- |
| `node` | `22.24.0` | mise registry | Node LTS runtime and npm |
| `npm:oxlint` | `1.95.0` | npm | Lint |
| `npm:oxfmt` | `0.80.0` | npm | Formatting |
| `npm:typescript` | `7.1.2` | npm | `tsc --noEmit` type checking |
| `npm:vitest` | `5.1.2` | npm | Test runner |

- The preferred toolchain is one Oxc stack for lint and format (`oxlint` plus `oxfmt`), `tsc --noEmit` for type
  checking and Vitest for tests. Avoid duplicate lint/format stacks such as ESLint with Prettier or a second test
  runner unless a project records an explicit deviation in its OpenSpec change.
- **Bun is optional and user-installed only.** DevBase does not pin Bun or use it as a default runtime or package
  manager. GitHub reports `NOASSERTION` for Bun's license and statically linked LGPL components, so Bun does not meet
  DevBase's permissive allow-tier pinned-tool rule. A user may install Bun externally for experiments, but no DevBase
  template, hook or check depends on it.
- **Bun lockfiles are not supported and fail closed.** `bun.lock`, `bun.lockb` and lockfile-less `package.json`
  remain unsupported in the license policy check; use `package-lock.json` with npm instead.
- All selected tools must remain permissively licensed (allow tier) and pinned with verified versions and backends;
  see the DevBase toolchain and license-policy references.

## Templates and placeholders

- `.oxlintrc.json.tmpl` (component `typescript.oxlint`) configures plugins `typescript`, `unicorn` and `oxc`.
  Categories are `correctness = "error"`, `suspicious = "warn"` and `pedantic = "off"`. Environments are
  browser/node/es2024. `no-console` is off and `no-debugger` is error. `ignorePatterns` is rendered from
  `overrides.paths.oxlint` plus the global `overrides.exclude` through `@@IGNORE_JSON:oxlint@@`.
- `.oxfmtrc.json.tmpl` (component `typescript.oxfmt`): print width 100, 2 spaces, semicolons, double quotes, trailing
  commas everywhere, bracket spacing, always parenthesized arrow parameters, LF line endings.

Both templates are rendered deterministically by sync; unresolved `@@...@@` placeholders must not remain in
materialized files. `tsc` and `vitest` have no configuration templates and use project-owned `tsconfig.json` and test
configuration.

## Hook jobs

Per-component snippets in `templates/hooks/`, expanded only for selected components:

- `typescript.oxlint.yml`: `oxlint {staged_files}` on `*.{js,jsx,mjs,cjs,ts,tsx,mts,cts}`.
- `typescript.oxfmt`, `typescript.tsc` and `typescript.vitest` have no hook snippet; their checks stay in the task
  tiers.

The hook job is file-scoped, deterministic and local; no generative LLM/OCR or network command is part of the snippet.
