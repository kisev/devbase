# node profile

`node` is a profile preset over two components: `node.oxlint` and `node.oxfmt`. Selecting the profile is equivalent to
selecting both components; a project can add either one with `components = ["node.oxfmt"]` or remove one with
`exclude_components = ["node.oxlint"]`. Unselected components materialize no configuration, generated check tasks or
hook jobs. The mandatory runtime components `core.sync` and `core.taskfile` cannot be excluded.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `node.oxlint` | `.oxlintrc.json` | `oxlint` | `templates/hooks/node.oxlint.yml` |
| `node.oxfmt` | `.oxfmtrc.json` | `oxfmt` | none |

The executable check contract lives in `stacks/node/checks.toml` (base input, not materialized). Each entry names its
`component`.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `oxlint` | `node.oxlint` | `oxlint` | `oxlint .` | `fast`, `full` |
| `oxfmt` | `node.oxfmt` | `oxfmt` | `oxfmt --check .` | `fast`, `full` |

`oxfmt` is the required formatter for the node preset; its check is part of the required contract and maps to `fast`
and `full`. Each selected component's checks are rendered as `dev:check-node-<id>` in `.devbase/taskfile.yml`, for
example `dev:check-node-oxlint` and `dev:check-node-oxfmt`. Only selected components generate tasks. Every required
check maps to at least one tier and to `full`; projects map `<profile>.<id>` check keys to generated tasks under
`[profile_checks]` in `.devbase/gates.toml`, and those mapped tasks must appear in `full`. The `full` tier remains the
mandatory merge gate.

## Knobs and defaults

- `.oxlintrc.json` (component `node.oxlint`) configures plugins `typescript`, `unicorn` and `oxc`. Categories are
  `correctness = "error"`, `suspicious = "warn"` and `pedantic = "off"`. Environments are browser/node/es2024.
  `no-console` is off and `no-debugger` is error. `ignorePatterns` is rendered from `overrides.paths.oxlint`.
- `.oxfmtrc.json` (component `node.oxfmt`): print width 100, 2 spaces, semicolons, double quotes, trailing commas
  everywhere, bracket spacing, always parenthesized arrow parameters, LF line endings.

Formatting is owned exclusively by `oxfmt`; there is no additional formatter configuration, check or hook.

## Hook jobs

Per-component snippets in `templates/hooks/`, expanded only for selected components:

- `node.oxlint.yml`: `oxlint {staged_files}` on `*.{js,jsx,mjs,cjs,ts,tsx,mts,cts}`.
- `node.oxfmt` has no hook snippet; its check stays in the `fast`/`full` task tiers.

The hook job is file-scoped, deterministic and local; no generative LLM/OCR or network command is part of the snippet.
