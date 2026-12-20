# Change: Optional security profile and selected-component security checks

## Why

DevBase already pins `gitleaks = "8.30.1"` and `trivy = "0.77.0"` and ships a staged `secret-scan` hook in
`core.lefthook`, but it has no opt-in project-wide secret or dependency vulnerability checks. Consuming projects need
an optional, explicitly selected security profile that adds deterministic secret scanning and offline vulnerability
scanning without expanding `core`, weakening required gates or duplicating the authoritative
`core.license-policy` pack.

The old stack-expansion WIP proposed `core.secrets` and `core.vulnerabilities` inside the `core` preset. Under the
current centralized catalog every `core.*` component is selected whenever `core` applies, and `core` always applies, so
that old design would expand the default core selection and DevBase dogfooding. Security therefore ships as a separate
optional `security` profile with selected components, no declarative profile manifests and no new tool pins. This
change is the focused security-pack slice; stack expansion, CI workflows, bootstrap, docs-site, Tauri and skills remain
separate optional changes.

## What Changes

- **Optional `security` profile**: add `"security"` to the centralized profile catalog with components
  `security.secrets` and `security.vulnerabilities`. The profile is additive and opt-in; selecting only `core` MUST NOT
  select it or either security component. The `security` preset equals selecting both components explicitly.
- **Secret scanning component**: `security.secrets` declares check id `secrets` mapped to generated task
  `dev:check-security-secrets` with command
  `gitleaks dir . --redact --no-banner --exit-code 1`, tool pin `gitleaks = "8.30.1"`, tier `full` only, and no new hook
  snippet. The existing staged `secret-scan` hook in `core.lefthook` stays the only commit hook; redaction is
  mandatory and secret values are never printed or placed in fixtures, docs or logs.
- **Offline vulnerability scanning component**: `security.vulnerabilities` declares check id `vulnerabilities` mapped
  to generated task `dev:check-security-vulnerabilities` with command
  `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`,
  existing tool pin `trivy = "0.77.0"`, tier `full` only, and no hook. A pre-populated vulnerability database/cache is
  an explicit offline prerequisite provisioned in a separate online/setup step; a missing DB or scanner error fails
  closed non-zero and never reports a clean scan.
- **Centralized catalog and pins**: add the profile/components/check contracts in `scripts/devbase.py`,
  `stacks/security/checks.toml` and `core/tools.toml` (`profile_tools.security = ["gitleaks", "trivy"]`). No
  declarative `profile.toml` or component fragments; `mise.toml` and version pins stay unchanged, no new scanner pins
  or alternative scanners (Grant/Syft/ecosystem scanners) are added.
- **Gates and exclusions**: each selected security component check renders `dev:check-security-secrets` or
  `dev:check-security-vulnerabilities`, maps under `[profile_checks]` and MUST appear in `full`. Excluding a security
  component removes only its own task and gate requirement. Existing `core` checks and `core.license-policy` stay
  mapped and required whenever selected.
- **Boundaries preserved**: `packs/licenses/` and `core.license-policy` stay authoritative and unchanged; security
  checks do not scan licenses, add license rules or bypass/weaken license policy. Stack-specific scanners and notes
  belong to `stack-expansion`; CI workflow files and workflow linters belong to `ci-pack`, which is expected to call
  the same commands and pins with a separately provisioned Trivy cache.
- **Tests, docs and evidence planned**: new `tests/test_security.py` covers command contracts, gate mappings,
  selection/exclusion, fake-binary offline prerequisite failures and redaction/no-secret fixtures. Bilingual EN/RU
  security docs, toolchain/license boundary updates and both baseline pages are planned as later tasks; this planning
  step writes only files under `openspec/changes/security-pack/`.

## Out of Scope

- No implementation, tests, docs, configs, existing specs, other changes, commits or archive in this planning-only
  step.
- CI workflows, composite actions and workflow linters (actionlint/zizmor); those belong to `ci-pack`, which must reuse
  the security commands, pins and offline cache contract defined here.
- Stack-specific vulnerability tooling and guidance (for example Go `govulncheck` and Rust `cargo-deny` notes); those
  belong to `stack-expansion` and are not added by this change.
- Changes to `packs/licenses/`, `core.license-policy`, its tiers/overrides, or license scans/rules; Trivy remains the
  only scanner pin and is used here for vulnerability scanning only.
- New tool pins or scanners (Grant, Syft, ecosystem-specific tools), declarative `stacks/<profile>/profile.toml` or
  component fragments, bootstrap, docs-site, Tauri, skills, and consuming-repository changes.
- No security check is added to `fast` or `pre-push`, and no new commit/push hook or network-fetching hook is added.

## Capabilities

### New Capabilities

- `security`: optional `security` profile with selected-component gitleaks secret scanning and offline Trivy
  vulnerability scanning, exact commands and tiers, gate mappings and exclusions, redaction and offline DB fail-closed
  behavior, license-policy and CI/stack integration boundaries, offline tests and bilingual docs/baseline evidence.

### Modified Capabilities

- `profiles`: additive optional `security` preset over `security.secrets` and `security.vulnerabilities` in the
  centralized component catalog, preserving `core` selection and existing required gates.

## Impact

- Future implementation paths: `scripts/devbase.py`, `core/tools.toml`, `stacks/security/checks.toml`,
  `stacks/security/README.md`, `tests/test_security.py`, shared tests
  (`tests/test_devbase_core.py`, `tests/test_toolchain.py`, `tests/test_templates_hooks.py`,
  `tests/test_offline_project.py`, `tests/test_docs_examples.py`), DevBase dogfooding generated outputs
  `.devbase/devbase.py` and `.devbase/manifest.json`, EN/RU security reference/guidance and existing reference pages,
  `README.md`, `AGENTS.md`, and both baseline pages. `mise.toml`, `packs/licenses/`, `core.license-policy` and
  existing non-security checks are not changed.
- Consuming projects opt in with `profiles = ["core", "security"]` or explicit security components; core-only projects
  see no security checks, hooks or gate requirements. DevBase itself keeps its existing selection and gains no
  security tasks in `fast`/`pre-push`/`full`.
