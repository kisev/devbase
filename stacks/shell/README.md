# shell profile

`shell` is a profile preset over two components. Selecting the profile is equivalent to selecting both components;
a project can add either component individually with `components = ["shell.shfmt"]` or remove one with
`exclude_components = ["shell.shellcheck"]`. Unselected components materialize no configuration, generated check tasks
or hook jobs. The mandatory runtime components `core.sync` and `core.taskfile` cannot be excluded.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `shell.shellcheck` | `.shellcheckrc` | `shellcheck` | `templates/hooks/shell.shellcheck.yml` |
| `shell.shfmt` | none (reads `[*.sh]` from core `.editorconfig`) | `shfmt` | `templates/hooks/shell.shfmt.yml` |

The executable check contract lives in `stacks/shell/checks.toml` (base input, not materialized). Each entry names its
`component`.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `shellcheck` | `shell.shellcheck` | `shellcheck` | `find . -type d \( -name .git -o -name .agents -o -name .devbase \) -prune -o -type f -name '*.sh' -print0 \| xargs -0 -r shellcheck` | `fast`, `full` |
| `shfmt` | `shell.shfmt` | `shfmt` | `find . -type d \( -name .git -o -name .agents -o -name .devbase \) -prune -o -type f -name '*.sh' -print0 \| xargs -0 -r shfmt -d` | `fast`, `full` |

Each selected component's checks are rendered as `dev:check-shell-<id>` in `.devbase/taskfile.yml`, for example
`dev:check-shell-shellcheck` and `dev:check-shell-shfmt`. Only selected components generate tasks. Every required check
maps to at least one tier and to `full`; projects map `<profile>.<id>` check keys to generated tasks under
`[profile_checks]` in `.devbase/gates.toml`, and those mapped tasks must appear in `full`. The `full` tier remains the
mandatory merge gate.

## Knobs and defaults

- `.shellcheckrc` (component `shell.shellcheck`): `shell=bash`, `enable=all`, `external-sources=false`,
  `source-path=SCRIPTDIR`. ShellCheck reads the file automatically from the repository root.
- `shfmt` (component `shell.shfmt`) reads its settings from `[*.sh]` in the core `.editorconfig` materialized by
  `core.editorconfig`: `indent_style = space`, `indent_size = 2`, `binary_next_line = true`,
  `switch_case_indent = true`, `space_redirects = true`, `keep_padding = false`.

## Hook jobs

Per-component snippets in `templates/hooks/`, expanded only for selected components:

- `shell.shellcheck.yml`: `shellcheck {staged_files}` on `*.sh`.
- `shell.shfmt.yml`: `shfmt -d {staged_files}` on `*.sh`.

Both are file-scoped, deterministic and local; no generative LLM/OCR or network command is part of any snippet.
