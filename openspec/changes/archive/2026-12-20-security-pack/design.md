# Design

## Context

DevBase composes projects from additive profiles over first-class components using the centralized Python catalog in
`scripts/devbase.py` (`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`, `CATALOG`). `core` always applies and every
component whose profile is selected becomes effective unless excluded. Check contracts live in
`stacks/<profile>/checks.toml`, hook snippets in `templates/hooks/<component>.yml`, and canonical tool pins in
`core/tools.toml` mirrored by `mise.toml`. Sync renders selected-component checks as `dev:check-<profile>-<id>` tasks;
gate validation requires every selected component check to map under `[profile_checks]` to a task in `full`.

`gitleaks = "8.30.1"` (MIT) and `trivy = "0.77.0"` (Apache-2.0, upstream mise backend `aqua:aquasecurity/trivy`) are
already canonical pins. `core.lefthook` already materializes the deterministic staged hook
`gitleaks protect --staged --redact --no-banner`. License policy is owned by the standalone `packs/licenses/` pack and
the thin `core.license-policy` component in `pre-push`/`full`, whose Node `package-lock.json` inventory uses the same
Trivy `0.77.0` pin.

The old stack-expansion WIP proposed `core.secrets` and `core.vulnerabilities` in `stacks/core/checks.toml`, tied them
to the `core` preset and put `core.secrets` in `fast`/`full`. That is not compatible with the current foundation:
`core` always applies and the catalog selects every component of a selected profile, so declaring security components
`core.*` would expand the default core selection, DevBase dogfooding and existing gate fixtures. This change instead
introduces a separate optional `security` profile with check-only components and keeps the centralized catalog, schema
v3 provenance and `packs/licenses/` boundary intact.

## Decisions

### D1. Use an optional `security` profile instead of always-on `core.*` components

Add `"security"` to `PROFILES` and `security.secrets`/`security.vulnerabilities` to `COMPONENTS`,
`COMPONENT_PROFILE`, `COMPONENT_TOOLS` and `profile_tools` (`core/tools.toml`: `security = ["gitleaks", "trivy"]`). The
profile is additive and opt-in: a project selects it with `profiles = ["core", "security"]` or selects individual
components with `components = ["security.secrets"]`. A project selecting only `core` MUST NOT select the `security`
profile, either component, any security task or any security gate requirement. The `security` preset MUST be
equivalent to selecting both security components explicitly. Security components are check-only: they add no
`CATALOG` artifact, no managed template and no hook snippet.

**Rejected alternative: old WIP `core.secrets`/`core.vulnerabilities` in the core preset.** Adding `core.*` components
to `COMPONENTS` means `_compute_effective_components` selects them whenever `core` applies, and `core` always applies.
That would silently expand default core behavior, add security tasks to every project and DevBase dogfooding, and
violate the requirement that security stays opt-in. The old WIP check mapping under core keys is likewise rejected;
the new keys are `security.secrets` and `security.vulnerabilities`.

**Rejected alternative: declarative `stacks/security/profile.toml` or component fragments.** The current foundation
keeps profiles/components/checks/hooks/pins in the centralized catalog and `stacks/<profile>/checks.toml`. Adding a
manifest loader migration for one optional profile would duplicate the catalog contract and split shared behavior.
No declarative profile manifest is introduced.

### D2. Exact check contracts, tools, tiers and task names

| Component | Check id / key | Generated task | Tool pin | Command | Tiers | Hook |
| --- | --- | --- | --- | --- | --- | --- |
| `security.secrets` | `secrets` / `security.secrets` | `dev:check-security-secrets` | gitleaks `8.30.1` (MIT) | `gitleaks dir . --redact --no-banner --exit-code 1` | `full` | none |
| `security.vulnerabilities` | `vulnerabilities` / `security.vulnerabilities` | `dev:check-security-vulnerabilities` | Trivy `0.77.0` (Apache-2.0) | `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .` | `full` | none |

