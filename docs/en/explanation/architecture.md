# Architecture

**Language:** English | [Русский](../../ru/explanation/architecture.md)

## Product charter

DevBase is a library of project templates and reusable engineering components. Improve a practice once in
DevBase and each project can pick it up on its next explicit update. The examples below describe the target
for future changes. They grant no permission to update a pinned project or bypass its checks.

### What a project can choose

The target has no mandatory bundle. A project adds a Task include and uses its tasks to install and update
a preset, a list of components or a combination of both. Prefer native includes where available.

- A project that wants only Ruff settings and a pre-commit hook needs Ruff, Git and a hook runner such as
  Lefthook. It can leave out CI, license scanning and any prescribed check tiers.
- A project can start with the Python preset, add a shell formatter and exclude pytest. An explicit update
  uses the preset from the chosen revision, keeps the formatter and honors the exclusion.
- If that preset gains a linter, the update lists and includes it by default. Projects that exclude it or
  select only individual components do not inherit it. Running checks never advances the revision.

### How local settings survive an update

The project owns editable configuration. Before writing, list new paths and protect staged, unstaged,
untracked and ignored work. A missing file may reflect a deliberate deletion. Keep unrelated files intact.

Suppose the Ruff template set `line-length = 100` and the project committed `120`. The next template changes
`target-version` from `py312` to `py313`. A maintainer or agent compares the two templates alongside
`git diff` and the new paths, keeps `120` and checks compatibility with Python 3.13 before accepting the update.
Repeating the same update leaves the result intact. A local difference alone is valid. Required checks and
integrity checks on executable inputs still apply.

### When to add custom logic

Use Task, Lefthook, CI and the selected tools directly. If Task already runs a formatter with all required
checks, another dispatcher or installer CLI adds no value. If a missing remote hook configuration silently
skips a required job, reproduce that failure and show why the native tools miss it. A small presence check
can qualify if it catches the missing file and lets the job run when present. Leave scheduling to Lefthook.
Agent coordination and general skill distribution belong in Skills.

## Current behavior

Check `base_source.commit` in the project's `.devbase/manifest.json` for the synced revision. For example,
a project pinned to DevBase 0.2.0 still inherits `core`. Editing a managed `ruff.toml` can fail
`task --offline dev:check` and block setup. The current update command is `task dev:sync`.

DevBase is a thin, spec-driven shared development layer, not an orchestrator. Consumers add remote GitHub Taskfile and
lefthook includes and run `task dev:setup`. That task fetches the selected ref temporarily. No local DevBase checkout,
symlink or `source` path is required.

Managed files are deterministic. Hooks are file-scoped and run offline against local config. Engine commands work on a
supplied base checkout.

## Components and presets

Components are the first-class attachable units. Profiles (`core`, `docs`, `shell`, `python`, `rust`, `node`,
`typescript`, `go`, `ci`, `security`) are additive presets over components. `core` always applies.

The profile and component catalog is centralized in the foundation engine. Profile source templates and checks live under
`stacks/<profile>/`.

Projects choose presets with `profiles`. They attach individual components with `components` and remove non-mandatory
ones with `exclude_components`. Mandatory runtime components (`core.sync`, `core.taskfile`) cannot be excluded.

The `python` preset expands to `python.ruff`, `python.ty`, `python.uv` and `python.pytest`. The `rust` preset expands to
`rust.rustfmt`, `rust.clippy`, `rust.nextest` and `rust.deny`. Optional `typescript` and `go` profiles contain four
components each. Optional `ci` expands to `ci.actionlint`, `ci.zizmor` and `ci.github`. Optional `security` expands to
check-only `security.secrets` and `security.vulnerabilities`. Legacy `node` remains unchanged.

Before writes, sync and check validate the effective selection. Destination collisions fail closed with an error naming
the destination and both components, for example `node` plus `typescript` on `.oxlintrc.json`/`.oxfmtrc.json`. See
[Components reference](../reference/components.md) and
[Stack profiles and preferred dependencies](../reference/stacks.md).

## Materialization and managed boundary

Source templates, hook snippets and executable checks live only under `stacks/<profile>/` and `templates/hooks/`. Active
root config files are materialized managed files recorded in `.devbase/manifest.json`. They are not template sources.

Managed root files include `.editorconfig`, `.ryl.toml`, `tombi.toml`, `.markdownlint-cli2.jsonc`, `.mdformat.toml`,
`ruff.toml`, `ty.toml`, `.oxlintrc.json`, `.oxfmtrc.json`, `deny.toml` and `LICENSE`. Selected `ci.github` workflows and
the setup action are managed too: `.github/workflows/devbase-{fast,pre-push,full,security,docs-site}.yml` and
`.github/actions/devbase-setup/action.yml`.

