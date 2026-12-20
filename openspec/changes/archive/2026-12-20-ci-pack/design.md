# Design

## Context

DevBase composes projects from additive profiles over first-class components using the centralized Python catalog in
`scripts/devbase.py` (`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`, `CATALOG`). Executable check contracts live in
`stacks/<profile>/checks.toml`; staged hook snippets live in `templates/hooks/<component>.yml`; canonical pins live in
`core/tools.toml` and are mirrored in `mise.toml`; sync renders `dev:check-<profile>-<id>` tasks and records managed
destinations and content provenance in `.devbase/manifest.json`. Gate validation requires every selected component
check to map under `[profile_checks]` to a task in `full`.

The foundation already includes `schema_version = 3` `base_source` (`url` plus exact full commit) and a fail-closed
pinned CI contract: setup resolves public HTTPS without a token, checks out the exact commit into cache/temp keyed by
URL and commit, verifies it, and passes `--devbase <checkout>` to `dev:check`/`dev:sync`; the engine and hooks never
fetch. Existing tool pins already include `gitleaks = "8.30.1"` and `trivy = "0.77.0"` and `node = "22.24.0"`.

The old stack-expansion work-in-progress proposed `stacks/ci/profile.toml`, `stacks/ci/components/*.toml`, a setup
action that used the checked-out repository instead of `base_source`, `core.secrets`/`core.vulnerabilities` names and a
VitePress pin in core. This change deliberately rejects those artifacts and adapts CI to the current foundation.

## Decisions

### D1. Centralized catalog, three components and mandatory selected-component checks

The `ci` profile lives in `scripts/devbase.py` as an optional preset over `ci.actionlint`, `ci.zizmor` and
`ci.github`. No `stacks/ci/profile.toml`, declarative component fragments or manifest loader are added. `core` always
applies; `ci` is additive and each CI component is individually attachable and excludable. Unselected components
materialize no artifacts, generated tasks or hook jobs.

`COMPONENT_TOOLS` maps `ci.actionlint` and `ci.zizmor` to logical tools `actionlint` and `zizmor`; `ci.github` maps to
the artifact category `github-actions` (no installed runtime pin), matching existing categories such as `taskfile` and
`devbase-script`. `CATALOG` entries for `ci.github` point at the six managed templates. The engine remains
standard-library only and offline.

Executable checks live in `stacks/ci/checks.toml`:

| Check id | Component | Tool | Command | Tiers | Generated task |
| --- | --- | --- | --- | --- | --- |
| `actionlint` | `ci.actionlint` | `actionlint` | `actionlint -no-color -shellcheck= -pyflakes=` | `fast`, `full` | `dev:check-ci-actionlint` |
| `zizmor` | `ci.zizmor` | `zizmor` | `zizmor --offline --format plain --no-progress --color never .github/workflows` | `fast`, `full` | `dev:check-ci-zizmor` |

`actionlint` `1.7.12` takes no directory argument; omitting the path lets it auto-discover the nearest
`.github/workflows` directory and fail closed when the directory or workflows are missing. External `shellcheck` and
`pyflakes` integrations are disabled explicitly for deterministic standalone runs. `zizmor` `1.33.1` audits
`.github/workflows` offline with deterministic plain output. Both checks declare `fast` and `full` tiers and are
mandatory whenever their components are selected: projects map `"ci.actionlint" = "dev:check-ci-actionlint"` and
`"ci.zizmor" = "dev:check-ci-zizmor"` under `[profile_checks]`, and the mapped tasks must appear in `full`; missing
mapping or removal from `full` fails gate validation naming the check. Generic `gates` validation enforces
`[profile_checks]` mapping and `full` membership (and that every `required` task is in some tier); it does not
generically enforce membership in every declared non-full tier such as `fast`. Generated bootstrap gates and DevBase
dogfooding therefore place both mapped CI tasks in `fast` and `full`. Required tools cannot be excluded through
`overrides.excluded_tools`. `ghalint` is optional guidance only: no pin, component, check, task, hook or workflow job.

Hook snippets are deterministic, file-scoped and offline:

- `templates/hooks/ci.actionlint.yml`: `actionlint -no-color -shellcheck= -pyflakes= {staged_files}` on staged
  `.github/workflows/*.{yml,yaml}` files.
- `templates/hooks/ci.zizmor.yml`: `zizmor --offline --format plain --no-progress --color never {staged_files}` on
  staged workflow files and `.github/actions/*/action.yml` files.

No hook snippet has remote includes, network commands or generative LLM/OCR review.

### D2. Exact permissive pins and explicit mise backends

