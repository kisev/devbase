# Getting started with DevBase

**Language:** English | [Русский](../../ru/tutorials/getting-started.md)

This tutorial adopts DevBase in a new project through remote GitHub includes.

Components are the first-class attachable units. Profiles are additive presets over components. It requires no local
DevBase checkout, symlink or `source` path. The remote Taskfile fetches the selected ref temporarily for setup and
maintenance tasks. Hooks run offline against local configuration.

## Prerequisites

- Network access to GitHub when remote tasks fetch the selected DevBase ref (default `main`), plus `git`.
- Python 3.12+ for the DevBase tool (standard library only). After setup the project uses its managed copy
  `.devbase/devbase.py`.
- `task` for the Taskfile contract and `lefthook` for local git hooks.
- The selected toolchain installed from explicit mise pins in `mise.toml`. See
  [Install the toolchain](../how-to/install-toolchain.md) and [Toolchain reference](../reference/toolchain.md).
- An initialized OpenSpec project to record adoption and deviations. See
  [Governance](../explanation/governance.md).

## 1. Configure components

Create `.devbase/config.toml` (project-owned). This example selects the mandatory `core` preset plus individual docs
and python components and no shell components.

Remote adoption omits `source`; it is only a local override. The `core` preset includes the non-mandatory
`core.license` (MIT `LICENSE`) and `core.license-policy` (offline dependency license check) components by default.
`[license]` supplies the deterministic holder and year, and no `spdx` field is required:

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

Key settings:

