# DevBase

**Language:** English | [Русский](docs/ru/README.md)

DevBase is a thin, spec-driven shared development layer for repositories. It ships first-class attachable components
grouped into additive profile presets (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci`),
executable component checks, deterministic materialized configuration, `fast`/`pre-push`/`full` verification tiers,
content-based provenance, offline license policy support through the optional `packs/licenses/` pack, and OpenSpec
planning rules. Stack profiles cover Python (`python.ruff`, `python.ty`, `python.uv`, `python.pytest`; prefer
`uv`/`ruff`/`ty`/pytest), TypeScript (`typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc`, `typescript.vitest`
on Node LTS/npm; one Oxc stack plus `tsc --noEmit` and Vitest), Rust (`rust.rustfmt`, `rust.clippy`, `rust.nextest`,
`rust.deny`; prefer `clap`, and keep `cargo-deny` to `[bans]`/`[sources]` so `core.license-policy` stays authoritative)
and Go (`go.fmt`, `go.vet`, `go.staticcheck`, `go.govulncheck`; standard library and `flag` first, full-only
`govulncheck` with its database/network caveat). Legacy `node` is preserved, while colliding `node`/`typescript`
destinations fail closed before writes. Bun is optional, user-installed and not pinned (`NOASSERTION`/LGPL caveat), and
`bun.lock`/`bun.lockb` fail closed in license policy. Every new or retained pin is permissive/allow-tier with explicit
backend and clean-install/baseline evidence. Hooks never fetch configuration over the network.

The optional `ci` profile over `ci.actionlint`, `ci.zizmor` and `ci.github` adds mandatory offline `actionlint` and
`zizmor` checks in `fast`/`full` with exact permissive aqua pins `"aqua:rhysd/actionlint" = "1.7.12"` and
`"aqua:zizmorcore/zizmor" = "1.33.1"`, deterministic staged-file hooks and managed reusable `devbase-*.yml` workflows
plus `.github/actions/devbase-setup/action.yml`. Project-owned `.github/workflows/ci.yml` and its triggers are never
written by sync; managed outputs are never hand-edited. The setup action checks out the exact public HTTPS
`base_source.commit` into a URL+commit keyed cache/temp directory (no token), passes `--devbase <checkout>` and keeps
pinned CI sync a clean no-op or fail-closed; engine and hooks stay offline. `ghalint` is optional guidance only, never a
pin, task or workflow job. The security workflow requires the optional security profile tasks for secret/offline
vulnerability scanning with explicit Trivy cache provisioning and no license-policy duplication; the docs-site workflow
builds static Pages output with Node LTS/npm and no Bun pin, VitePress core pin or server runtime. Release tags follow
the manual immutable `major.minor.patch` / moving `major.minor` policy with no `v` prefix; consumers may pin workflows
and the action by full commit SHA.

The optional `security` profile over check-only `security.secrets` and `security.vulnerabilities` is opt-in and adds
`full`-only redacted gitleaks and offline Trivy checks mapped under `[profile_checks]`, reusing existing gitleaks/Trivy
pins with a pre-populated `TRIVY_CACHE_DIR` cache, no duplicate hook and unchanged authoritative `packs/licenses/` and
`core.license-policy`; CI integration stays a `ci-pack` boundary and no security workflow is core.

DevBase dogfoods the component model: source templates and checks live only under `stacks/` (plus the license pack
under `packs/licenses/`), while active root config files are materialized managed files recorded in
`.devbase/manifest.json`. DevBase itself selects `profiles = ["core", "ci"]` plus explicit docs and python components
(no shell components). The project-owned root `taskfile.yml` includes the synced local fragment with `flatten: true`.

Documentation is organized by Diátaxis in English and Russian:

- [Documentation language chooser](docs/README.md)
- [English documentation index](docs/en/README.md)
- [Русская документация](docs/ru/README.md)

Start with the [English getting-started tutorial](docs/en/tutorials/getting-started.md) or its
[Russian counterpart](docs/ru/tutorials/getting-started.md). Reference pages cover
[components](docs/en/reference/components.md), [stack profiles and preferred dependencies](docs/en/reference/stacks.md),
[CI profile and workflows](docs/en/reference/ci.md),
[security profile and checks](docs/en/reference/security.md), [configuration](docs/en/reference/config.md),
[CLI](docs/en/reference/cli.md), [gates](docs/en/reference/gates.md), [toolchain](docs/en/reference/toolchain.md),
[license policy](docs/en/reference/license-policy.md), [manifest](docs/en/reference/manifest.md) and
[skill](docs/en/reference/skill.md). The English skill package lives at `skills/devbase/SKILL.md` with optional
references under `skills/devbase/references/` and is discoverable or installable from this repository with `npx skills`
only as an explicit operator action. Agent rules live in [AGENTS.md](AGENTS.md); commits follow Conventional Commits
1.0.0 and user-visible changes are recorded in the multilingual [changelog](CHANGELOG.md). Meta-spec governance and the
advisory `openspec-verify-change` (`opsx verify`) pre-archive workflow are described in
[governance](docs/en/explanation/governance.md) and its [Russian counterpart](docs/ru/explanation/governance.md).