All CI tool pins are permissive/allow-tier, explicit and mirrored in `core/tools.toml`, `mise.toml`,
`[profile_tools] ci` and `tests/test_toolchain.py` (`TOOL_BINARIES`):

| Component | Canonical pin key | Version | Backend | License | Binary |
| --- | --- | --- | --- | --- | --- |
| `ci.actionlint` | `"aqua:rhysd/actionlint"` | `1.7.12` | aqua (mise) | MIT | `actionlint` |
| `ci.zizmor` | `"aqua:zizmorcore/zizmor"` | `1.33.1` | aqua (mise) | MIT | `zizmor` |
| `ci.github` | none (artifact category `github-actions`) | n/a | n/a | n/a | n/a |

`[profile_tools]` gains `ci = ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"]`; existing pins stay unchanged.
No `ghalint`, `bun`, VitePress or other new tool is pinned. Clean-install and binary-start evidence for both pins is
recorded in both baselines before completion.

### D3. Managed workflow templates, mapping and SHA pins

`ci.github` materializes exactly these managed destinations through `dev:sync`:

- `.github/workflows/devbase-fast.yml`
- `.github/workflows/devbase-pre-push.yml`
- `.github/workflows/devbase-full.yml`
- `.github/workflows/devbase-security.yml`
- `.github/workflows/devbase-docs-site.yml`
- `.github/actions/devbase-setup/action.yml`

The templates are sources under `stacks/ci/files/.github/**` with the standard managed-file header. `.github/workflows/ci.yml`
is project-owned, is never a template destination and is never written by sync; bootstrap or the consumer supplies its
caller later. Excluding `ci.github` removes the managed destinations while leaving project-owned callers untouched.
The managed workflows are reusable `workflow_call` contracts only and have no direct `push`, `pull_request`,
`schedule` or release triggers.

| Workflow | Job mapping and contract |
| --- | --- |
| `devbase-fast.yml` | `workflow_call`; `contents: read`; concurrency with cancel; 15-minute timeout; SHA-pinned checkout with `persist-credentials: false`; setup action; `task fast` |
| `devbase-pre-push.yml` | `workflow_call`; `contents: read`; concurrency with cancel; 20-minute timeout; checkout; setup action; `task pre-push` |
| `devbase-full.yml` | `workflow_call`; `contents: read`; non-cancelling concurrency; 30-minute timeout; checkout; setup action; `task full`, `task dev:check`, `task --silent dev:measure > devbase-measure.json`; uploads `devbase-measure` artifact (`retention-days: 7`) |
| `devbase-security.yml` | `workflow_call`; `contents: read`; concurrency with cancel; 25-minute timeout; checkout; setup action; security prerequisite check, Trivy cache restore/provisioning and offline security tasks (D5) |
| `devbase-docs-site.yml` | `workflow_call` with `page_url` output; build job `contents: read` + `pages: read`, 20-minute timeout; deploy job `pages: write` + `id-token: write` in `github-pages` environment, 10-minute timeout; non-cancelling concurrency; checkout; setup; npm cache; `actions/configure-pages`; `npm ci --no-audit --no-fund`; `npm run docs:build`; upload `docs/.vitepress/dist`; deploy Pages (D6) |

`devbase-full.yml` MUST run the complete `task full` merge gate plus `task dev:check` and tier measurement; it is never
weaker than local `full` and cannot skip any selected required component check. `devbase-fast.yml` and
`devbase-pre-push.yml` map directly to the same local tier tasks.

All third-party actions are pinned to immutable full 40-character commit SHAs with exact `# vX.Y.Z` version comments.
All listed actions are MIT and in the permissive allow tier:

| Action | Version | Pinned commit SHA |
| --- | --- | --- |
| `actions/checkout` | `v7.0.1` | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `jdx/mise-action` | `v5.6.2` | `409a78585f16b1cb5a75497118d8054c35839b01` |
| `actions/upload-artifact` | `v7.0.2` | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
| `actions/cache` | `v6.1.0` | `55cc8345863c7cc4c66a329aec7e433d2d1c52a9` |
| `actions/configure-pages` | `v6.0.0` | `45bfe0192ca1faeb007ade9deae92b16b8254a0d` |
| `actions/upload-pages-artifact` | `v5.0.1` | `184611a949513b20f61dfa428290541c8711cfdf` |
| `actions/deploy-pages` | `v5.0.1` | `368f82528645a54fb793d4d04e342629a3f51346` |

Local action references use `uses: ./.github/actions/devbase-setup` with the inline comment
`# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support`, because zizmor prefers `$/` self-repository
syntax while actionlint `1.7.12` rejects it. Templates set least-privilege top-level permissions, concurrency groups and
explicit timeouts, never use `write-all` or unpinned version tags, and set `persist-credentials: false` on checkout.

