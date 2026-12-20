# Change: Optional CI profile with managed GitHub Actions workflows

## Why

Consuming projects need an optional, composable CI baseline on top of the existing DevBase foundation: deterministic
GitHub Actions lint and audit checks, reusable workflow templates with a pinned base-source setup contract, clear
security and docs-site integration boundaries, and an explicit release/tag policy. This work belongs in its own
optional `ci-pack` change, separate from stack expansion, security components/checks, bootstrap, docs-site, Tauri and
skills.

The foundation already provides the centralized component catalog in `scripts/devbase.py`, selected-component checks
mapped into `full`, deterministic hook snippets, `schema_version = 3` `base_source` provenance and a fail-closed pinned
CI sync contract. The old stack-expansion work-in-progress mixed CI with declarative `profile.toml`/component fragments,
stale `core.secrets`/`core.vulnerabilities` names and a setup action that did not resolve `base_source`. This change
adapts the CI scope to the current foundation without copying those fragments.

## What Changes

- **Optional `ci` profile and components**: add optional profile `ci` over three first-class components registered in
  the centralized catalog (`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`, `CATALOG`) in `scripts/devbase.py`:
  `ci.actionlint`, `ci.zizmor` and `ci.github`. No declarative `stacks/ci/profile.toml`, component fragments or loader
  migration are introduced. Selecting `ci` is equivalent to selecting all three components; components are individually
  attachable and excludable, and unselected components materialize no artifacts, checks or hooks.
- **Mandatory workflow checks and hooks**: `stacks/ci/checks.toml` declares `actionlint`
  (`actionlint -no-color -shellcheck= -pyflakes=`) and `zizmor`
  (`zizmor --offline --format plain --no-progress --color never .github/workflows`). Both are selected-component checks
  with tiers `fast` and `full`, rendered as `dev:check-ci-actionlint` and `dev:check-ci-zizmor`; they map under
  `[profile_checks]` to tasks present in `full` with no bypass, and generated/dogfooded gates place both tasks in `fast`
  and `full` (generic gate validation enforces mapping and `full`, not every declared non-full tier). `ghalint` is
  optional guidance only: it is not
  primary, not shipped, not pinned and has no required task or workflow job. Add deterministic, file-scoped, offline
  hook snippets `templates/hooks/ci.actionlint.yml` and `templates/hooks/ci.zizmor.yml` for staged workflow and action
  YAML files, with no network or generative review.
- **Exact permissive pins**: pin `actionlint` `1.7.12` (MIT, mise backend `aqua:rhysd/actionlint`) and `zizmor`
  `1.33.1` (MIT, mise backend `aqua:zizmorcore/zizmor`) in `core/tools.toml` and `mise.toml`, add the `ci` entry to
  `[profile_tools]`, and record clean-install/binary-start and baseline evidence before completion.
- **Managed GitHub Actions templates**: `ci.github` materializes five reusable `workflow_call` workflows and one
  composite setup action through `dev:sync`: `.github/workflows/devbase-fast.yml`,
  `.github/workflows/devbase-pre-push.yml`, `.github/workflows/devbase-full.yml`,
  `.github/workflows/devbase-security.yml`, `.github/workflows/devbase-docs-site.yml` and
  `.github/actions/devbase-setup/action.yml`. All third-party actions are pinned to immutable full commit SHAs with
  exact version comments; templates use least-privilege permissions, concurrency groups, timeouts and
  `persist-credentials: false`. The complete `task full` gate runs in `devbase-full.yml` and is never weakened. The
  project-owned caller `.github/workflows/ci.yml` remains project-owned and is never written by sync; its caller
  template is shipped later by bootstrap or the consumer.
- **Base-source CI setup contract**: the composite setup action resolves the manifest's public HTTPS
  `base_source.url` (`https://github.com/kisev/devbase.git`) without a token, checks out the exact full
  `base_source.commit` into a cache/temp directory keyed by URL and commit, verifies the checked-out commit, and passes
  `--devbase <checkout>` to `dev:check` and `dev:sync`. `dev:check` reports stale/mismatch without writes; pinned CI
  `dev:sync` is permitted only as a clean no-op and fails closed before writes on fingerprint/commit mismatch or planned
  drift. Hooks and the engine never perform network fetches.
- **Security and docs-site integration boundaries**: the security workflow consumes the optional security profile's
  `dev:check-security-secrets` (gitleaks `8.30.1`) and `dev:check-security-vulnerabilities` (Trivy `0.77.0`) tasks from
  the separate security-pack change, with an explicit fail-closed prerequisite when those tasks are absent, a separate
  online Trivy database cache provisioning boundary, offline scanning and no duplication or weakening of the license
  policy. The docs-site workflow builds and deploys a static site via Node LTS `22.24.0` and npm with GitHub Pages
  permissions, SHA pins and no server runtime; the VitePress template and pin remain owned by the separate docs-site
  change, with no Bun pin and no VitePress core tool.
