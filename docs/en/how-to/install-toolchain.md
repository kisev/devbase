# Install the toolchain

**Language:** English | [Русский](../../ru/how-to/install-toolchain.md)

Every selected tool must resolve in project-owned `mise.toml` with an explicit backend identifier where the registry is
not implicit. DevBase's canonical pins live in `core/tools.toml`; `dev:check` reports drift against them as a non-fatal
warning and never rewrites `mise.toml`.

## Pin tools

A selecting project mirrors the canonical versions for its selected components, including `ty = "1.5.0"` for
`python.ty`, `trivy = "0.77.0"` for the offline license pack inventory, and the `npm:*` pins for `node.oxlint` and
required formatter `node.oxfmt`. The license pack uses the existing Trivy pin and adds no new tool. See
[Toolchain reference](../reference/toolchain.md) for the full pin list.

## Verify a clean environment

Install from the project's pins in a clean environment and start every selected binary:

```bash
mise install
mise exec -- ty --version
mise exec -- ruff --version
```

Registry-only declarations, placeholder versions and unset shims are not accepted; unit tests alone do not prove tools
install or invoke. Record exact install and binary-start results in the project's baseline evidence. The generated
`ty.toml` configures Python 3.12 type checking and excludes `.devbase/`; the `docs.markdownlint` component manages
`.markdownlint-cli2.jsonc`. For the optional license policy check, verify Trivy `0.77.0` starts and that the Python
`.venv` (`uv sync`) and Rust cargo cache (`cargo fetch --locked`) prerequisites are available before running
`pre-push`/`full`.
