# CLI

**Language:** English | [Русский](../../ru/reference/cli.md)

Consumers adopt a project through:

- the remote Taskfile include
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- the remote lefthook `remotes` config (`configs: [remote/lefthook.yml]`);
- `task dev:setup`.

No local DevBase checkout, symlink or `source` path is required.

Task sets `DEVBASE_RUNTIME` for subprocesses. Internal CLI syntax:

```text
python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" setup|sync|check|measure|gates [--project DIR] [--devbase DIR] [--remote]
```

The license policy CLI lives in the separate license pack, not in `scripts/devbase.py`:

```text
python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses [--project DIR] [--policy PATH] [--format text|json]
```

The pre-Task diagnostic `scripts/diagnose.py` is separate from `scripts/devbase.py`, is not auto-installed or run by
DevBase tasks, and executes only the bytes of the copy you invoke; a cold checkout is not thereby trusted. Review the
script before running it and see [diagnose before Task](../how-to/diagnose.md) and the
[diagnostics reference](diagnostics.md). Its bounded static report does not prove full hook compatibility, repair files
or provide OS isolation.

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

The license pack CLI has no `--devbase` option. It accepts:

- `--project DIR` (default current directory);
- `--policy PATH` (default `license-policy.toml` beside the pack script);
- `--format text|json`.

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
Setup installs `task --offline dev:hook`. The guard runs `task --offline dev:hook-check` for direct runs.
Setup also installs `commit-msg` and `pre-push` when present in the merged Lefthook configuration.
Offline hook-check verifies the bytes and executable status of every required Git wrapper.
Shared setup verifies every affected worktree before writing a shared launcher or wrapper and repeats verification
under the setup lock. It checks actual Git hooks directories, effective `core.hooksPath` value with origin and scope,
expected hook groups from each tree's effective merged Lefthook configuration, personal Lefthook configuration,
conflicting launcher state, extra known DevBase or stock wrappers and existing user hooks. Refusal names the tree,
path, origin/scope and reason and leaves shared files unchanged. Inventory reads Git metadata and the offline
declarative Lefthook dump only; it never runs another tree's hooks, Taskfile or job commands and disables network
protocols. Every tree's effective hooks path must be the shared local hooks directory; explicit `core.hooksPath`
values resolving there are accepted, while arbitrary, relative or worktree paths that differ or fail to resolve are
refused. Personal configuration that adds or removes a hook group or changes remote/extends metadata is refused;
personal jobs inside an existing valid group remain allowed. Extra known wrappers for unconfigured groups are
reported for owner review and never removed, while unknown user hooks for unmanaged events are preserved. Offline
hook-check applies the same shared path, group and extra-known-wrapper checks. A single compatible tree needs no
extra dump and keeps working normally. Preview promises unchanged Git wrappers only; compatible preview and setup
may still prepare runtime, cache and the shared launcher. Inventory resolves empty and relative `PATH` entries
against the initiating worktree so sibling tool directories and child Git lookups are never used, without changing
project task environments. Ambient `LEFTHOOK_CONFIG` overrides are refused before shared writes. Mandatory
pre-commit dispatchers (`devbase-guard`, `devbase-staged`), the `devbase-runtime` tag and every selected nested staged
job name derived from the project manifest and runtime templates cannot be excluded through `exclude_tags`;
project-only exclusions remain allowed. Known-wrapper inspection covers only managed events (`pre-commit`,
`commit-msg`, `pre-push`), does not follow symlinks and uses bounded single reads; foreign events and files, including
a configured stock `post-commit` wrapper, unreadable files and unrelated backups, are preserved. A staged snapshot
requires the private marker and index identity written by `_pre_commit` and is verified against real worktrees and
their effective configuration; ordinary copied `.git` trees are refused, and duplicate actual Git directories or
indexes by path or existing device/inode between registered worktrees are refused.
Active stock wrapper migration keeps the preview and approval modes and additionally requires
`DEVBASE_HOOK_MAINTENANCE=all-git-stopped` when every owner has stopped all Git operations for the maintenance
window. Before replacing anything Setup verifies separate copies of each old wrapper's bytes and mode, then prepares
and verifies one complete wrapper in the same hooks directory and atomically replaces only one active path on tested
Linux x86-64. Replacement requires owner-only write modes on both the executable hook and hooks directory, a
single-link target, a hooks directory on verified local ext4-family or tmpfs storage, the existing setup lock and the
confirmed window; broader write modes, unknown, network, overlay or ambiguous filesystems and unverified platforms
refuse without changing modes or hooks. Only exact stock bytes referencing the independently verified path of the
trusted pinned Lefthook 2.3.3 binary qualify; the candidate path is never executed and unconfirmed paths are preserved
with a refusal. Ordinary setup without an active replacement does not require the confirmation. Refusal or
interruption leaves each prior path with exact old or new bytes, not a missing hook or a whole-set atomic transition.
Unknown files that appear concurrently are not overwritten. An interrupted process or a failure after backups or
replacements began, including an I/O error, leaves `.git/devbase-setup.lock` and reports its path with owner review
steps; preflight refusal before migration begins leaves no new lock. Repeat setup refuses until owners verify no hook
installer or Git operation is active and explicitly remove the empty lock. DevBase does not reclaim stale locks by
PID or age, recover a whole hook set, or protect against arbitrary non-cooperating writers or untested platforms.
DevBase removes `LEFTHOOK_VERBOSE` only for `lefthook dump --format json`. With `LEFTHOOK_VERBOSE=1`,
hook jobs still emit verbose diagnostics. A failed dump or invalid JSON blocks dispatch before jobs.
The extra hooks check prerequisites before forwarding Git arguments and stdin to Lefthook.
Use `use_stdin: true` for an entry reading push updates. Native job and command filters still apply.
For the effective merged `pre-push` group, DevBase forces execution only when the whole group consists of simple
unconditional `jobs` and/or `commands` entries from `lefthook dump --format json`. Group keys are limited to `jobs`,
`commands`, `parallel` and `piped`; each entry may contain only `run`, `use_stdin`, `env`, `fail_text` and `tags`
(plus `name` for jobs and the command name key). `run` must be non-empty and contain none of the Lefthook 2.3.3 file
template substrings `{files}`, `{all_files}`, `{staged_files}` or `{push_files}`, including inside quotes or shell
text such as `${push_files}`; unrelated shell parameters such as `${profiles:-prod}` are not file templates. `tags`
do not skip an entry by themselves, but explicit `LEFTHOOK_EXCLUDE` exclusions by name or tag remain honored;
group-level `exclude_tags` and other tag selection are not supported. Classification uses the effective merged dump:
fields that Lefthook itself omits from that dump, such as `priority` on a job, are not boundaries, while any visible
key outside the allowlist, such as `interactive`, `timeout`, `root`, `stage_fixed`, `files`, `script` or a command
`priority`, keeps native selection.
In a supported group the existing single wrapper invocation uses `--force`: one call per push for empty stdin,
matching upstream, a new branch, an empty commit ahead, multiple refs and deletion. Arguments, stdin including the
final line feed, order and multiplicity, failure propagation and LFS behavior are unchanged. Body exit code 42
blocks the push; 0 allows it.
Any other effective group, including mixed groups with a filtered entry, a personal `lefthook-local.yml` filter,
conditional `skip`/`only`, a file template or an unknown option, keeps Lefthook's native file selection: an
unmatched `glob` runs zero times and a matching `glob` runs once. Mixed groups are not forced, so an unconditional
entry can still be skipped when the pushed diff has no matching files; DevBase does not promise a universal
pre-push guarantee for them. Previously skipped simple unconditional `commands` now run on every push, so expect
new failures or extra work on empty pushes where such commands exist.
The shared remote launcher cache uses native Lefthook 2.3.3 ref encoding: each `-` in a ref becomes `--`, so
`test-ref` uses `devbase-test--ref`; `main`, `0.2.0` and full 40/64-character SHA refs keep their existing paths.
Unsupported refs fail before shared writes, unrelated legacy paths stay untouched, and setup, native `lefthook dump`,
`dev:hook-check` and `dev:staged` verify the native key.
The cached launcher calls `task --offline dev:staged`. See [Recovery](../how-to/update-base.md).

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
mismatched target/digest, a declared variable without native Task checksum, or missing/mismatched
raw-SHA Lefthook ref fails non-zero before candidate execution and without project writes. Old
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

