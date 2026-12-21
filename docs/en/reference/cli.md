# CLI

**Language:** English | [Русский](../../ru/reference/cli.md)

Consumers adopt a project through:

- the remote Taskfile include
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- the remote lefthook `remotes` config (`configs: [remote/lefthook.yml]`);
- `task dev:setup`.

No local DevBase checkout, symlink or `source` path is required.

After setup a consuming project runs its synced copy of the standard-library tool:

```text
python3 .devbase/devbase.py setup|sync|check|measure|gates [--project DIR] [--devbase DIR] [--remote]
```

The license policy CLI lives in the separate license pack, not in `.devbase/devbase.py`:

```text
python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]
```

## Arguments and base acquisition

`--project DIR` defaults to the current directory.

Remote `dev:setup`/`dev:sync`/`dev:check` fetch the selected ref into a temporary directory or tool cache and pass
`--devbase <checkout>` with `--remote`.

- The default ref is `main`.
- Release tags become normal after a release.
- A full commit SHA is optional.
- `DEVBASE_SOURCE` is an optional remote-task override for offline tests, fixtures and DevBase development. It is
  never a required project setting.

For `.devbase/devbase.py`, `--devbase DIR` or `DEVBASE_HOME` overrides the optional `[devbase] source` with a supplied
local or CI base checkout.

The engine operates on a supplied checkout and does not fetch `base_source` or configuration itself. Hooks run offline
against local config, and remote includes use tool-managed caches.

The license pack CLI has no `--devbase` option. It accepts:

- `--project DIR` (default current directory);
- `--policy PATH` (default `license-policy.toml` beside the pack script);
- `--format text|json`.

`dev:setup`, `dev:sync`, `dev:check`, `dev:gates` and `dev:measure` are managed Taskfile tasks. Arguments after `--` are
forwarded through Task's `CLI_ARGS`.

The `dev:check-core-license-policy` task invokes the license pack CLI
`python3 .devbase/packs/licenses/license_policy.py licenses --project .` in the `pre-push` and `full` tiers only. It is
not in `fast` and has no `pre-commit` hook.

Selected `ci.actionlint`/`ci.zizmor` components add generated `dev:check-ci-actionlint` and
`dev:check-ci-zizmor` tasks to `fast` and `full`, with exact command contracts from `stacks/ci/checks.toml`.

## Commands

### `setup`

Missing gates are seeded from selected checks. Setup validates existing mappings without rewriting them.
`dev:fast`, `dev:pre-push` and `dev:full` execute mapped tasks through Task. A project can override the
short aliases. The include URL supplies the ref. Tag and SHA checks use strict checkout comparison.
With `CI` and `DEVBASE_SOURCE` set, check and sync use the supplied checkout in strict pinned mode.

`setup` creates a default `.devbase/config.toml` when it is missing and runs sync. Remote `task dev:setup` fetches the
selected ref temporarily and passes `--remote`, so fresh projects need no pre-existing DevBase checkout, symlink or
`source` path.

### `sync [--dry-run] [--resolve overwrite]`

`sync` resolves the effective component selection. It rejects destination collisions, for example `node` with
`typescript` on `.oxlintrc.json`/`.oxfmtrc.json`, fail-closed before writes. The error names the destination and both
components.

It renders only selected components' templates and hook snippets. It generates only selected components'
`dev:check-<profile>-<id>` tasks in `.devbase/taskfile.yml`, writes only managed destinations, and records provenance in
`.devbase/manifest.json`.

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

An explicit `task dev:sync`, including the remote task that acquires the selected ref, is the reviewed update flow for
changed base content. It writes the updated managed files plus new `base_source`/`base_fingerprint`/`base_revision`
provenance.

Pinned CI sync (`--devbase <checkout>` without remote semantics) fails closed before writes on fingerprint or
`base_source.commit` mismatch. It requires a clean no-op state. Any managed-file drift, planned change or manifest change
fails before writes. Run `dev:check`, fix drift and use the explicit local or update flow instead of auto-sync.

### `check`

`check` resolves the supplied base checkout (`source`, `--devbase DIR`, `DEVBASE_HOME` or a remote task's temporary
fetch).

Without remote semantics, it recomputes `base_fingerprint` before reporting. It fails closed on mismatch with recorded
and current fingerprints before any write or `OK`. It reports fail-closed:

- missing or modified managed files;
- gate mapping errors;
- outdated or malformed manifest provenance;
- stale base content (`STALE_BASE`/`OUTDATED`).

It exits non-zero without changing files.

With `--remote`, a newer upstream `main` commit is normal and does not fail the check by itself. Modified or missing
managed files, gate errors, and malformed or outdated manifests still fail closed.

`check` reports `STALE_BASE recorded <recorded> current <current>` when recorded and current `base_fingerprint`
differ. A different `base_revision` alone is not stale.

Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are read as outdated and require
explicit sync; unknown or unsupported versions fail closed naming the manifest path and version.

An offline manifest-only check without the base checkout is rejected because it cannot detect base drift or recompute the
fingerprint.

`check` also validates `.devbase/gates.toml` and compares `mise.toml` pins with `core/tools.toml`. It reports tool version
drift, including qualified keys, as a non-fatal warning that never rewrites `mise.toml`.

### `measure`

`measure` runs the tier mapping and prints machine-readable JSON with each tier's total duration and each task's
duration. It does not change source files.

### `gates`

`gates` validates `.devbase/gates.toml` (`required`, `fast`, `pre-push`, `full` and `[profile_checks]`).

It rejects mappings that:

- drop a required check;
- omit a required check from `full`;
- fail to map a required check of a selected component;
- map a profile check to a task missing from `full`.

### `licenses` (license pack CLI only)

The license pack CLI evaluates dependency licenses offline. It uses:

- the pack's canonical policy table, default `license-policy.toml` beside the pack script;
- `--policy PATH` to select an alternate table;
- project `[license.policy]` overrides and exceptions from `.devbase/config.toml`.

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
request), never auto-sync.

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
