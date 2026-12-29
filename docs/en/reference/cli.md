# CLI

**Language:** English | [Русский](../../ru/reference/cli.md)

Consumers adopt a project through:

- the remote Taskfile include
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- project-owned `.pre-commit-config.yaml` for prek;
- `task dev:setup`.

No local DevBase checkout, symlink or `source` path is required.

Task sets `DEVBASE_RUNTIME` for subprocesses. After selection and runtime verification, checks
with plain arguments run directly in the project root. Task still handles commands with
shell syntax. Both paths preserve output and failures. Internal CLI syntax:

```text
python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" setup|sync|check|measure|gates [--project DIR] [--devbase DIR] [--remote]
```

The standalone advisory license command lives in the license pack.

```text
python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses [--project DIR]
```

If Task cannot load the project, inspect the root `taskfile.yml`, its YAML, include URL and checksum,
and check tool availability before running project code. Restore missing or malformed inputs from a reviewed
revision. Only in a trusted, prepared checkout run `task --offline dev:check` and inspect native hook errors.

## Arguments and base acquisition

`--project DIR` defaults to the current directory.

`task dev:setup` initializes new projects and restores `base_source.commit` on existing clones.
It installs the offline Git hook. Only `task dev:sync` updates the locked runtime.
The engine uses verified local inputs and does not fetch `base_source` itself.
CI sets `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` before loading Task. With `CI=true`, DevBase tasks and direct engine
invocations reject a missing, incomplete or mismatched local pair before source acquisition, runtime access, engine
launch or writes; direct operations must pass `--devbase` matching `DEVBASE_SOURCE`, reject `--remote`, and refuse
`setup`. Task include loading and project tasks that do not invoke DevBase remain separate.

The engine operates on a supplied checkout and does not fetch `base_source` or configuration itself. Hooks run offline
against local config, and remote includes use tool-managed caches.

The license pack CLI accepts `--project DIR` (default current directory). It has no `--devbase` option.
The earlier policy and JSON interfaces are retired.

`dev:setup`, `dev:sync`, `dev:check`, `dev:gates` and `dev:measure` are managed Taskfile tasks. Arguments after `--` are
forwarded through Task's `CLI_ARGS`.

The `dev:check-core-license-policy` task invokes the license pack CLI
`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`
in the `pre-push` and `full` tiers only. It is
not in `fast` and has no `pre-commit` hook.

Selected `ci.actionlint`/`ci.zizmor` components add generated `dev:check-ci-actionlint` and
`dev:check-ci-zizmor` tasks to `fast` and `full`, with exact command contracts from `stacks/ci/checks.toml`.

## Commands

### `setup`

On first adoption setup requires a reviewed full `--target-commit` (or a verified local/raw-SHA input),
fetches exactly that commit and initializes missing config and gates. With a manifest it restores the exact
manifest commit without applying a newer target and verifies provenance without changing project files; old
0.2.0 CLI restore remains compatible without new flags.
For runtime cache recovery, setup reuses a valid record unchanged and serializes same-key publishers with a ten-second
bounded lock. It strictly inventories the record and prepares and verifies a full replacement before publishing a
damaged known-only record: missing expected files/directories are repairable, but inventory errors, extra entries,
links and unsafe paths cause refusal without moving or deleting the record. A valid record must have the exact expected
file and directory sets, private ownership and permissions, and no unsupported entries or multiply-linked files.
Replacing an existing record requires Linux `renameat2(RENAME_EXCHANGE)`; if atomic exchange is unavailable,
setup refuses before changing the damaged record. It never falls back to remove-then-rename or automatic
cleanup/quarantine. For a missing key, publication uses a same-filesystem rename.

Readers do not take the publisher lock. Immediately before launching the cached engine, the remote Task wrapper checks
the complete content-derived runtime digest and refuses an invalid tree. The regression fixture exercises this actual
guarded launch during a controlled exchange. After interruption before exchange, retry can repair the prior known-only
record; after exchange, retry reuses the verified generation. The publisher never exchanges damaged bytes back,
including after failed post-exchange verification. Abandoned sibling staging data is not cleaned automatically.
Guarantees cover cooperating local processes and supported local filesystems, not arbitrary writers or network
filesystems. See [Update the base content](../how-to/update-base.md) for recovery guidance.

Only `task dev:setup` invokes `prek install` for selected hooks. Direct engine setup, sync and CI
do not install Git hooks. [Review active scripts](../how-to/update-base.md) before installation.
Native installation can move an existing script and run both. DevBase provides no automatic migration.

