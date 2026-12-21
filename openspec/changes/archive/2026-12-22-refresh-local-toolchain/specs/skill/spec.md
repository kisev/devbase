# skill specification delta

## MODIFIED Requirements

### Requirement: Skill describes planned stack, CI and security packs accurately

The skill MUST describe the settled optional stack, CI and security packs without claiming unimplemented files exist.
It MUST cover Python `uv`/`pytest`, TypeScript on Node LTS `26.15.1` + npm, Rust `nextest`/bans-sources `cargo-deny`,
Go `gofmt`/`vet`/`staticcheck`/full-only `govulncheck`, optional user-installed Bun (`NOASSERTION`/LGPL caveat, no
pin), mandatory `ci` `actionlint` + `zizmor` with managed workflows/setup and guidance-only `ghalint`, and optional
`security` profile checks.

#### Scenario: Stack, Node/npm and Bun decisions are accurate

- **WHEN** the skill package is checked for stack and runtime guidance
- **THEN** it mentions `python.uv`, `python.pytest`, `typescript`, `rust.nextest`, `rust.deny`, `go`, `staticcheck`,
  `govulncheck`, Node LTS `26.15.1`, `npm`, `package-lock.json`, `NOASSERTION`, `LGPL`, and that Bun is optional,
  user-installed and not pinned while Bun manifests stay fail-closed

#### Scenario: CI guidance keeps both mandatory checks

- **WHEN** the skill describes the CI pack
- **THEN** it states `ci.actionlint` and `ci.zizmor` are both mandatory in `fast`/`full`, managed workflows and the
  base-source setup action are materialized only by selected components, the caller is project-owned, third-party
  actions are SHA-pinned, `ghalint` is optional guidance only, and release tags follow the release policy: immutable
  full `major.minor.patch` tags only after a green `full` gate, moving `major.minor` on each patch release, `main` as
  latest, no `v` prefix, consumer SHA pinning allowed without weakening gates, and a manual checklist with no automatic
  tag, release or publishing workflow

#### Scenario: Security guidance keeps policy boundaries

- **WHEN** the skill describes the security pack
- **THEN** it names the optional `security` profile with full-only redacted gitleaks and offline cached-DB Trivy checks,
  fail-closed missing-DB behavior, no duplicate secret hook and no license-policy replacement or duplication

### Requirement: Skill describes planned offline bootstrap renderer and templates

The skill MUST describe the planned offline standard-library bootstrap renderer (`scripts/bootstrap.py` `list`/`render`,
deterministic placeholders, no overwrite without `--force`), common skeleton, composed `AGENTS.md` and templates
`python`, `typescript`, `rust`, `go`, `docs-site` and `tauri-rust-gui`. It MUST state `_common` selects `core` and `ci`,
overlays add stack profiles, and Node LTS `26.15.1` + npm with `package-lock.json` is pinned only for Node-based
templates, not other templates.

#### Scenario: Bootstrap needles are present

- **WHEN** the skill package is checked for bootstrap guidance
- **THEN** it mentions `scripts/bootstrap.py`, `list`, `render`, `--force`, `templates/bootstrap/`, `AGENTS.md`, all
  six template names, standard library/offline rendering, deterministic placeholders, `_common` selecting `core` and
  `ci` plus stack overlays, and the final Tauri selection `core`, `ci`, `rust` and `typescript`

#### Scenario: Node LTS and npm defaults cover Node-based templates only

- **WHEN** the skill package is checked for template runtime defaults
- **THEN** it states Node LTS `26.15.1` + npm with `package-lock.json` is the pinned default only for Node-based
  templates (`typescript`, `docs-site`, `tauri-rust-gui`) and not for `python`, `rust` or `go` templates
