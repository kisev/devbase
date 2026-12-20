# Toolchain

**Language:** English | [Русский](../../ru/reference/toolchain.md)

DevBase pins chosen tools in `core/tools.toml`; a consuming project pins its own project-owned `mise.toml` to the same
versions with explicit backend identifiers where the registry is not implicit. `dev:check` compares pins with
`core/tools.toml` (including qualified keys) and reports drift as a non-fatal warning without rewriting `mise.toml`.

## Example pins

```toml
[tools]
node = "22.24.0"
gitleaks = "8.30.1"
trivy = "0.77.0"
"aqua:owenlamont/ryl" = "0.30.1"
"npm:markdownlint-cli2" = "0.24.2"
"pipx:mdformat" = "1.0.0"
ty = "1.5.0"
shellcheck = "0.12.0"
shfmt = "3.15.0"
ruff = "0.17.8"
uv = "0.14.0"
"pipx:pytest" = "9.2.0"
rust = "1.88.0"
cargo-nextest = "0.9.154"
cargo-deny = "0.22.3"
"npm:oxlint" = "1.95.0"
"npm:oxfmt" = "0.80.0"
"npm:typescript" = "7.1.2"
"npm:vitest" = "5.1.2"
"npm:@tauri-apps/cli" = "2.13.1"
go = "1.27.5"
staticcheck = "2026.2.2"
"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"
"aqua:rhysd/actionlint" = "1.7.12"
"aqua:zizmorcore/zizmor" = "1.33.1"
```

- `python.ty` uses `ty = "1.5.0"`; its generated `ty.toml` configures Python 3.12 and excludes `.devbase/`.
  `python.uv` pins `uv = "0.14.0"` (mise registry, Apache-2.0 OR MIT) and `python.pytest` pins
  `"pipx:pytest" = "9.2.0"` (pipx backend, MIT). Preferred guidance is `uv`/`ruff`/`ty`/pytest; starter projects stay
  standard-library only and pytest stays out of `fast` and commit hooks.
- `node` uses node `22.24.0` with `npm:oxlint` and required formatter `npm:oxfmt`; no Prettier pin is shipped. The
  TypeScript profile uses Node LTS `22.24.0` with npm and `package-lock.json` as the pinned default runtime, plus
  `"npm:oxlint" = "1.95.0"` (npm, MIT), `"npm:oxfmt" = "0.80.0"` (npm, MIT),
  `"npm:typescript" = "7.1.2"` (npm, Apache-2.0) and `"npm:vitest" = "5.1.2"` (npm, MIT). Prefer one Oxc stack with
  `tsc --noEmit` and Vitest. Legacy `node` is preserved, and a destination collision between
  `node` and `typescript` (`.oxlintrc.json`/`.oxfmtrc.json`) fails closed before writes with an error naming destination
  and components.
- **Bun is not pinned and not a default.** It is optional and user-installed only: GitHub reports `NOASSERTION` for
  Bun's license and statically linked LGPL components, outside the permissive allow-tier toolchain rule. No `bun` key
  exists in `core/tools.toml`, `mise.toml` or `[profile_tools]`; `bun.lock`, `bun.lockb` and lockfile-less
  `package.json` remain unsupported and fail closed in license policy.