DevBase owns only declared managed destinations. These stay project-owned:

- `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml`, `.devbase/gates.toml` and `mise.toml`;
- project source, tests and docs;
- project-owned `.github/workflows/ci.yml` callers.

`task dev:sync` writes managed files. `task dev:check` reports drift without writing.

## License pack boundary

Core has no license-specific logic. It renders generic `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml` and
materializes declared artifacts from external packs.

The license domain lives in the separate `packs/licenses/` pack:

- the standalone standard-library CLI `license_policy.py`;
- the canonical policy table `license-policy.toml`;
- the `LICENSE.tmpl` template.

The verified external runtime includes the selected license pack.

`core.license` is a light artifact-only component using `[license] copyright_holder` and `copyright_year`. No `spdx`
field is required or validated. Policy evaluation, tier tables and overrides belong to the pack. See
[License policy reference](../reference/license-policy.md).

## Default license and dependency policy

The `core` preset includes two non-mandatory license components.

`core.license` renders the MIT `LICENSE` from the license pack template through generic config placeholders. It uses
normal managed conflict protection. An existing project can exclude it to keep its own license, or explicitly resolve
`CONFLICT LICENSE`.

`core.license-policy` runs the offline dependency license check through the standalone pack CLI
(`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`). It checks against
`packs/licenses/license-policy.toml` with `allow`, `deny-strong`, `deny-weak` and fail-closed `unknown` tiers.

The check runs only in `pre-push` and `full`, not `fast`. It provides no `pre-commit` hook, so commits and `fast` remain
usable without Python or Rust dependency metadata. The pack reads `[license.policy]` allow, deny and exceptions from
`.devbase/config.toml`.

Inventory and metadata are offline:

- Trivy `0.77.0` supplies Node `package-lock.json` inventory;
- Python licenses come from `.venv` dist-info (`uv sync` prerequisite);
- Rust licenses come from `cargo metadata --offline` or the local registry cache (`cargo fetch --locked` prerequisite).

Missing metadata fails `pre-push`/`full` with an explicit prerequisite. It never reports a false green.
`bun.lock` and `bun.lockb` remain unsupported and fail closed.

The narrowed standard-library evaluator plus Trivy inventory is preferred over Grant/Syft or ecosystem-specific
scanners. That keeps the tier, SPDX and override contract in one place and avoids toolchain sprawl. No new tool pin is
added.

Stack profiles follow the same permissive and offline boundary. Node LTS `26.15.1` with npm is the pinned TypeScript
default. Bun is optional and unpinned: GitHub reports `NOASSERTION` plus statically linked LGPL components, so Bun
lockfiles fail closed. Rust `cargo-deny` is scoped to offline bans and sources only and never replaces
`core.license-policy`. Go `govulncheck` is `full`-only with its vulnerability database and network caveat. All pins have
explicit backends and clean-install baseline evidence. See [Stack profiles and preferred dependencies](../reference/stacks.md)
and [License policy reference](../reference/license-policy.md).

## Optional security profile

The optional `security` profile is opt-in and additive over the check-only `security.secrets` and
`security.vulnerabilities` components. `core` alone never selects it. DevBase dogfooding keeps
`profiles = ["core", "ci"]` without security tasks.

Both checks are `full`-only. They generate `dev:check-security-secrets`
(`gitleaks dir . --redact --no-banner --exit-code 1`) and `dev:check-security-vulnerabilities`
(`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`).
Both map under `[profile_checks]` in `full`.

They add no artifacts, hooks or duplicate secret hook. The existing staged `secret-scan` hook in `core.lefthook` stays the
only secret hook. The secret check keeps redaction mandatory and never prints secret values.

The vulnerability check needs a separately provisioned offline Trivy cache. Set `TRIVY_CACHE_DIR` and run
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` in an online setup step. A missing database or cache fails
closed.

Existing `gitleaks = "8.30.1"` and `trivy = "0.77.0"` pins are reused with no new pin. Trivy `0.77.0` stays the single
scanner pin. `packs/licenses/` and `core.license-policy` remain authoritative and unchanged; security commands never scan
licenses or invoke the license pack.

CI workflow files and cache orchestration stay a `ci-pack` integration boundary. Stack-specific security checks belong
to `stack-expansion`. The security profile adds no CI workflow to core. See
[Security profile and checks](../reference/security.md).

## Provenance and base source

Manifest `schema_version = 3` records selected `components`, `base_source`, `base_fingerprint` and diagnostic
`base_revision`.

`base_source` pins the canonical public HTTPS `url` (`https://github.com/kisev/devbase.git`, no credentials or tokens)
and the exact full 40-character lowercase `commit` SHA of the supplied checkout (64-character for SHA-256 repositories).
Tags may resolve to a full commit at sync time. Only the resolved commit is stored; moving refs are never stored.

