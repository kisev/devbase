# docs profile

`docs` is a profile preset over four components. Selecting the profile is equivalent to selecting all four components;
a project can instead add individual components with `components = ["docs.ryl"]` or remove selected ones with
`exclude_components = ["docs.tombi"]`. Excluded or unselected components materialize no configuration, generated check
tasks or hook jobs. The mandatory runtime components `core.sync` and `core.taskfile` cannot be excluded.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `docs.ryl` | `.ryl.toml` | `ryl-check`, `ryl-format` | `templates/hooks/docs.ryl.yml` |
| `docs.tombi` | `tombi.toml` | `tombi-lint`, `tombi-format` | `templates/hooks/docs.tombi.yml` |
| `docs.markdownlint` | `.markdownlint-cli2.jsonc` | `markdownlint` | `templates/hooks/docs.markdownlint.yml` |
| `docs.mdformat` | `.mdformat.toml` | `mdformat` | `templates/hooks/docs.mdformat.yml` |

Profile and component metadata is centralized in the DevBase catalog. The executable check contract lives in
`stacks/docs/checks.toml` (base input, not materialized). Each entry names its `component`.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `ryl-check` | `docs.ryl` | `ryl` | `ryl check .` | `fast`, `full` |
| `ryl-format` | `docs.ryl` | `ryl` | `ryl format --check .` | `fast`, `full` |
| `tombi-lint` | `docs.tombi` | `tombi` | `tombi lint --offline .` | `fast`, `full` |
| `tombi-format` | `docs.tombi` | `tombi` | `tombi format --check --offline .` | `fast`, `full` |
| `markdownlint` | `docs.markdownlint` | `markdownlint` | `markdownlint-cli2 "**/*.md" "#.agents/**" "#.git/**" "#.devbase/**"` | `fast`, `full` |
| `mdformat` | `docs.mdformat` | `mdformat` | `find . -type d \( -name .git -o -name .agents -o -name .devbase -o -name node_modules \) -prune -o -type f -name '*.md' -print0 \| xargs -0 -r mdformat --check --exclude 'skills/**'` | `fast`, `full` |

Each selected component's checks are rendered as `dev:check-docs-<id>` in `.devbase/taskfile.yml`, for example
`dev:check-docs-ryl-check`, `dev:check-docs-ryl-format`, `dev:check-docs-markdownlint` and
`dev:check-docs-mdformat`. Only selected components generate tasks: selecting `docs.ryl` alone generates
`dev:check-docs-ryl-check` and `dev:check-docs-ryl-format` and no other docs check task, and excluding `docs.tombi`
omits `dev:check-docs-tombi-lint` and `dev:check-docs-tombi-format`. Every required check maps to at least one tier and
to `full`; projects map `<profile>.<id>` check keys to generated tasks under `[profile_checks]` in
`.devbase/gates.toml`, and those mapped tasks must appear in `full`. The `full` tier remains the mandatory merge gate.

## Knobs and defaults

- `.ryl.toml` (component `docs.ryl`): `[files] yaml = ["**/*.yaml", "**/*.yml"]`; lint enables `anchors`, `braces`,
  `brackets`, `colons`, `commas`, `empty-lines`, `hyphens`, `indentation`, `key-duplicates`,
  `new-line-at-end-of-file`, `new-lines` and `trailing-spaces`, and disables `comments-indentation`, `document-end`,
  `document-start`, `empty-values`, `float-values`, `key-ordering`, `octal-values` and `quoted-strings`. `comments`
  warns with `min-spaces-from-content = 1`, `line-length` warns with `max = 120`, and `truthy` allows
  `["true", "false"]` with `check-keys = false` at warning level. Formatting uses `[format] quote-style = "preserve"`.
  The `docs.ryl` template is static and does not interpolate `overrides.paths` patterns; use repository ignore files and
  hook globs for exclusions.
- `tombi.toml` (component `docs.tombi`) includes `**/*.toml`. `files.exclude` is rendered from
  `overrides.paths.tombi`. Formatting uses line width 100, space indentation width 2 and LF line endings. Lint rules
  use `key-empty = "error"` and ordering rules use `"warn"`.
- `.markdownlint-cli2.jsonc` (component `docs.markdownlint`): auto-detected by `markdownlint-cli2`; the top-level
  `config` object holds `default: true`, `MD013` line length 120 (code blocks, tables and headings exempt),
  `MD024.siblings_only: true`, inline HTML allowed (`MD033: false`) and first-line heading required (`MD041: true`);
  the top-level `ignores` array is rendered from `overrides.paths.markdownlint`.
- `.mdformat.toml` (component `docs.mdformat`): `wrap = "keep"`, consecutive list numbering enabled, LF endings,
  validation enabled. The `exclude` key is intentionally omitted because mdformat 1.0 allows it only on Python 3.13
  and DevBase pins Python 3.12; use CLI `--exclude` patterns plus repository ignore files and hook globs for
  exclusions. Full-gate mdformat uses a `find` exclusion for `.git`, `.agents`, `.devbase` and `node_modules` and
  passes `--exclude 'skills/**'` so mdformat 1.0.0 on Python 3.12 does not reformat YAML frontmatter in skill files;
  `markdownlint` still validates skill Markdown and the required gates are unchanged.

## Hook jobs

Each component has its own snippet in `templates/hooks/`, expanded under `pre-commit.jobs` only when that component is
selected:

- `docs.ryl.yml`: `ryl check {staged_files}` and `ryl format --check {staged_files}` on `*.{yaml,yml}`.
- `docs.tombi.yml`: `tombi lint --offline {staged_files}` and `tombi format --check --offline {staged_files}` on
  `*.toml`.
- `docs.markdownlint.yml`: `markdownlint-cli2 {staged_files}` on `*.{md,markdown}` (using auto-detected
  `.markdownlint-cli2.jsonc`).
- `docs.mdformat.yml`: `mdformat --check --exclude 'skills/**' {staged_files}` on `*.{md,markdown}`, preserving
  skill frontmatter while keeping markdownlint coverage intact.

All jobs are file-scoped, deterministic and run offline against local config files. No generative LLM/OCR or network
command is part of any snippet.
