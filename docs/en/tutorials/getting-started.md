# Getting started with DevBase

**Language:** English | [Русский](../../ru/tutorials/getting-started.md)

This tutorial adopts DevBase from a local checkout in a new project. Components are the first-class attachable units;
profiles are additive presets over components. The workflow is offline: hooks never fetch DevBase or any configuration
over the network.

## Prerequisites

- A local DevBase checkout (for example `../devbase` next to the project).
- Python 3.12+ for the DevBase tool (standard library only): bootstrap runs `../devbase/scripts/devbase.py`, then the
  project uses its managed copy `.devbase/devbase.py`.
- `task` for the Taskfile contract and `lefthook` for local git hooks.
- The selected toolchain installed from explicit mise pins in `mise.toml`; see
  [Install the toolchain](../how-to/install-toolchain.md) and [Toolchain reference](../reference/toolchain.md).
- An initialized OpenSpec project to record adoption and deviations; see [Governance](../explanation/governance.md).

## 1. Configure components

Create `.devbase/config.toml` (project-owned). This example selects the mandatory `core` preset plus individual docs
and python components and no shell components. The `core` preset includes the non-mandatory `core.license` (MIT
`LICENSE`) and `core.license-policy` (offline dependency license check) components by default; `[license]` supplies the
deterministic holder and year, and no `spdx` field is required:

```toml
[devbase]
profiles = ["core"]
components = [
  "docs.ryl",
  "docs.tombi",
  "docs.markdownlint",
  "docs.mdformat",
  "python.ruff",
  "python.ty",
]
exclude_components = []
source = "../devbase"
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = []
deny = []

[overrides]
exclude = []

[overrides.paths]
ruff = [".devbase"]
ty = []
```

