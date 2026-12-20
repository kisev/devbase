# Security profile and checks

**Language:** English | [Русский](../../ru/reference/security.md)

The optional `security` profile is an opt-in, additive preset over two check-only components, `security.secrets` and
`security.vulnerabilities`, in the centralized component catalog. It is not part of `core` and is never selected by a
`core`-only project: DevBase dogfooding keeps `profiles = ["core", "ci"]` without security components and gains no
security tasks in `fast`, `pre-push` or `full`. Select the profile with `profiles = ["core", "security"]` or select
individual components with `components = ["security.secrets"]`; the `security` preset is equivalent to selecting both
components explicitly. Profile/component metadata lives in `scripts/devbase.py`, `stacks/security/checks.toml` and
`core/tools.toml`; there is no declarative `profile.toml` or component fragment.

Security components are check-only: they materialize no managed template or other artifact, no declarative manifest and
no hook snippet, and they add no duplicate secret hook. `profiles` lists `core`, `docs`, `shell`, `python`, `rust`,
`node`, `typescript`, `go`, `ci` and the optional `security` profile.

## Opt-in configuration

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = []
```

`profiles = ["core", "security"]` selects `security.secrets` and `security.vulnerabilities`; `profiles = ["core"]`
plus `components = ["security.secrets"]` selects only secret scanning. All other selected components, including
`core.license`, `core.license-policy` and any `ci.*` components, remain unchanged.

## Checks, tasks and tiers

| Component | Check id / key | Generated task | Tool pin | Command | Tiers | Hook |
| --- | --- | --- | --- | --- | --- | --- |
| `security.secrets` | `secrets` / `security.secrets` | `dev:check-security-secrets` | `gitleaks = "8.30.1"` (MIT) | `gitleaks dir . --redact --no-banner --exit-code 1` | `full` only | none |
| `security.vulnerabilities` | `vulnerabilities` / `security.vulnerabilities` | `dev:check-security-vulnerabilities` | `trivy = "0.77.0"` (Apache-2.0) | `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .` | `full` only | none |

Both checks are `full`-only: they are absent from `fast` and `pre-push` and have no `pre-commit` hook. `sync` renders
only selected components' checks as `dev:check-<profile>-<id>` tasks in `.devbase/taskfile.yml`; when the security
components are selected, the exact `dev:check-security-secrets` and `dev:check-security-vulnerabilities` tasks are
generated and `[profile_checks]` must map each selected component's check key to its task in `full`:

```toml
full = [
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-security-secrets",
  "dev:check-security-vulnerabilities",
]

