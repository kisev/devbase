# Components and profiles

**Language:** English | [Русский](../../ru/reference/components.md)

Components are the first-class attachable units. Profiles (`core`, `docs`, `shell`, `python`, `rust`, `node`,
`typescript`, `go`, `ci`, `security`) are additive presets over their profile's components; `core` always applies. A
profile preset
remains
equivalent to selecting all of its components. Only selected components materialize files, generate
`dev:check-<profile>-<id>` tasks and expand per-component lefthook jobs. The foundation catalog is centralized: profiles
and components are defined by the engine and the profile check/template files under `stacks/<profile>/`.

## Component catalog

| Component | Profile preset | Artifacts | Checks / runtime tasks | Hook job(s) |
| --- | --- | --- | --- | --- |
| `core.sync` | `core` (mandatory runtime) | — | `core.sync-check` -> `dev:check-core-sync-check` | none |
| `core.taskfile` | `core` (mandatory runtime) | — | none (`dev:sync`, `dev:check`, `dev:measure` facade) | none |
| `core.lefthook` | `core` | — | `core.lefthook-validate` -> `dev:check-core-lefthook-validate` | shared job wiring |
| `core.editorconfig` | `core` | `.editorconfig` | none | none |
| `core.license` | `core` | `LICENSE` (MIT) | none (light artifact-only component; no `spdx` validation) | none |
| `core.license-policy` | `core` | none (license pack CLI/policy under `$DEVBASE_RUNTIME/packs/licenses/`) | `core.license-policy` -> `dev:check-core-license-policy` (`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`, `pre-push`/`full`) | none |
| `docs.ryl` | `docs` | `.ryl.toml` | `docs.ryl-check`, `docs.ryl-format` -> `dev:check-docs-ryl-check`, `dev:check-docs-ryl-format` | `ryl-check`, `ryl-format` |
| `docs.tombi` | `docs` | `tombi.toml` | `docs.tombi-lint`, `docs.tombi-format` -> `dev:check-docs-tombi-lint`, `dev:check-docs-tombi-format` | `tombi-lint`, `tombi-format` |
| `docs.markdownlint` | `docs` | `.markdownlint-cli2.jsonc` | `docs.markdownlint` -> `dev:check-docs-markdownlint` | `markdownlint` |
| `docs.mdformat` | `docs` | `.mdformat.toml` | `docs.mdformat` -> `dev:check-docs-mdformat` | `mdformat` |
| `shell.shellcheck` | `shell` | `.shellcheckrc` | `shell.shellcheck` -> `dev:check-shell-shellcheck` | `shellcheck` |
| `shell.shfmt` | `shell` | none (reads `.editorconfig`) | `shell.shfmt` -> `dev:check-shell-shfmt` | `shfmt` |
| `python.ruff` | `python` | `ruff.toml` | `python.ruff-check`, `python.ruff-format` -> `dev:check-python-ruff-check`, `dev:check-python-ruff-format` | `ruff-check`, `ruff-format` |
| `python.ty` | `python` | `ty.toml` | `python.ty` -> `dev:check-python-ty` (`ty check .`) | none (types run in tiers) |
| `python.uv` | `python` | none (project owns `pyproject.toml`/`uv.lock`) | `python.uv-lock` -> `dev:check-python-uv-lock` (`uv lock --check`, `fast`/`full`) | `uv-lock` on `pyproject.toml`/`uv.lock` |
| `python.pytest` | `python` | none | `python.pytest` -> `dev:check-python-pytest` (`uv run pytest`, `pre-push`/`full`) | none (tests stay out of hooks) |
| `rust.rustfmt` | `rust` | `rustfmt.toml` | `rust.rustfmt` -> `dev:check-rust-rustfmt` | `rustfmt` |
| `rust.clippy` | `rust` | `clippy.toml` | `rust.clippy` -> `dev:check-rust-clippy` | none (clippy runs in tiers) |
| `rust.nextest` | `rust` | none | `rust.nextest` -> `dev:check-rust-nextest` (`cargo nextest run`, `pre-push`/`full`) | none (tests stay out of hooks) |
| `rust.deny` | `rust` | `deny.toml` (`[bans]`/`[sources]` only) | `rust.deny` -> `dev:check-rust-deny` (`cargo deny --offline check bans sources`, `pre-push`/`full`) | none (policy stays in tiers) |
| `node.oxlint` | `node` | `.oxlintrc.json` | `node.oxlint` -> `dev:check-node-oxlint` | `oxlint` |
| `node.oxfmt` | `node` | `.oxfmtrc.json` (required formatter) | `node.oxfmt` -> `dev:check-node-oxfmt` | none (check runs in `fast`/`full` tiers) |
| `typescript.oxlint` | `typescript` | `.oxlintrc.json` | `typescript.oxlint` -> `dev:check-typescript-oxlint` (`oxlint .`, `fast`/`full`) | `oxlint` on JS/TS staged files |
| `typescript.oxfmt` | `typescript` | `.oxfmtrc.json` | `typescript.oxfmt-format` -> `dev:check-typescript-oxfmt-format` (`oxfmt --check .`, `fast`/`full`) | none |
| `typescript.tsc` | `typescript` | none | `typescript.tsc` -> `dev:check-typescript-tsc` (`tsc --noEmit`, `fast`/`full`) | none |
| `typescript.vitest` | `typescript` | none | `typescript.vitest` -> `dev:check-typescript-vitest` (`vitest run`, `pre-push`/`full`) | none (tests stay out of hooks) |
| `ci.actionlint` | `ci` | none | `ci.actionlint` -> `dev:check-ci-actionlint` (`actionlint -no-color -shellcheck= -pyflakes=`, `fast`/`full`) | `actionlint` on staged `.github/workflows/*.{yml,yaml}` |
| `ci.zizmor` | `ci` | none | `ci.zizmor` -> `dev:check-ci-zizmor` (`zizmor --offline --format plain --no-progress --color never .github/workflows`, `fast`/`full`) | `zizmor-workflows`/`zizmor-actions` on staged workflow/action YAML |
| `ci.github` | `ci` | managed `.github/workflows/devbase-{fast,pre-push,full,security,docs-site}.yml` and `.github/actions/devbase-setup/action.yml` | none (artifact-only `github-actions` category) | none |
| `go.fmt` | `go` | none | `go.gofmt` -> `dev:check-go-gofmt` (`files=$(gofmt -l .) && test -z "$files"`, `fast`/`full`) | `gofmt` on staged `*.go` files |
| `go.vet` | `go` | none | `go.vet` -> `dev:check-go-vet` (`go vet ./...`, `fast`/`full`) | none (vet stays in tiers) |
| `go.staticcheck` | `go` | none | `go.staticcheck` -> `dev:check-go-staticcheck` (`staticcheck ./...`, `fast`/`full`) | none (lint stays in tiers) |
| `go.govulncheck` | `go` | none | `go.govulncheck` -> `dev:check-go-govulncheck` (`govulncheck ./...`, `full` only) | none (full-only, no hook) |
| `security.secrets` | `security` (optional, opt-in) | none (check-only) | `security.secrets` -> `dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`, `full` only) | none (existing `secret-scan` hook stays the only secret hook) |
| `security.vulnerabilities` | `security` (optional, opt-in) | none (check-only) | `security.vulnerabilities` -> `dev:check-security-vulnerabilities` (`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`, `full` only) | none (full-only, no hook) |