The license pack CLI evaluates dependency licenses offline. It uses:

- the pack's canonical policy table, default `license-policy.toml` beside the pack script;
- `--policy PATH` to select an alternate table;
- project `[license.policy]` overrides and exceptions from `.devbase/config.toml`.

Project and `--policy` table `allow` arrays reject the reserved `UNKNOWN` marker, including whitespace-padded forms,
before scanning and name the invalid field. Custom tables keep `schema_version = 1`.

It writes no project files and makes no network requests.

Text output is deterministic and sorted by package identity. It includes `ALLOWED`, `DENIED`, `UNKNOWN` or `EXCEPTION`
decisions, package identity, license expression, tier, and optional selected branch or reason.

JSON output has `schema_version = 1`, `ok`, `no_manifest` and a `findings` array.

Unsupported root manifests fail closed with exit `1`. These include `bun.lock`, `bun.lockb`, `deno.lock`,
`composer.json`, `composer.lock`, `Gemfile`, `Gemfile.lock`, `Package.resolved`, `mix.lock`, `go.work` and
`package.json` without a supported JavaScript lockfile.

- In text mode, the CLI prints
  `unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet` per sorted file.
- In JSON mode, it prints `schema_version = 1`, `ok = false`, `no_manifest = false`,
  `error = "unsupported dependency manifests"`, `unsupported_manifests = [...]`, `findings = []`.