- **Release/tag policy**: document and test immutable full `major.minor.patch` tags only after a green `full` gate,
  moving `major.minor` on patch releases, `main` as latest, no `v` prefix, consumer SHA pinning of workflows/action
  without weakening required gates, and a manual release checklist by default with no automatic tag/release workflow
  unless explicitly approved later.
- **Documentation, tests, dogfooding and baselines (later implementation)**: update EN/RU documentation
  (`reference/ci`, `how-to/configure-ci`, components/config/gates/toolchain/manifest/cli pages, README indexes),
  `README.md`, `AGENTS.md`, `stacks/ci/README.md`, shared tests and DevBase dogfooding selection/gates/managed outputs,
  and both baseline pages with exact commands, exit codes and durations. Planning tasks carry shared serialization
  points and dependencies.

## Out of Scope

- Stack expansion (Python `uv`/`pytest`, TypeScript, Rust `nextest`/`cargo-deny`, Go), declarative
  `stacks/<profile>/profile.toml`/component manifests, and any changes to existing profiles/checks other than adding
  `ci` and its pins.
- Security pack implementation: no gitleaks/Trivy security components, checks, tasks, profile or scanner behavior are
  implemented here; security-pack owns the optional security profile and `dev:check-security-secrets`/
  `dev:check-security-vulnerabilities` tasks. `core.secrets` and `core.vulnerabilities` are not introduced and are not
  dependencies of this change.
- License policy changes: `packs/licenses/`, `core.license-policy`, policy tiers, SPDX evaluation, overrides, Trivy
  license inventory and `pre-push`/`full` placement stay unchanged; the security workflow must not replace or duplicate
  the license policy check.
- Docs-site template and toolchain: no VitePress pin/template, `package.json`/lockfile, docs build configuration,
  Bun pin or docs-site addition to core tools; the docs-site change owns VitePress and its template. No server runtime.
- Bootstrap, `ci.yml` caller template, Tauri/Rune or `npx` skills; no automatic release/tag/publishing workflow; no
  `ghalint` pin, task or required job; no other CI providers or containerized CI templates.
- Gate weakening, network-dependent hooks or network-dependent unit tests, generative LLM/OCR review in hooks, or
  automatic CI sync that writes drift. No secrets in files, fixtures, examples or logs.
- No implementation, tests, documentation, configuration, generated files, specs, commits or archives are changed in
  this planning step. Only `openspec/changes/ci-pack/` artifacts are created.

## Capabilities

### New Capabilities

- `ci`: optional `ci` profile over `ci.actionlint`, `ci.zizmor` and `ci.github`; mandatory offline workflow checks and
  hooks; exact permissive pins; managed reusable workflows and composite setup action; base-source exact-commit CI
  contract; security and docs-site integration boundaries; release/tag policy; docs, tests and baseline evidence.

### Modified Capabilities

- `profiles`: additive requirement only for the optional `ci` profile over the centralized component catalog; existing
  profile, component, exclusion and gate-integrity requirements are unchanged.

## Impact

- Future implementation paths: `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `stacks/ci/checks.toml`,
  `stacks/ci/README.md`, `stacks/ci/files/.github/workflows/devbase-{fast,pre-push,full,security,docs-site}.yml.tmpl`,
  `stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl`, `templates/hooks/ci.actionlint.yml`,
  `templates/hooks/ci.zizmor.yml`, `tests/test_ci_contracts.py`, `tests/test_ci_workflows.py`,
  `tests/test_devbase_core.py`, `tests/test_toolchain.py`, `tests/test_templates_hooks.py`,
  `tests/test_docs_examples.py`, `tests/test_offline_project.py`, `docs/en/**`, `docs/ru/**`, `README.md`,
  `AGENTS.md`, DevBase dogfooding files (`.devbase/config.toml`, `.devbase/gates.toml`, generated `.devbase/**` and
  managed `.github/**` workflow/action outputs, never `.github/workflows/ci.yml`) and both baseline pages.
- Shared files (`scripts/devbase.py`, `core/tools.toml`, `mise.toml`, shared tests/docs) have one owning task and are
  serialized against concurrent optional changes; `stacks/ci/**` and `templates/hooks/ci.*.yml` stay disjoint from
  security-pack and docs-site files.
- Consuming projects gain an optional `ci` profile with mandatory local/CI workflow lint gates, managed reusable
  workflows and a pinned public base-source setup contract. Existing profiles, gates, license policy and base-source
  provenance remain compatible; security and docs-site workflows require their separate optional profiles/templates.