- `profiles` selects presets (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci`, `security`).
  `core` always applies.
- `components` attaches individual components, including ones from unselected profiles.
- `exclude_components` removes non-mandatory components. Mandatory runtime components `core.sync` and `core.taskfile`
  cannot be excluded.
- `python.ty` renders `ty.toml` with Python 3.12 and `.devbase` exclusion.
- `python.ruff` renders `ruff.toml`.
- `docs.ryl` renders `.ryl.toml` with `ryl check .` and `ryl format --check .`.
- Other docs components render their configs and checks.

`source` is optional: omit it for remote adoption. Local self-hosted DevBase keeps `source = "."`. `--devbase DIR`
overrides any source with a supplied checkout for CI or tests. `DEVBASE_SOURCE` is an optional remote-task override for
offline tests, fixtures and DevBase development, not part of default project configuration.

Remote tasks obtain the selected ref in a temporary directory or tool cache and pass `--devbase <checkout>` with remote
semantics to the engine. `task dev:setup` creates a default `.devbase/config.toml` when it is missing, then syncs
managed files.

The manifest uses `schema_version = 3` with
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-character lowercase commit SHA>" }`.
The URL is public HTTPS with no token. SHA-256 repositories use the full 64-character lowercase commit SHA. Release tags
resolve to a full commit at sync time; moving refs are never stored. The manifest also records `base_fingerprint` and
diagnostic `base_revision`.

Because the default ref is `main` (a floating ref), a newer upstream commit is expected. Remote `dev:check` does not
fail solely because upstream advanced, and still reports modified or missing managed files. Explicit `task dev:sync`
applies updates.

### License configuration

The license domain lives in the separate `packs/licenses/` pack (`license_policy.py`, `license-policy.toml`,
`LICENSE.tmpl`), not in core logic. Core renders generic `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml`.

`core.license` is light and artifact-only. It uses `[license] copyright_holder` and `copyright_year`; no `spdx` field is
required or validated.

Existing projects with their own `LICENSE` can:

- keep it with `exclude_components = ["core.license"]` (then holder/year may be omitted);
- resolve the reported `CONFLICT LICENSE` with `task dev:sync -- --resolve overwrite`.

Sync never silently overwrites an unmanaged license.

`[license.policy]` `allow`/`deny` and `[[license.policy.exceptions]]` are reviewed project overrides read by the pack.
See [Choose license policy](../how-to/choose-license-policy.md).

The policy check runs offline with Trivy `0.77.0` for Node `package-lock.json`, Python `.venv` metadata (`uv sync`
prerequisite) and Rust cargo metadata/cache (`cargo fetch --locked` prerequisite). Missing metadata does not affect
commit or `fast`. It fails `pre-push`/`full` with an explicit prerequisite and never reports a false green.
`bun.lock` and `bun.lockb` are unsupported and fail closed. See
[License policy reference](../reference/license-policy.md).

## 2. Map gates

For a new project you can skip the example mapping. `task dev:setup` creates a missing `.devbase/gates.toml`
from selected checks. Existing mappings are validated and preserved. Add project checks to the file and update it
when selecting more components. Task provides `fast`, `pre-push` and `full` as aliases. Project tasks with those
names take precedence. Run `task dev:full` to execute the mapped merge gate directly.

Map project gates in `.devbase/gates.toml` (project-owned).

- Every pre-adoption required check must stay in at least one tier.
- `full` must contain the complete merge gate.
- `[profile_checks]` must map every required check of every selected component to a task that appears in `full`.
- The license policy check runs only in `pre-push` and `full`, not `fast`, and has no `pre-commit` hook.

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

Check keys keep the form `<profile>.<check_id>`. Validation checks only selected components' checks. It rejects a
mapping that drops a required check, omits a check from `full`, leaves a selected component check unmapped, or maps it
to a task missing from `full`.

## 3. Include the remote Taskfile

The root `taskfile.yml` stays project-owned. It includes the remote DevBase Taskfile with `flatten: true`. This exposes
`dev:setup`, `dev:sync`, `dev:check`, `dev:gates`, `dev:measure` and generated checks under their `dev:*` names.

The default ref is `main`; release tags become the normal released form after a release, and a full commit SHA is
optional:

```yaml
version: '3'

includes:
  devbase:
    taskfile: https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main
    flatten: true

tasks:
  test:
    desc: Project-owned smoke test
    cmds:
      - python3 -c "print('fixture test ok')"

  devbase-check:
    desc: Check DevBase managed files and gates for drift
    cmds:
      - task dev:check

  lefthook-validate:
    desc: Validate lefthook configuration
    cmds:
      - lefthook validate
```

Task caches the downloaded remote Taskfile under the project task cache. That cache is tool-managed and is not a
project-owned DevBase checkout or a committed file.

## 4. Add the remote lefthook config

The project-owned `lefthook.yml` references the shared remote lefthook configuration instead of a local fragment:

```yaml
# Project-owned entrypoint. Shared jobs come from the DevBase remote config;
# lefthook keeps its clone in its own git metadata cache.
remotes:
  - git_url: https://github.com/kisev/devbase.git
    ref: main
    configs:
      - remote/lefthook.yml
```

Shared jobs are deterministic and file-scoped. They check the project's selected components before running, so
unselected component tools are skipped, including core jobs when `core.lefthook` is excluded.

No generative LLM/OCR review runs in `pre-commit` or `pre-push`. Lefthook's remote config clone is tool-managed git
metadata rather than a project-owned file.

## 5. Run setup and the Taskfile contract

For a tag, change `main` in both snippets. Task 3.55 and Lefthook 2.3.3 clone Git includes by branch or tag.
For a commit, set the Taskfile URL to `https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml`
with the full SHA. After setup use `extends: [.devbase/lefthook.yml]` in place of `remotes` for the synced hooks.
Review the trust prompt and license details, then run `lefthook install` after setup.

Run `task dev:setup` from the project root. It fetches the selected DevBase ref temporarily, writes a default config if
needed and syncs the selected managed files. No local clone, symlink or source path is required.

Then use the Taskfile contract:

```bash
task dev:setup
task dev:sync -- --dry-run
task dev:sync
task dev:sync -- --resolve overwrite
task dev:check
task dev:gates
task dev:measure
```

The CLI behind those tasks is:

```text
python3 .devbase/devbase.py setup|sync|check|measure|gates [--project DIR] [--devbase DIR] [--remote]
python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]
```

### Sync, check and measure

`task dev:sync -- --dry-run` prints planned changes without writing.

`task dev:sync` fetches the selected ref temporarily. It:

- generates `dev:check-<profile>-<id>` tasks and per-component lefthook jobs only for selected components;
- writes only managed destinations;
- creates the configured MIT `LICENSE` via `core.license` and `dev:check-core-license-policy` via
  `core.license-policy` from the `packs/licenses/` pack;
- records provenance in `.devbase/manifest.json`.

The manifest contains `schema_version = 3`, selected `components`, `base_source` with public HTTPS URL and exact full
commit SHA, content-based `base_fingerprint` and diagnostic `base_revision`. Tags resolve to a full commit at sync time
and moving refs are never stored.

Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are outdated and require explicit
`task dev:sync` to upgrade. Unknown or unsupported versions fail closed naming the manifest path and version. Repeated
sync with unchanged inputs is a no-op.

`task dev:check` obtains the selected base temporarily for remote checks. With remote semantics, a newer upstream
`main` commit is normal and does not fail the check by itself. Modified or missing managed files, gate mapping errors,
outdated or unknown manifest versions and diagnostics still fail closed without writing.

For a pinned ref or explicit local checkout, `dev:check` reports `STALE_BASE` and outdated provenance fail-closed. It
exits non-zero on drift and never modifies files.

Explicit `task dev:sync` is the reviewed update flow that writes updated managed files and provenance. Pinned CI sync
(`--devbase` without remote semantics) fails closed before writes on fingerprint or commit mismatch or on drift, and
requires a clean no-op. An offline manifest-only check without a base checkout is rejected because it cannot detect base
drift or recompute the fingerprint.

`task dev:measure` prints per-tier and per-task durations as JSON. Validate gates directly with
`python3 .devbase/devbase.py gates --project .`.

### Offline license policy

Run the offline license policy through the pack CLI:

```bash
python3 .devbase/packs/licenses/license_policy.py licenses --project .
```

Use `--format json` for JSON output. The command writes no files and prints deterministic sorted findings (`ALLOWED`,
`DENIED`, `UNKNOWN`, `EXCEPTION`).

It exits `0` when compliant or when no recognized or unsupported dependency manifests exist. It exits non-zero on:

- violations or `UNKNOWN` metadata;
- unsupported manifests (including `bun.lock` and `bun.lockb`);
- declaring manifests with empty inventory;
- invalid policy or config;
- scanner errors;
- missing `uv sync`/`cargo fetch --locked` prerequisites.

See [License policy reference](../reference/license-policy.md) for the canonical unsupported manifest list and exact
error output.

### CI integration

In CI, the optional `ci` profile materializes `.github/actions/devbase-setup/action.yml`. It checks out the exact
public HTTPS `base_source.commit` with no token into a URL+commit keyed cache/temp directory, verifies the commit and
passes `--devbase <checkout>` to `dev:check`/`dev:sync`.

Pinned CI `sync` prints `No changes` or fails closed on commit or fingerprint mismatch or on drift. Otherwise the
explicit reviewed update flow is required instead of auto-sync.

Managed `devbase-*.yml` workflows and the setup action are never hand-edited. Project-owned `.github/workflows/ci.yml`
owns triggers and is never written by sync.

Remote setup tasks acquire the selected ref explicitly. Engine commands operate on a supplied checkout; the engine does
not fetch `base_source` itself. Hooks run offline against local config with lefthook's tool-managed remote config cache.
See [Configure CI](../how-to/configure-ci.md) and [CI reference](../reference/ci.md).

### Optional security profile

The optional `security` profile is a separate opt-in preset over the check-only `security.secrets` and
`security.vulnerabilities` components. `core` alone never selects it.

It generates only two tasks in `full`:

- `dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`);
- `dev:check-security-vulnerabilities`
  (`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`).