- The `tauri-rust-gui` template mirrors the canonical `"npm:@tauri-apps/cli" = "2.13.1"` pin (npm backend, Apache-2.0
  OR MIT, binary `tauri`) in its project `mise.toml`. Tauri 2 is the default Rust GUI stack; Electron is not included,
  and Rune is a future stack to revisit later only with no Rune crates, files, scripts or implementation. The minimal
  TypeScript + Vite frontend uses Node LTS `22.24.0` + `npm` with committed `package-lock.json` and exact pins `vite`
  `8.4.4` (MIT), `typescript` `7.1.2` (Apache-2.0), `vitest` `5.1.2` (MIT), `oxlint` `1.95.0` (MIT) and `oxfmt`
  `0.80.0` (MIT); `src-tauri/Cargo.toml` uses Tauri 2-line version constraints `tauri` `2.13.1` and `tauri-build`
  `2.8.1` (Apache-2.0 OR MIT), with exact versions resolved via `Cargo.lock`. The template selects
  `profiles = ["core", "ci", "rust", "typescript"]` and mirrors the canonical CI pins
  `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"` in `mise.toml`; it inherits core + Rust
  agent rules through `templates/bootstrap/tauri-rust-gui/.bootstrap.toml` with `agent = "rust"` (single core H1 and
  Rust H2, no dedicated Tauri agent), keeps `core.license-policy` only in `pre-push`/`full` with no hook and maps every
  selected check into `full`. Mandatory `ci.actionlint` and `ci.zizmor` checks run in `fast`, `pre-push` and `full`;
  `ci.github` materializes the managed `devbase-*.yml` workflows and `.github/actions/devbase-setup/action.yml` for the
  project-owned `.github/workflows/ci.yml` caller, which references local `devbase-fast.yml`, `devbase-pre-push.yml` and
  `devbase-full.yml` workflows and is never written by sync. `npm run tauri -- dev` and `npm run tauri -- build` drive
  development and release builds; capabilities are deny-by-default with only `core:default` on the `main` window; icons
  are generated with `npm run tauri -- icon path/to/app-icon.png` and no binary placeholders are committed; signing
  material stays in `TAURI_SIGNING_PRIVATE_KEY` and `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` environment variables or CI
  secrets. No Bun, Electron or VitePress key is added to the template or canonical toolchain: Bun stays
  optional/user-installed with the `NOASSERTION`/LGPL caveat and fail-closed Bun lockfiles, while VitePress `1.6.4`
  docs-site generation and security checks remain separate boundaries, not Tauri dependencies; the `ci` profile contract
  comes from `ci-pack`.
- `rust` uses `rust = "1.88.0"`, `cargo-nextest = "0.9.154"` (mise registry, MIT OR Apache-2.0) and
  `cargo-deny = "0.22.3"` (mise registry, MIT OR Apache-2.0). Prefer `clap` for CLI parsing. `cargo-deny` is scoped to
  offline `cargo deny --offline check bans sources` with `deny.toml` limited to `[bans]`/`[sources]`; no `[licenses]`,
  `[advisories]` or advisory database URL exists, because `core.license-policy` remains the authoritative license gate.
- `go` uses `go = "1.27.5"` (mise registry, BSD-3-Clause; `gofmt` and `go vet` ship with Go and need no separate pin),
  `staticcheck = "2026.2.2"` (mise registry, MIT) and
  `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` (go backend, BSD-3-Clause). Prefer the Go standard library and the
  `flag` package first. `govulncheck` is `full`-only with no hook or `pre-push` entry and needs the Go vulnerability
  database; offline environments need a pre-populated module cache and local database (`-db` or mirror), and an
  unreachable database is a failure rather than a passing scan.
- `ci.actionlint` pins `"aqua:rhysd/actionlint" = "1.7.12"` (aqua mise backend, MIT, binary `actionlint`) and
  `ci.zizmor` pins `"aqua:zizmorcore/zizmor" = "1.33.1"` (aqua mise backend, MIT, binary `zizmor`);
  `[profile_tools] ci` lists both canonical keys. Both checks run in `fast` and `full`; `ghalint` is optional guidance
  only with no pin, task, hook or workflow job, and no `bun`, VitePress or ghalint core pin is added.
- `docs.ryl` uses `"aqua:owenlamont/ryl" = "0.30.1"`, renders `.ryl.toml`, and runs `ryl check .` and
  `ryl format --check .`; it is the only YAML lint and format source of truth.
