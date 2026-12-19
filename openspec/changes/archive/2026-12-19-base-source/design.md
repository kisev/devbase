# Design

## Context

The foundation manifest uses `schema_version = 2`, selected `components`, per-destination hashes, content-based
`base_fingerprint` and diagnostic `base_revision`. It does not record the canonical public repository URL and exact
commit that a project or CI can check out reproducibly. Adding `base_source` must preserve content-fingerprint
semantics, keep hooks and the engine offline, refuse moving refs, make `dev:check` report stale/outdated content without
writes, make local explicit `dev:sync` the reviewed update flow, make pinned CI sync fail closed on mismatch or planned
drift, and give the later CI pack a precise setup contract without putting optional CI/security/bootstrap packs into core.

## Decisions

### D1. Manifest shape and `base_source` record

Manifests gain a pinned source record alongside existing provenance fields:

```json
{
  "schema_version": 3,
  "base_source": {
    "url": "https://github.com/kisev/devbase.git",
    "commit": "<full 40- or 64-character lowercase hexadecimal commit SHA>"
  },
  "base_fingerprint": "<content fingerprint over selected base inputs>",
  "base_revision": "<diagnostic git HEAD>",
  "components": ["..."],
  "files": {}
}
```

- `base_source.url` is the canonical public HTTPS repository URL
  `https://github.com/kisev/devbase.git` by default. It contains no credentials or tokens; the operator chose public
  HTTPS so CI setup needs no token.
- `base_source.commit` MUST be a full 40- or 64-character commit SHA. Tags or branches MAY be resolved to a full
  commit at sync time (for example `git rev-parse <tag>^{commit}`), but only the resolved full commit is written;
  moving refs MUST NOT be stored.
- `base_fingerprint` remains the authoritative content hash over selected base inputs (templates, scripts, components,
  selected checks/hooks, tool metadata and selected license pack files). `base_revision` remains diagnostic git HEAD
  only and MUST NOT drive stale checks by itself.
- `components` and per-file hashes remain unchanged in shape. The manifest remains a project-reviewable file written
  only by explicit `sync`.

Schema handling and backward compatibility:

- New manifests use `schema_version = 3`.
- Loaders MUST accept legacy `schema_version = 1` and `2` manifests (without `base_source`) as outdated: `dev:check`
  reports them as outdated schema/base source and requires explicit local `dev:sync` to upgrade, not silently treated as
  current or rewritten during `check`.
- Only unknown/unsupported schema versions (not `1`, `2` or `3`) fail closed, with a clear error naming the manifest
  path and version.
- Documentation explains the v1/v2-to-v3 upgrade path and the explicit `task dev:sync` review flow.

### D2. Source resolution, fingerprint recomputation and fail-closed gating

The engine never fetches network. It operates on a local base checkout supplied by project `source` (for self-hosted
DevBase, `source = "."`) or by the CI setup's `--devbase <checkout>` override.

Before any `check` or `sync` result is reported:

1. Resolve the local base checkout path and verify it exists.
2. Resolve the source commit: use the checkout's full git commit SHA for new sync writes; validate that any recorded
   `base_source.commit` is a full 40- or 64-character hexadecimal SHA and matches the checked-out commit when
   verifying a pinned checkout.
3. Recompute `base_fingerprint` from the selected base inputs in that checkout using the existing deterministic
   algorithm.
4. Compare it with the manifest recorded fingerprint. `dev:check` reports `STALE_BASE`/outdated with recorded and current
   fingerprints and MUST NOT write project files. Local explicit `dev:sync` is the reviewed update flow and writes the
   new provenance and managed diff when local base content changed, subject to normal local-edit conflict protection.
   Pinned CI check/sync fails closed on mismatch before writes as described below.

Sync gating:

- **Local explicit sync**: `task dev:sync` writes the new `base_source`, fingerprint, managed files and manifest in one
  reviewable project diff, including when local base content changed. Changing `base_source.commit` or content requires
  this explicit sync.
- **Pinned CI check and sync**: CI setup checks out `base_source.commit` and passes `--devbase <checkout>` to
  `dev:check`/`dev:sync`. Pinned `dev:sync` fails closed before writes on fingerprint mismatch, `base_source.commit`
  mismatch, or any planned file or manifest change (create/update/remove/conflict). CI sync is permitted only when the
  checkout's recomputed fingerprint and commit match the manifest and the working tree/manifest already require no
  changes (clean no-op state). Otherwise CI MUST fail closed and use an explicit reviewed update flow (local or
  dedicated update job/PR); CI must not auto-sync unverified base changes.
- **Offline manifest-only check**: a mode that validates only the manifest without a local base checkout/fingerprint
  recomputation is rejected because it cannot detect base drift or verify the content fingerprint.

