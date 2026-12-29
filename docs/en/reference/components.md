# Components and profiles

**Language:** English | [Русский](../../ru/reference/components.md)

The root [Taskfile](config.md) selects additive presets and individual components.
`DEVBASE_PROFILES` or neither selector implies `core`. With `DEVBASE_PRESETS: []`, only
`core.sync` and `core.taskfile` are mandatory. Selected jobs need prek independently of
`core.prek`. Only the core hook bundle needs Gitleaks for staged secret scanning.
All tier placements below apply when using the [native tiers](gates.md).
The project owns delivered files. Removing a selection leaves its existing files and hooks intact.

## Component catalog

| Component | Profile preset | Artifacts | Checks / runtime tasks | Hook job(s) |
| --- | --- | --- | --- | --- |
| `core.sync` | `core` (mandatory runtime) | — | `core.sync-check` -> `dev:check-core-sync-check` | none |
| `core.taskfile` | `core` (mandatory runtime) | — | none (`dev:sync`, `dev:check`, `dev:measure` facade) | none |
| `core.gates` | `core` | — | Native tier validation and measurement | none |
| `core.prek` | `core` | — | `core.prek-validate` -> `dev:check-core-prek-validate` | core jobs |
| `core.editorconfig` | `core` | `.editorconfig` | none | none |
| `core.license` | `core` | `LICENSE` (MIT) | none (light artifact-only component; no `spdx` validation) | none |
| `core.license-policy` | `core` | none (license adapter under `$DEVBASE_RUNTIME/packs/licenses/`) | `core.license-policy` -> `dev:check-core-license-policy` (`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`, `pre-push`/`full`) | none |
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

The catalog in `scripts/devbase.py` binds templates to destinations. Check definitions live in
`stacks/<profile>/checks.toml`, local jobs in `templates/hooks/` and canonical pins in
`core/tools.toml`. Use [stack guidance](stacks.md) before combining Node and TypeScript components
that target the same file. Review [license inputs](license-policy.md) before selecting `core.license`.
Only the MIT template needs holder and year. The audit is independent of that choice.
