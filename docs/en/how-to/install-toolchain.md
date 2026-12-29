# Install the toolchain

**Language:** English | [Русский](../../ru/how-to/install-toolchain.md)

Declare tools in the project's `mise.toml` with explicit backend identifiers where the registry is ambiguous.
`dev:check` compares versions with `core/tools.toml` and reports drift without rewriting `mise.toml`.

In DevBase and the Python starter, mise supplies Python and uv. Activate mise and run `mise install` followed
by `uv sync --locked`. This prepares the project's pytest and pytest-xdist together, including the imports
needed for type checking. Verify with `uv run --locked --offline pytest --version`.

## Pin tools

A selecting project mirrors the canonical versions for its selected components, including `ty = "1.5.0"` for
`python.ty`, `uv = "0.14.0"` for `python.uv`, `"pipx:pytest" = "9.2.0"` for standalone pytest, `trivy = "0.77.0"` for the
offline license pack inventory, the `npm:*` pins (`npm:oxlint`, `npm:oxfmt`, `npm:typescript`, `npm:vitest`) for `node`
and `typescript`, `cargo-nextest = "0.9.154"`/`cargo-deny = "0.22.3"` for `rust`, and `go = "1.27.5"`,
`staticcheck = "2026.2.2"` and `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` for `go`, and
`"aqua:rhysd/actionlint" = "1.7.12"`/`"aqua:zizmorcore/zizmor" = "1.33.1"` for `ci.actionlint`/`ci.zizmor` with
explicit aqua mise backends and MIT licenses. No `bun`, VitePress or `ghalint` pin is added. Node LTS `26.15.1` with
npm and `package-lock.json` is the pinned TypeScript default; legacy `node` keeps its `npm:oxlint` and required formatter
`npm:oxfmt`. Bun is optional, user-installed and not pinned (`NOASSERTION`/LGPL caveat).
The license audit reports `bun.lock` and `bun.lockb` as unsupported without blocking checks.

Every selected tool must have a verified permissive/allow-tier license and an explicit backend identifier where the
registry is not implicit: mise registry for `uv`/`node`/`cargo-nextest`/`cargo-deny`/`go`/`staticcheck` (`uv`
Apache-2.0 OR MIT, `node` MIT, `cargo-nextest`/`cargo-deny` MIT OR Apache-2.0, `go` BSD-3-Clause, `staticcheck` MIT),
aqua for `"aqua:rhysd/actionlint"`/`"aqua:zizmorcore/zizmor"` (MIT),
pipx for `"pipx:pytest"` (MIT), npm for `"npm:*"` (`npm:typescript` Apache-2.0; `npm:oxlint`/`npm:oxfmt`/`npm:vitest`
MIT) and go for `"go:golang.org/x/vuln/cmd/govulncheck"` (BSD-3-Clause). For the audit, keep Trivy and add
`"aqua:jqlang/jq" = "1.8.2"` to the project’s `[tools]`. See [Toolchain reference](../reference/toolchain.md),
[Stack profiles and preferred dependencies](../reference/stacks.md) and [Baseline](../reference/baseline.md) for the
full pin list and evidence rule.

## Verify a clean environment

Install from the project's pins in a clean environment and start every selected binary:

```bash
mise install
mise exec -- ty --version
mise exec -- ruff --version
mise exec -- uv --version
mise exec -- node --version
mise exec -- tsc --version
mise exec -- vitest --version
mise exec -- cargo nextest --version
mise exec -- cargo deny --version
mise exec -- go version
mise exec -- staticcheck -version
mise exec -- govulncheck -version
mise exec -- actionlint --version
mise exec -- zizmor --version
```

Registry-only declarations, placeholder versions and unset shims are not accepted; unit tests alone do not prove tools
install or invoke. Record exact install and binary-start results in the project's baseline evidence, including every
new stack pin, `actionlint`/`zizmor` and Trivy `0.77.0`; the permissive-license plus
clean-install/binary-start/baseline rule applies to every
new or retained pin. Offline fixtures and unit tests verify documented examples without network access or secrets. The
generated `ty.toml` configures Python 3.12 type checking and excludes `.devbase/`; the `docs.markdownlint` component
manages `.markdownlint-cli2.jsonc`. For the advisory license task, check Trivy `0.77.0` and the optional Python
[compatibility provider](../reference/license-policy.md). Missing tools are visible as coverage gaps.
`govulncheck` runs only in `full`. In offline environments provide a pre-populated Go module cache and
local vulnerability database (`-db` or mirror), and treat an unreachable database as a failure.