Local self-hosted DevBase keeps `source = "."` in `.devbase/config.toml`; its local checkout supplies both files and
the exact commit recorded in `base_source`, and `dev:check`/`dev:sync` remain offline and content-fingerprint driven.
Uncommitted local content is represented by the fingerprint while `base_source.commit` remains the exact HEAD; a
commit that changes only `HEAD` with unchanged content does not create `STALE_BASE`.

### D3. CI composite/setup contract

The later optional CI pack MUST provide a composite/setup action or setup step that resolves `base_source` without
network fetch in hooks:

- reads `base_source.url` and `base_source.commit` from the project manifest/config contract; validates the URL is
  public HTTPS `https://github.com/kisev/devbase.git` and commit is full 40- or 64-char SHA; uses no token/secret;
- checks out exactly `base_source.commit` (never a branch or moving tag) into a cache/temp directory keyed by URL and
  commit;
- exposes that directory as the base checkout and invokes `dev:check` and `dev:sync` with `--devbase <checkout>` so
  the engine recomputes the fingerprint from the exact checkout;
- fails closed if the checkout commit differs, the fingerprint mismatches, or any file or manifest change would be
  required; pinned CI sync MUST be a clean no-op and never write in CI. No network fetch occurs in
  `pre-commit`/`pre-push` hooks or engine commands.

Base-source defines and tests this contract with a local git-checkout fixture so the follow-up CI pack can consume it
without re-specifying engine semantics. The CI pack itself (workflows, composite action packaging) remains a separate
optional pack/change after base-source.

### D4. Rejected alternatives

- **Manifest-only offline check**: cheap, but cannot detect base drift or recompute the content fingerprint from actual
  base inputs; a stale or tampered manifest could report green. Rejected.
- **Fetching `base_source` inside `dev:check`, `dev:sync` or hooks**: breaks offline hook/sync guarantees and adds
  auth/network non-determinism. Resolution belongs to CI setup or caller-provided local checkout only. Rejected.
- **Storing a moving branch or tag in the manifest**: changes meaning over time and defeats reproducibility unless
  resolved to a full commit; moving refs MUST NOT be stored. Rejected.
- **Automatic CI sync on fingerprint mismatch**: would hide unreviewed base updates in a generated diff. Rejected;
  explicit update flow only.
- **Private/token-based source in this change**: operator chose public HTTPS `https://github.com/kisev/devbase.git`
  without token to keep CI setup simple; private-auth support can be a later explicit change. Rejected here.
- **Putting optional packs (CI, security, Go/TypeScript/Python/Rust test tools, VitePress, bootstrap, Tauri,
  `npx skills`) in core**: expands core beyond the generic sync/check/manifest/components/gates/render contract.
  Optional packs stay separate changes after license-policy and base-source.

### D5. Tests, documentation and baseline plan

- Engine/manifest tests: schema v3 shape, legacy v1/v2 backward-compatible outdated and explicit-upgrade handling,
  unsupported version failure, full 40- or 64-char commit validation, tag-to-full-commit resolution at sync time,
  moving-ref rejection, `dev:check` reporting `STALE_BASE`/outdated without writes, local explicit sync reviewed update,
  pinned CI check/sync fail-closed on fingerprint/commit mismatch and any planned drift/no-op violation, local
  self-hosted `source = "."` behavior, offline manifest-only check rejection, and hooks never fetching network.
- CI setup contract fixture: local git repository with exact commit checkout into cache/temp, public HTTPS URL no token,
  `--devbase` passed to `dev:check`/`dev:sync`, pinned check/sync fail-closed on mismatch or planned drift, and clean
  no-op sync success. The optional CI pack later materializes the composite/setup artifact against this contract.
- Documentation updates in both locales: `docs/en/` and `docs/ru/` manifest, config, CLI, adoption/how-to, dogfood and
  governance pages with language-switch links and matching runnable examples; `tests/test_docs_examples.py` needles
  cover `base_source`, full commit SHA, no moving refs, local `source = "."`, CI public HTTPS setup, check stale reporting
  without writes, local explicit update flow, and pinned CI fail-closed gating.
- Baselines: record exact commands, exit codes and durations for manifest/loader/CLI/check/sync tests, local
  self-hosted sync/check, tag resolution, check mismatch without writes, local explicit update, pinned CI setup fixture
  checkout and clean no-op/drift fail-closed behavior, hooks no-fetch check, task tiers, unit suite, docs checks and
  `openspec validate --all` after archive order. No secrets/network in fixtures.

### D6. Sequencing and optional packs

Archive order is `devbase-foundation` -> `license-policy` -> `base-source`; base-source's MODIFIED specs validate
against foundation archived requirements after the prior changes archive. Follow-up optional packs
(Go/TypeScript/Python/Rust test tools, CI pack workflows/composite setup, security, VitePress docs-site, bootstrap,
Tauri, `npx skills`) happen after license-policy and base-source as separate optional packs/changes, not in core.