### D4. Base-source CI setup contract

The composite setup action `.github/actions/devbase-setup/action.yml` installs mise and the selected toolchain through
pinned `jdx/mise-action` (input `mise-version` default `2026.12.11`, `cache: true`) and then enforces the archived
base-source contract. Its description MUST state that it checks out the pinned public DevBase base commit; it MUST NOT
claim that no remote base source is fetched. The action:

1. Reads `.devbase/manifest.json` with standard-library Python (no extra action) and requires `schema_version == 3`
   and a `base_source` object. It validates `base_source.url` equals the canonical public HTTPS URL
   `https://github.com/kisev/devbase.git` with no token, credentials, userinfo, query secret or other scheme, and
   validates `base_source.commit` is a full 40- or 64-character lowercase hexadecimal commit SHA. Missing, legacy
   v1/v2, malformed or non-canonical provenance fails closed before fetch or project writes with an actionable message to
   run explicit local sync/update.
2. Derives a deterministic cache/temp directory under the runner temp path keyed by SHA-256 of the URL and commit (for
   example `${{ runner.temp }}/devbase-base/<url-commit-hash>`). An existing directory is reused only when its checked-out
   `HEAD` equals the full recorded commit.
3. When absent or invalid, cleans the directory and checks out exactly `base_source.commit` from the public HTTPS URL
   into it using git with `GIT_TERMINAL_PROMPT=0`, no token and no credential helper; it fetches by exact commit SHA and
   detaches `HEAD` at that commit. It never checks out `main`, a branch or a moving tag and never falls back to another
   ref. It verifies `git rev-parse HEAD` equals the full recorded commit and fails closed on fetch, checkout or
   verification failure.
4. Passes the verified directory as `--devbase <checkout>` to
   `python3 .devbase/devbase.py check --project . --devbase <checkout>` and to pinned
   `python3 .devbase/devbase.py sync --project . --devbase <checkout>`. `dev:check` recomputes the content fingerprint
   from that checkout and reports `STALE_BASE`/mismatch non-zero without writes; pinned CI sync must print exactly
   `No changes` and fails closed before writes on fingerprint mismatch, commit mismatch, any planned file or manifest
   change (create/update/remove/conflict), or drift, directing the operator to the explicit reviewed update flow. Setup
   never auto-syncs or auto-updates provenance.
5. Prints no secret values. Only mise tool installation may use the automatic local GitHub token; base-source git
   operations use the public HTTPS URL without a token. The composite action never fetches DevBase `main` or a moving
   ref.

Network access for base-source checkout happens only in this CI setup step. Hooks and the standard-library engine
(`check`, `sync`, `gates`, `measure`, render) never fetch `base_source` or configuration; an offline manifest-only
check remains rejected because it cannot recompute the fingerprint.

### D5. Security workflow integration boundary

Security components, checks and tasks are implemented by the separate optional `security-pack` change. This change
assumes that change provides optional security profile tasks `dev:check-security-secrets` (gitleaks `8.30.1`) and
`dev:check-security-vulnerabilities` (Trivy `0.77.0`), using the existing canonical pins in `core/tools.toml` and
`mise.toml`. `core.secrets` and `core.vulnerabilities` are not planned and MUST NOT be referenced.

`devbase-security.yml`:

- Restores `.cache/trivy` with `actions/cache` and explicitly provisions the vulnerability database in a separate
  online step: `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` with
  `TRIVY_CACHE_DIR: ${{ github.workspace }}/.cache/trivy`. This provisioning command is supported by the pinned Trivy
  `0.77.0` CLI (`fs --download-db-only` and `--cache-dir`) and is the single documented form across the workflow,
  CI/security/toolchain/tutorial docs and security-pack artifacts.
- Fails closed with a clear prerequisite message if the optional security profile is not selected or the generated
  tasks `dev:check-security-secrets`/`dev:check-security-vulnerabilities` are absent; it never silently skips the
  security stage or reports a false green. Missing prerequisites are documented in the CI reference/how-to.
- Runs the security-pack task contracts `dev:check-security-secrets` and `dev:check-security-vulnerabilities` rather
  than duplicating scanner policy logic. Secret scanning keeps redacted, non-printing output; the vulnerability task
  runs in offline mode against the pre-populated cache (`--offline-scan`-style contract owned by security-pack). A cold
  cache without successful provisioning and any scan finding or tool error fails closed.
