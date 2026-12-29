# DevBase documentation (English)

**Language:** English | [Русский](../ru/README.md)

Documentation is organized by Diátaxis. Start with the tutorial for a first adoption, use how-to guides for specific
tasks, consult reference for exact contracts, and read explanation for the design and governance model.

## Tutorials

- [Getting started](tutorials/getting-started.md) — adopt DevBase from remote GitHub Taskfile include
  with `task dev:setup` and a runnable component example.

## How-to guides

- [Adopt components](how-to/adopt-components.md) — attach a single component, use presets and exclude components.
- [Bootstrap a project](how-to/bootstrap-project.md) — render a starter and set up tools and hooks.
- [Configure CI](how-to/configure-ci.md) — select the optional `ci` profile, map mandatory `actionlint`/`zizmor` checks,
  write the project-owned caller, wire security/docs-site workflows and follow the manual release checklist.
- [Bootstrap a docs site](how-to/bootstrap-docs-site.md) — render the VitePress docs-site template, sync, build and
  configure GitHub Pages.
- [Migrate the license audit](how-to/choose-license-policy.md) — preserve existing terms and required lock paths,
  review legacy settings and check project-owned release conditions.
- [Update the base content](how-to/update-base.md) — review the source pin and reconcile explicit refreshes in Git.
- [Manage drift](how-to/manage-drift.md) — protect local edits before a refresh.
- [Measure gates](how-to/measure-gates.md) — measure tier and task durations with `task dev:measure`.
- [Dogfood DevBase](how-to/dogfood-devbase.md) — DevBase's own component selection and source-vs-materialized files.
- [Install the toolchain](how-to/install-toolchain.md) — install pinned tools and verify binary starts.

## Reference

- [Components](reference/components.md) — full component catalog and profile presets, including the license pack
  components, expanded Python/Rust stacks and optional TypeScript/Go profiles.
- [CI profile and workflows](reference/ci.md) — `ci` profile/components, mandatory checks and hooks, exact aqua pins,
  managed workflows and caller boundary, base-source setup contract, security/docs-site boundaries and release policy.
- [Security profile and checks](reference/security.md) — redacted Gitleaks and offline Trivy checks.
- [Stack profiles and preferred dependencies](reference/stacks.md) — per-stack components, checks, tiers, hooks,
  pins/backends/licenses, preferred dependencies, Bun caveat and collision rules.
- [Configuration](reference/config.md) — root Taskfile variables and native tool settings.
- [CLI](reference/cli.md) — `sync`, `check`, `measure`, `gates` and the standalone license pack `licenses` command,
  flags and exit codes.
- [Docs-site template](reference/docs-site.md) — VitePress `1.6.4` layout, pins, locales, Pages caller, optional
  `llms` output and offline/license boundaries.
- [Gates](reference/gates.md) — optional `core.gates`, direct checks and required native tasks.
- [License audit](reference/license-policy.md) — optional MIT template, offline inventory, compatibility evidence,
  missing inputs and coverage limits.
- [Manifest](reference/manifest.md) — historical reference for earlier pins, including 0.3.0.
- [Skill](reference/skill.md) — English `skills/devbase/SKILL.md` package, optional references, `npx skills` discovery
  as an operator action, foundation and optional-pack coverage, Conventional Commits 1.0.0 and safety boundaries.
- [Toolchain](reference/toolchain.md) — canonical pins, backends, permissive licenses, Trivy Apache-2.0,
  Node LTS/npm default, non-pinned Bun caveat, clean-install requirements and baseline evidence rule.
- [Baseline](reference/baseline.md) — evidence-based baseline commands, exit codes and durations.
- [Bootstrap templates](reference/bootstrap.md) — renderer CLI, placeholders, validation, common skeleton, base
  templates and optional docs-site/Tauri template coverage, agent composition and inherited Conventional Commits 1.0.0
  and multilingual changelog rules.
- [Changelog](reference/changelog.md) — multilingual `changelog/en.md`/`changelog/ru.md` layout, root `CHANGELOG.md`
  chooser, Keep a Changelog-style sections, human-written entries and inherited guidance.

## Explanation

- [Architecture](explanation/architecture.md) — remote includes, components, expanded stack presets, collision
  validation, materialization, provenance, license pack boundary and offline design.
- [Governance](explanation/governance.md) — meta-spec relationship, adoption, deviations, change order and the `vibe`
  readiness gate.
- [Planning rules](explanation/planning-rules.md) — owned paths, dependencies, contracts, acceptance tests and vertical
  slices.
