# Stack profiles and preferred dependencies

**Language:** English | [Русский](../../ru/reference/stacks.md)

DevBase ships additive stack profiles over the centralized component catalog: `python` and `rust` are expanded presets
over four components each, while `typescript` and `go` are optional profiles. The legacy `node` profile remains
available. `core` always applies, and only selected components materialize artifacts, generated
`dev:check-<profile>-<id>` tasks and per-component lefthook jobs. See [Components](components.md) for the full catalog
and [Gates](gates.md) for tier rules.

## Selecting expanded stack components

Selecting a stack preset is equivalent to selecting all of its components explicitly. Individual components can be
attached with `components` or removed with `exclude_components`; unselected components produce no artifacts, tasks or
hooks:

```toml
[devbase]
profiles = ["core", "typescript"]
components = []
exclude_components = ["typescript.vitest"]
extensions = []
```

## Staged inputs

The installed pre-commit hook and `task --offline dev:staged` check the active Git index,
including on the first commit. A missing staged destination stops the run before file
filters apply. Restore its working copy or stage the deletion. Renames require only the
destination. Tree checks still read working files.

Read-only jobs run in place when staged files match. For partial edits DevBase copies
visible project files and the active index into a temporary directory. Only split
destinations receive indexed bytes and executable modes. Other local edits remain
visible. Independent jobs can still require a staged deletion, such as a package manifest.

The view shares Git metadata and can link ignored data back to writable originals.
Even `ruff check` can populate an existing ignored `.ruff_cache` through a link.
Use trusted jobs, private dependencies and disposable caches. Keep `TMPDIR` and
persistent logs outside the checkout. Explicit `stage_fixed` projects retain
Lefthook's native stash and re-stage behavior. For timing comparisons keep staged
blobs and jobs identical and change only the unstaged bytes.

## Keep your Tombi rules

Use a DevBase revision that supports `project_owned_configs`. Commit a regular `tombi.toml` at the project
root. Merge these settings into `.devbase/config.toml`, keeping your other selections:

```toml
[devbase]
profiles = ["core"]
components = ["docs.tombi"]
exclude_components = ["core.license"]

[overrides]
project_owned_configs = ["tombi.toml"]
```

This example keeps an existing license. Run `task dev:setup` for initial adoption. In an existing gates file,
map both `docs.tombi-lint` and `docs.tombi-format` to `dev:check-docs-tombi-lint` and
`dev:check-docs-tombi-format` respectively and include both tasks in `fast` and `full`.

If DevBase already manages the file, `task dev:sync` reports `RELEASE tombi.toml` and drops its manifest
entry without touching the file. Remove any obsolete managed header yourself. Run `task dev:check` and repeat
sync to confirm `No changes`. A missing file, symlink or directory fails validation. Removing the option restores
management on sync. Review any conflict with the template before replacing your rules.

Only `tombi.toml` is supported. Both offline tasks and staged jobs use Tombi's own rules. Set exclusions directly
in the file, including those for managed files. `overrides.paths.tombi` only affects the managed template.

### Separate lint and format exclusions

Both checks remain required. In the project-owned `tombi.toml`, use native `[[overrides]]` to turn off
one check for matching files. This example keeps lint on vendored Python manifests, checks only formatting
on `root.toml` and excludes Cargo manifests and `.devbase` from both:

```toml
[files]
exclude = [".devbase/**", "**/Cargo.toml"]

[lint.rules]
key-empty = "error"

[[overrides]]
files.include = ["vendor/**/pyproject.toml"]
format.enabled = false

[[overrides]]
files.include = ["root.toml"]
lint.enabled = false
```

Run `task dev:check-docs-tombi-lint` and `task dev:check-docs-tombi-format` to check the tree.
The synced and remote pre-commit jobs use the same rules for staged paths, including nested files with
`glob_matcher: doublestar`. Tombi opens the staged files at their project-relative paths.
Neither check rewrites files.

### Check tool.uv with a pinned schema

Ordinary `tombi lint --offline` can warn about a missing external schema and still succeed.
To catch a string such as `package = "invalid"` under `[tool.uv]` even on a fresh machine,
select `docs.tombi` and add exact paths to the existing `[overrides]` in `.devbase/config.toml`:

