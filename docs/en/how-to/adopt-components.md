# Adopt components

**Language:** English | [Русский](../../ru/how-to/adopt-components.md)

Components are the first-class attachable units. Profiles are additive presets that bundle their profile's components.
`core` is always applied.

Profiles: `core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci` and `security`. Profiles and
components are defined by the centralized foundation catalog.

In `.devbase/config.toml`:

- select presets with `profiles`;
- attach individual components with `components`;
- remove non-mandatory components with `exclude_components`.

## Attach a single component

Add a component without selecting its whole preset. This example selects the `core` preset and only `docs.ryl`:

```toml
[devbase]
profiles = ["core"]
components = ["docs.ryl"]
exclude_components = []
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

After `task dev:sync`, only these are materialized:

- core artifacts, including `LICENSE` from `core.license`;
- the generated `dev:check-core-license-policy` task from `core.license-policy`, supplied by the `packs/licenses/`
  pack;
- `.ryl.toml`;
- the generated `dev:check-docs-ryl-check` and `dev:check-docs-ryl-format` tasks;
- the `docs.ryl` hook jobs.

No other docs artifacts, tasks or hook jobs appear.

## Exclude a component from a preset

Remove a non-mandatory component from a selected preset:

```toml
[devbase]
profiles = ["core", "docs"]
components = []
exclude_components = ["docs.tombi"]
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

Tombi artifacts, checks and hook jobs are omitted while the other docs components remain.

Excluding a mandatory runtime component (`core.sync`, `core.taskfile`) or an unknown component fails before writing any
file.

## Expanded stack components and collisions

The `python` preset expands to:

- `python.ruff`;
- `python.ty`;
- `python.uv` (`uv lock --check` plus a staged-file hook);
- `python.pytest` (`uv run pytest` in `pre-push`/`full`, no hook).

The `rust` preset expands to:

- `rust.rustfmt`;
- `rust.clippy`;
- `rust.nextest` (`cargo nextest run`);
- `rust.deny` (`cargo deny --offline check bans sources` with `deny.toml` limited to `[bans]`/`[sources]`;
  `core.license-policy` reports license findings separately).

The optional `typescript` profile provides `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and
`typescript.vitest` on Node LTS `26.15.1` with npm as the pinned default. Prefer one Oxc stack plus `tsc --noEmit` and
Vitest.

Bun is optional, user-installed and not pinned (`NOASSERTION`/LGPL caveat). The audit flags `bun.lock` and
`bun.lockb` as unsupported inputs without blocking tests or release.

The optional `go` profile provides `go.fmt`, `go.vet`, `go.staticcheck` and full-only `go.govulncheck`. Prefer the Go
standard library and `flag` package. Document the `govulncheck` database/network caveat.

Each component is individually selectable with `components` and removable with `exclude_components`.

The legacy `node` profile stays unchanged. `node.oxlint`/`node.oxfmt` and `typescript.oxlint`/`typescript.oxfmt` both
materialize `.oxlintrc.json`/`.oxfmtrc.json`.

Selecting colliding components, including `node` plus `typescript`, fails closed before writes. The error names the
destination and components. Resolve it by selecting one profile or excluding a conflicting component. See
[Stack profiles and preferred dependencies](../reference/stacks.md) for checks, tiers, hooks, pins, backends and
licenses.

The optional `ci` profile contains `ci.actionlint`, `ci.zizmor` and `ci.github`.

Both `actionlint` and `zizmor` checks are mandatory in `fast`/`full`. They map under `[profile_checks]` as
`ci.actionlint`/`ci.zizmor`, pin `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"` (MIT
aqua backends) and run deterministic offline file-scoped hooks.

`ci.github` materializes managed `devbase-*.yml` workflows and the `devbase-setup` action. Project-owned
`.github/workflows/ci.yml` and its triggers remain yours. Managed outputs are never hand-edited. `ghalint` is optional
guidance only. See the [CI reference](../reference/ci.md).

## Optional security profile

The optional `security` profile adds the check-only `security.secrets` and `security.vulnerabilities` components. It is
opt-in and `core` alone never selects it. Select the preset or individual components explicitly:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = []
```

After `task dev:sync`, only two tasks are generated:

- `dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`);
- `dev:check-security-vulnerabilities`
  (`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`).

Both run in `full` only, not `fast`/`pre-push`. They map under `[profile_checks]` as `security.secrets` and
`security.vulnerabilities` and must appear in `full`.

They add no artifacts, hooks or duplicate secret hook. The existing `core.prek` staged `secret-scan` hook remains
the only secret hook.

`security.vulnerabilities` requires a pre-populated offline Trivy cache. Set `TRIVY_CACHE_DIR` and run
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` in a separate online setup step. It fails closed when the
database or cache is missing.