`base_fingerprint` is a deterministic content hash of selected base inputs:

- template and script sources;
- selected hook snippets;
- selected `stacks/<profile>/checks.toml` contracts;
- selected license pack sources and policy table under `packs/licenses/`;
- `core/tools.toml`.

`base_revision` is diagnostic git HEAD metadata only.

Consumers adopt DevBase with the remote Taskfile include
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`), the remote lefthook `remotes`
entry (`git_url: https://github.com/kisev/devbase.git`, `ref: main`, `configs: [remote/lefthook.yml]`), and
`task dev:setup`. No local DevBase checkout, symlink or `source` path is required. The default ref is `main`. Release
tags become normal after a release, and a full commit SHA is optional.

`task dev:setup` initializes new projects and restores `base_source.commit` on existing clones.
It installs the offline Git hook. Only `task dev:sync` updates the locked runtime.
The engine uses verified local inputs and does not fetch `base_source` itself.
CI sets `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` before loading Task.

`task --offline dev:check` recomputes `base_fingerprint`, the effective checks and expected files from
verified inputs. A newer `main` has no effect until `task dev:sync`. Drift or invalid evidence fails closed.
For a pinned ref or explicit local checkout, `dev:check` reports `STALE_BASE` or outdated provenance fail-closed without
writes. Pinned CI sync (`--devbase` without remote semantics) fails closed before writes on fingerprint or commit
mismatch, or on drift, and requires a clean no-op.

An offline manifest-only check without the base checkout is rejected because it cannot detect base drift or recompute
the fingerprint. Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are outdated and
require explicit sync. Unknown or unsupported versions fail closed naming the manifest path and version.

Local self-hosted DevBase uses `source = "."`. Its local checkout supplies the exact stored commit and fingerprint.
Uncommitted content is represented by the fingerprint while `base_source.commit` remains the exact HEAD. A commit that
changes only `HEAD` with unchanged content does not produce `STALE_BASE`.

The engine operates on the supplied checkout and does not fetch `base_source` or configuration itself. Remote setup
tasks are the explicit local acquisition path. Hooks run offline against local config with lefthook's tool-managed
remote config cache.

The optional `ci` profile's `ci.github` component materializes `.github/actions/devbase-setup/action.yml`. It validates
the public HTTPS URL and full commit with no token, checks out the exact commit into a cache/temp directory keyed by URL
and commit, verifies the commit and passes the directory via `--devbase <checkout>` to `dev:check`/`dev:sync`. It fails
closed on missing, legacy or malformed provenance, or on commit or fingerprint mismatch.

Pinned CI `sync` is permitted only as a consistent no-op that prints `No changes`. Any mismatch or drift requires the
explicit reviewed update flow instead of auto-sync. Managed `.github/workflows/devbase-*.yml` and the setup action are
never hand-edited. Project-owned `.github/workflows/ci.yml` is never written by sync. See
[Manifest reference](../reference/manifest.md) and [CI reference](../reference/ci.md).

## Gates and hooks

Every required check of a selected component is generated as `dev:check-<profile>-<id>`. It maps under
`[profile_checks]` to a task in `full`. This includes `dev:check-core-license-policy` for the selected
`core.license-policy` component.

`fast`, `pre-push` and `full` partition checks without dropping required ones. `full` is mandatory before merge. The
license policy check belongs to `pre-push`/`full` only, is not a `fast` check and has no staged `pre-commit` hook.

Selected `ci.actionlint` and `ci.zizmor` checks are mandatory in `fast`/`full`. They map to
`dev:check-ci-actionlint`/`dev:check-ci-zizmor`, rely on required non-excludable tools and use offline file-scoped
hooks. `ghalint` is optional guidance only.

The separate optional security profile's checks stay `full`-only with no hook. Its `ci-pack` security workflow boundary
consumes only its runtime tasks with an explicit offline Trivy cache and never duplicates `core.license-policy`. No
security workflow is part of core or the profile.

The docs-site workflow builds static Node LTS/npm Pages output without a Bun pin, VitePress core pin or server runtime.

Commit hooks are deterministic and file-scoped. Remote lefthook jobs check selected components before running and skip
unselected tools. Generative LLM/OCR review runs in a separate stage and never as a blocking `pre-commit` or `pre-push`
hook. See [Gates reference](../reference/gates.md).
