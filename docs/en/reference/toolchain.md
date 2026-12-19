# Toolchain

**Language:** English | [Русский](../../ru/reference/toolchain.md)

DevBase pins chosen tools in `core/tools.toml`; a consuming project pins its own project-owned `mise.toml` to the same
versions with explicit backend identifiers where the registry is not implicit. `dev:check` compares pins with
`core/tools.toml` (including qualified keys) and reports drift as a non-fatal warning without rewriting `mise.toml`.

## Example pins

```toml
[tools]
node = "22.24.0"
trivy = "0.77.0"
"aqua:owenlamont/ryl" = "0.30.1"
"npm:markdownlint-cli2" = "0.24.2"
"pipx:mdformat" = "1.0.0"
ty = "1.5.0"
shellcheck = "0.12.0"
shfmt = "3.15.0"
ruff = "0.17.8"
"npm:oxlint" = "1.95.0"
"npm:oxfmt" = "0.80.0"
```

- `python.ty` uses `ty = "1.5.0"`; its generated `ty.toml` configures Python 3.12 and excludes `.devbase/`.
- `node` uses node `22.24.0` with `npm:oxlint` and required formatter `npm:oxfmt`; no Prettier pin is shipped.
- `docs.ryl` uses `"aqua:owenlamont/ryl" = "0.30.1"`, renders `.ryl.toml`, and runs `ryl check .` and
  `ryl format --check .`; it is the only YAML lint and format source of truth.
- `docs.markdownlint` manages `.markdownlint-cli2.jsonc` matching `markdownlint-cli2`; `docs.tombi`,
  `docs.mdformat`, `shell`, `rust` and `node` tools use their listed pins.
- The canonical key is `trivy = "0.77.0"` with upstream mise registry backend `aqua:aquasecurity/trivy`; Trivy is
  Apache-2.0 licensed and is the only dependency license inventory scanner used by the `packs/licenses/` pack. The
  license pack adds no new tool pin: Python and Rust use local `.venv` dist-info and `cargo metadata`/registry cache
  metadata, and Grant/Syft or ecosystem-specific scanners are rejected to avoid toolchain sprawl. Every future DevBase
  tool addition MUST have a verified permissive/allow-tier license, evidenced before pinning in toolchain docs and
  baseline evidence; non-permissive tools are not added.

## Clean install requirement

A clean environment must install the selected toolchain and successfully start each selected binary, including Trivy
`0.77.0` for the offline license inventory check. Registry-only declarations, placeholder versions and unset shims are
not accepted; unit tests alone do not prove tools install or invoke. Record exact commands, exit codes and durations in
[Baseline](baseline.md); `ty = "1.5.0"` and `trivy = "0.77.0"` must be verified by clean installation and binary start
before the baseline is recorded. See [Install the toolchain](../how-to/install-toolchain.md) and
[License policy](license-policy.md).
