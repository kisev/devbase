# Tasks

## Planning record

- Owned paths: `1.1` owns `scripts/devbase.py`, `core/tools.toml`, `stacks/security/checks.toml`,
  `stacks/security/README.md`, `tests/test_security.py`, `tests/test_devbase_core.py`, `tests/test_toolchain.py`,
  `tests/test_templates_hooks.py`, `tests/test_offline_project.py`, `.devbase/devbase.py`, `.devbase/manifest.json`;
  `1.2` owns `docs/en/reference/security.md`, `docs/ru/reference/security.md`,
  `docs/en/reference/components.md`, `docs/ru/reference/components.md`, `docs/en/reference/config.md`,
  `docs/ru/reference/config.md`, `docs/en/reference/gates.md`, `docs/ru/reference/gates.md`,
  `docs/en/reference/toolchain.md`, `docs/ru/reference/toolchain.md`, `docs/en/reference/license-policy.md`,
  `docs/ru/reference/license-policy.md`, `docs/en/how-to/adopt-components.md`,
  `docs/ru/how-to/adopt-components.md`, `docs/en/tutorials/getting-started.md`,
  `docs/ru/tutorials/getting-started.md`, `docs/en/explanation/architecture.md`,
  `docs/ru/explanation/architecture.md`, `docs/en/README.md`, `docs/ru/README.md`, `README.md`, `AGENTS.md`,
  `tests/test_docs_examples.py`; `1.3` owns `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`.
- Dependencies: `1.1` has none; `1.2` depends on `1.1` (documents the implemented profile, components, commands,
  tiers, mappings and boundaries); `1.3` depends on `1.1` and `1.2` (records executed evidence for implemented code,
  tests and docs). The dependency graph is acyclic.
- Contract/interface changes: `1.1` adds the optional `security` profile, `security.secrets`/`security.vulnerabilities`
  components, `COMPONENT_TOOLS`/`profile_tools` entries for existing gitleaks/trivy pins, and check contracts
  `security.secrets` (`dev:check-security-secrets`, `full` only) and `security.vulnerabilities`
  (`dev:check-security-vulnerabilities`, `full` only); `1.2` changes no interface/code contract and documents the
  existing/added config, gates, toolchain and boundary contracts; `1.3` changes no contract and records evidence.
  Existing `core` selection, `packs/licenses/`, `core.license-policy`, `schema_version = 3` provenance and hooks remain
  unchanged; no declarative manifest or new tool pin is added.
- Acceptance tests: `1.1` -> `tests/test_security.py` (new) plus updated `tests/test_devbase_core.py`,
  `tests/test_toolchain.py`, `tests/test_templates_hooks.py`, `tests/test_offline_project.py`; `1.2` ->
  `tests/test_docs_examples.py` plus markdown lint/format on changed docs; `1.3` -> recorded commands in both baseline
  pages plus full verification `task fast`, `task pre-push`, `task full`, `task dev:measure`,
  `python3 -m unittest discover -s tests -p 'test_*.py'`, `openspec validate --all`.
- Serialization points: `scripts/devbase.py`, `core/tools.toml`, `tests/test_security.py`, shared tests
  `tests/test_devbase_core.py`/`tests/test_toolchain.py`/`tests/test_templates_hooks.py`/`tests/test_offline_project.py`
  and generated DevBase dogfooding outputs `.devbase/devbase.py`/`.devbase/manifest.json` are owned only by `1.1`; all
  non-baseline docs (EN/RU security/reference/how-to/tutorial/architecture/index pages), `README.md`, `AGENTS.md` and
  `tests/test_docs_examples.py` are owned only by `1.2`; both baseline pages are owned only by `1.3`. No task writes
  another task's paths; shared/generated files are sequenced through `1.1`, `1.2` and `1.3`.
- Parallelism: `1.1` starts first and is the single owner of engine/catalog/shared tests/generated resync; `1.2` waits
  for `1.1` because docs/tests must describe the implemented contract; `1.3` is last after `1.2`. No two tasks have
  overlapping write sets. If `stack-expansion` or another active change is being implemented concurrently, shared
  paths (`scripts/devbase.py`, `tests/*`, docs pages, baselines) must be rebased/sequenced from this change's single
  owners rather than edited by their tasks.
- Ceremony: full record (shared behavior change: profile/catalog, components, checks, gates, tests, docs and baseline
  evidence).
- Closeout: `task full` and `openspec validate --all` are required; advisory `openspec-verify-change` (`opsx verify`)
  runs before archive with CRITICAL findings fixed and its result recorded; verify is not a required task gate or CI
  step and does not authorize commit or archive without explicit operator approval. No commit or archive is performed
  by this planning step.

## Tasks