Both contracts live in new `stacks/security/checks.toml` as `[[checks]]` entries with `component` matching the
`security` profile. Component tools map to `("gitleaks",)` and `("trivy",)`; both pins already exist in `core/tools.toml`
and `mise.toml`, so no pin version, backend or `mise.toml` change is added. `gitleaks` is already in `core.lefthook`'s
base hook; adding it to `COMPONENT_TOOLS`/`ALL_TOOLS` makes it a known required tool like `trivy`, while the security
components themselves remain non-mandatory and removable via `exclude_components`. `overrides.excluded_tools` keeps
its existing fail-closed required-tool semantics; component exclusions are the supported opt-out.

**Tier decision: `full` only for both checks.** `gitleaks dir .` scans the whole project tree and `trivy fs` scans
dependencies; both are heavier merge-gate checks. `fast` remains the inner loop and a commit-time staged secret scan
already exists in `core.lefthook` (`gitleaks protect --staged --redact --no-banner`), so adding a full-repo scan to
`fast` or another secret hook would duplicate work and slow commits. Neither security check is added to `pre-push` or
any hook. `full` remains the mandatory merge gate and every selected security check must appear in `full` through
`[profile_checks]`. This rejects the old WIP `fast`/`full` placement for `core.secrets`.

### D3. Gitleaks redaction and no-secret fixtures

`security.secrets` MUST use `gitleaks dir . --redact --no-banner --exit-code 1`: `--redact` prevents matched secret
values from appearing in command output/logs, `--no-banner` keeps output deterministic, and `--exit-code 1` makes any
finding fail the check. The base `secret-scan` staged hook stays unchanged in `stacks/core/files/.devbase/lefthook.yml`;
no `templates/hooks/security.secrets.yml` exists and `security.vulnerabilities` has no hook either. Do not disable
redaction, print raw findings or place secret material in tests, fixtures, logs, docs or examples. Offline tests use
fake binaries and at most a non-secret synthetic marker carried in an environment variable to prove the `--redact` flag
is wired and never echoed; fixture files contain no secret-like literals and no real or realistic credentials.

### D4. Trivy vulnerability scan is offline-only and fails closed

`security.vulnerabilities` MUST use this exact offline command:

```bash
trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .
```

`--scanners vuln` limits scanning to dependency vulnerabilities (no license, secret or misconfiguration scanners);
`--offline-scan`, `--skip-db-update`, `--skip-check-update` and `--skip-version-check` prevent network fetch;
`--exit-code 1` fails on findings. No hook or task in this change downloads a database.

A cached vulnerability database is an explicit prerequisite provisioned in a separate online/setup step while the
project or CI environment has network access. For example, with an explicit cache directory exported through
`TRIVY_CACHE_DIR`:

```bash
export TRIVY_CACHE_DIR="$PWD/.cache/trivy"
trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .
```

The runtime check uses the same populated cache (via `TRIVY_CACHE_DIR`, Trivy's default cache path or the CI cache
mount) and never downloads in the check. With `--skip-db-update` and an absent/unavailable cache, Trivy exits non-zero
with a database/cache error; the check MUST be treated as failed and MUST NOT be weakened or wrapped to report a clean
scan. Unit tests never require a real DB or network: fake `trivy` binaries assert the exact argv, fail non-zero when the
simulated DB is missing (including a clear DB/cache error) and pass only when the simulated cached DB is present.
Documentation MUST record this prerequisite, the fail-closed behavior and that a missing DB is never a pass.

**Rejected alternative: download DB inside the hook/check.** Network access in checks or hooks breaks the offline
contract and deterministic hooks; provisioning belongs in a separate online setup step (later owned by `ci-pack` for
CI).

