# rust profile

`rust` is a profile preset over two components: `rust.rustfmt` and `rust.clippy`. Selecting the profile is equivalent
to selecting both components; a project can add either component individually with `components = ["rust.clippy"]` or
remove one with `exclude_components = ["rust.clippy"]`. Unselected components materialize no configuration, generated
check tasks or hook jobs. The mandatory runtime components `core.sync` and `core.taskfile` cannot be excluded.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `rust.rustfmt` | `rustfmt.toml` | `rustfmt` | `templates/hooks/rust.rustfmt.yml` |
| `rust.clippy` | `clippy.toml` | `clippy` | none (lint stays in task tiers) |

Profile and component metadata is centralized in the DevBase catalog. The executable check contract lives in
`stacks/rust/checks.toml` (base input, not materialized). Each entry names its `component`.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `rustfmt` | `rust.rustfmt` | `rustfmt` | `cargo fmt --all -- --check` | `fast`, `full` |
| `clippy` | `rust.clippy` | `clippy` | `cargo clippy --all-targets --all-features -- -D warnings` | `pre-push`, `full` |

Each selected component's checks are rendered as `dev:check-rust-<id>` in `.devbase/taskfile.yml`, for example
`dev:check-rust-rustfmt` and `dev:check-rust-clippy`. Only selected components generate tasks. Every required check maps
to at least one tier and to `full`; projects map `<profile>.<id>` check keys to generated tasks under
`[profile_checks]` in `.devbase/gates.toml`, and those mapped tasks must appear in `full`. The `full` tier remains the
mandatory merge gate.

## Knobs and defaults

- `rustfmt.toml` (component `rust.rustfmt`): edition 2021, max width 100, spaces with tab width 4, Unix newlines,
  field-init and try shorthand enabled, import and module reordering enabled, derive merging enabled. All keys are
  stable rustfmt options.
- `clippy.toml` (component `rust.clippy`): MSRV 1.88, exported API breaking allowed off
  (`avoid-breaking-exported-api = false`), `too-many-arguments-threshold = 7`, `too-many-lines-threshold = 100`,
  `type-complexity-threshold = 250`.

## Hook jobs

Per-component snippets in `templates/hooks/`, expanded only for selected components:

- `rust.rustfmt.yml`: `rustfmt --check {staged_files}` on `*.rs`.
- `rust.clippy` has no hook snippet; lint stays in the task tiers, not in `pre-commit`.

The hook job is file-scoped, deterministic and local; no generative LLM/OCR or network command is part of the snippet.