Both map under `[profile_checks]` in `full` without adding artifacts or hooks. `core.license-policy` and
`packs/licenses/` remain authoritative.

Vulnerability scanning needs a pre-populated offline Trivy cache. Set `TRIVY_CACHE_DIR` and provision it in a separate
online step with `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`. The scan fails closed when the cache
is missing. CI integration belongs to `ci-pack`. See [Security profile and checks](../reference/security.md).

## Next steps

- [Adopt components](../how-to/adopt-components.md) — add or exclude individual components, including `core.license`
  and the optional `security` profile.
- [Choose a license policy](../how-to/choose-license-policy.md) — configure project policy overrides and exceptions.
- [Security profile and checks](../reference/security.md) — opt-in `security` components, full-only checks and offline
  Trivy cache prerequisite.
- [Update the base content](../how-to/update-base.md) and [Manage drift](../how-to/manage-drift.md).
- Copy the advisory OpenSpec verify workflow (`openspec-verify-change` / `opsx verify`) into your project's `AGENTS.md`
  and OpenSpec closeout. Run it before archive, fix CRITICAL findings and record the result. It is advisory, never a
  required gate or CI step; `task full` and `openspec validate --all` remain mandatory. Sync does not manage `AGENTS.md`,
  docs or `openspec/config.yaml`; enable the skill with `openspec config profile` and `openspec update` if it is
  missing. See [Governance](../explanation/governance.md) and [Planning rules](../explanation/planning-rules.md).
- References: [components](../reference/components.md), [stack profiles](../reference/stacks.md),
  [security](../reference/security.md), [configuration](../reference/config.md),
  [license policy](../reference/license-policy.md), [CLI](../reference/cli.md), [gates](../reference/gates.md) and
  [manifest](../reference/manifest.md).