The `core` preset includes the two license components by default: `core.license` is a light artifact-only component
rendering the MIT `LICENSE` from the `packs/licenses/LICENSE.tmpl` template with generic `@@CONFIG:<path>@@` values for
`[license] copyright_holder` and `copyright_year` (no `spdx` field is required or validated), and `core.license-policy`
runs the offline dependency license check through the separate `packs/licenses/` pack. The license domain is not part of
core logic: core has no license validation or bundled evaluator, and the pack owns `license_policy.py`,
`license-policy.toml` and `LICENSE.tmpl`. `core.license-policy` runs only in `pre-push` and `full` (not `fast`) and has
no `pre-commit` hook. Existing projects can exclude `core.license` to keep their own license and can exclude
`core.license-policy` to remove its task, pack and gate requirement. See the
[License policy reference](license-policy.md) for tiers, overrides, offline metadata, CLI behavior and pack boundary.

The legacy Node profile has exactly two components: `node.oxlint` and `node.oxfmt`. `oxfmt` is the required formatter;
no additional formatter component, template, check, hook or canonical pin is shipped for `node`. The Python preset is
the set of `python.ruff`, `python.ty`, `python.uv` and `python.pytest`; its type check is `python.ty` using `ty.toml`
with Python 3.12 and `.devbase` exclusion, `python.uv` runs `uv lock --check` with a staged-file hook, and
`python.pytest` runs `uv run pytest` in `pre-push`/`full` without a hook. The Rust preset is the set of `rust.rustfmt`,
`rust.clippy`, `rust.nextest` and `rust.deny`; `deny.toml` is limited to `[bans]` and `[sources]`, and
`core.license-policy` remains the authoritative dependency license gate.