- Does not invoke, replace or duplicate `dev:check-core-license-policy` or `packs/licenses/`; license policy remains the
  `core.license-policy` contract in `pre-push`/`full` unchanged. The workflow also does not require actionlint/zizmor
  binaries, keeping workflow lint gates in their own selected-component fast/full tasks.
- Keeps local hooks and unit tests offline; only the explicit CI provisioning step may download the Trivy database.

### D6. Docs-site workflow integration boundary

The VitePress template and VitePress dependency pin are owned by the separate `docs-site` change. This change adds only
the reusable `devbase-docs-site.yml` template and its build/deploy contract: static site via the existing Node LTS
`22.24.0` and npm toolchain, root `package.json`/`package-lock.json`, `npm ci --no-audit --no-fund`,
`npm run docs:build` with `VITEPRESS_BASE: ${{ steps.pages.outputs.base_path }}`, static output at
`docs/.vitepress/dist`, GitHub Pages permissions split between build (`contents: read`, `pages: read`) and deploy
(`pages: write`, `id-token: write` in the `github-pages` environment), SHA-pinned Pages actions and `page_url` output.
Missing package files, script or output fail the workflow closed through the npm/build/upload steps. There is no server
runtime, no Bun pin (Bun is rejected for permissive-license reasons by the docs-site change), no VitePress pin in
`core/tools.toml`/`mise.toml` and no docs-site change to core tools. The project owns the trigger caller and scopes
Pages/id-token permissions only to the docs-site job; sync never writes that caller.

### D7. Release and tag policy

The release/tag policy is documented in EN/RU CI reference/how-to pages and `stacks/ci/README.md`, and covered by
tests:

- Publish immutable full `major.minor.patch` tags only after a green `full` gate on the exact commit.
- Move the `major.minor` tag on each patch release; `main` is latest; release tags have no `v` prefix.
- Consumers may pin DevBase workflows and the composite action by full commit SHA; SHA pinning remains supported and
  must not weaken required CI gates.
- Release checklist is manual by default; no automatic tag, release or publishing workflow is included unless an
  explicit later change approves it. Template tests assert reusable workflows have no release/tag triggers or tag/
  publish commands.

### D8. Documentation, tests, baseline evidence and serialization

Implementation updates EN/RU docs with language-switch links and matching runnable examples: new
`docs/en/reference/ci.md`, `docs/ru/reference/ci.md`, `docs/en/how-to/configure-ci.md`,
`docs/ru/how-to/configure-ci.md`, plus components/config/gates/toolchain/manifest/CLI/architecture/governance pages,
README indexes, `README.md`, `AGENTS.md` and `stacks/ci/README.md`. Docs must not copy stale WIP claims: no `[license] spdx`
field requirement, no `core.secrets`/`core.vulnerabilities` names, and no claim that setup avoids remote fetch (it
checks out the exact public base commit; engine/hooks are offline). Docs document the security-profile prerequisite,
docs-site boundary, both mandatory checks in `fast`/`full`, ghalint as optional guidance only and the release policy.

Offline tests are split into `tests/test_ci_workflows.py` (templates, pins, base-source setup contract, security/
docs-site boundaries, release policy, rendered workflow actionlint/zizmor contract, and deterministic fake-binary
invocation tests for rendered-template linting and generated `dev:check-ci-actionlint`/`dev:check-ci-zizmor` commands
that assert exact argv, fail non-zero on simulated findings and cover missing workflow/tool behavior without depending on
host-installed tools; real-tool checks remain optional) and `tests/test_ci_contracts.py` (profile/component catalog,
checks, hooks, pins, gates, sync/check fixtures, component selection/exclusion, exclude-after-sync preserving
project-owned callers, and dogfooded/bootstrap gate mappings in `fast`/`full`), with shared tests updated
(`tests/test_devbase_core.py`, `tests/test_toolchain.py`, `tests/test_templates_hooks.py`,
`tests/test_docs_examples.py`, `tests/test_offline_project.py` as needed). No test requires network or contains secrets;
tool invocations use offline env or fake binaries with local git fixtures for setup.

Both baseline pages record exact commands, exit codes and wall-clock durations for clean toolchain install and binary
starts of `actionlint 1.7.12` and `zizmor 1.33.1`, check/hook fixtures, sync/check, gates, rendered workflow
actionlint/zizmor runs, security/docs-site boundary tests, release policy tests, docs checks, `task fast`,
`task pre-push`, `task full`, `task dev:measure`, the full unit suite and `openspec validate --all`. The advisory
`openspec-verify-change` (`opsx verify`) runs before archive with CRITICAL findings fixed and its result recorded; it is
not a required gate or CI step and never replaces `task full`/`openspec validate --all` or operator approval. No commit
or archive occurs without an explicit operator command.