Exclude one component to remove only its own task and gate requirement:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = ["security.secrets"]
```

The selected `core.license-policy` audit is independent of blocking security checks. Security checks never run
license scans (`--scanners license` is forbidden), invoke the license pack or add new tool pins. See the
[Security reference](../reference/security.md).

## Existing license and license policy components

The `core` preset includes two non-mandatory license components from the separate `packs/licenses/` pack.

`core.license` is a light artifact-only MIT `LICENSE`. It uses `[license] copyright_holder` and `copyright_year` through
generic `@@CONFIG:<path>@@` placeholders. No `spdx` field is required or validated.

`core.license-policy` runs the offline dependency license check. It generates `dev:check-core-license-policy` in
`pre-push`/`full` only, with no `pre-commit` hook.

A project that already has its own `LICENSE` can keep it by excluding `core.license`. Then `[license]` holder/year may
be omitted, and sync does not report a `LICENSE` conflict:

```toml
[devbase]
profiles = ["core"]
components = []
exclude_components = ["core.license"]
extensions = []
```

If `LICENSE` is unmanaged and `core.license` remains selected, sync reports `CONFLICT LICENSE` and never overwrites it.
Either keep the file via the exclusion above or explicitly run `task dev:sync -- --resolve overwrite` to adopt MIT.

Excluding `core.license-policy` removes its runtime task, pack requirement and gate mapping. Keeping the task
makes coverage visible. If Trivy is missing the audit reports incomplete coverage. A selected Trivy vulnerability
check still fails when the tool is missing.

See [Migrate the license audit](choose-license-policy.md) for old configurations and
[License audit reference](../reference/license-policy.md) for coverage limits.

## Base source and reproducibility

Consumers adopt DevBase through remote GitHub includes:

- root `taskfile.yml` includes
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`;
- sync creates a missing project-owned `.pre-commit-config.yaml` with local prek jobs. Review and reconcile
  it on each selection change. Excluding `core.prek` keeps independently selected hooks and the prek pin.
- `task dev:setup` fetches the selected ref temporarily before syncing.

No local DevBase checkout, symlink or `source` path is required. The default ref is `main`; release tags become normal
after a release, and a full commit SHA is optional.

Remote adoption omits `source` in `.devbase/config.toml`. Local self-hosted DevBase keeps `source = "."`.
`--devbase DIR` or `DEVBASE_SOURCE` overrides the base for CI, tests and DevBase development.

After `task dev:sync`, `.devbase/manifest.json` uses `schema_version = 3`. It records
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-char lowercase commit SHA>" }`
alongside `base_fingerprint` and diagnostic `base_revision`.

Sync keeps short identifier lists on one line using Oxfmt's default width of 100 columns
and two-space indentation. Review the formatting change on the next explicit sync.
Use `oxfmt --check .devbase/manifest.json` to check the generated file without rewriting it.

A tag may resolve to a full commit at sync time. Only the resolved commit is stored; moving refs are never stored.
SHA-256 repositories use the full 64-character lowercase commit SHA. Local self-hosted DevBase keeps `source = "."` and
resolves `base_source` from its local checkout.

Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are reported as outdated and
require explicit `task dev:sync` to upgrade. Unknown or unsupported versions fail closed naming the manifest path and
version.

`task --offline dev:check` recomputes `base_fingerprint`, the effective checks and expected files from
verified inputs. A newer `main` has no effect until `task dev:sync`. Drift or invalid evidence fails closed.

Explicit `task dev:sync` is the reviewed update flow that writes updated managed files and provenance. Pinned CI sync
(`--devbase` without remote semantics) fails closed before writes on mismatch or drift and requires a clean no-op. An
offline manifest-only check is rejected because it cannot detect base drift or recompute the fingerprint.

The optional `ci` profile's `ci.github` component materializes `.github/actions/devbase-setup/action.yml`.

The action resolves the canonical public HTTPS `base_source.url` with no token. It checks out the exact full
`base_source.commit` into a cache/temp directory keyed by URL and commit, verifies the commit, and passes
`--devbase <checkout>` to `dev:check` and `dev:sync`.

Pinned CI `sync` prints exactly `No changes` or fails closed before writes on commit or fingerprint mismatch or on
drift. A mismatch requires the explicit reviewed update flow, not auto-sync. Sync never writes project-owned
`.github/workflows/ci.yml`.

`task dev:setup` initializes new projects and restores `base_source.commit` on existing clones.
It installs the offline Git hook. Only `task dev:sync` updates the locked runtime.
The engine uses verified local inputs and does not fetch `base_source` itself.
CI sets `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` before loading Task.

## Task cache and checksums

Run Task processes sharing a Git include cache one at a time. In Task 3.55.0, concurrent loads can
fail with missing cache files or `not a git repository` even for `task --list-all`. Wait for other
processes to finish, then rerun each failed command. A lock inside a DevBase task would start too late.

A `checksum` next to `flatten: true` pins the SHA-256 digest of `remote/taskfile.yml` alone.
Define it once as a YAML anchor in root `vars.DEVBASE_TASKFILE_SHA256` and use `checksum: *alias`;
Task 3.55.0 does not template `checksum`. With `ref=main`, the rest of the repository still floats;
apply therefore needs the explicit reviewed `--target-commit` (or a verified local/raw-SHA input).
If the file changes, Task rejects the include before `dev:check` or `dev:sync` can run. Review the
file at the intended commit, calculate `sha256sum remote/taskfile.yml` on those exact bytes and
update the project's anchor explicitly. Never copy an unexpected digest from an error without review.
The raw SHA URL must match the target commit.

