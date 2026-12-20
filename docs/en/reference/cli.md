# CLI

**Language:** English | [Русский](../../ru/reference/cli.md)

After bootstrap a consuming project runs its synced copy of the standard-library tool:

```text
python3 .devbase/devbase.py sync|check|measure|gates [--project DIR] [--devbase DIR]
```

The license policy CLI lives in the separate license pack, not in `.devbase/devbase.py`:

```text
python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]
```

Bootstrap uses the local checkout source script once: `python3 ../devbase/scripts/devbase.py sync --project .`.
`--project DIR` defaults to the current directory. For `.devbase/devbase.py`, `--devbase DIR` overrides
`[devbase] source` with a supplied local/CI base checkout and is not needed when the config points at the local
checkout. The license pack CLI has no `--devbase` option: it accepts `--project DIR` (default current directory),
`--policy PATH` (default `license-policy.toml` beside the pack script) and `--format text|json`. The engine and hooks
never fetch `base_source` or configuration over the network. `dev:sync`, `dev:check` and `dev:measure` are managed
Taskfile tasks;
arguments
after `--` are forwarded through Task's `CLI_ARGS`. `dev:check-core-license-policy` invokes the license pack CLI
`python3 .devbase/packs/licenses/license_policy.py licenses --project .` in the `pre-push` and `full` tiers only (not
`fast`, with no `pre-commit` hook). Selected `ci.actionlint`/`ci.zizmor` components add generated
`dev:check-ci-actionlint` and `dev:check-ci-zizmor` tasks to `fast` and `full`, with exact command contracts from
`stacks/ci/checks.toml`.

## Commands

- `sync [--dry-run] [--resolve overwrite]` resolves the effective component selection, rejects destination collisions
  (for example `node` with `typescript` on `.oxlintrc.json`/`.oxfmtrc.json`) fail-closed before writes with an error
  naming the destination and both components, renders only selected components' templates and hook snippets, generates only
  selected components' `dev:check-<profile>-<id>` tasks in `.devbase/taskfile.yml`, writes only managed destinations and
  records provenance in `.devbase/manifest.json`.
  `schema_version = 3` records selected `components`, `base_source` (`url = "https://github.com/kisev/devbase.git"`
  and a full 40-character lowercase `commit`, or 64-character for SHA-256 repositories, resolved at sync time; moving
  refs (tags or branches) are never stored),
  content-based `base_fingerprint` and diagnostic `base_revision`. Repeated sync with unchanged inputs is a no-op.
  `--dry-run` prints planned creates/updates/removals and writes nothing. Resolve a destination collision by selecting
  one profile or excluding the conflicting component with `exclude_components`. If a managed file was edited locally, sync
  refuses to overwrite it and names the conflict; `--resolve overwrite` explicitly replaces it without touching
  project-owned files. A local explicit `task dev:sync` (without `--devbase`) is the reviewed update flow for changed
  base content and writes the updated managed files plus new
  `base_source`/`base_fingerprint`/`base_revision` provenance.
  Pinned CI sync (`--devbase <checkout>`) fails closed before writes on fingerprint or `base_source.commit` mismatch and
  requires a clean no-op state: any managed-file drift, planned change or manifest change fails before writes; run
  `dev:check`, fix drift and use the explicit local/update flow instead of auto-sync.
- `check` recomputes `base_fingerprint` from the supplied local/CI base checkout before reporting and fails closed on
  mismatch with the recorded and current fingerprints before any write or `OK`; it reports missing or modified managed
  files, gate mapping errors, outdated/malformed manifest provenance and stale base content (`STALE_BASE`/`OUTDATED`)
  fail-closed, exiting non-zero without changing files. It reports `STALE_BASE recorded <recorded> current <current>`
  when the recorded and current `base_fingerprint` differ; a different `base_revision` alone is not stale. Legacy
  `schema_version = 1` and `schema_version = 2` manifests without `base_source` are read as outdated requiring explicit
  local sync, and unknown or unsupported versions fail closed naming the manifest path and version. An offline
  manifest-only check without the base checkout is rejected because it cannot detect base drift or recompute the
  fingerprint. `check` also validates `.devbase/gates.toml` and compares `mise.toml` pins with `core/tools.toml`,
  reporting tool version drift (including qualified keys) as a non-fatal warning that never rewrites `mise.toml`.
- `measure` runs the tier mapping and prints machine-readable JSON with each tier's total duration and each task's
  duration without changing source files.