- [x] 1.1 Add the optional security profile, check contracts, gate mappings and offline security tests

  - Owned paths: `scripts/devbase.py`, `core/tools.toml`, `stacks/security/checks.toml`,
    `stacks/security/README.md`, `tests/test_security.py`, `tests/test_devbase_core.py`, `tests/test_toolchain.py`,
    `tests/test_templates_hooks.py`, `tests/test_offline_project.py`, `.devbase/devbase.py`,
    `.devbase/manifest.json`
  - Dependencies: none
  - Contract: adds `security` to centralized `PROFILES` and check-only components `security.secrets` and
    `security.vulnerabilities` to `COMPONENTS`, `COMPONENT_PROFILE` and `COMPONENT_TOOLS`
    (`security.secrets -> ("gitleaks",)`, `security.vulnerabilities -> ("trivy",)`); adds
    `profile_tools.security = ["gitleaks", "trivy"]` in `core/tools.toml` without changing `gitleaks = "8.30.1"`,
    `trivy = "0.77.0"`, `mise.toml` or any other pin; adds `stacks/security/checks.toml` entries
    `id = "secrets"`/`component = "security.secrets"`/`tool = "gitleaks"` with command
    `gitleaks dir . --redact --no-banner --exit-code 1` and `tiers = ["full"]`, and `id = "vulnerabilities"`/
    `component = "security.vulnerabilities"`/`tool = "trivy"` with command
    `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`
    and `tiers = ["full"]`; keeps `core` preset/components/checks and `packs/licenses/`/`core.license-policy` unchanged;
    adds no `CATALOG` artifacts, no `templates/hooks/security.*.yml`, no declarative manifests and no new tool pins;
    resyncs only DevBase dogfooding generated `.devbase/devbase.py` and `.devbase/manifest.json` (config and gates
    unchanged, no security profile selected in DevBase's own config). Consumers: `1.2` (docs and docs tests).
  - Acceptance tests: new `tests/test_security.py` covers exact check contracts/tools/tiers, generated task names and
    commands (`dev:check-security-secrets`, `dev:check-security-vulnerabilities`), `[profile_checks]` mapping
    (`"security.secrets"`, `"security.vulnerabilities"`), missing mapping/full rejection naming security keys,
    `security` preset equivalence with explicit components, core-only absence of security tasks/components, component
    selection/exclusion removing only their own tasks/requirements while preserving `core.license-policy`, no duplicate
    hook or artifacts, and offline fixture sync/check including fingerprint changes for `stacks/security/checks.toml`.
    It also uses fake `gitleaks`/`trivy` binaries with unreachable proxies: asserts gitleaks argv contains `dir .`,
    `--redact`, `--no-banner`, `--exit-code 1`, fails non-zero on findings and never echoes a non-secret synthetic env
    marker; asserts Trivy argv contains `fs`, `--scanners vuln`, `--offline-scan`, `--skip-db-update`,
    `--skip-check-update`, `--skip-version-check`, `--exit-code 1`, `.`, has no download/license scanner flags, exits
    non-zero with a DB/cache error when simulated cache is missing (never clean) and passes only with simulated cached
    DB; asserts no real scans/network/secret material in fixtures/docs. `tests/test_devbase_core.py` updates expected
    profiles/components and asserts old `core.secrets`/`core.vulnerabilities` stay absent; `tests/test_toolchain.py`
    updates expected `profile_tools` for security and asserts pins/mise unchanged, no new tool keys/scanners;
    `tests/test_templates_hooks.py` updates expected security checks and asserts hook snippet set unchanged;
    `tests/test_offline_project.py` asserts core/docs/python fixture stays free of security tasks/mappings.
  - Serialization points: `scripts/devbase.py`, `core/tools.toml`, `stacks/security/checks.toml`,
    `stacks/security/README.md`, `tests/test_security.py`, `tests/test_devbase_core.py`, `tests/test_toolchain.py`,
    `tests/test_templates_hooks.py`, `tests/test_offline_project.py`, `.devbase/devbase.py` and
    `.devbase/manifest.json` are owned only by task `1.1`; `1.2` and `1.3` do not edit them.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files;
    `python3 -m unittest tests.test_security tests.test_devbase_core tests.test_toolchain -v`;
    `python3 -m unittest tests.test_templates_hooks tests.test_offline_project -v`;
    `task dev:sync` then `task dev:sync -- --dry-run` reports `No changes`; `task dev:check`;
    `python3 .devbase/devbase.py gates --project .`; `task fast`; `task full`; `openspec validate --all`; no network in
    fixtures and no secrets.

- [x] 1.2 Document the security profile and boundaries in both locales with offline docs tests

  - Owned paths: `docs/en/reference/security.md`, `docs/ru/reference/security.md`,
    `docs/en/reference/components.md`, `docs/ru/reference/components.md`, `docs/en/reference/config.md`,
    `docs/ru/reference/config.md`, `docs/en/reference/gates.md`, `docs/ru/reference/gates.md`,
    `docs/en/reference/toolchain.md`, `docs/ru/reference/toolchain.md`, `docs/en/reference/license-policy.md`,
    `docs/ru/reference/license-policy.md`, `docs/en/how-to/adopt-components.md`,
    `docs/ru/how-to/adopt-components.md`, `docs/en/tutorials/getting-started.md`,
    `docs/ru/tutorials/getting-started.md`, `docs/en/explanation/architecture.md`,
    `docs/ru/explanation/architecture.md`, `docs/en/README.md`, `docs/ru/README.md`, `README.md`, `AGENTS.md`,
    `tests/test_docs_examples.py`
  - Dependencies: `1.1` (implemented profile, check contracts, gate behavior and boundary tests)
  - Contract: changes no code/interface; adds bilingual reference/guidance `reference/security.md` (EN/RU with language
    switch and equivalent runnable examples) covering opt-in `security` profile/components, `full`-only checks,
    generated tasks and `[profile_checks]`/`full` mapping, exclusions, mandatory gitleaks redaction/no-secret rule, no
    duplicate hook, offline Trivy prerequisite (`TRIVY_CACHE_DIR` with
    `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` in a separate online setup step), fail-closed
    missing DB, unchanged authoritative `packs/licenses/`/`core.license-policy` boundary and
    Trivy `0.77.0` single-scanner-pin boundary, and `ci-pack` expected security-stage integration boundary without
    claiming a workflow file exists yet; docs MUST NOT add stack-specific scanner guidance belonging to
    `stack-expansion`; updates existing EN/RU components/config/gates/toolchain/license-policy/how-to/tutorial/
    architecture/index pages, `README.md` and `AGENTS.md` for the optional profile/components/boundaries.
  - Acceptance tests: `tests/test_docs_examples.py` adds `reference/security.md` to localized pages/required docs,
    removes it from removed expansion pages, verifies EN/RU block equality and language-switch/local links, checks
    documented security component ids and exact commands from `stacks/security/checks.toml`
    (`gitleaks dir . --redact --no-banner --exit-code 1` and the Trivy offline vulnerability command), `full`-only
    tiers, mapping/exclusion, offline cache/fail-closed prerequisite, license-policy boundary and
    no-hook/no-CI-workflow-claim wording in both locales; keeps no-secret pattern scan clean; retains assertions that
    old `core.secrets`/`core.vulnerabilities`/`dev:check-core-secrets`/`dev:check-core-vulnerabilities` and
    stack/CI workflow needles are absent; markdownlint/mdformat on changed docs pass.
  - Serialization points: all listed docs, `README.md`, `AGENTS.md` and `tests/test_docs_examples.py` are owned only by
    task `1.2`; no other task writes them and `1.1`/`1.3` do not edit docs tests.
  - Verification: `markdownlint-cli2` on changed Markdown files; `mdformat --check` on changed Markdown files;
    `python3 -m unittest tests.test_docs_examples -v`; `task dev:check`; `task fast`; `openspec validate --all`; local
    links/language-switch checks and no secrets; no network.

- [x] 1.3 Record security baseline evidence in both locales and run final full verification

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.1`, `1.2` (all implementation, tests and docs must be present before evidence is recorded)
  - Contract: changes no public interface; updates both baseline pages with equivalent EN/RU evidence and
    language-switch links for the optional `security` profile, unchanged existing `gitleaks 8.30.1` and Trivy `0.77.0`
    pins (no new pins added by this change), security check commands/tiers/mappings/exclusions, redaction and offline
    cache/fail-closed evidence, license-policy/CI/stack boundaries, and unchanged DevBase dogfooding selection without
    security tasks by default.
  - Acceptance tests: both baseline pages record exact commands, exit codes and durations for clean isolated toolchain
    install and binary starts of existing `gitleaks = "8.30.1"` and `trivy = "0.77.0"` (no new pins), offline
    `tests/test_security.py` fixtures including fake-binary gitleaks/Trivy command contracts, missing-DB non-zero
    failure and cached-DB pass, fixture security-profile sync/check/gates, `task dev:sync -- --dry-run`,
    `task dev:check`, `python3 .devbase/devbase.py gates --project .`, `task fast`, `task pre-push`, `task full`,
    `task dev:measure`, full unit suite, lint/format/type checks and `openspec validate --all`. Offline scan evidence
    uses fake binaries/fixtures and never claims a real Trivy DB scan as green unless a cache was actually provisioned;
    failures are not hidden. The baseline records the advisory `openspec-verify-change` (`opsx verify`) result with
    CRITICAL findings fixed and states that commit/archive requires explicit operator approval.
  - Serialization points: `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` are owned only by task
    `1.3`; no other task writes them.
  - Verification: all recorded commands pass; markdownlint/mdformat on both baselines; `task fast`; `task pre-push`;
    `task full`; `task dev:measure`; `python3 -m unittest discover -s tests -p 'test_*.py' -v`; `ruff format --check`/
    `ruff check`/`ty check .`; `openspec validate --all`; advisory `openspec-verify-change` (`opsx verify`) result
    recorded before archive with CRITICAL findings fixed; no commit/archive without explicit operator approval.

## Closeout

- Required verification: `task fast`; `task pre-push`; `task full`; `openspec validate --all`.
- Advisory review: run `openspec-verify-change` (`opsx verify`) before archive, fix CRITICAL findings and record the
  result here; verify is advisory only and does not replace required verification or operator archive approval. If the
  skill is missing, enable it with `openspec config profile` and `openspec update`.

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
