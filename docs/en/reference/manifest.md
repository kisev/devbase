# Manifest

**Language:** English | [Русский](../../ru/reference/manifest.md)

`task dev:sync` writes `.devbase/manifest.json` and commits with the managed files. Never hand-edit it. The manifest is
the managed boundary and provenance record.

## Schema version 3

```json
{
  "schema_version": 3,
  "base_source": {
    "url": "https://github.com/kisev/devbase.git",
    "commit": "<full 40-char lowercase commit SHA>"
  },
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

- `schema_version = 3` is required for content-based provenance with a pinned base source.
- `base_source` is the canonical public source record: `url` defaults to the public HTTPS repository URL
  `https://github.com/kisev/devbase.git` (no token or credentials are stored); `commit` is the full
  40-character lowercase hexadecimal commit SHA of the DevBase checkout used for sync (SHA-256 repositories use the
  full 64-character lowercase commit SHA). Tags or branches MAY be
  resolved to a full commit at sync time (for example `git rev-parse <tag>^{commit}`), but only the resolved full
  commit is written; moving refs MUST NOT be stored.
- `components` records the effective selected component list after resolving presets, `components` and
  `exclude_components`.
- `profiles` records the selected profile presets; `files` records every managed destination, its source template or
  script, profile, tool and rendered content hash. Selected license components also record their managed license pack
  files under `.devbase/packs/licenses/` (`license_policy.py` and `license-policy.toml`) as managed destinations; the
  pack source `packs/licenses/LICENSE.tmpl` renders the root `LICENSE` managed destination and is not copied under
  `.devbase/packs/licenses/`.
- `base_fingerprint` is a deterministic content hash of the selected base inputs: template and script sources, selected
  hook snippets, selected `stacks/<profile>/checks.toml` contracts, selected license pack sources and policy table
  (`packs/licenses/`), and `core/tools.toml`.
- `base_revision` is the git HEAD of the DevBase source at sync time and is diagnostic metadata only. Advancing git HEAD
  without changing base content does not change `base_fingerprint` and does not make a project stale.

## Schema compatibility and explicit upgrade

- New manifests use `schema_version = 3`. Legacy `schema_version = 1` and `schema_version = 2` manifests without
  `base_source` are read explicitly as outdated for schema/base source and require an explicit local `task dev:sync`
  to upgrade; `dev:check` reports the outdated manifest fail-closed without writes and does not silently rewrite it.
- Unknown or unsupported manifest schema versions fail closed with a clear error naming the manifest path and version.

## Fingerprint verification and updates

Before reporting `check` or `sync` results, the engine resolves the supplied local base checkout (`source` or
`--devbase DIR`), validates the source commit, recomputes `base_fingerprint` from the selected base inputs in that
checkout, and compares it with the manifest. `dev:check` reports `STALE_BASE recorded <recorded> current <current>`
with recorded and current fingerprints and outdated provenance fail-closed, exits non-zero and never writes files. A
local explicit `task dev:sync` (without `--devbase`) is the reviewed update flow: after `--dry-run` review it writes
the updated managed files, the new `base_source`/`base_fingerprint`/`base_revision` provenance and `.devbase/manifest.json`
in one reviewable diff.
Pinned CI sync (`--devbase <checkout>`) fails closed before writes on fingerprint or `base_source.commit` mismatch and
requires a clean no-op state: any managed-file drift, planned create/update/remove or manifest change fails before
writing, so CI runs `dev:check`, fixes drift and uses the explicit local/update flow instead of auto-sync. A self-source
commit with unchanged content leaves `dev:sync` a no-op and `dev:check` clean.

Local self-hosted DevBase keeps `source = "."`; its local checkout supplies the exact stored `base_source.commit` and
the content fingerprint. Uncommitted local content is represented by `base_fingerprint` while `base_source.commit`
remains the exact HEAD, and a commit that changes only `HEAD` with unchanged content does not create `STALE_BASE`. The
engine and hooks never fetch `base_source` or any configuration over the network.

An offline manifest-only check that validates the manifest without a local base checkout is rejected because it cannot
detect base drift or recompute the fingerprint; verification always needs the supplied local/CI checkout.

## CI source checkout contract

The optional `ci` profile's `ci.github` component materializes the composite action
`.github/actions/devbase-setup/action.yml`, which consumes this contract for its public HTTPS setup: with no token or
secret it validates `base_source.url == "https://github.com/kisev/devbase.git"` and a full 40-character lowercase
`base_source.commit` (64-character for SHA-256 repositories), checks out exactly that commit (never a branch or moving
tag) into a cache/temp directory keyed by URL and commit, verifies it, and passes the directory as
`--devbase <checkout>` to `dev:check` and `dev:sync`. CI setup fails closed on missing/legacy/malformed provenance,
checked-out commit mismatch or recomputed fingerprint mismatch. In CI, `sync` is permitted only in a clean no-op state
that prints `No changes`, where the commit and recomputed fingerprint match the manifest and no managed-file drift or
manifest change is pending; any mismatch, drift or manifest change fails before writes and requires the explicit
reviewed update flow (local sync or a dedicated update pull request), never auto-sync. Selected `ci.github` managed
workflow/action destinations are recorded under `files`; project-owned `.github/workflows/ci.yml` is never managed. No
network fetch occurs in `pre-commit`/`pre-push` hooks or engine commands; only the CI setup step checks out the base
source.

See [Update the base content](../how-to/update-base.md), [Configuration](config.md), [CLI](cli.md),
[CI reference](ci.md) and [Architecture](../explanation/architecture.md).
