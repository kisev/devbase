# AGENTS.md

Instructions for agents working in the DevBase repository.

- Write OpenSpec artifacts, code, comments and commit messages in **English**. Talk to the operator in Russian.
- **No secrets** in files, fixtures, examples, logs or commits. Secrets belong only in environment variables and must
  never be printed into chat.
- **OpenSpec is required**: every behavior change goes through `openspec/changes/<name>/` with delta specs, design
  (for shared behavior), tasks and `openspec validate --all` passing. Read `openspec/config.yaml` and the change
  artifacts before editing. Before archiving or declaring a change ready, agents SHOULD run the advisory
  `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts verification, fix CRITICAL findings and record
  the result; verify does not replace tests, `task fast`, `task pre-push`, `task full` or `openspec validate --all`,
  and never authorizes commit or archive without an explicit operator command. If the skill is missing, enable it via
  `openspec config profile` and `openspec update`. Archive order is foundation first, then `license-policy` after the
  foundation specs exist and its MODIFIED delta specs validate, then future optional packs/changes; do **not** commit
  or archive a change without an explicit operator command.
- Do **not** commit, archive a change, push or rewrite history without an explicit operator command.
- Follow `templates/planning-rules/`: every task declares owned paths, dependencies, contract/interface changes,
  acceptance tests, serialization points and verification. Tasks are vertical, independently mergeable slices; parallel
  tasks must have disjoint write sets; shared/generated files have one owner or are sequenced. Small local fixes may use
  the minimal record.
- Components are the first-class attachable units and profiles are presets over them; `.devbase/config.toml` supports
  `profiles`, `components` and non-mandatory `exclude_components`. Profiles are additive (`core`, `docs`, `shell`,
  `python`, `rust`, `node`) and `core` always applies; the catalog is centralized in the foundation engine.
  `core.sync` and `core.taskfile` are mandatory.
  Docs source templates/checks live only under `stacks/<profile>/`; active root config files are materialized managed
  files recorded in the manifest. DevBase dogfoods its component selection in `.devbase/config.toml`
  (`profiles = ["core"]` plus explicit `docs.ryl`, `docs.tombi`, `docs.markdownlint`, `docs.mdformat`, `python.ruff`
  and `python.ty` components, no shell components because it has no shell scripts).
- License scope is a separate optional pack under `packs/licenses/` (`license_policy.py` standalone stdlib CLI,
  `license-policy.toml` canonical tier table, `LICENSE.tmpl`). Core has no license-specific logic and renders generic
  `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml`. `core.license` is a light artifact-only component using
  `[license] copyright_holder` and `copyright_year` (no `spdx` field is required or validated). `core.license-policy`
  runs only in `pre-push`/`full` (not `fast`, no `pre-commit` hook), generated as `dev:check-core-license-policy` with
  `python3 .devbase/packs/licenses/license_policy.py licenses --project .`; the pack reads
  `[license.policy] allow/deny/exceptions` from `.devbase/config.toml`. Policy tiers, SPDX AND/OR/WITH semantics,
  overrides and
  fail-closed `UNKNOWN`/GPL handling stay unchanged; offline prerequisites are Python `.venv` (`uv sync`), Rust cargo
  metadata/cache (`cargo fetch --locked`) and Trivy `0.77.0` inventory for Node `package-lock.json`. `bun.lock` and
  `bun.lockb` stay unsupported fail-closed. Do not add new stack profiles, bootstrap templates, docs-site, skills or
  other core expansion to this repository change.
- Do not weaken required gates. `full` remains the merge gate; no LLM/OCR review in `pre-commit` or `pre-push`.
  Every required check declared by a selected component in `stacks/<profile>/checks.toml` must map under
  `[profile_checks]` to a task that appears in `full`; validation checks only selected components' checks, and sync
  generates `dev:check-<profile>-<id>` tasks and per-component hook jobs only for selected components. The license
  policy check is a `pre-push`/`full` selected-component check and has no staged `pre-commit` hook.
- Provenance is content-based: manifest `schema_version = 3` records the selected `components`, pinned `base_source`
  (`url = "https://github.com/kisev/devbase.git"` and exact full commit SHA; moving refs are never stored), plus
  `base_fingerprint` over the selected base inputs (template/script sources, selected hook snippets, selected
  `stacks/<profile>/checks.toml`, selected license pack sources/policy, `core/tools.toml`) and diagnostic
  `base_revision` git HEAD only. Legacy `schema_version = 1` and `schema_version = 2` manifests without
  `base_source` are outdated and require explicit local sync to upgrade; unknown/unsupported versions fail closed naming
  the manifest path and version.
  `dev:check` reports `STALE_BASE`/outdated provenance fail-closed without writes only when `base_fingerprint` or
  provenance differs, never solely because HEAD advanced; local explicit `dev:sync` is the reviewed update flow, while
  pinned CI sync (`--devbase`) fails closed unless commit, fingerprint and tree/manifest form a clean no-op.
- Pin selected tools with explicit mise backend identifiers (for example `"aqua:owenlamont/ryl" = "0.30.1"`,
  `"npm:markdownlint-cli2"`, `"pipx:mdformat"`, `ty = "1.5.0"`, node `22.24.0`, trivy `0.77.0`) and verify clean
  installation plus binary start. Baseline evidence in `docs/en/reference/baseline.md` and
  `docs/ru/reference/baseline.md` must record exact commands, exit codes and durations for the selected components
  (including `ty check .` for `python.ty`); unit tests alone do not prove toolchain or component gates work. The license
  pack uses the existing Trivy `0.77.0` pin only; Grant/Syft and ecosystem-specific scanners are rejected to avoid
  toolchain sprawl.
- Do not modify `vibe`, `gitlaw`, `skills` or other consuming repositories from here; DevBase is the template source.
  Their adoption and deviations belong in their own OpenSpec changes. `vibe` adoption is a separate change gated by
  the readiness gate in `docs/en/explanation/governance.md` and `docs/ru/explanation/governance.md`.
- Keep `scripts/devbase.py` Python standard-library only; hooks and sync must work offline against a local checkout.
  The license pack CLI `packs/licenses/license_policy.py` is likewise standard-library only and offline.
- Documentation is localized under `docs/en/` and `docs/ru/` using the Diátaxis structure (`tutorials/`, `how-to/`,
  `reference/`, `explanation/`), with a language-switch link between every page and its counterpart. New locales use
  `docs/<locale>/` with the same structure. Keep runnable examples in sync between locales; OpenSpec artifacts, code,
  comments and commit messages remain English while conversation with the operator stays Russian.
- Update docs/examples when behavior changes; tests must prove documented examples and fixtures, with no network use.
- Verify before marking tasks done: relevant unit tests, `task fast`, `task pre-push`, and `task full` for merge-ready
  work; `task hooks` installs DevBase's local lefthook hooks; `openspec validate --all` validates specs. As an advisory
  pre-archive review, run `openspec-verify-change` (`opsx verify`) and fix CRITICAL findings; it complements and never
  replaces the required checks or explicit operator approval.