```toml
[overrides]
tombi_uv = ["pyproject.toml", "vendor/with space/pyproject.toml"]
```

List only existing regular files relative to the project root. Duplicates, globs, aliases,
symlinks and missing working copies fail. Run `task dev:sync` after changing the list.
Omit it or use `[]` for the default behavior with no additional invocation.

`task --offline dev:check-docs-tombi-lint` runs ordinary lint first. After success, one
additional `tombi lint --offline --no-cache --error-on-warnings` checks private copies at
the same relative paths. Its temporary `[[schemas]]` binds only `tool.uv` to the original
uv 0.14.0 schema. The verified runtime carries the schema and MIT notice. Neither uv nor a
download is required. Missing or corrupt inputs block the check. Restore a damaged runtime
with `task dev:setup` from the reviewed revision.

The batch uses the root `tombi.toml` file filters and native `[[overrides]]` lint switches.
Tree discovery respects `files.include`. The hook passes only explicitly staged paths on the
list, using indexed content and Tombi's explicit-path semantics. File exclusions and lint
disables apply. A format-only exclusion keeps lint active. Remove conflicting `#:schema`
or `# tombi:` directives from selected files. The extra pass treats warnings as errors.
Ordinary lint and format retain their settings and cache. Other external schemas, such as
Ruff or Mypy, still depend on their availability to ordinary Tombi.

## Shell formatting

Select `shell.shfmt` independently to keep project indentation without adding ShellCheck. For a new consumer
with its own `.editorconfig`, use:

```toml
[devbase]
profiles = ["core"]
components = ["shell.shfmt"]
exclude_components = ["core.editorconfig"]

[overrides]
exclude = ["**/generated/*.sh"]

[overrides.paths]
shfmt = ["vendor/**"]
```

`task dev:check-shell-shfmt` checks the working copies of tracked regular `.sh` files in `fast` and `full`.
Use `git add` to include new scripts. Untracked dependencies, symlinks and scripts under `.agents`, `.git`
or `.devbase` are skipped. The pre-commit job reads changed script bytes from the active Git index, including
partial staging. Both modes use the visible project EditorConfig settings. The check never writes files.

Global and shfmt exclusions add up. Match paths from the project root, case sensitively. `*`, `?` and character
classes match within one segment. `**` matches zero or more segments. To restrict a check further, pass literal
project-relative paths after `--`. Absolute paths and `..` are invalid.

Task supplies `DEVBASE_RUNTIME` to the check. Internal CLI examples:

```text
python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" check-shfmt -- "tools/build app.sh"
python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" check-shfmt --staged -- "tools/build app.sh"
```

The staged hook uses the locked engine until `task dev:sync`. Sync may remove `.editorconfig` if
its component is excluded. Save any settings you want to keep before changing ownership.

## Python: uv, ruff, ty and pytest

The `python` profile contains `python.ruff`, `python.ty`, `python.uv` and `python.pytest`.

| Component | Check id | Command | Tiers | Hook |
| --- | --- | --- | --- | --- |
| `python.ruff` | `ruff-check`, `ruff-format` | `ruff check .`, `ruff format --check .` | `fast`, `full` | `python.ruff` staged files |
| `python.ty` | `ty` | `ty check .` | `fast`, `full` | none |
| `python.uv` | `uv-lock` | `uv lock --check` | `fast`, `full` | `python.uv` on `pyproject.toml`/`uv.lock` |
| `python.pytest` | `pytest` | `uv run pytest` | `pre-push`, `full` | none |

Preferred stack guidance: use `uv` for environments, lockfiles and command execution (`uv sync`, `uv lock --check`,
`uv run`), `ruff` for linting and formatting, `ty` for type checking and `pytest` when tests are adopted. Keep starter
projects standard-library only (`argparse`/`unittest`) with no third-party runtime dependency and opt into
`python.pytest` only when tests need pytest. `python.uv` pins `uv = "0.14.0"` (mise registry backend, Apache-2.0 OR
MIT) and `python.pytest` pins `"pipx:pytest" = "9.2.0"` (pipx backend, MIT). `pytest` stays out of `fast` and out of
commit hooks.

