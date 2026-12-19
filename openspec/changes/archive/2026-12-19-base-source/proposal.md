# Change: Reproducible base-source provenance and checkout contract

## Why

A synced project currently records the DevBase content fingerprint and a diagnostic git revision, but it does not
record which public repository and exact immutable commit the base came from. Consuming projects and CI need a
reviewable, reproducible base identity that can be checked out without reflecting a moving branch or tag, while hooks
must remain offline and must never fetch configuration. An offline check that reads only the manifest cannot detect
base drift, so the engine must recompute the fingerprint from an actual local or CI-checked-out base source:
`dev:check` reports stale/outdated content without writes, local explicit `dev:sync` is the reviewed update flow, and
pinned CI sync fails closed on mismatch or planned drift.

## What Changes

- **Manifest `base_source`**: record
  `base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40- or 64-char commit SHA>" }` alongside
  `base_fingerprint` and the diagnostic `base_revision`. Tags may be resolved to a full commit at sync time, but only
  full 40- or 64-character commit SHAs are stored; moving refs are forbidden. Manifest schema versioning and backward
  compatibility are documented and enforced: legacy `schema_version = 1` and `2` manifests are accepted as outdated and
  upgraded only by explicit local sync; unknown/unsupported versions fail closed naming the manifest path and version.
- **Fail-closed fingerprint verification and reviewed sync**: the engine recomputes `base_fingerprint` from the supplied
  local base checkout before reporting `check` or `sync`. `dev:check` reports `STALE_BASE`/outdated without writing;
  local explicit `dev:sync` applies the reviewed update and writes new provenance/managed diff; pinned CI `dev:sync`
  (`--devbase`) fails closed before writes on fingerprint or commit mismatch and on any planned file/manifest change
  (must be a clean no-op), requiring check/fix/explicit update flow otherwise.
- **CI composite/setup contract**: the later CI setup/composite action resolves the public HTTPS `base_source.url`
  without a token (operator chose public), checks out the exact `base_source.commit` into a cache/temp directory and
  passes `--devbase <checkout>` to `dev:check` and `dev:sync`. The engine itself never fetches network.
- **Local self-hosted DevBase**: `source = "."` remains the default self-hosting path; local `dev:sync`/`dev:check`
  resolve `base_source` from the local checkout and keep content-based fingerprint semantics offline.
- **Hooks and offline check**: hooks never fetch the base; an offline manifest-only check is rejected because it cannot
  detect base drift or recompute the fingerprint from base inputs.
- **Documentation, tests and baseline plan**: update EN/RU manifest, config, CLI, adoption, dogfooding, governance
  pages and both baselines; add tests for manifest schema/loader/backward compatibility (v1/v2 outdated upgrade,
  unknown fail-closed), tag-to-commit resolution, check stale reporting without writes, local explicit update, pinned CI
  fingerprint/commit mismatch and planned-drift fail-closed gating, and CI setup exact checkout.

## Out of Scope

- No private/authenticated repository support or token handling in this change; operator selected public HTTPS
  `https://github.com/kisev/devbase.git` without tokens.
- No network fetch in hooks, `dev:check`, `dev:sync` or the engine; no moving branches or tags stored in manifests.
- No automatic sync in CI when fingerprints differ; updates remain explicit and reviewable.
- No optional packs in core: Go/TypeScript/Python/Rust test-tool packs, CI pack workflows, security pack, VitePress
  docs-site, bootstrap, Tauri and `npx skills` follow license-policy and base-source as separate optional packs/changes.
- No code, docs, tests, config or baseline edits in this OpenSpec authoring step; implementation is planned in
  `tasks.md` and base-source archives after `devbase-foundation` and `license-policy`.

## Capabilities

### New Capabilities

- None: base-source extends existing sync and governance contracts.

### Modified Capabilities

- `sync`: manifest `base_source` URL/exact commit, legacy v1/v2 outdated upgrade and unknown schema fail-closed
  handling, check stale/outdated reporting without writes, local explicit reviewed sync update, pinned CI sync
  fail-closed on fingerprint/commit mismatch and any planned file/manifest change (clean no-op required), local
  self-hosted `source = "."`, no network fetch in hooks or engine, and rejection of offline manifest-only check.
- `governance`: base provenance includes public `base_source` exact commit plus fingerprint, ordered archive/readiness
  dependency after foundation and license-policy, CI setup resolution contract and optional-pack sequencing.

## Impact

- Future implementation paths: `scripts/devbase.py`, `tests/test_base_source.py`/`tests/test_devbase_core.py`,
  bilingual docs (manifest, config, CLI, adoption, dogfood, governance) and `tests/test_docs_examples.py`, both
  baseline pages, plus the CI setup/composite contract consumed by the later CI pack.
- Consuming repositories gain a pinned public base source commit alongside the content fingerprint; local DevBase
  checkouts with `source = "."` continue to work offline. No consuming repository is modified by this change.