- `gates` validates `.devbase/gates.toml` (`required`, `fast`, `pre-push`, `full` and `[profile_checks]`); it rejects
  mappings that drop a required check, omit a required check from `full`, fail to map a required check of a selected
  component, or map a profile check to a task missing from `full`.
- `licenses [--project DIR] [--policy PATH] [--format text|json]` (license pack CLI only) evaluates dependency
  licenses offline against the pack's canonical policy table (default `license-policy.toml` beside the pack script;
  `--policy PATH` selects an alternate table), project `[license.policy]` overrides and exceptions read from
  `.devbase/config.toml`. It writes no project files and makes no network requests. Text output is deterministic and
  sorted by package identity with `ALLOWED`, `DENIED`, `UNKNOWN` or `EXCEPTION` decisions, package identity, license
  expression, tier and optional selected branch/reason; JSON output has `schema_version = 1`, `ok`, `no_manifest` and a
  `findings` array. Unsupported root manifests (`bun.lock`, `bun.lockb`, `deno.lock`, `composer.json`, `composer.lock`,
  `Gemfile`, `Gemfile.lock`, `Package.resolved`, `mix.lock`, `go.work`, and `package.json` without a supported
  JavaScript lockfile) fail closed with exit `1`: text mode prints
  `unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet` per sorted file, and JSON
  mode prints `schema_version = 1`, `ok = false`, `no_manifest = false`, `error = "unsupported dependency manifests"`,
  `unsupported_manifests = [...]`, `findings = []`. The clean no-manifest path (`OK no dependency manifests found` or
  JSON `ok = true`, `no_manifest = true`, `findings = []`, exit `0`) applies only when no recognized and no unsupported
  manifests exist. Recognized manifests yielding zero packages stay clean for dependency-free manifests
  (`OK no dependency packages found`, exit `0`) but fail closed for manifests that declare dependencies: text prints
  `dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies`, JSON prints
  `schema_version = 1`, `ok = false`, `no_manifest = false`, `error = "dependency inventory is empty"`,
  `inventory_manifests = [...]`, `findings = []`, exit `1`. Offline prerequisites: Trivy (`trivy = "0.77.0"`, upstream
  mise backend `aqua:aquasecurity/trivy`) for Node `package-lock.json` inventory, Python `.venv` dist-info (`uv sync`
  when missing) and Rust `cargo metadata --offline` or registry cache (`cargo fetch --locked` when missing). Missing
  metadata does not affect commit or `fast`; it fails `pre-push`/`full` with an explicit prerequisite and never reports
  a false green. Missing/non-SPDX/unlisted metadata is `UNKNOWN` fail-closed. See
  [License policy](license-policy.md).

## CI source checkout contract

The optional `ci` profile's `ci.github` component materializes the composite action
`.github/actions/devbase-setup/action.yml`, which resolves the public HTTPS `base_source.url` with no token or secret,
checks out the exact full `base_source.commit` (never a branch or moving tag) into a cache/temp directory keyed by URL
and commit, verifies that commit, and passes `--devbase <checkout>` to `dev:check` and `dev:sync`. CI setup fails closed
on commit or fingerprint mismatch. In CI, `sync` is permitted only in a clean no-op state that prints `No changes`, where
the checked-out commit and recomputed fingerprint match the manifest and no managed-file drift or manifest change is
pending; any mismatch or drift fails closed before writes and requires the explicit reviewed update flow (local sync or
a dedicated update pull request), never auto-sync. Project-owned `.github/workflows/ci.yml` and its triggers are never
created or managed by sync; managed `.github/workflows/devbase-*.yml` and `.github/actions/devbase-setup/action.yml` are
never hand-edited. Local self-hosted DevBase keeps `source = "."` and resolves `base_source` from its local checkout
offline. See [CI reference](ci.md).

## Exit codes

`0` means success, clean check or compliant license check (including clean no-manifest and dependency-free manifest
paths); non-zero means validation failed, drift, stale/outdated base provenance or fingerprint mismatch was reported, a
conflict blocked sync, a measured task failed, or the license check found policy violations/`UNKNOWN`, unsupported
dependency manifests, empty dependency inventory for declaring manifests, invalid config/policy, a scanner error or a
missing `uv sync`/`cargo fetch` prerequisite. `task dev:sync -- --dry-run` must not change files. See [Gates](gates.md),
[License policy](license-policy.md), [Manifest](manifest.md) and [Manage drift](../how-to/manage-drift.md).