The optional `typescript` profile is the set of `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and
`typescript.vitest` on Node LTS `26.15.1` with npm and `package-lock.json` as the pinned default runtime. Preferred
dependencies are one Oxc stack plus `tsc --noEmit` and Vitest. Bun is optional and user-installed only, is not pinned,
and carries a `NOASSERTION`/statically linked LGPL license caveat outside the permissive allow tier; `bun.lock`,
`bun.lockb` and lockfile-less `package.json` fail closed in license policy. Because `node.oxlint`/`node.oxfmt` and
`typescript.oxlint`/`typescript.oxfmt` materialize the same `.oxlintrc.json`/`.oxfmtrc.json` destinations, selecting
colliding components (including `node` with `typescript`) fails closed before writes with an error naming destination
and components; resolve it by selecting one profile or excluding a conflicting component. The optional `go` profile is
the set of `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`, prefers the Go standard library and `flag` CLI
package, pins `go = "1.27.5"`, `staticcheck = "2026.2.2"` and
`"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`, and runs `govulncheck ./...` in `full` only with the documented
vulnerability-database/network caveat. See [Stack profiles and preferred dependencies](stacks.md) for the full
per-stack checks, pins, backends, licenses and hooks.

The optional `security` profile is the additive, opt-in preset over the check-only components `security.secrets` and
`security.vulnerabilities`; `core` alone never selects it. Both components materialize no managed artifacts or hooks,
generate only `dev:check-security-secrets` and `dev:check-security-vulnerabilities` in `full` (not `fast`/`pre-push`) and
map under `[profile_checks]` with keys `security.secrets` and `security.vulnerabilities`. They reuse the existing
`gitleaks = "8.30.1"` and `trivy = "0.77.0"` pins with no new pin, keep the existing `core.lefthook` staged `secret-scan`
hook as the only secret hook, require a separately provisioned offline Trivy cache, and leave `packs/licenses/` and
`core.license-policy` authoritative and unchanged. See [Security profile and checks](security.md).

## Mandatory runtime components

`core.sync` and `core.taskfile` cannot be excluded. Unknown components and mandatory exclusions fail `sync` and `check`
before writing any file. `exclude_components` removes non-mandatory components from the effective selection; for
example `exclude_components = ["core.license"]` keeps an existing unmanaged `LICENSE` without configuring `[license]`.

## Check contracts

Each `stacks/<profile>/checks.toml` declares executable contracts with fields `id`, `component`, `tool`, `description`,
`command`, `tiers` and optional boolean `strict_tiers`. The runtime resolves selected checks as
`dev:check-<profile>-<id>`. A check with `strict_tiers = true` must place its mapped task and any separately scheduled
own generated task in every declared tier and outside undeclared tiers during explicit gate validation; other explicit
arrays keep independent tiers, order and repetition. `core.license-policy` sets `strict_tiers` for `pre-push`/`full`.
Every required selected component check must be mapped under `[profile_checks]` in
`.devbase/gates.toml` to a task that appears in `full`; check keys keep the form `<profile>.<check_id>`. The
`core.license-policy` check is a `pre-push`/`full` check and must not be placed in `fast` or a commit hook. New
stack checks follow the same selected-component rule: `python.pytest`, `typescript.vitest`, `rust.nextest` and
`rust.deny` run in `pre-push`/`full` without hooks, `go.govulncheck` runs in `full` only without a hook or `pre-push`
entry, and every selected component check must map in `full`; selected `ci.actionlint`/`ci.zizmor` checks map to
`dev:check-ci-actionlint`/`dev:check-ci-zizmor` in `fast`/`full` with required tools that cannot be excluded. Selected
security checks map `"security.secrets" = "dev:check-security-secrets"` and
`"security.vulnerabilities" = "dev:check-security-vulnerabilities"` in `full` only without hooks; excluding a security
component removes only its own task and gate requirement while preserving selected `core.license-policy`. See
[Stack profiles and preferred dependencies](stacks.md), [Security profile and checks](security.md), [CI reference](ci.md),
[Configuration](config.md), [Gates](gates.md) and [CLI](cli.md).