### Parallel Task calls on Linux

Normal setup and sequential commands use plain `task` without any extra files.

Serialize all Task 3.55.0 loads that share a Git cache, even across projects. An ordinary
`--offline` hook can overlap an online clone and the clone can lose its staging directory.
Use the launcher below for online checks that must run alongside warm offline hooks.

For independent online commands, copy `scripts/task_isolated.py` from a reviewed DevBase commit
that contains it. Open `https://raw.githubusercontent.com/kisev/devbase/<SHA>/scripts/task_isolated.py`
with the full commit ID, review the file and save it under the same path in your project.
The standalone script needs Python 3 and Task. It requires no DevBase checkout or sync changes.

```sh
python3 scripts/task_isolated.py --list-all
python3 scripts/task_isolated.py dev:check
```

Use one launcher per process. It isolates the Git and remote Taskfile caches before loading includes
and removes them on exit. Each run starts cold and may prompt again. Pin a reviewed `checksum`
for unattended runs. Keep ordinary `task dev:setup` and offline hooks serialized with their usual
caches. Never run simultaneous writes to the same project or parallel nested Task processes.

Run ordinary `task dev:setup` first for `dev:check`. The updated include uses the original
cache home captured by the launcher in `DEVBASE_ORIGINAL_CACHE_HOME` for the DevBase runtime.
Leave this variable unset in your shell. The check verifies the locked revision and runtime
contents before execution. If verification fails, inspect the cache and repeat ordinary setup.
The launcher starts with empty Task caches and cannot warm the ordinary offline include.

Child tools inherit temporary `XDG_CACHE_HOME`. Set tool-specific cache paths in advance or use
`XDG_CACHE_HOME="$DEVBASE_ORIGINAL_CACHE_HOME"` on an individual tool command that needs the
original cache. Keep the private XDG path for Task itself.

## Calling Task from a project hook

Git can export `GIT_DIR` for a linked worktree. Task may then resolve `main` in the project
and report `invalid ref` or attempt checkout in the wrong tree. Task loads Git includes before
the remote command can isolate its own checkout.

If a project hook invokes Task, scope the cleanup to each invocation in the hook script.
This POSIX shell function forwards the original task and arguments:

```sh
project_task() (
  unset GIT_DIR GIT_COMMON_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_IMPLICIT_WORK_TREE
  unset GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_QUARANTINE_PATH
  unset GIT_PREFIX GIT_GRAFT_FILE GIT_SHALLOW_FILE GIT_REPLACE_REF_BASE GIT_NAMESPACE
  exec task "$@"
)
```

In a project script call `project_task --offline pre-push`. Prepare the ordinary Task cache first.
For a gate on every push use `stages: [pre-push]`, `always_run: true` and `pass_filenames: false`.
Add `pre-push` to `default_install_hook_types` before setup. Keep staged linting independent of Task.

## OpenSpec verify workflow guidance

Adopted projects copy the advisory OpenSpec verify workflow into their own `AGENTS.md` and OpenSpec closeout. Run
`openspec-verify-change` (`opsx verify`) before archiving, fix CRITICAL findings and record the result.

It is advisory, not a required gate or CI step. `task full` and `openspec validate --all` remain mandatory. If the skill
is missing, enable it with `openspec config profile` and `openspec update`.

Sync does not manage `AGENTS.md`, docs or `openspec/config.yaml`. Copy the copyable fragments from
`templates/planning-rules/` and see [Governance](../explanation/governance.md).

## Presets and validation

Selecting a profile preset is equivalent to selecting all of its components:

- `core`: `core.sync`, `core.taskfile`, `core.prek`, `core.editorconfig`, `core.license` and `core.license-policy`;
- `docs`: `docs.ryl`, `docs.tombi`, `docs.markdownlint` and `docs.mdformat`;
- `shell`: `shell.shellcheck` and `shell.shfmt`;
- `python`: `python.ruff`, `python.ty`, `python.uv` and `python.pytest`;
- `rust`: `rust.rustfmt`, `rust.clippy`, `rust.nextest` and `rust.deny`;
- `node`: only `node.oxlint` and `node.oxfmt`, with `oxfmt` as the required formatter;
- `typescript`: `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and `typescript.vitest`;
- `go`: `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`;
- `ci`: `ci.actionlint`, `ci.zizmor` and `ci.github`;
- optional `security`: check-only `security.secrets` and `security.vulnerabilities` (opt-in, `full`-only checks).

Every required check of a selected component must be mapped under `[profile_checks]` in `.devbase/gates.toml`. This
includes `"core.license-policy" = "dev:check-core-license-policy"` in `pre-push`/`full` and every selected stack check
in `full`.

See [Gates reference](../reference/gates.md), [Components reference](../reference/components.md),
[Stack profiles and preferred dependencies](../reference/stacks.md), the [Security reference](../reference/security.md)
and the [CI reference](../reference/ci.md).