Rejected higher-sprawl alternatives: do not add a second environment or lockfile manager (`Poetry`, Conda or
`pip-tools`) alongside `uv`, a second lint/format stack (`Black`, `isort`, `Flake8` or `Pylint`) alongside `ruff`,
another type checker (for example `mypy` or `pyright`) alongside `ty`, or a second test runner or parallel test stack
alongside `pytest`. Keep one tool per role: prefer `uv`/`ruff`/`ty`/`pytest` where selected, and avoid third-party
runtime dependencies for standard-library starters (`argparse`/`unittest`).

## TypeScript: one Oxc stack, tsc and Vitest on Node LTS/npm

The `typescript` profile contains `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and `typescript.vitest`.
It materializes `.oxlintrc.json` from `stacks/typescript/files/.oxlintrc.json.tmpl` and `.oxfmtrc.json` from
`stacks/typescript/files/.oxfmtrc.json.tmpl`.

| Component | Check id | Command | Tiers | Hook |
| --- | --- | --- | --- | --- |
| `typescript.oxlint` | `oxlint` | `oxlint .` | `fast`, `full` | `typescript.oxlint` staged files |
| `typescript.oxfmt` | `oxfmt-format` | `oxfmt --check .` | `fast`, `full` | none |
| `typescript.tsc` | `tsc` | `tsc --noEmit` | `fast`, `full` | none |
| `typescript.vitest` | `vitest` | `vitest run` | `pre-push`, `full` | none |

Node LTS `26.15.1` with npm and `package-lock.json` is the pinned and default runtime and package manager. Additional
canonical pins are `"npm:oxlint" = "1.99.0"` (npm, MIT), `"npm:oxfmt" = "0.84.0"` (npm, MIT),
`"npm:typescript" = "7.1.2"` (npm, Apache-2.0) and `"npm:vitest" = "5.1.2"` (npm, MIT). The preferred dependency stack
is one Oxc stack (`oxlint` plus `oxfmt`) for lint and format, `tsc --noEmit` for type checking and Vitest for tests;
avoid a second linter, formatter or test runner unless a concrete constraint is recorded as a project deviation.

**Bun is optional and user-installed only.** DevBase does not pin Bun, provide a Bun profile tool or make Bun a default
runtime, package manager, template dependency, hook or check dependency. GitHub reports `NOASSERTION` for Bun's license
and statically linked LGPL components, so Bun does not meet the permissive allow-tier pinned-tool rule. Do not add a
`bun` pin to `core/tools.toml` or `mise.toml`. `bun.lock`, `bun.lockb` and lockfile-less `package.json` remain
unsupported and trigger coverage warnings in `core.license-policy`. Use npm with `package-lock.json` for inventory.

The legacy `node` profile (`node.oxlint`, `node.oxfmt`) is preserved unchanged. Both `node` and `typescript`
materialize `.oxlintrc.json` and `.oxfmtrc.json`; selecting `node` with `typescript`, `node.oxlint` with
`typescript.oxlint`, or `node.oxfmt` with `typescript.oxfmt` fails closed before any write with an error naming the
colliding destination and components. Resolve the collision by selecting one profile or excluding the conflicting
component with `exclude_components`; non-conflicting combinations remain valid.

## Rust: rustfmt, clippy, cargo-nextest and cargo-deny bans/sources

The `rust` profile contains `rust.rustfmt`, `rust.clippy`, `rust.nextest` and `rust.deny`.

| Component | Check id | Command | Tiers | Hook |
| --- | --- | --- | --- | --- |
| `rust.rustfmt` | `rustfmt` | `cargo fmt --all -- --check` | `fast`, `full` | `rust.rustfmt` staged files |
| `rust.clippy` | `clippy` | `cargo clippy --all-targets --all-features -- -D warnings` | `pre-push`, `full` | none |
| `rust.nextest` | `nextest` | `cargo nextest run` | `pre-push`, `full` | none |
| `rust.deny` | `deny` | `cargo deny --offline check bans sources` | `pre-push`, `full` | none |

Prefer `clap` for Rust CLI argument parsing and subcommands over hand-rolled parsing or duplicate CLI frameworks.
The canonical pins are `cargo-nextest = "0.9.154"` (mise registry, MIT OR Apache-2.0) and `cargo-deny = "0.22.3"` (mise
registry, MIT OR Apache-2.0, alongside the retained `rust = "1.100.1"` toolchain pin).

`rust.deny` manages `deny.toml` from `stacks/rust/files/deny.toml.tmpl` and is intentionally limited to `[bans]` and
`[sources]`: no `[licenses]` or `[advisories]` section, no license rules and no advisory database URL. The check is
offline and never fetches an advisory database. `core.license-policy`
(`dev:check-core-license-policy`) reports license evidence separately. The report is advisory.
The cargo-deny bans/sources checks remain blocking. Excluding `rust.deny` removes only those checks and their artifact.
Neither `rust.nextest` nor `rust.deny` has a commit hook.

## Go: gofmt, go vet, staticcheck and govulncheck

The `go` profile contains `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`.

| Component | Check id | Command | Tiers | Hook |
| --- | --- | --- | --- | --- |
| `go.fmt` | `gofmt` | `files=$(gofmt -l .) && test -z "$files"` | `fast`, `full` | `go.fmt` on staged `*.go` files |
| `go.vet` | `vet` | `go vet ./...` | `fast`, `full` | none |
| `go.staticcheck` | `staticcheck` | `staticcheck ./...` | `fast`, `full` | none |
| `go.govulncheck` | `govulncheck` | `govulncheck ./...` | `full` | none |

The `go.fmt` command preserves `gofmt`'s exit status and stderr. Unformatted files, Go syntax errors and a missing
`gofmt` binary all fail the check instead of reporting empty stdout as clean.

The Go toolchain is pinned as `go = "1.27.5"` (mise registry, BSD-3-Clause); `gofmt` and `go vet` ship with Go and need
no separate pin. `staticcheck = "2026.2.2"` (mise registry, MIT) and
`"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` (go backend, BSD-3-Clause) are pinned tooling dependencies, not
application runtime dependencies.