[profile_checks]
"core.sync-check" = "devbase-check"
"core.lefthook-validate" = "lefthook-validate"
"core.license-policy" = "dev:check-core-license-policy"
"security.secrets" = "dev:check-security-secrets"
"security.vulnerabilities" = "dev:check-security-vulnerabilities"
```

Gate validation checks only selected components' checks and fails non-zero naming the missing `security.secrets` or
`security.vulnerabilities` key or the mapped task missing from `full`. The mapped tasks must appear in the `full` merge
gate and must not be placed in `fast` or `pre-push`.

## Exclusions

```toml
[devbase]
profiles = ["core", "security"]
exclude_components = ["security.secrets"]
```

Excluding a security component with `exclude_components` removes only that component's generated task, manifest
component and gate requirement. The other security component remains selected and required, and selected core and
license-policy checks remain mapped and required. Selecting, excluding or failing a security component never removes or
bypasses `core.license-policy` when it is selected.

## Secret scanning and redaction

`security.secrets` runs `gitleaks dir . --redact --no-banner --exit-code 1`. `--redact` is mandatory: matched secret
values must never be printed into command output, logs, fixtures, examples, docs or commits. `--no-banner` keeps output
deterministic and `--exit-code 1` makes any finding fail the check. Do not disable redaction or publish raw findings;
fixture files and tests use only non-secret synthetic markers or environment variables, never secret-like literals or
credentials. The existing staged `secret-scan` hook in `core.lefthook`
(`gitleaks protect --staged --redact --no-banner`) stays the only secret hook; `security.secrets` and
`security.vulnerabilities` add no hook snippet or duplicate security hook. `gitleaks = "8.30.1"` is the existing
canonical pin; no pin is added or changed.

## Offline vulnerability scanning

`security.vulnerabilities` runs
`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`.
`--scanners vuln` limits scanning to dependency vulnerabilities, while `--offline-scan`, `--skip-db-update`,
`--skip-check-update` and `--skip-version-check` prevent any network fetch; `--exit-code 1` fails on findings. No hook,
task or unit fixture downloads a database.

A populated Trivy vulnerability database cache is an explicit offline prerequisite provisioned in a separate
online/setup step while the environment has network access. For example, using an explicit cache directory:

```bash
export TRIVY_CACHE_DIR="$PWD/.cache/trivy"
trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .
```

The runtime check reuses that populated cache through `TRIVY_CACHE_DIR`, Trivy's default cache path or a CI cache mount
and never downloads in the check. With `--skip-db-update`, a missing or unavailable cache makes Trivy exit non-zero with
a database/cache error; the check fails closed and must never be wrapped or weakened to report a clean scan. A missing
database is never a pass.

## License policy boundary

`packs/licenses/` and `core.license-policy` remain authoritative and unchanged by this profile. Security components do
not run license scans (`--scanners license` is forbidden), do not invoke the license pack, do not add license rules,
tiers, overrides or exceptions and do not replace or relax `core.license-policy`. Selecting, excluding or failing a
security component never removes or bypasses `core.license-policy` when it is selected; its `pre-push`/`full` mapping
and no-hook rule stay required.

Trivy `0.77.0` is the single scanner pin reused for two separated uses: the license pack keeps its own semantics,
including the Node `package-lock.json` inventory, while `security.vulnerabilities` uses Trivy only with
`--scanners vuln` for vulnerability scanning. No Grant/Syft, ecosystem-specific scanner or additional tool pin is added;
`gitleaks = "8.30.1"` and `trivy = "0.77.0"` and `mise.toml` pins are unchanged, and `core/tools.toml` only maps
`profile_tools.security = ["gitleaks", "trivy"]`.

## CI and stack integration boundaries

CI workflow files, composite setup actions, workflow linters and cache-provisioning orchestration belong to `ci-pack`,
not this profile. The security profile itself materializes no CI workflow and no core workflow file; no security
workflow is part of `core` or the security profile. The `ci-pack` security stage is an integration boundary that
consumes the same optional security tasks (`dev:check-security-secrets` with gitleaks `8.30.1` and
`dev:check-security-vulnerabilities` with Trivy `0.77.0`), commands and pins, provisions the Trivy cache in a separate
online setup step before the offline scan, keeps secret output redacted and never replaces or duplicates
`core.license-policy`. When CI integration is selected through `ci.github`, the managed `devbase-security.yml` workflow
implements that boundary and fails closed when the optional security profile tasks are absent. See [CI reference](ci.md)
and [Configure CI](../how-to/configure-ci.md).

Stack-specific security checks and guidance, such as stack-specific vulnerability scanning, belong to
`stack-expansion`; this profile adds no stack-specific security component, scanner pin, check, hook, template or
guidance.

## Toolchain and dogfooding

`core/tools.toml` maps `profile_tools.security = ["gitleaks", "trivy"]` using the existing `gitleaks = "8.30.1"` and
`trivy = "0.77.0"` pins. DevBase itself does not select the security profile and keeps `profiles = ["core", "ci"]`;
core-only projects see no security checks, artifacts, hooks or gate requirements. See [Components](components.md),
[Configuration](config.md), [Gates](gates.md), [Toolchain](toolchain.md), [License policy](license-policy.md) and
[CI reference](ci.md).
