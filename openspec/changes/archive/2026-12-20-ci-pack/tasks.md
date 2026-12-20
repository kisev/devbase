# Tasks

## Planning record

- Owned paths: `1.1` owns `stacks/ci/files/.github/workflows/devbase-fast.yml.tmpl`,
  `stacks/ci/files/.github/workflows/devbase-pre-push.yml.tmpl`,
  `stacks/ci/files/.github/workflows/devbase-full.yml.tmpl`,
  `stacks/ci/files/.github/workflows/devbase-security.yml.tmpl`,
  `stacks/ci/files/.github/workflows/devbase-docs-site.yml.tmpl`,
  `stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl`, `tests/test_ci_workflows.py`; `1.2` owns
  `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `stacks/ci/checks.toml`,
  `templates/hooks/ci.actionlint.yml`, `templates/hooks/ci.zizmor.yml`, `tests/test_devbase_core.py`,
  `tests/test_toolchain.py`, `tests/test_templates_hooks.py`, `tests/test_ci_contracts.py`; `1.3` owns
  `stacks/ci/README.md`, `tests/test_docs_examples.py`, `tests/test_offline_project.py`, `docs/en/**` excluding
  `docs/en/reference/baseline.md`, `docs/ru/**` excluding `docs/ru/reference/baseline.md`, `README.md`, `AGENTS.md`,
  `.devbase/config.toml`, `.devbase/gates.toml`, generated `.devbase/devbase.py`, `.devbase/manifest.json`,
  `.devbase/taskfile.yml`, `.devbase/lefthook.yml`, generated managed `.github/workflows/devbase-*.yml` and
  `.github/actions/devbase-setup/action.yml`; `1.4` owns `docs/en/reference/baseline.md` and
  `docs/ru/reference/baseline.md`. `.github/workflows/ci.yml` is project-owned and owned by no task.
- Dependencies: `1.1` has none (template sources consume the archived base-source contract); `1.2` depends on `1.1`
  (the `ci.github` catalog artifacts reference the template sources and tests render them); `1.3` depends on `1.1` and
  `1.2` (documents shipped profile/components/workflows/contracts and resyncs dogfooding outputs); `1.4` depends on
  `1.3` (records evidence after implementation/docs/tests are complete). The graph is acyclic.
- Contract/interface changes: `1.1` adds the managed workflow and composite setup templates plus their static/offline
  contract tests; `1.2` adds optional `ci` profile and `ci.actionlint`/`ci.zizmor`/`ci.github` to the centralized
  catalog, exact pins/`[profile_tools]`, check contracts `dev:check-ci-actionlint`/`dev:check-ci-zizmor` in
  `fast`/`full`, ready hook snippets, artifact destinations and gate mapping expectations; `1.3` updates shared tests/
  docs/dogfooding selection and generated outputs; `1.4` records evidence only. Existing profiles, gates, license
  policy, `packs/licenses/`, manifest schema, VitePress/docs-site and security-pack contracts remain unchanged.
- Acceptance tests: `1.1` -> `tests/test_ci_workflows.py` (workflow templates, SHA pins, permissions/concurrency/
  timeouts, base-source setup contract offline fixture, security task boundary, docs-site structure, release policy,
  rendered actionlint/zizmor contract); `1.2` -> `tests/test_ci_contracts.py`, `tests/test_devbase_core.py`,
  `tests/test_toolchain.py`, `tests/test_templates_hooks.py`; `1.3` -> `tests/test_docs_examples.py`,
  `tests/test_offline_project.py` plus docs/config checks and dogfooding `dev:sync`/`dev:check`; `1.4` -> recorded
  commands in both baselines plus full verification `task fast`, `task pre-push`, `task full`, `task dev:measure`,
  `python3 -m unittest discover -s tests -p 'test_*.py'`, `openspec validate --all`.
- Serialization points: `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `tests/test_devbase_core.py`,
  `tests/test_toolchain.py`, `tests/test_templates_hooks.py` and `tests/test_ci_contracts.py` are owned only by `1.2`;
  `stacks/ci/checks.toml` and `templates/hooks/ci.*.yml` are owned only by `1.2`; `stacks/ci/files/.github/**` and
  `tests/test_ci_workflows.py` are owned only by `1.1`; shared docs/tests/README/AGENTS and generated `.devbase/**` /
  managed `.github/**` outputs are owned only by `1.3`; both baseline pages are owned only by `1.4`. Shared catalog/pin
  files must be serialized against concurrent optional changes (stack-expansion, security-pack, docs-site): only one
  writer at a time, with rebase/re-run of sync and `task full`. CI stack/hook/template paths stay disjoint from
  `stacks/security/**`, `packs/security/**`, `templates/hooks/security.*` and docs-site template files.
- Parallelism: tasks are ordered `1.1` -> `1.2` -> `1.3` -> `1.4`; no task may be dispatched until its listed
  dependencies land. After `1.1` lands, `1.2` can proceed while only reading the templates; `1.3` and `1.4` sequence
  shared/docs/generated writes. No parallel write sets overlap within this change.
- Ceremony: full record (shared behavior change: profile/catalog, pins, checks, hooks, gates, managed workflow
  contract, setup contract, docs and baseline evidence).
- Closeout: `task fast`, `task pre-push`, `task full` and `openspec validate --all` are required; advisory
  `openspec-verify-change` (`opsx verify`) runs before archive with CRITICAL findings fixed and its result recorded;
  verify is not a required task gate or CI step and does not authorize commit or archive without explicit operator
  approval. Enable the skill with `openspec config profile` and `openspec update` if missing. No commit or archive is
  performed by this planning step.

## Tasks

- [x] 1.1 Add managed GitHub Actions workflow and composite setup action templates with offline contract tests

  - Owned paths: `stacks/ci/files/.github/workflows/devbase-fast.yml.tmpl`,
    `stacks/ci/files/.github/workflows/devbase-pre-push.yml.tmpl`,
    `stacks/ci/files/.github/workflows/devbase-full.yml.tmpl`,
    `stacks/ci/files/.github/workflows/devbase-security.yml.tmpl`,
    `stacks/ci/files/.github/workflows/devbase-docs-site.yml.tmpl`,
    `stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl`, `tests/test_ci_workflows.py`
  - Dependencies: none
  - Contract: adds reusable `workflow_call` templates materialized as
    `.github/workflows/devbase-fast.yml` (`task fast`), `.github/workflows/devbase-pre-push.yml` (`task pre-push`),
    `.github/workflows/devbase-full.yml` (`task full`, `task dev:check`,
    `task --silent dev:measure > devbase-measure.json`, artifact upload),
    `.github/workflows/devbase-security.yml` and `.github/workflows/devbase-docs-site.yml` (Node LTS `22.24.0` +
    npm, Pages permissions, `page_url`), plus composite
    `.github/actions/devbase-setup/action.yml`; all third-party actions use immutable full commit SHAs with exact
    version comments, least-privilege permissions, concurrency and timeouts, checkout `persist-credentials: false`,
    local `./` references with the zizmor ignore comment; no `ci.yml` template/trigger caller; setup pins mise via
    `jdx/mise-action`, validates manifest schema v3 public HTTPS `base_source.url` and full 40/64-char commit, checks
    out exact commit into a URL+commit keyed cache/temp directory, verifies commit, passes `--devbase <checkout>` to
    `dev:check`/`dev:sync`, enforces clean no-op/fail-closed pinned sync without token/secret; security workflow
    consumes optional security-pack tasks `dev:check-security-secrets`/`dev:check-security-vulnerabilities` with
    fail-closed prerequisite, explicit `.cache/trivy`/`TRIVY_CACHE_DIR` online provisioning then offline scan, no
    `core.secrets`/`core.vulnerabilities` and no license-policy duplication; docs-site consumes docs-site build
    contract without Bun/VitePress core pin/server runtime; release policy has no automatic tag/release workflow.
  - Acceptance tests: `tests/test_ci_workflows.py` covers template/destination presence and managed headers, no `@@`,
    workflow_call-only triggers, permissions/concurrency/timeouts, exact SHA/version pins, local action reference
    comment, fast/pre-push/full mapping and full-gate completeness, base-source URL/commit validation and cache-key/
    exact-commit verification with offline local git/fake-tool fixtures including pinned clean no-op and drift/mismatch
    fail-closed, no-token/no-secret assertions, security prerequisite/cache/offline/no-license-policy contract,
    docs-site permissions/npm/no-Bun/no-server contract and release policy no-auto-release checks; deterministic
    offline fake-binary tests cover rendered-template lint invocation and generated CI task command execution (exact
    argv, findings fail non-zero, missing workflow/tool behavior), while the optional real-tool actionlint/zizmor run
    is retained; no network or secrets.
  - Serialization points: `stacks/ci/files/.github/**` and `tests/test_ci_workflows.py` only; no edits to shared
    catalog, pins, hooks, docs or generated `.github` outputs.
  - Verification: `python3 -m unittest tests.test_ci_workflows -v`; `ryl check`/`ryl format --check` or YAML parsing
    on templates/tests; optional rendered actionlint/zizmor offline fixture; `openspec validate --all`; no network and
    no secrets.

- [x] 1.2 Register the ci profile, pins, checks, hooks and gate contract in the centralized catalog and shared tests

  - Owned paths: `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `stacks/ci/checks.toml`,
    `templates/hooks/ci.actionlint.yml`, `templates/hooks/ci.zizmor.yml`, `tests/test_devbase_core.py`,
    `tests/test_toolchain.py`, `tests/test_templates_hooks.py`, `tests/test_ci_contracts.py`
  - Dependencies: `1.1` (`ci.github` artifact template sources and workflow contract tests must exist)
  - Contract: adds optional profile `ci` over `ci.actionlint`/`ci.zizmor`/`ci.github` to `PROFILES`, `COMPONENTS`,
    `COMPONENT_TOOLS` (logical `actionlint`, `zizmor`; `github-actions` artifact category for `ci.github`) and `CATALOG`
    with the six managed destinations from `1.1`; adds pins
    `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"` to `core/tools.toml`/`mise.toml`
    and `[profile_tools] ci = ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"]`; adds `stacks/ci/checks.toml`
    `actionlint`/`zizmor` checks with exact commands and `fast`/`full` tiers; adds file-scoped deterministic offline
    hook snippets for staged workflow/action YAML; keeps `core` always applied, components selectable/excludable,
    required tools non-excludable, no `ghalint`/`core.secrets`/`core.vulnerabilities`, no declarative manifests, and
    existing gates/license policy unchanged; updates shared fixtures/toolchain binary mapping and expectations.
  - Acceptance tests: `tests/test_ci_contracts.py` covers profile preset equals explicit components, component
    selection/exclusion, generated CI tasks/commands/tiers, hook snippets staged scope and no network/generative
    words, artifact destinations and no `ci.yml`, gate mapping in `fast`/`full` for dogfooded and bootstrap-generated
    gates (generic validation enforces mapping and `full`), missing mapping/`full` rejection, exclude-after-sync that
    removes managed outputs while preserving project-owned callers, pinned sync/check fixture, pins/backends/
    `[profile_tools]` consistency and absence of ghalint/core security names;
    `tests/test_devbase_core.py`, `tests/test_toolchain.py` and `tests/test_templates_hooks.py` updated for `ci`
    profile/checks/hooks/pins while existing profile and license-policy regressions stay green; offline
    `dev:sync`/`dev:check` fixtures use no network or secrets.
  - Serialization points: `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `tests/test_devbase_core.py`,
    `tests/test_toolchain.py`, `tests/test_templates_hooks.py`, `tests/test_ci_contracts.py`,
    `stacks/ci/checks.toml` and `templates/hooks/ci.*.yml` are owned only by task `1.2`; serialize with concurrent
    optional changes before editing shared catalog/pin files.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files; unittest modules
    `tests.test_ci_contracts`, `tests.test_devbase_core`, `tests.test_toolchain` and
    `tests.test_templates_hooks` pass; `task dev:sync -- --dry-run` on isolated fixture;
    `openspec validate --all`; no network and no secrets.

- [x] 1.3 Update bilingual documentation, README/AGENTS, shared docs/integration tests and DevBase dogfooding

  - Owned paths: `stacks/ci/README.md`, `tests/test_docs_examples.py`, `tests/test_offline_project.py`,
    `docs/en/**` excluding `docs/en/reference/baseline.md`, `docs/ru/**` excluding
    `docs/ru/reference/baseline.md`, `README.md`, `AGENTS.md`, `.devbase/config.toml`, `.devbase/gates.toml`,
    `.devbase/devbase.py`, `.devbase/manifest.json`, `.devbase/taskfile.yml`, `.devbase/lefthook.yml`,
    `.github/workflows/devbase-fast.yml`, `.github/workflows/devbase-pre-push.yml`,
    `.github/workflows/devbase-full.yml`, `.github/workflows/devbase-security.yml`,
    `.github/workflows/devbase-docs-site.yml`, `.github/actions/devbase-setup/action.yml`
  - Dependencies: `1.1`, `1.2`
  - Contract: adds EN/RU `reference/ci.md` and `how-to/configure-ci.md` plus updates components/config/gates/
    toolchain/manifest/CLI/architecture/governance/README indexes, `stacks/ci/README.md`, `README.md` and `AGENTS.md`
    to document `ci` profile/components, mandatory actionlint/zizmor checks declaring `fast`/`full` with generic
    validation enforcing mapping plus `full` and generated/dogfooded gates mapping `fast`/`full`, ghalint optional
    guidance, exact pins/backends/licenses, managed workflow mapping/caller boundary, exact base-source checkout setup
    and clean no-op/fail-closed pinned sync, security-profile prerequisite and offline cache boundary without
    `core.secrets`/`core.vulnerabilities` or license-policy duplication, docs-site Node/npm/Pages boundary without
    Bun/VitePress core pin, release/tag policy and current config examples without stale `spdx` field claims;
    dogfoods `ci` in `.devbase/config.toml`, adds both `dev:check-ci-actionlint`/`dev:check-ci-zizmor` tasks to
    `.devbase/gates.toml` required/fast/pre-push/full mappings, runs `task dev:sync` to materialize managed
    `.github/**` outputs and update `.devbase/devbase.py`/manifest/taskfile/lefthook (never creates or manages
    `.github/workflows/ci.yml`).
  - Acceptance tests: `tests/test_docs_examples.py` verifies EN/RU fenced block equality, language-switch/local links,
    required CI/base-source/security/docs-site/release-policy needles and absence of stale `spdx`/
    `core.secrets`/`core.vulnerabilities`/local-only-setup claims; `tests/test_offline_project.py` covers updated
    offline integration where needed; `task dev:sync -- --dry-run` reports `No changes`; `task dev:check` passes;
    markdown/YAML/TOML lint-format checks pass; no secrets.
  - Serialization points: all non-baseline docs, README/AGENTS, documented tests and generated `.devbase/**`/managed
    `.github/**` outputs are owned only by task `1.3`; no other task edits them; generated outputs are produced by
    `task dev:sync`, never hand-edited.
  - Verification: markdown lint/format and YAML/TOML checks on changed docs/configs; unittest modules
    `tests.test_docs_examples`, `tests.test_offline_project`, `tests.test_ci_contracts` and
    `tests.test_ci_workflows` pass; `task dev:sync` then `task dev:sync -- --dry-run` reports `No changes`;
    `task dev:check`; `task fast`; `openspec validate --all`; no secrets.

- [x] 1.4 Record baseline evidence in both locales and run final full verification

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.3` (and `1.1`/`1.2` through it; implementation, tests, docs and dogfooding complete)
  - Contract: no public interface change; records executed evidence for the CI pack including clean isolated toolchain
    install and binary starts for `actionlint 1.7.12`/`zizmor 1.33.1`, CI profile/check/hook fixtures, sync/check,
    gates, rendered workflow actionlint/zizmor, base-source setup contract and pinned sync behavior, security/docs-site
    boundary tests, release policy tests, docs checks and required gates with EN/RU equivalent content and
    language-switch links.
  - Acceptance tests: both baseline pages record exact commands, exit codes and durations for clean install/binary
    starts, CI tests, rendered lint, `task dev:sync -- --dry-run`, `task dev:check`, gate validation, `task fast`,
    `task pre-push`, `task full`, `task dev:measure`, full unit suite, lint/format/type checks and
    `openspec validate --all`; both locales agree, no failed command is hidden and no secrets appear.
  - Serialization points: `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` are owned only by task
    `1.4`; no other task writes them.
  - Verification: all recorded commands pass; markdown lint/format on both baselines; `task fast`; `task pre-push`;
    `task full`; `task dev:measure`; `python3 -m unittest discover -s tests -p 'test_*.py' -v`;
    `openspec validate --all`; advisory `openspec-verify-change` (`opsx verify`) result recorded before archive with
    CRITICAL findings fixed; no commit or archive without explicit operator approval.

## Final closeout verification

- Final baseline evidence is recorded in `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` on
  2026-12-20 with equivalent EN/RU content and language-switch links; required gates `task fast`, `task pre-push`,
  `task full` and `task dev:measure`, the full unittest suite, lint/format/type checks and `openspec validate --all`
  passed on the final tree.
- Advisory `openspec-verify-change` (`opsx verify`) was run for this change after all tasks were marked complete;
  findings were addressed and no CRITICAL findings remain. Verify is advisory only and does not replace required
  verification or operator archive approval.
- No commit, archive, push, tag or history rewrite was performed; commit or archive requires explicit operator
  approval.