The clean no-manifest path (`OK no dependency manifests found`, or JSON `ok = true`, `no_manifest = true`,
`findings = []`, exit `0`) applies only when no recognized and no unsupported manifests exist.

Recognized manifests yielding zero packages stay clean for dependency-free manifests (`OK no dependency packages found`,
exit `0`). They fail closed for manifests that declare dependencies:

- text prints
  `dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies`;
- JSON prints `schema_version = 1`, `ok = false`, `no_manifest = false`, `error = "dependency inventory is empty"`,
  `inventory_manifests = [...]`, `findings = []`, exit `1`.

Offline prerequisites:

- Trivy (`trivy = "0.77.0"`, upstream mise backend `aqua:aquasecurity/trivy`) for Node `package-lock.json` inventory;
- Python `.venv` dist-info (`uv sync` when missing);
- Rust `cargo metadata --offline` or registry cache (`cargo fetch --locked` when missing).

Missing metadata does not affect commit or `fast`. It fails `pre-push`/`full` with an explicit prerequisite and never
reports a false green. Missing, non-SPDX or unlisted metadata is `UNKNOWN` fail-closed. See
[License policy](license-policy.md).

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
Engine commands operate on a supplied checkout without fetching `base_source`. Hooks run offline with tool-managed remote
include caches.

Local self-hosted DevBase keeps `source = "."` and resolves `base_source` from its local checkout offline. See
[CI reference](ci.md).

## Exit codes

`0` means success, clean check or compliant license check. This includes clean no-manifest and dependency-free manifest
paths.

Non-zero means:

- validation failed, drift or stale/outdated base provenance or fingerprint mismatch was reported;
- a conflict blocked sync;
- a measured task failed;
- the license check found policy violations or `UNKNOWN`;
- unsupported dependency manifests or empty dependency inventory for declaring manifests;
- invalid config or policy;
- a scanner error;
- a missing `uv sync`/`cargo fetch` prerequisite.

`task dev:sync -- --dry-run` must not change files. See [Gates](gates.md), [License policy](license-policy.md),
[Manifest](manifest.md) and [Manage drift](../how-to/manage-drift.md).
