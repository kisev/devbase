# Manifest

**Language:** English | [Русский](../../ru/reference/manifest.md)

Review `.devbase/manifest.json` with the managed files after `task dev:sync`. Never hand-edit it.

The manifest is the managed boundary and provenance record.

## Schema version 3

```json
{
  "schema_version": 3,
  "base_source": {
    "url": "https://github.com/kisev/devbase.git",
    "commit": "<full 40-char lowercase commit SHA>"
  },
  "runtime_sha256": "<64 lowercase hexadecimal digits>",
  "config_fingerprint": "<normalized config hash>",
  "check_keys": ["core.sync-check", "core.lefthook-validate", "core.license-policy"],
  "base_fingerprint": "<content fingerprint over selected base inputs>",
  "base_revision": "<diagnostic git HEAD>",
  "profiles": ["core"],
  "components": [
    "core.sync",
    "core.taskfile",
    "core.lefthook",
    "core.editorconfig",
    "core.license",
    "core.license-policy"
  ],
  "files": {
    ".editorconfig": {
      "source": "stacks/core/files/.editorconfig.tmpl",
      "profile": "core",
      "tool": "editorconfig",
      "sha256": "<rendered content hash>"
    }
  }
}
```

Fields:

- `schema_version = 3` is required for content-based provenance with a pinned base source.
- `base_source` is the canonical public source record.
  - `url` defaults to the public HTTPS repository URL `https://github.com/kisev/devbase.git`. No token or credentials are
    stored.
  - `commit` is the full 40-character lowercase hexadecimal commit SHA of the DevBase checkout used for sync. SHA-256
    repositories use the full 64-character lowercase commit SHA.
  - Tags or branches MAY be resolved to a full commit at sync time (for example `git rev-parse <tag>^{commit}`). Only
    the resolved full commit is written and moving refs MUST NOT be stored.
- `components` records the effective selected component list after resolving presets, `components` and
  `exclude_components`.
- `profiles` records the selected profile presets.
- `files` records every managed destination, its source template or script, profile, tool and rendered content hash.
- `base_fingerprint` is a deterministic content hash of selected base inputs:
  - template and script sources;
  - selected hook snippets;
  - selected `stacks/<profile>/checks.toml` contracts;
  - selected audit adapter and license template inputs (`packs/licenses/`);
  - `core/tools.toml`.
- `base_revision` is the git HEAD of the DevBase source at sync time. It is diagnostic metadata only. Advancing git HEAD
  without changing base content does not change `base_fingerprint` and does not make a project stale.

`runtime_sha256` binds the exact commit to sorted paths and hashes of the verified inputs, including both
remote entrypoints, engine, hook adapter, selected templates, checks, tools and pack files. It contains
64 lowercase hexadecimal digits. Schema 3 without this field is outdated.
The selected `license_policy.py` stays in the verified external runtime. Its retired policy table is excluded.
`packs/licenses/LICENSE.tmpl` renders the root `LICENSE` and is not copied under `.devbase/`.

## Schema compatibility and explicit upgrade

- New manifests use `schema_version = 3`.
- Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are read explicitly as outdated
  for schema and base source. They require an explicit local `task dev:sync` to upgrade.
- `dev:check` reports the outdated manifest fail-closed without writes and does not silently rewrite it.
- Unknown or unsupported manifest schema versions fail closed with a clear error naming the manifest path and version.

## Fingerprint verification and updates

### Remote adoption

Consumers adopt DevBase with:

- the remote Taskfile include
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- the remote lefthook `remotes` entry (`configs: [remote/lefthook.yml]`);
- `task dev:setup`.

This requires no local DevBase checkout, symlink or `source` path.

`task dev:setup` initializes new projects and restores `base_source.commit` on existing clones.
It installs the offline Git hook. Only `task dev:sync` updates the locked runtime.
The engine uses verified local inputs and does not fetch `base_source` itself.
CI sets `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` before loading Task.

- The default ref is `main`.
- Release tags become normal after a release.
- A full commit SHA is optional.

### Check and sync behavior

`task --offline dev:check` recomputes `base_fingerprint`, the effective checks and expected files from
verified inputs. A newer `main` has no effect until `task dev:sync`. Drift or invalid evidence fails closed.

`config_fingerprint` covers normalized settings. `check_keys` records selected checks. A mismatch can produce
`STALE_BASE recorded <recorded> current <current>` with recorded and current fingerprints. Outdated provenance also fails
closed. The command exits non-zero and never writes files.

An explicit `task dev:sync`, after `--dry-run` review, is the reviewed update flow. It writes the updated managed files,
the new `base_source`/`base_fingerprint`/`base_revision` provenance, and `.devbase/manifest.json` in one reviewable
diff.

Pinned CI sync (`--devbase <checkout>` without remote semantics) fails closed before writes on fingerprint or
`base_source.commit` mismatch. It requires a clean no-op state:

- any managed-file drift;
- any planned create, update, or remove;
- any manifest change;

all fail before writing. CI runs `dev:check`, fixes drift and uses the explicit local or update flow instead of
auto-sync.

A self-source commit with unchanged content leaves `dev:sync` a no-op and `dev:check` clean.

### Local self-hosted DevBase

Local self-hosted DevBase keeps `source = "."`. Its local checkout supplies the exact stored `base_source.commit` and
the content fingerprint.

Uncommitted local content is represented by `base_fingerprint` while `base_source.commit` remains the exact HEAD. A
commit that changes only `HEAD` with unchanged content does not create `STALE_BASE`.

An offline manifest-only check cannot detect base drift. Verification requires the runtime or verified source.

## CI source checkout contract

The optional `ci` profile's `ci.github` component materializes the composite action
`.github/actions/devbase-setup/action.yml`. That action consumes this contract for public HTTPS setup.

With no token or secret, it:

- validates `base_source.url == "https://github.com/kisev/devbase.git"`;
- validates a full 40-character lowercase `base_source.commit` (64-character for SHA-256 repositories);
- checks out exactly that commit, never a branch or moving tag, into a cache/temp directory keyed by URL and commit;
- verifies the checkout;
- passes the directory as `--devbase <checkout>` to `dev:check` and `dev:sync`.

CI setup fails closed on missing, legacy, or malformed provenance, checked-out commit mismatch, or recomputed fingerprint
mismatch. A `CI=true` DevBase task or direct engine invocation additionally requires the matching local
`DEVBASE_SOURCE`/`DEVBASE_TASKFILE` pair and fails before source acquisition, runtime reads or writes when it is
missing, incomplete or mismatched; direct operations also require matching `--devbase`, reject `--remote` and refuse
`setup`, while Task include loading and project tasks that do not invoke DevBase stay separate.

In CI, `sync` is permitted only in a clean no-op state that prints `No changes`. The commit and recomputed fingerprint
must match the manifest, and no managed-file drift or manifest change may be pending. Any mismatch, drift, or manifest
change fails before writes and requires the explicit reviewed update flow (local sync or a dedicated update pull
request), never auto-sync.

Selected `ci.github` managed workflow and action destinations are recorded under `files`. Project-owned
`.github/workflows/ci.yml` is never managed.

In CI the setup step is the only base-source checkout. Locally remote setup tasks acquire the selected ref explicitly.
Engine commands operate on a supplied checkout without fetching `base_source`. Hooks run offline against local config
with tool-managed remote include caches.

See [Update the base content](../how-to/update-base.md), [Configuration](config.md), [CLI](cli.md),
[CI reference](ci.md) and [Architecture](../explanation/architecture.md).