- `docs.markdownlint` manages `.markdownlint-cli2.jsonc` matching `markdownlint-cli2`; `docs.tombi`,
  `docs.mdformat`, `shell`, `rust`, `node`, `typescript`, `go` and `ci` tools use their listed pins. All new and retained
  pins are permissive/allow-tier: `uv` Apache-2.0 OR MIT, `pipx:pytest` MIT, `node` MIT, `npm:oxlint`/`npm:oxfmt`/
  `npm:vitest` MIT, `npm:typescript` Apache-2.0, `npm:@tauri-apps/cli` Apache-2.0 OR MIT, `cargo-nextest`/`cargo-deny`
  MIT OR Apache-2.0, `go` BSD-3-Clause, `staticcheck` MIT,
  `go:golang.org/x/vuln/cmd/govulncheck` BSD-3-Clause and `actionlint`/`zizmor` MIT. Backends are mise registry for
  `uv`/`node`/`cargo-nextest`/`cargo-deny`/`go`/`staticcheck`, pipx for `pipx:pytest`, npm for `npm:*` including
  `npm:@tauri-apps/cli`, aqua for `aqua:rhysd/actionlint`/`aqua:zizmorcore/zizmor` and go for
  `go:golang.org/x/vuln/cmd/govulncheck`.
- The canonical key is `trivy = "0.77.0"` with upstream mise registry backend `aqua:aquasecurity/trivy`; Trivy is
  Apache-2.0 licensed and is the only dependency license inventory scanner used by the `packs/licenses/` pack. The
  license pack adds no new tool pin: Python and Rust use local `.venv` dist-info and `cargo metadata`/registry cache
  metadata, and Grant/Syft or ecosystem-specific scanners are rejected to avoid toolchain sprawl. Every new or retained
  DevBase pin MUST have a verified permissive/allow-tier license, explicit backend identifier (for example
  `"aqua:owenlamont/ryl" = "0.30.1"`, `"npm:markdownlint-cli2"`, `"pipx:pytest"`,
  `"go:golang.org/x/vuln/cmd/govulncheck"`), clean-install and binary-start evidence recorded in [Baseline](baseline.md);
  non-permissive tools are not added.
- The optional `security` profile maps `profile_tools.security = ["gitleaks", "trivy"]` over the existing pins
  `gitleaks = "8.30.1"` (MIT, mise registry) and `trivy = "0.77.0"` (Apache-2.0, `aqua:aquasecurity/trivy`). No new pin,
  backend or scanner is added and `mise.toml` stays unchanged. `security.secrets` runs the redacted `full`-only
  `gitleaks dir . --redact --no-banner --exit-code 1`; `security.vulnerabilities` runs the offline `full`-only Trivy
  `--scanners vuln` command from a separately provisioned cache (`TRIVY_CACHE_DIR`, with
  `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` in a separate online setup step) and fails closed when
  the database/cache is missing.
  Trivy `0.77.0` remains the single scanner pin: the license pack keeps its own `core.license-policy` semantics, while
  the security vulnerability check never runs `--scanners license` or invokes the license pack. The security profile
  adds no hook or CI workflow; CI integration belongs to `ci-pack`. See [Security profile and checks](security.md).

## Clean install requirement

A clean environment must install the selected toolchain and successfully start each selected binary, including Trivy
`0.77.0` for the offline license inventory check and every new pin (`uv`, `pipx:pytest`, `npm:typescript`,
`npm:vitest`, `npm:@tauri-apps/cli` `2.13.1`, `cargo-nextest`, `cargo-deny`, `go`, `staticcheck`,
`go:golang.org/x/vuln/cmd/govulncheck`, `actionlint` `1.7.12`, `zizmor` `1.33.1`). Clean Cargo metadata/build
verification is also recorded for the Tauri 2-line crate constraints `tauri` `2.13.1` and `tauri-build` `2.8.1`,
recording the exact versions resolved through `Cargo.lock`; unit tests never run npm or Cargo network installs.
Registry-only
declarations, placeholder versions and unset shims are not accepted; unit tests alone do not prove tools install or
invoke. Record exact commands, exit codes and durations in [Baseline](baseline.md); `ty = "1.5.0"`, `trivy = "0.77.0"`,
the stack-expansion pins, `actionlint`/`zizmor` and the Tauri CLI pin must be verified by clean installation and binary
start before the
baseline is recorded. Offline fixtures and unit tests never use the network or secrets. See
[Install the toolchain](../how-to/install-toolchain.md), [Stack profiles and preferred dependencies](stacks.md) and
[License policy](license-policy.md) and [CI reference](ci.md).
