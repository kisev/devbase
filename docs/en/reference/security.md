# Security profile and checks

**Language:** English | [Русский](../../ru/reference/security.md)

Use `DEVBASE_PROFILES: [core, security]` to select both scanners. Alternatively add
`security.secrets` or `security.vulnerabilities` to `DEVBASE_COMPONENTS`.
Neither scanner adds a project file or a hook. The implicit core preset selects neither scanner.

Run the selected checks directly after provisioning the database described below.

```bash
task --offline dev:check-security-secrets
task --offline dev:check-security-vulnerabilities
```

With `core.gates`, schedule each selected scanner in `full` only. To omit one, use
`DEVBASE_EXCLUDE_COMPONENTS` and adjust the project's tasks. The other scanner and license
audit retain their respective schedules. The shared [security workflow](ci.md) requires both scanners.

## Secret scanning and redaction

`security.secrets` runs `gitleaks dir . --redact --no-banner --exit-code 1`. `--redact` is mandatory: matched secret
values must never be printed into command output, logs, fixtures, examples, docs or commits. `--no-banner` keeps output
deterministic and `--exit-code 1` makes any finding fail the check. Do not disable redaction or publish raw findings;
fixture files and tests use only non-secret synthetic markers or environment variables, never secret-like literals or
credentials. The existing staged `secret-scan` hook in `core.prek`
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

The selected `core.license-policy` task in `packs/licenses/` stays scheduled in `pre-push` and `full`
without a commit hook. Its findings, unsupported inputs and scanner failures are advisory.
Security components do not run license scans (`--scanners license` is forbidden), invoke the license pack,
change its schedule or duplicate its report. An unavailable vulnerability database, security finding
or failed security tool still blocks the security check.

Trivy `0.77.0` is the single scanner pin reused for two separated uses: the license pack keeps its own semantics,
including the Node `package-lock.json` inventory, while `security.vulnerabilities` uses Trivy only with
`--scanners vuln` for vulnerability scanning. No Grant/Syft, ecosystem-specific scanner or additional tool pin is added;
`gitleaks = "8.30.1"` and `trivy = "0.77.0"` and `mise.toml` pins are unchanged, and `core/tools.toml` only maps
`profile_tools.security = ["gitleaks", "trivy"]`.

See [Components](components.md) for the catalog and [Toolchain](toolchain.md) for pins.