**Rejected alternative: second vulnerability scanner or new pins.** Grant/Syft, ecosystem-specific scanners and
additional tools are rejected to avoid toolchain sprawl and new pins/licenses. Trivy `0.77.0` is already pinned and
permissive; it remains the single scanner pin for both license inventory and vulnerability scanning. Go
`govulncheck`, Rust `cargo-deny` and stack-specific security notes belong to `stack-expansion`, not this change.

### D5. License policy remains authoritative and unchanged

`packs/licenses/` and `core.license-policy` are untouched: the pack CLI, canonical policy table, SPDX evaluator,
overrides/exceptions, `pre-push`/`full` placement and no-hook rule stay exactly as implemented. Security components MUST
NOT run a license scan (`--scanners license` is forbidden), MUST NOT invoke the license pack, MUST NOT add license
rules/tiers, and MUST NOT replace or relax Trivy's role as the sole license inventory scanner. Selecting, excluding or
failing a security component MUST NOT remove or bypass `core.license-policy` when it is selected; its mapping stays
required in `full`. Trivy `0.77.0` is reused with `--scanners vuln` for vulnerabilities only, while the license policy
keeps its own pack semantics. Objectively, the same pinned binary has two separated uses and no second scanner is
introduced.

**Rejected alternative: duplicate license scanning in `security.vulnerabilities`.** Running Trivy license scanners or
copying policy rules would create a second policy engine that can drift from `packs/licenses/license-policy.toml` and
project overrides, and would violate the single authoritative license gate.

### D6. CI and stack integration boundaries

CI workflow files, composite setup actions, workflow linters and cache provisioning orchestration are out of scope and
owned by `ci-pack`. The later CI security stage is expected to invoke the same security commands/tasks and canonical pins
defined here: gitleaks with `--redact`, Trivy `0.77.0` with the exact offline vulnerability command, a separately
provisioned Trivy cache in an online setup step, no secret values in logs and no license-policy replacement. Until
`ci-pack` implements it, security documentation MUST describe this as an integration boundary/expected contract and MUST
NOT claim a workflow file exists or add workflow configuration here.

Stack-specific security checks and their caveats (for example Go vulnerability scanning and Rust `cargo-deny`
advisories/bans notes) belong to `stack-expansion`; this change adds no stack components, templates, hooks or docs
claims about them.

### D7. Selection, exclusions and gate integrity

`load_profile_checks` continues to load checks only for profiles/components in the effective selection. For a project
selecting `security`, generated tasks `dev:check-security-secrets` and `dev:check-security-vulnerabilities` are appended
to `.devbase/taskfile.yml` and their `[profile_checks]` keys are `security.secrets` and `security.vulnerabilities`.
Gate validation fails non-zero naming the missing key/task when a selected security check is unmapped or its mapped task
is absent from `full`. Excluding a security component with `exclude_components` removes only that component's task and
gate requirement; the other component and all core/license checks remain. A core-only project produces no security task
or mapping requirement. DevBase dogfooding keeps `.devbase/config.toml` and `.devbase/gates.toml` unchanged (no
security profile selected); only generated `.devbase/devbase.py` and `.devbase/manifest.json` are resynced because the
engine artifact and base fingerprint change.

**Rejected alternative: selected security check only in a separate non-gate task.** That would allow merge without
secret/vulnerability scanning when the component is selected; every selected security check stays mapped in `full`.

### D8. Tests, documentation and baseline evidence

New `tests/test_security.py` uses only the standard library and fake binaries in isolated temporary fixtures, with
unreachable proxy environment variables and no network. It covers: static exact commands/tools/tiers, generated task
names/commands and `[profile_checks]` mapping; missing mapping and missing-`full` gate rejection; `security` preset
equivalence and component-only selection; core-only absence; component exclusions leaving only their own task/requirement
removed and preserving `core.license-policy`; fake gitleaks argv including `--redact --no-banner --exit-code 1` and
finding failure without leaking a synthetic env marker; fake Trivy argv including `--scanners vuln` and offline flags,
missing-DB non-zero failure naming DB/cache (never clean) and cached-DB pass; no download flags, no network tools, no
`--scanners license`/license pack invocation; no secret material in fixtures/docs; and offline fixture sync/check
behavior (including fingerprint changes when `stacks/security/checks.toml` changes for a security-selected project).

