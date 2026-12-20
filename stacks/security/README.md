# security profile

`security` is an optional, additive profile preset over two check-only components: `security.secrets` and
`security.vulnerabilities`. It is opt-in: projects select it with `profiles = ["core", "security"]` or select
individual components with `components = ["security.secrets"]`. Selecting only `core` never selects the profile, either
component, any security task or any security gate requirement. The `security` preset is equivalent to selecting both
components explicitly.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `security.secrets` | none | `secrets` | none |
| `security.vulnerabilities` | none | `vulnerabilities` | none |

Both components are check-only: they add no `CATALOG` artifact, no managed template, no declarative profile or component
fragment and no hook snippet. Profile, component and tool metadata is centralized in `scripts/devbase.py`,
`stacks/security/checks.toml` and `core/tools.toml`; `profile_tools.security` reuses the existing `gitleaks = "8.30.1"`
and `trivy = "0.77.0"` pins without adding a new pin or scanner.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `secrets` | `security.secrets` | `gitleaks` | `gitleaks dir . --redact --no-banner --exit-code 1` | `full` |
| `vulnerabilities` | `security.vulnerabilities` | `trivy` | `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .` | `full` |

Selected components render `dev:check-security-secrets` and `dev:check-security-vulnerabilities` in
`.devbase/taskfile.yml`. Both checks run only in `full`: they are absent from `fast` and `pre-push`, and they have no
`pre-commit` hook. Projects map `"security.secrets"` and `"security.vulnerabilities"` under `[profile_checks]` in
`.devbase/gates.toml` to the generated tasks, and those mapped tasks must appear in `full`. Excluding a security
component with `exclude_components` removes only that component's task and gate requirement; the other security
component and all selected core and license-policy checks remain required.

## Secret scanning and redaction

`security.secrets` runs `gitleaks dir . --redact --no-banner --exit-code 1`. `--redact` is mandatory: matched secret
values must never be printed into command output, logs, fixtures, examples, docs or commits, `--no-banner` keeps output
deterministic and `--exit-code 1` makes any finding fail the check. Do not disable redaction or publish raw findings.
Fixture files contain no secret material, and tests use only a non-secret synthetic environment marker to prove the
redaction wiring. The existing staged `secret-scan` hook in `core.lefthook`
(`gitleaks protect --staged --redact --no-banner`) stays the only secret hook; the security profile adds no duplicate
hook.

## Offline vulnerability scanning

`security.vulnerabilities` runs
`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`.
`--scanners vuln` limits scanning to dependency vulnerabilities, while `--offline-scan`, `--skip-db-update`,
`--skip-check-update` and `--skip-version-check` prevent any network fetch. No hook, task or unit fixture downloads a
vulnerability database.

A populated Trivy vulnerability database cache is an explicit offline prerequisite provisioned in a separate
online/setup step while the environment has network access. For example, using an explicit cache directory:

```bash
export TRIVY_CACHE_DIR="$PWD/.cache/trivy"
trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .
```

The check reuses that populated cache through `TRIVY_CACHE_DIR`, Trivy's default cache path or a CI cache mount. With
`--skip-db-update` and a missing or unavailable cache, Trivy exits non-zero with a database/cache error; the check fails
closed and must never be wrapped or weakened to report a clean scan. A missing database is never a pass.

## License-policy boundary

`packs/licenses/` and `core.license-policy` remain the authoritative license gate and are unchanged by this profile.
Security components do not run a license scan (`--scanners license` is forbidden), do not invoke the license pack and do
not add license rules, tiers, overrides or exceptions. Trivy `0.77.0` remains the single scanner pin: the license policy
keeps its own pack semantics, including the Node `package-lock.json` inventory use, while `security.vulnerabilities`
uses Trivy only for vulnerability scanning. Selecting, excluding or failing a security component never removes or
bypasses `core.license-policy` when it is selected; its `pre-push`/`full` mapping and no-hook rule stay required.

## CI and stack integration boundaries

CI workflow files, composite setup actions, workflow linters and cache-provisioning orchestration belong to `ci-pack`,
not this profile, and this change adds none of them. The `ci-pack` security stage is an integration boundary expected to
invoke the same `dev:check-security-secrets` and `dev:check-security-vulnerabilities` tasks, commands and canonical pins,
with a separately provisioned Trivy cache in an online setup step, redacted secret output and no license-policy
replacement. This profile does not claim a workflow file exists.

Stack-specific security checks and guidance, such as Go vulnerability scanning and Rust advisory or bans notes, belong
to `stack-expansion`. This profile adds no stack-specific security component, scanner pin, check, hook or template.
