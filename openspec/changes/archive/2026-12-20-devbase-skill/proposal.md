# Change: DevBase skill package for npx skills discovery

## Why

Consuming repositories and coding agents need a discoverable, self-contained DevBase skill installed from the DevBase
repository with `npx skills` instead of cloning or modifying a consuming repository by hand. The old stack-expansion
work-in-progress included a `skills/devbase/SKILL.md` draft written for a different foundation: it referenced
declarative profile/component manifests, `[license] spdx`, `core.secrets`/`core.vulnerabilities` in core, license
policy checks in `fast` or hooks, and predated the settled Node/npm, Bun, VitePress, Tauri 2, CI and security
decisions.

This change is the focused optional `devbase-skill` pack. It adapts the skill deliverable to the current centralized
foundation and planned optional packs, keeps the skill as agent guidance rather than an auto-mutating workflow, and
ships the package locally inside the DevBase repository.

## What Changes

- **Skill package under `skills/devbase/`**: add `skills/devbase/SKILL.md` with valid YAML frontmatter
  (`name: devbase`, non-empty `description`) and English guidance, plus optional English references under
  `skills/devbase/references/` (`foundation.md`, `optional-packs.md`). The package is discoverable and installable with
  `npx skills` from the DevBase repository; no consuming repository is modified directly.
- **Foundation-accurate content**: describe additive profiles (`core`, `docs`, `shell`, `python`, `rust`, `node`,
  `typescript`, `go`, `ci`, `security`) and first-class components (`core` always applies,
  `components`/`exclude_components`, no declarative manifests), explicit offline `dev:sync`/`dev:check`, manifest
  `schema_version = 3` with public HTTPS `base_source` and content-based `base_fingerprint`, the standalone
  `packs/licenses/` policy pack, permissive-only tool rule, `fast`/`pre-push`/`full` gates, offline deterministic
  hooks, OpenSpec planning rules and advisory `openspec-verify-change` (`opsx verify`).
- **Planned optional-pack content**: describe the settled optional packs and decisions accurately without claiming
  unimplemented artifacts exist: Python/TypeScript/Rust/Go stack expansion with TypeScript on Node LTS `22.24.0` + npm
  and Bun only optional/user-installed with the `NOASSERTION`/LGPL caveat (never pinned; Bun manifests remain
  fail-closed); mandatory CI `actionlint` + `zizmor` with managed workflows/setup action and the immutable
  `major.minor.patch`/moving `major.minor` release policy; optional `security` profile with full-only redacted gitleaks
  and offline Trivy checks; offline bootstrap renderer and templates; VitePress `1.6.4` docs-site; Tauri 2 Rust GUI
  with no Electron and Rune later. Node LTS `22.24.0` + npm is the pinned default only for the Node-based templates
  (`typescript`, `docs-site`, `tauri-rust-gui`), not for `python`, `rust` or `go`; the `_common` skeleton selects
  `core` and `ci` plus the stack profile selected by each overlay, and the final Tauri template selects `core`, `ci`,
  `rust` and `typescript`; EN/RU docs use language-switch links. Preserve permissive-only tools, offline stdlib
  scripts/tests and all required gates.
- **Guidance and operator boundaries**: skill instructions guide agents and MUST NOT contain executable commands that
  mutate without explicit operator permission. They preserve `full` as the merge gate, forbid gate weakening, network
  fetches or generative review in hooks, secrets in files/fixtures/examples/logs, and direct modification of consuming
  repositories (`vibe`, `gitlaw`, `skills` and others).
- **Conventional Commits 1.0.0 shared rule**: skill instructions MUST require every future commit in DevBase and in
  projects generated or launched via DevBase to follow Conventional Commits 1.0.0: a type with optional scope and an
  English imperative summary (`type(optional-scope): summary`), breaking-change markers `!` and/or a
  `BREAKING CHANGE:` footer when applicable, no secrets in commit messages/history, and no history rewrite without
  explicit operator permission. Tests and localized docs must verify these instructions; no commit hook, validator or
  history rewrite is added by this change.