Prefer the Go standard library first and keep third-party dependencies minimal. For a Go CLI, use the standard-library
`flag` package by default; add a CLI framework only when a concrete constraint justifies it. Only `go.fmt` has a hook.

`govulncheck ./...` runs in `full` only, never in `pre-push` or a commit hook. By default it consults the Go
vulnerability database, so a clean run may need network access or a locally available database/cache. Offline or
air-gapped environments need a pre-populated module cache and a local vulnerability database (for example through
`govulncheck`'s `-db` option or an internal mirror) before running the check. An unreachable vulnerability database is a
failure, not a passing scan; record an explicit reviewed exception instead of treating it as clean. Offline unit
fixtures never invoke `govulncheck` and require no network access.

## Pins, licenses, clean installs and offline verification

Every new or retained tool pin is explicit in `core/tools.toml` and mirrored in `mise.toml` with its backend and
permissive/allow-tier license: `uv` (mise registry, Apache-2.0 OR MIT), `pipx:pytest` (pipx, MIT), `node` (mise
registry, MIT), `npm:oxlint` (npm, MIT), `npm:oxfmt` (npm, MIT), `npm:typescript` (npm, Apache-2.0), `npm:vitest` (npm,
MIT), `cargo-nextest` (mise registry, MIT OR Apache-2.0), `cargo-deny` (mise registry, MIT OR Apache-2.0), `go` (mise
registry, BSD-3-Clause), `staticcheck` (mise registry, MIT) and `go:golang.org/x/vuln/cmd/govulncheck` (go backend,
BSD-3-Clause). No `bun` pin exists.

Each selected pin must install cleanly in a clean environment, start its binary and be recorded with exact commands,
exit codes and durations in [Baseline](baseline.md) before it is treated as evidence. Unit tests alone do not prove
clean installation or binary startup. Per-stack offline tests (`tests/test_stack_python.py`,
`tests/test_stack_typescript.py`, `tests/test_stack_rust.py`, `tests/test_stack_go.py`), shared template/hook/offline
tests and bilingual documentation tests run without network access and contain no secrets. Stack docs and the root
README/AGENTS guidance keep English and Russian pages and fenced examples in sync.

Commit messages in DevBase and generated projects follow Conventional Commits 1.0.0; see the copyable
[commits.md](../../../templates/planning-rules/commits.md) fragment. This remains a documented convention only, not a
new required gate, hook or tool.
