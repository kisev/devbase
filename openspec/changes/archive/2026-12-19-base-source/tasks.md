# Tasks

## Planning record

- Owned paths: `1.1` owns `scripts/devbase.py` and engine/base-source tests; `1.2` owns bilingual documentation,
  `stacks/core/README.md` and docs tests; `1.3` owns both baseline pages. The later optional CI pack owns the actual CI
  composite/setup/workflow files; base-source owns the engine contract and local git-checkout contract fixture.
- Dependencies: `devbase-foundation` and `license-policy` MUST archive first so foundation base specs exist; `1.1` has
  no code dependency beyond foundation/license-policy contracts; `1.2` depends on `1.1`; `1.3` depends on `1.1` and
  `1.2`. Archive/readiness order: `devbase-foundation` -> `license-policy` -> `base-source` -> optional follow-up packs.
  Do not archive from implementation tasks.
- Contract/interface changes: `1.1` adds manifest `schema_version = 3` and
  `base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40- or 64-char SHA>" }` alongside
  `base_fingerprint` and diagnostic `base_revision`; tag resolution to full commit at sync time, no moving refs;
  legacy v1/v2 read/outdated handling and unknown/unsupported-version fail-closed handling; recompute from local
  checkout with `dev:check` reporting `STALE_BASE`/outdated without writes, local explicit `dev:sync` as reviewed update
  flow, and pinned CI check/sync failing closed on fingerprint/commit mismatch or any planned file/manifest change
  (clean no-op required); local self-hosted `source = "."`; hooks never fetch; offline manifest-only check rejected; CI
  composite/setup consumption contract (public HTTPS, no token, exact commit checkout into cache/temp, `--devbase` to
  check/sync) exercised by a local git fixture for the later CI pack. No new CLI flag is invented beyond
  `--devbase`/source resolution.
- Acceptance tests: `1.1` -> `tests/test_base_source.py` + `tests/test_devbase_core.py` (manifest schema/loader,
  tag-to-commit, moving-ref rejection, check mismatch reporting without writes, local explicit update, pinned CI
  mismatch/planned-drift fail-closed gating and clean no-op success, local source, hooks no-fetch, manifest-only
  rejection, CI setup fixture); `1.2` -> `tests/test_docs_examples.py`, docs checks and EN/RU link/block equality;
  `1.3` -> recorded commands in both baselines.
- Serialization points: `scripts/devbase.py` and `tests/test_base_source.py`/`tests/test_devbase_core.py` are owned by
  `1.1`; non-baseline docs, `stacks/core/README.md` and `tests/test_docs_examples.py` by `1.2`; both baseline pages by
  `1.3`. The optional CI pack later owns `.github/actions/devbase-setup` and workflow files and consumes the contract;
  no task here writes generated `.devbase/**` or CI pack files unless explicitly owned.
- Parallelism: `1.1` proceeds alone; `1.2` follows engine contract; `1.3` follows docs. Follow-up optional packs
  (Go/TypeScript/Python/Rust test-tool packs, CI workflows/composite packaging, security, VitePress docs-site,
  bootstrap, Tauri, `npx skills`) are separate changes after license-policy and base-source, not in core.
- Ceremony: full record (shared provenance/sync behavior with manifest schema change, CI contract and docs/baseline).

## Tasks

- [x] 1.1 Implement manifest `base_source`, fail-closed fingerprint verification, CI contract fixture and tests

  - Owned paths: `scripts/devbase.py`, `tests/test_base_source.py`, `tests/test_devbase_core.py`
  - Dependencies: `devbase-foundation` and `license-policy` contracts archived/available for final validation
  - Contract: extend manifest to `schema_version = 3` with
    `base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40- or 64-char lowercase SHA>" }`
    alongside `base_fingerprint` and diagnostic `base_revision`; resolve tags to full commit at sync time and reject
    moving refs; accept legacy v1/v2 manifests without `base_source` as outdated requiring explicit local sync to
    upgrade and fail closed only on unknown/unsupported versions naming path/version; recompute `base_fingerprint` from
    the supplied local/CI checkout; `dev:check` reports `STALE_BASE`/outdated without writes, local explicit `dev:sync`
    applies the reviewed update and managed diff, and pinned CI check/sync fails closed on fingerprint/commit mismatch or
    any planned file/manifest change (clean no-op required) and requires explicit update flow otherwise; preserve local
    self-hosted DevBase `source = "."` content-fingerprint semantics; never fetch network in engine/hooks; reject offline
    manifest-only check because it cannot detect base drift or fingerprint. Define/test against a local git fixture the
    CI composite/setup contract the later CI pack consumes: public HTTPS URL without token, exact commit checkout into
    cache/temp, pass `--devbase <checkout>` to `dev:check`/`dev:sync`.
  - Acceptance tests: `tests/test_base_source.py` covers manifest v3 shape/loader, legacy v1/v2 outdated handling and
    explicit upgrade, unknown version failure naming path/version, full 40- or 64-char commit validation,
    tag-to-full-commit resolution, moving-ref rejection, check stale reporting without writes, local explicit update,
    pinned CI check/sync mismatch/planned-drift fail-closed gating and clean no-op success, local self-hosted
    `source = "."` self-source commit no-stale behavior, offline manifest-only check rejection, hooks no-fetch fixture,
    and local git CI setup checkout contract passing `--devbase` to check/sync with no token/network;
    `tests/test_devbase_core.py` regression stays green; no secrets.
  - Serialization points: `scripts/devbase.py`, `tests/test_base_source.py`, `tests/test_devbase_core.py` only; no
    generated `.devbase/**` writes outside explicit test fixtures; no CI pack files in this task.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files;
    `python3 -m unittest tests.test_base_source tests.test_devbase_core -v`; local self-hosted
    `task dev:sync -- --dry-run`/`task dev:check`; isolated fingerprint mismatch fixture; `openspec validate --all`
    after foundation/license-policy archive order.