Sync creates a missing project-owned `.pre-commit-config.yaml` with selected local jobs.
Maintain it manually after changes. Run `prek validate-config .pre-commit-config.yaml` explicitly
so a missing file fails. Use `default_install_hook_types` and matching `stages` for optional
`commit-msg` and `pre-push` jobs. See [staged inputs](stacks.md) for native limitations.

### `sync [--dry-run] [--resolve overwrite] [--target-commit SHA]`

`sync` resolves the effective component selection. It rejects destination collisions, for example `node` with
`typescript` on `.oxlintrc.json`/`.oxfmtrc.json`, fail-closed before writes. The error names the destination and both
components.

Sync refreshes the runtime and `.devbase/manifest.json` without reinstalling hooks.

Provenance under `schema_version = 3`:

- selected `components`;
- `base_source`: `url = "https://github.com/kisev/devbase.git"` and a full 40-character lowercase `commit`, or
  64-character for SHA-256 repositories, resolved at sync time. Tags or branches resolve at sync time and moving refs are
  never stored;
- content-based `base_fingerprint`;
- diagnostic `base_revision`.

Repeated sync with unchanged inputs is a no-op. `--dry-run` prints planned creates, updates and removals and writes
nothing.

Resolve a destination collision by selecting one profile or excluding the conflicting component with
`exclude_components`.

If a managed file was edited locally, sync refuses to overwrite it and names the conflict. `--resolve overwrite`
explicitly replaces it without touching project-owned files.

For a moving ref, pass a full lowercase `--target-commit SHA` matching the reviewed root include
checksum; apply fetches that exact commit and verifies the include digest before launching the new
engine. Without the flag, an existing manifest sync uses its locked manifest commit. Missing or
mismatched target/digest, a declared variable without native Task checksum or a conflicting raw SHA
fails non-zero before candidate execution and without project writes. Old
cached loaders without target binding are refused for remote writes.

An explicit `task dev:sync`, including the remote task that acquires the selected ref, is the reviewed update flow for
changed base content. It writes the updated managed files plus new `base_source`/`base_fingerprint`/`base_revision`
provenance.

Pinned CI sync (`--devbase <checkout>` without remote semantics) fails closed before writes on fingerprint or
`base_source.commit` mismatch. It requires a clean no-op state. Any managed-file drift, planned change or manifest change
fails before writes. Run `dev:check`, fix drift and use the explicit local or update flow instead of auto-sync.

### `check`

`task --offline dev:check` recomputes `base_fingerprint`, the effective checks and expected files from
verified inputs. A newer `main` has no effect until `task dev:sync`. Drift or invalid evidence fails closed.

The following errors block verification:

- missing or modified managed files;
- gate mapping errors;
- outdated or malformed manifest provenance;
- stale base content (`STALE_BASE`/`OUTDATED`).

It exits non-zero without changing files.

`task --offline dev:check-<profile>-<id>` rejects unknown or unselected checks.
With `src` pointing to the verified checkout, the equivalent internal command is:

```text
python3 -I -B "$src/scripts/devbase.py" run-check dev:check-<profile>-<id> --project . --devbase "$src"
```

`check` reports `STALE_BASE recorded <recorded> current <current>` when recorded and current `base_fingerprint`
differ. A different `base_revision` alone is not stale.

Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are read as outdated and require
explicit sync; unknown or unsupported versions fail closed naming the manifest path and version.

An offline manifest-only check without the base checkout is rejected because it cannot detect base drift or recompute the
fingerprint.

`check` also validates `.devbase/gates.toml` and compares `mise.toml` pins with `core/tools.toml`, including qualified
keys. A comparable pin is a string or a table with one `version` string containing exactly three ASCII numeric
components separated by dots. A different comparable version prints non-fatal
`TOOL_DRIFT <tool>: project <version> canonical <version>`. Ranges, `latest`, incomplete versions and other ambiguous or
non-comparable forms print non-fatal `TOOL_AMBIGUOUS <tool>: project pin has no single exact version` without echoing
the pin value and are not treated as matches. Both warnings preserve exit status and never rewrite `mise.toml`.

### `measure`

`measure` runs the tier mapping and prints machine-readable JSON with each tier's total duration and each task's
duration. It does not change source files.

Schema 1 retains `project` and ordered `tiers` (`tier`, `duration_ms`, `tasks` with `task`,
`duration_ms`, `exit_code`). The new top-level `timing_mode` is `single-pass-prefix` for
validated `[tier_end]` and `independent` for explicit arrays. Older reports omit this field
and used independent runs. Times are rounded monotonic milliseconds.

