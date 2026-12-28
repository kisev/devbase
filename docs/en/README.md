# DevBase documentation (English)

**Language:** English | [Русский](../ru/README.md)

Documentation is organized by Diátaxis. Start with the tutorial for a first adoption, use how-to guides for specific
tasks, consult reference for exact contracts, and read explanation for the design and governance model.

## Tutorials

- [Getting started](tutorials/getting-started.md) — adopt DevBase from remote GitHub Taskfile and lefthook includes
  with `task dev:setup` and a runnable component example.

## How-to guides

- [Adopt components](how-to/adopt-components.md) — attach a single component, use presets and exclude components.
- [Bootstrap a project](how-to/bootstrap-project.md) — render a Python, TypeScript, Rust or Go base starter skeleton
  offline, run `task dev:setup` to sync managed files and run fast checks; separate changes add the optional docs-site
  and Tauri template trees, and the DevBase skill package is covered separately.
- [Configure CI](how-to/configure-ci.md) — select the optional `ci` profile, map mandatory `actionlint`/`zizmor` checks,
  write the project-owned caller, wire security/docs-site workflows and follow the manual release checklist.
- [Bootstrap a docs site](how-to/bootstrap-docs-site.md) — render the VitePress docs-site template, sync, build and
  configure GitHub Pages.
- [Choose a license policy](how-to/choose-license-policy.md) — configure MIT copyright holder/year, the license pack,
  policy overrides and per-package exceptions.
- [Update the base content](how-to/update-base.md) — review and apply remote or local base changes using the content
  fingerprint.
- [Manage drift](how-to/manage-drift.md) — handle modified or missing managed files, local-edit and `LICENSE` conflicts.
- [Measure gates](how-to/measure-gates.md) — measure tier and task durations with `task dev:measure`.
- [Diagnose before Task](how-to/diagnose.md) — run reviewed standalone standard-library script bytes before Task
  to inspect known 0.2.0 files and return one JSON v1 document; static causes and unknown boundaries only, without
  auto-installation, full compatibility proof or OS isolation.
- [Dogfood DevBase](how-to/dogfood-devbase.md) — DevBase's own component selection and source-vs-materialized files.
- [Install the toolchain](how-to/install-toolchain.md) — install pinned tools and verify binary starts.

## Reference

- [Components](reference/components.md) — full component catalog and profile presets, including the license pack
  components, expanded Python/Rust stacks and optional TypeScript/Go profiles.
- [CI profile and workflows](reference/ci.md) — `ci` profile/components, mandatory checks and hooks, exact aqua pins,
  managed workflows and caller boundary, base-source setup contract, security/docs-site boundaries and release policy.
- [Security profile and checks](reference/security.md) — optional `security.secrets`/`security.vulnerabilities`,
  `full`-only redacted gitleaks and offline Trivy checks, gate mappings/exclusions, offline cache prerequisite,
  unchanged `core.license-policy`/`packs/licenses/` boundary and `ci-pack`/stack boundaries.
- [Stack profiles and preferred dependencies](reference/stacks.md) — per-stack components, checks, tiers, hooks,
  pins/backends/licenses, preferred dependencies, Bun caveat and collision rules.
- [Configuration](reference/config.md) — `.devbase/config.toml` keys, `[license]`/`[license.policy]`, overrides and
  validation errors.
- [CLI](reference/cli.md) — `sync`, `check`, `measure`, `gates` and the standalone license pack `licenses` command,
  flags and exit codes.
- [Diagnostics reference](reference/diagnostics.md) — frozen JSON v1 contract, exit codes, safe-read and
  unknown/neighbor boundaries for standalone `scripts/diagnose.py`; it does not replace Task checks or prove full hook
  compatibility.
- [Docs-site template](reference/docs-site.md) — VitePress `1.6.4` layout, pins, locales, Pages caller, optional
  `llms` output and offline/license boundaries.
- [Gates](reference/gates.md) — tier contract, `[profile_checks]`, license policy gate and review rules.
- [License policy](reference/license-policy.md) — MIT license component, the `packs/licenses/` pack, dependency tiers,
  SPDX rules, offline metadata, overrides and CLI behavior.
- [Manifest](reference/manifest.md) — `schema_version = 3`, pinned `base_source`, components, `base_fingerprint` and
  `base_revision`.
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