Shared tests are updated by the same owner: `tests/test_devbase_core.py` adds the security profile/components while
asserting old `core.secrets`/`core.vulnerabilities` stay absent and core-only selection has no security checks;
`tests/test_toolchain.py` adds `security = ["gitleaks", "trivy"]` to expected `profile_tools`, asserts existing pins are
unchanged and no new tools/scanners are added; `tests/test_templates_hooks.py` adds expected security checks and asserts
the hook snippet set is unchanged (no security hook); `tests/test_offline_project.py` keeps core/docs/python regression
free of security tasks; `tests/test_docs_examples.py` adds security page/link/content/boundary checks with EN/RU
equivalence and no-secret checks.

Bilingual documentation (`docs/en/reference/security.md`, `docs/ru/reference/security.md` plus affected EN/RU reference,
how-to, tutorial, architecture, index, `README.md` and `AGENTS.md` updates) covers: opt-in profile/components, commands,
tier `full` only, gate mapping/exclusions, redaction/no secrets, Trivy offline DB provisioning with
`TRIVY_CACHE_DIR`/`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`, fail-closed missing DB, no duplicate
hook, license-policy boundary,
CI `ci-pack` boundary and absence of stack-specific scanners in this change. Both baseline pages record exact commands,
exit codes and durations for existing gitleaks/Trivy pin install/binary starts (no new pins added by this change), the
security unit fixtures (fake binaries, missing DB failure and cached DB pass), fixture sync/check/gates, DevBase
sync/check/gates with no security profile selected, `task fast`, `task pre-push`, `task full`, unit suite, lint/format/
type checks and `openspec validate --all`. Offline baseline evidence uses fake binaries for scan checks and does not
claim a real Trivy DB scan as green unless a cache was actually provisioned; failures are never hidden. Before archive,
agents run advisory `openspec-verify-change` (`opsx verify`), fix CRITICAL findings and record the result; verify is not
a required gate/CI step and never authorizes commit or archive without explicit operator approval.

## Risks and mitigations

- **Security accidentally selected by core-only projects**: tests assert core-only manifests/tasks/gates omit both
  security components; DevBase dogfooding config remains `profiles = ["core"]`.
- **Heavy scans slow inner loop or commits**: both checks are `full` only, have no hooks, and the existing staged
  `secret-scan` hook stays the only secret hook; tests assert absence from `fast`/`pre-push` and hooks.
- **Missing Trivy DB falsely reported clean**: command keeps `--offline-scan --skip-db-update` and tests fake the
  missing/cached DB cases; docs state fail-closed prerequisite and CI provisioning boundary.
- **Secret leakage in logs/tests/docs**: `--redact` is mandatory, tests use non-secret synthetic env markers and static
  fake output, docs tests scan for secret patterns and forbid raw findings examples.
- **License policy drift or duplication**: `packs/licenses/` and `core.license-policy` stay untouched; tests assert
  license check/task/gate still present and security command has no license scanner or pack invocation.
- **Toolchain sprawl or new unverified pins**: reuse existing `gitleaks 8.30.1` and Trivy `0.77.0`; tests assert no new
  tool keys, no `mise.toml` pin changes and no Grant/Syft/ecosystem scanners.
- **Shared files edited by parallel work**: task `1.1` owns the engine, pins metadata, new check contract, shared tests
  and generated `.devbase` resync; task `1.2` owns all bilingual docs/docs tests; task `1.3` owns both baseline pages.
  Paths are disjoint and ordered so no two tasks write the same serialization point.
- **Docs claim unimplemented CI workflow or stack scanners**: docs task requires ci-pack/stack-expansion boundary
  wording and docs tests forbid stale workflow/stack-specific claims.