`source` points at the local DevBase checkout relative to the project or absolute; `--devbase DIR` overrides it with
another supplied local/CI checkout. The engine and hooks never fetch `base_source` or configuration over the network.
`profiles` selects presets (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci`, `security`)
and `core` always applies; `components` attaches individual components, including ones from unselected profiles;
`exclude_components` removes
non-mandatory components. Mandatory runtime components `core.sync` and `core.taskfile` cannot be excluded. The selected
`python.ty` component renders `ty.toml` with Python 3.12 and `.devbase` exclusion; `python.ruff` renders `ruff.toml`; `docs.ryl`
renders `.ryl.toml` with `ryl check .` and `ryl format --check .`, and the other docs components render their configs and
checks. `task dev:sync` resolves the supplied checkout to manifest `schema_version = 3` with
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-character lowercase commit SHA>" }`
(public HTTPS, no token; SHA-256 repositories use the full 64-character lowercase commit SHA; tags resolve to a
full commit at sync time and moving refs are never stored), alongside
`base_fingerprint` and diagnostic `base_revision`. Local self-hosted DevBase keeps `source = "."`.

The license domain lives in the separate `packs/licenses/` pack (`license_policy.py`, `license-policy.toml`,
`LICENSE.tmpl`), not in core logic. Core renders generic `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml`.
`core.license` is light and artifact-only, using `[license] copyright_holder` and `copyright_year`; no `spdx` field is
required or validated. Existing projects with their own `LICENSE` either keep it with
`exclude_components = ["core.license"]` (then holder/year may be omitted) or resolve the reported `CONFLICT LICENSE` with
`task dev:sync -- --resolve overwrite`; sync never silently overwrites an unmanaged license. `[license.policy]`
`allow`/`deny` and `[[license.policy.exceptions]]` are reviewed project overrides read by the pack (see
[Choose license policy](../how-to/choose-license-policy.md)); the policy check runs offline with Trivy `0.77.0` for
Node `package-lock.json`, Python `.venv` metadata (`uv sync` prerequisite) and Rust cargo metadata/cache
(`cargo fetch --locked` prerequisite). Missing metadata does not affect commit/`fast`; it fails `pre-push`/`full` with
an explicit prerequisite and never reports a false green. `bun.lock` and `bun.lockb` are unsupported and fail closed.
See [License policy reference](../reference/license-policy.md).

## 2. Map gates

Map project gates in `.devbase/gates.toml` (project-owned). Every pre-adoption required check must stay in at least
one tier, `full` must contain the complete merge gate, and `[profile_checks]` must map every required check of every
selected component to a task that appears in `full`. The license policy check runs only in `pre-push` and `full` (not
`fast`) and has no `pre-commit` hook:

```toml
required = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-docs-ryl-check",
  "dev:check-docs-ryl-format",
  "dev:check-docs-tombi-lint",
  "dev:check-docs-tombi-format",
  "dev:check-docs-markdownlint",
  "dev:check-docs-mdformat",
  "dev:check-python-ruff-check",
  "dev:check-python-ruff-format",
  "dev:check-python-ty",
]

fast = [
  "devbase-check",
  "lefthook-validate",
  "dev:check-docs-ryl-check",
  "dev:check-docs-ryl-format",
  "dev:check-docs-tombi-lint",
  "dev:check-docs-tombi-format",
  "dev:check-docs-markdownlint",
  "dev:check-docs-mdformat",
  "dev:check-python-ruff-check",
  "dev:check-python-ruff-format",
  "dev:check-python-ty",
]

pre-push = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-docs-ryl-check",
  "dev:check-docs-ryl-format",
  "dev:check-docs-tombi-lint",
  "dev:check-docs-tombi-format",
  "dev:check-docs-markdownlint",
  "dev:check-docs-mdformat",
  "dev:check-python-ruff-check",
  "dev:check-python-ruff-format",
  "dev:check-python-ty",
]

full = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-docs-ryl-check",
  "dev:check-docs-ryl-format",
  "dev:check-docs-tombi-lint",
  "dev:check-docs-tombi-format",
  "dev:check-docs-markdownlint",
  "dev:check-docs-mdformat",
  "dev:check-python-ruff-check",
  "dev:check-python-ruff-format",
  "dev:check-python-ty",
]

[profile_checks]
"core.sync-check" = "devbase-check"
"core.lefthook-validate" = "lefthook-validate"
"core.license-policy" = "dev:check-core-license-policy"
"docs.ryl-check" = "dev:check-docs-ryl-check"
"docs.ryl-format" = "dev:check-docs-ryl-format"
"docs.tombi-lint" = "dev:check-docs-tombi-lint"
"docs.tombi-format" = "dev:check-docs-tombi-format"
"docs.markdownlint" = "dev:check-docs-markdownlint"
"docs.mdformat" = "dev:check-docs-mdformat"
"python.ruff-check" = "dev:check-python-ruff-check"
"python.ruff-format" = "dev:check-python-ruff-format"
"python.ty" = "dev:check-python-ty"
```

Check keys keep the form `<profile>.<check_id>`. Validation checks only selected components' checks and rejects a
mapping that drops a required check, omits a check from `full`, leaves a selected component check unmapped, or maps it
to a task missing from `full`.

## 3. Include the local Taskfile fragment

The root `taskfile.yml` stays project-owned and includes the locally synced fragment with `flatten: true`. This exposes
managed tasks under their `dev:*` names without any network include:

```yaml
version: '3'

includes:
  devbase:
    taskfile: .devbase/taskfile.yml
    flatten: true

tasks:
  test:
    desc: Project-owned smoke test
    cmds:
      - python3 -c "print('fixture test ok')"

  devbase-check:
    desc: Check DevBase managed files and content fingerprint for drift
    cmds:
      - task dev:check

  lefthook-validate:
    desc: Validate lefthook configuration
    cmds:
      - lefthook validate
```

## 4. Extend the local lefthook fragment

The project-owned `lefthook.yml` extends the locally synced hook fragment; shared jobs are local and deterministic:

```yaml
# Project-owned entrypoint. The shared jobs are local; nothing is fetched.
extends:
  - .devbase/lefthook.yml
```

## 5. Bootstrap and run the Taskfile contract

Because `.devbase/taskfile.yml` does not exist until the first sync, bootstrap once directly with the local checkout:

```bash
python3 ../devbase/scripts/devbase.py sync --project .
```

`source = "../devbase"` resolves the local checkout, so `--devbase` is not needed unless overriding that source. Then use
the Taskfile contract:

```bash
task dev:sync -- --dry-run
task dev:sync
task dev:sync -- --resolve overwrite
task dev:check
task dev:measure
```

The CLI behind those tasks is:

```text
python3 .devbase/devbase.py sync|check|measure|gates [--project DIR] [--devbase DIR]
python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]
```

`task dev:sync -- --dry-run` prints planned changes without writing. `task dev:sync` generates
`dev:check-<profile>-<id>` tasks and per-component lefthook jobs only for selected components, writes only managed
destinations and records provenance in `.devbase/manifest.json` (`schema_version = 3`, selected `components`,
`base_source` with public HTTPS URL and exact full commit SHA, content-based `base_fingerprint`, and diagnostic
`base_revision`). Tags resolve to a full commit at sync time and moving refs are never stored. Legacy
`schema_version = 1` and `schema_version = 2` manifests without `base_source` are outdated and require explicit
`task dev:sync` to upgrade; unknown or unsupported versions fail closed naming the manifest path and version. It creates
the configured MIT `LICENSE` via `core.license` and `dev:check-core-license-policy` via `core.license-policy` from the
`packs/licenses/` pack. Repeated
sync with unchanged inputs is a no-op.

`task dev:check` recomputes `base_fingerprint` from the supplied local/CI checkout and reports missing or modified
managed files, gate mapping errors, outdated provenance and stale base content (`STALE_BASE`) fail-closed, exiting
non-zero on drift and never modifying files. Local explicit `task dev:sync` is the reviewed update flow that writes the
updated managed files and provenance; pinned CI sync (`--devbase`) fails closed before writes on fingerprint/commit
mismatch or drift and requires a clean no-op. An offline manifest-only check without the base checkout is rejected
because it cannot detect base drift or recompute the fingerprint. `task dev:measure` prints per-tier and per-task
durations as JSON. Validate gates directly
with `python3 .devbase/devbase.py gates --project .`. Run the offline license policy through the pack CLI with
`python3 .devbase/packs/licenses/license_policy.py licenses --project .` (or `--format json`); it writes no files, prints
deterministic sorted findings (`ALLOWED`, `DENIED`, `UNKNOWN`, `EXCEPTION`), exits `0` when compliant or when no
recognized/unsupported dependency manifests exist, and exits non-zero on violations, `UNKNOWN` metadata, unsupported
manifests (including `bun.lock` and `bun.lockb`), declaring manifests with empty inventory, invalid policy/config,
scanner errors or missing `uv sync`/`cargo fetch --locked` prerequisites. See
[License policy reference](../reference/license-policy.md) for the canonical unsupported manifest list and exact error
output.

In CI, the optional `ci` profile materializes `.github/actions/devbase-setup/action.yml`, which checks out the exact
public HTTPS `base_source.commit` with no token into a URL+commit keyed cache/temp directory, verifies the commit and
passes `--devbase <checkout>` to `dev:check`/`dev:sync`. Pinned CI `sync` prints `No changes` or fails closed on
commit/fingerprint mismatch or drift; otherwise the explicit reviewed update flow is required instead of auto-sync.
Managed `devbase-*.yml` workflows and the setup action are never hand-edited, project-owned `.github/workflows/ci.yml`
owns triggers and is never written by sync, and hooks and engine commands never fetch the base source or configuration
over the network. See [Configure CI](../how-to/configure-ci.md) and [CI reference](../reference/ci.md).

The optional `security` profile is a separate opt-in preset over the check-only `security.secrets` and
`security.vulnerabilities` components; `core` alone never selects it. It generates only `dev:check-security-secrets`
(`gitleaks dir . --redact --no-banner --exit-code 1`) and `dev:check-security-vulnerabilities`
(`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`)
in `full` only, maps them under `[profile_checks]` in `full` without adding artifacts or hooks, and leaves
`core.license-policy` and `packs/licenses/` authoritative. Vulnerability scanning needs a pre-populated offline Trivy
cache (`TRIVY_CACHE_DIR`, provisioned in a separate online step with
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`) and fails closed
when it is missing; CI integration belongs to `ci-pack`. See [Security profile and checks](../reference/security.md).

## Next steps

- [Adopt components](../how-to/adopt-components.md) — add or exclude individual components, including `core.license` and
  the optional `security` profile.
- [Choose a license policy](../how-to/choose-license-policy.md) — configure project policy overrides and exceptions.
- [Security profile and checks](../reference/security.md) — opt-in `security` components, full-only checks and offline
  Trivy cache prerequisite.
- [Update the base content](../how-to/update-base.md) and [Manage drift](../how-to/manage-drift.md).
- Copy the advisory OpenSpec verify workflow (`openspec-verify-change` / `opsx verify`) into your project's
  `AGENTS.md` and OpenSpec closeout: run it before archive, fix CRITICAL findings and record the result. It is
  advisory, never a required gate or CI step; `task full` and `openspec validate --all` remain mandatory. Sync does not
  manage `AGENTS.md`, docs or `openspec/config.yaml`; enable the skill with `openspec config profile` and
  `openspec update` if it is missing. See [Governance](../explanation/governance.md) and
  [Planning rules](../explanation/planning-rules.md).
- [Reference: components](../reference/components.md), [stack profiles](../reference/stacks.md),
  [security](../reference/security.md), [configuration](../reference/config.md),
  [license policy](../reference/license-policy.md), [CLI](../reference/cli.md), [gates](../reference/gates.md) and
  [manifest](../reference/manifest.md).