- [x] 1.2 Update bilingual documentation, core stack README and docs tests for `base_source`

  - Owned paths: `stacks/core/README.md`, `docs/en/**` (excluding `docs/en/reference/baseline.md`), `docs/ru/**`
    (excluding `docs/ru/reference/baseline.md`), `tests/test_docs_examples.py`
  - Dependencies: `1.1`
  - Contract: document manifest `base_source` URL/full commit schema v3, tag-to-full-commit resolution and no moving
    refs, legacy v1/v2 backward compatibility/explicit sync upgrade and unknown schema fail-closed, `base_fingerprint`
    plus diagnostic `base_revision`, local self-hosted `source = "."`, CI composite/setup public HTTPS no-token
    exact-commit checkout into cache/temp passing `--devbase` to check/sync, `dev:check` stale reporting without writes,
    local explicit reviewed update, pinned CI sync fail-closed on fingerprint/commit mismatch and planned drift with
    clean no-op required, no network fetch in hooks/engine, and rejection of offline manifest-only check. Update EN/RU
    manifest, config, CLI, adoption/how-to, dogfood and governance pages and
    `stacks/core/README.md` with matching examples, language-switch links and no stale contract claims; tests/docs
    must not require network or secrets.
  - Acceptance tests: `tests/test_docs_examples.py` verifies documented base_source schema/examples, local
    `source = "."`, public HTTPS no-token exact commit CI setup, fingerprint fail-closed and manifest-only rejection
    needles, EN/RU fenced blocks equal and local/language links resolve; markdown/docs checks pass; no secrets.
  - Serialization points: `stacks/core/README.md`, localized non-baseline docs and `tests/test_docs_examples.py` only;
    baseline pages excluded.
  - Verification: markdown lint/format on changed docs; `python3 -m unittest tests.test_docs_examples -v`;
    `task fast`; `task dev:check`; `openspec validate --all` after archive order.

- [x] 1.3 Record base-source baseline evidence and final verification in both locales

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.1`, `1.2`
  - Contract: record exact commands, exit codes and durations for manifest schema/loader/backward compatibility tests
    (legacy v1/v2 outdated upgrade, unknown schema fail-closed), tag-to-full-commit resolution, moving-ref rejection,
    local self-hosted `source = "."` sync/check, check stale reporting without writes, local explicit update, pinned CI
    setup fixture checking out exact public HTTPS commit into cache/temp with no token and passing `--devbase` to
    check/sync, pinned CI clean no-op and drift/mismatch fail-closed gating, offline manifest-only check rejection, hooks
    no-fetch fixture, unit suite, docs checks, `task fast`,
    `task pre-push`, `task full`, `task dev:measure` and `openspec validate --all` after archive order; EN/RU
    equivalent with language-switch links; no secrets/network in fixtures.
  - Acceptance tests: all recorded commands pass; both locales record equivalent outcomes and no stale claims; baseline
    markdown lint/format pass; baseline needles in docs tests pass.
  - Serialization points: both baseline pages only; no other task writes them.
  - Verification: recorded commands pass; markdown lint/format on both baselines; `tests.test_docs_examples`;
    `task fast`; `task pre-push`; `task full`; `task dev:measure`; `openspec validate --all` after archive order; no
    secret material or network use in fixtures.

## Archive order note

Do not archive from implementation tasks. Archive `devbase-foundation` first, then `license-policy` after its MODIFIED
deltas validate, then `base-source` after its MODIFIED deltas validate against archived foundation sync/governance
requirements. The later optional CI pack implements the CI composite/setup packaging against the base-source contract;
optional packs (Go/TypeScript/Python/Rust test tools, CI, security, VitePress docs-site, bootstrap, Tauri,
`npx skills`) happen after license-policy and base-source as separate changes, not in core.