Serialization: `scripts/devbase.py`, `core/tools.toml`, `mise.toml` and shared core/toolchain/template tests have one
owning task; `stacks/ci/**` and `templates/hooks/ci.*.yml` are disjoint from security-pack and docs-site paths; shared
integration/docs/dogfooding outputs and baseline pages have single owners and ordered dependencies. Concurrent optional
changes must serialize edits to the shared catalog/pin files and re-run sync and `task full`.

## Rejected alternatives

- **`ghalint` as a primary/required check or shipped tool**: rejected because `actionlint` and `zizmor` already cover
  workflow syntax lint and offline security audit with explicit permissive pins and deterministic behavior; adding a
  third required linter would add pin/toolchain sprawl and a bypass surface. `ghalint` remains optional guidance only,
  with no pin, task or workflow job.
- **Unpinned action tags or branches in workflow templates**: rejected for supply-chain reproducibility and least
  trust; third-party actions use immutable full commit SHAs with exact version comments, and consumers may pin DevBase
  workflows/action by full commit SHA. No unpinned `@vN` reference or `write-all` permissions is allowed.
- **Automatic release/tag/publishing workflow**: rejected because releases stay a manual checklist after a green
  `full` run; automation could move tags or publish without review. No automatic tag/release workflow is included unless
  a future explicit change approves it.
- **Network fetch in hooks or engine**: rejected; hooks and `check`/`sync`/`gates`/`measure` must run offline against a
  supplied local checkout. Only the CI setup action checks out the exact public base commit into cache/temp and passes
  `--devbase`; CI sync fails closed instead of auto-updating drift.
- **Old declarative `profile.toml`/component-fragment architecture**: rejected; the current centralized catalog in
  `scripts/devbase.py` plus `stacks/<profile>/checks.toml` and `templates/hooks/` remains canonical, avoiding a second
  schema/loader contract.
- **Security workflow depending on `core.secrets`/`core.vulnerabilities` or duplicating license policy**: rejected;
  those core names are not planned, security checks belong to the separate optional security profile, and the license
  policy remains the single `core.license-policy` check mapped in `pre-push`/`full`.
- **Pinning VitePress or Bun in core for docs-site**: rejected; the docs-site change owns VitePress template/pin, Node
  LTS/npm is already pinned, and Bun is not permissive-pinned. The docs-site workflow consumes only the build contract and
  deploys static Pages output with no server runtime.
- **Network-dependent or generative tests/hooks**: rejected; unit fixtures are offline, hook snippets are deterministic
  and file-scoped, and no LLM/OCR review runs in hooks.

## Risks and mitigations

- **Workflow template drift or unpinned actions**: static contract tests assert exact SHA/version pins, workflow_call
  shape, permissions, concurrency, timeouts, mapping and no release triggers; rendered templates are linted offline
  with actionlint/zizmor when installed, otherwise with deterministic fake binaries.
- **Setup action fetches the wrong ref or writes drift**: tests and docs enforce canonical public HTTPS URL, full
  commit SHA validation, URL+commit cache keying, exact commit verification, no token, and clean no-op/fail-closed pinned
  sync behavior; the engine already rejects drift before writes.
- **Security workflow gives false green when security profile is absent**: explicit fail-closed prerequisite step and
  docs; no fallback to `core.secrets`/`core.vulnerabilities` or online scan.
- **Docs-site workflow drifts from docs-site change contract**: document the root npm `docs:build`/output/`VITEPRESS_BASE`
  contract, fail closed on missing package/script/output, keep VitePress pin/template ownership in docs-site and forbid
  Bun/core VitePress pins here.
- **Shared catalog/pin conflicts with parallel optional changes**: single owning task and serialization point for
  `scripts/devbase.py`, `core/tools.toml`, `mise.toml` and shared tests/docs; CI stack and hook paths are disjoint from
  security/docs-site trees; dependent tasks sequence through `1.1` -> `1.2` -> `1.3` -> `1.4`.
- **Stale WIP documentation claims**: docs tests reject `spdx` field claims, `core.secrets`/`core.vulnerabilities`,
  local-only setup wording and Bun/VitePress core pins; EN/RU blocks and links are verified offline.
- **Gate weakening**: both CI checks remain selected-component checks mapped to tasks in `full` (generated/dogfooded
  gates also map `fast`), required tools are not excludable, and no change relaxes existing gates or license policy.
- **Non-permissive or unverified pins**: both new pins are MIT/allow-tier with explicit aqua backends; clean-install and
  binary-start evidence is recorded in both baselines before completion.