- **Docs, tooling and tests (later implementation)**: add EN/RU `reference/skill.md` pages with language-switch links
  covering the skill and Conventional Commits guidance, update README/AGENTS/docs indexes and governance references,
  exclude `skills/**` from the `docs.mdformat` full check and staged hook so mdformat 1.0.0 on Python 3.12 does not
  reformat skill frontmatter, keep markdownlint and all gates intact, add offline `tests/test_devbase_skill.py`, update
  shared docs/tests, and record evidence in both baseline pages. No new tool pins are added.

## Out of Scope

- No implementation, tests, documentation, configuration, generated files, existing specs or other active changes are
  modified by this planning step. Only `openspec/changes/devbase-skill/` artifacts are created.
- No changes to the core engine, profile/component catalog, sync/manifest schema, gates, license pack, security, CI,
  bootstrap, docs-site or Tauri implementations. No declarative profile/component manifests and no core license logic
  are introduced.
- No Bun pin or default runtime, no Electron, no Rune implementation, no VitePress core pin, no additional scanners or
  non-permissive tools, and no new required gate or CI step for advisory verify.
- No modifications to consuming repositories (`vibe`, `gitlaw`, `skills` or others), no network use in tests or hooks,
  and no `npx skills` installation executed as part of tests or hooks.
- No gate weakening, no network-dependent or generative hooks/tests, no secrets in files/fixtures/examples/logs, and no
  commit, push, tag or archive without an explicit operator command. No commit-msg hook, commitlint/CI validator or
  history rewrite is implemented by this change; the Conventional Commits 1.0.0 rule is carried in skill guidance,
  localized docs and tests.

## Capabilities

### New Capabilities

- `skill`: discoverable English DevBase skill package under `skills/devbase/` (`SKILL.md` plus optional references),
  valid `npx skills` frontmatter, accurate current-foundation and planned optional-pack content, Conventional Commits
  1.0.0 commit guidance, operator-permission and safety boundaries, docs/tooling/README/AGENTS integration, offline
  tests and bilingual baseline evidence.

### Modified Capabilities

- None. Existing `profiles`, `sync`, `gates`, `licenses`, `governance` and `planning-rules` requirements are referenced
  without modification; the skill is an agent-guidance package, not a profile, component, sync destination or gate.

## Impact

- Future implementation paths: `skills/devbase/SKILL.md`, `skills/devbase/references/foundation.md`,
  `skills/devbase/references/optional-packs.md`, `tests/test_devbase_skill.py`, `stacks/docs/checks.toml`,
  `stacks/docs/README.md`, `templates/hooks/docs.mdformat.yml`, `docs/en/reference/skill.md`,
  `docs/ru/reference/skill.md`, `docs/en/README.md`, `docs/ru/README.md`, `docs/README.md`,
  `docs/en/explanation/governance.md`, `docs/ru/explanation/governance.md`, `README.md`, `AGENTS.md`,
  `tests/test_docs_examples.py`, `tests/test_devbase_core.py`, `tests/test_templates_hooks.py`, generated
  `.devbase/taskfile.yml`, `.devbase/lefthook.yml`, `.devbase/manifest.json` (and `.devbase/devbase.py` only if a
  resync changes it), `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md`.
- Consuming projects are not modified directly; they can discover and install the skill from the DevBase repository
  with `npx skills`. Sync does not copy skill files into projects, and existing profiles, components, license policy,
  CI, security and gate behavior remain unchanged.
- Shared documentation pages, docs tests, docs tooling templates/checks and generated DevBase dogfooding outputs are
  single-owner serialization points against concurrent optional changes. Skill implementation can run last or in
  parallel after contracts, with content needles and docs review aligned to the shipped optional packs.