Each tier adds `first_failure`: `null` if all its tasks returned zero, otherwise an object
with one-based `position`, `task`, Task `exit_code` (127 on launch failure) and `elapsed_ms`
from the start of the sequence through that failure. Later entries are diagnostic only.
The tier duration includes them. Any failed task makes the CLI return 1 after reporting.
Invalid inputs fail before dispatch without a timing report.

### `gates`

`gates` validates `.devbase/gates.toml` (`required`, `fast`, `pre-push`, `full` and `[profile_checks]`)
or the [compact form](gates.md) with `required` and `[tier_end]`.

It rejects mappings that:

- drop a required check;
- omit a required check from `full`;
- fail to map a required check of a selected component;
- map a profile check to a task missing from `full`;
- map a selected check to another check's generated `dev:check-*` task;
- place a `strict_tiers` check's mapped task or separately scheduled own generated task outside its declared tiers
  (`core.license-policy` requires `pre-push` and `full`, outside `fast`).

`gates` accepts project wrappers and each selected check's own generated task, and never rewrites gates. It does not
execute wrappers; wrapper coverage is verified by running the wrapper. `task --offline dev:gates` uses the project's
installed runtime; for pre-transition diagnostics with a verified target DevBase revision, run its
`scripts/devbase.py gates --project "$project" --devbase "$target_devbase"` directly (see [Gates reference](gates.md)).
`gates`, `check`, `measure` and every tier validate all explicit
`required`, `fast`, `pre-push` and `full` entries and selected `[profile_checks]` mapping values before any task
starts. Empty, NUL-containing (including TOML-escaped), flag-like, assignment-like and direct recursive gate names are
rejected with the gates file path, key and position or mapping key; the rejected value is not printed.

### `licenses` (license pack CLI only)

The advisory audit uses local Trivy inventory and jq to query the bundled OSADL snapshot. It reports the
observed project grant, package versions, use and distribution evidence, findings and coverage gaps.
The standalone command writes no project files. Check its output even when it exits successfully.
See [License audit](license-policy.md) and [migration from 0.3.0](../how-to/choose-license-policy.md).

## CI source checkout contract

The optional `ci` profile's `ci.github` component materializes the composite action
`.github/actions/devbase-setup/action.yml`.

The action resolves the public HTTPS `base_source.url` with no token or secret. It checks out the exact full
`base_source.commit`, never a branch or moving tag, into a cache/temp directory keyed by URL and commit. It verifies that
commit and passes `--devbase <checkout>` to `dev:check` and `dev:sync`.

CI setup fails closed on commit or fingerprint mismatch.

In CI, `sync` is permitted only in a clean no-op state that prints `No changes`. The checked-out commit and recomputed
fingerprint must match the manifest, and no managed-file drift or manifest change may be pending. Any mismatch or drift
fails closed before writes and requires the explicit reviewed update flow (local sync or a dedicated update pull
request), never auto-sync. Direct engine `sync`/`check` calls in CI follow the same verified-pair binding: `--devbase`
must match `DEVBASE_SOURCE`, `--remote` and `setup` are refused, and sync is pinned: clean state prints exactly
`No changes` with no writes even with `--resolve overwrite` or `--dry-run` applied separately, while drift with any
option fails closed before writes.

Project-owned `.github/workflows/ci.yml` and its triggers are never created or managed by sync. Managed
`.github/workflows/devbase-*.yml` and `.github/actions/devbase-setup/action.yml` are never hand-edited.

Pinned CI sync is the only exact-commit checkout path in CI. Locally remote tasks acquire the selected ref explicitly.
Engine commands operate on a supplied checkout without fetching `base_source`. Hooks run offline with local config.

Local self-hosted DevBase keeps `source = "."` and resolves `base_source` from its local checkout offline. See
[CI reference](ci.md).

## Exit codes

`0` means the invoked command completed successfully. For the advisory audit this includes conflicts,
missing or unsupported inputs, missing tools and handled scanner failures. Check the report for scope
and completeness.

Invalid invocations, cancellation and errors in the verified runtime still interrupt work. Configuration
errors, drift, stale provenance, fingerprint mismatches, blocked sync and failed required checks retain
their nonzero status. Security scans enforce their own rules.

`task dev:sync -- --dry-run` must not change files. See [Gates](gates.md), [License policy](license-policy.md),
[Manifest](manifest.md) and [Manage drift](../how-to/manage-drift.md).
