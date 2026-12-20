# rust profile

`rust` is a profile preset over four components: `rust.rustfmt`, `rust.clippy`, `rust.nextest` and `rust.deny`.
Selecting the profile is equivalent to selecting all four components; a project can add any one with
`components = ["rust.nextest"]` or remove one with `exclude_components = ["rust.deny"]`. Unselected components
materialize no configuration, generated check tasks or hook jobs. The mandatory runtime components `core.sync` and
`core.taskfile` cannot be excluded.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `rust.rustfmt` | `rustfmt.toml` | `rustfmt` | `templates/hooks/rust.rustfmt.yml` |
| `rust.clippy` | `clippy.toml` | `clippy` | none (lint stays in task tiers) |
| `rust.nextest` | none (uses Cargo project metadata) | `nextest` | none (tests stay in task tiers) |
| `rust.deny` | `deny.toml` | `deny` | none (bans/sources stay in task tiers) |

Profile and component metadata is centralized in the DevBase catalog. The executable check contract lives in
`stacks/rust/checks.toml` (base input, not materialized). Each entry names its `component`.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `rustfmt` | `rust.rustfmt` | `rustfmt` | `cargo fmt --all -- --check` | `fast`, `full` |
| `clippy` | `rust.clippy` | `clippy` | `cargo clippy --all-targets --all-features -- -D warnings` | `pre-push`, `full` |
| `nextest` | `rust.nextest` | `cargo-nextest` | `cargo nextest run` | `pre-push`, `full` |
| `deny` | `rust.deny` | `cargo-deny` | `cargo deny --offline check bans sources` | `pre-push`, `full` |

Each selected component's checks are rendered as `dev:check-rust-<id>` in `.devbase/taskfile.yml`, for example
`dev:check-rust-rustfmt`, `dev:check-rust-clippy`, `dev:check-rust-nextest` and `dev:check-rust-deny`. Only selected
components generate tasks. Every required check maps to at least one tier and to `full`; projects map
`<profile>.<id>` check keys (for example `"rust.nextest" = "dev:check-rust-nextest"`) to generated tasks under
`[profile_checks]` in `.devbase/gates.toml`, and those mapped tasks must appear in `full`. The `full` tier remains the
mandatory merge gate.

## Knobs and defaults

- `rustfmt.toml` (component `rust.rustfmt`): edition 2021, max width 100, spaces with tab width 4, Unix newlines,
  field-init and try shorthand enabled, import and module reordering enabled, derive merging enabled. All keys are
  stable rustfmt options.
- `clippy.toml` (component `rust.clippy`): MSRV 1.88, exported API breaking allowed off
  (`avoid-breaking-exported-api = false`), `too-many-arguments-threshold = 7`, `too-many-lines-threshold = 100`,
  `type-complexity-threshold = 250`.
- `deny.toml` (component `rust.deny`, rendered from `stacks/rust/files/deny.toml.tmpl`):
  `[bans] multiple-versions = "warn"` and `wildcards = "allow"`; `[sources] unknown-registry = "deny"`,
  `unknown-git = "deny"`, crates.io in `allow-registry` and `allow-git = []`. The template contains no `[licenses]`
  or `[advisories]` section and no advisory database URL, so `cargo deny --offline check bans sources` stays offline
  and never fetches an advisory database.
- `rust.nextest` intentionally ships no managed configuration file; `cargo nextest run` uses the project's Cargo and
  nextest configuration. Both `rust.nextest` and `rust.deny` are tier-only components with no hook snippet, keeping
  test execution and dependency policy checks out of `pre-commit`.

## License policy boundary

Dependency license policy stays owned by `core.license-policy` (`dev:check-core-license-policy`) as the authoritative
gate. `cargo-deny` is
scoped to `bans` and `sources` only and must not duplicate, relax, weaken or bypass the canonical allow/deny/unknown
rules in `packs/licenses/license-policy.toml` or project `[license.policy]` overrides. If `core.license-policy` is
selected, its check remains required and mapped in `full`; a cargo-deny result never replaces it. The `deny.toml`
template carries no `[licenses]` configuration, and excluding `rust.deny` removes only the bans/sources check and its
artifact.

## Preferred Rust dependencies and toolchain

- Prefer `clap` for Rust CLI argument parsing and subcommands. Avoid hand-rolled parsing and duplicate CLI frameworks
  unless a concrete constraint justifies them; `clap` is permissively licensed (MIT/Apache-2.0), and any tool added
  to DevBase must follow the permissive-only toolchain rule.
- Use `cargo-nextest` (`cargo-nextest = "0.9.154"`, mise registry backend) for test execution and `cargo-deny`
  (`cargo-deny = "0.22.3"`, mise registry backend) for bans and sources policy checks. Both canonical pins live in
  `core/tools.toml` and `mise.toml`; this profile documentation does not pin or install tools by itself. New tool pins
  must be verified as allow-tier licensed, clean-install/binary-start tested and recorded in baseline evidence.
- Checks and hooks are offline and deterministic: `cargo nextest run` runs locally against the Cargo project, and
  `cargo deny --offline check bans sources` uses the local cargo metadata/cache and denies unknown registries or Git
  sources without contacting an advisory database.

## Hook jobs

Per-component snippets in `templates/hooks/`, expanded only for selected components:

- `rust.rustfmt.yml`: `rustfmt --check {staged_files}` on `*.rs`.
- `rust.clippy`, `rust.nextest` and `rust.deny` have no hook snippets; lint, tests and dependency policy checks stay
  in the `pre-push`/`full` task tiers, not in `pre-commit`.

The hook job is file-scoped, deterministic and local; no generative LLM/OCR or network command is part of the snippet.
