# AGENTS.md

Instructions for agents working in the DevBase repository.

- Write OpenSpec artifacts, code, comments and commit messages in **English**. Talk to the operator in Russian.
- **No secrets** in files, fixtures, examples, logs or commits. Secrets belong only in environment variables and must
  never be printed into chat.
- Consumers adopt DevBase through remote GitHub includes: root `taskfile.yml` includes
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`, root `lefthook.yml` uses
  `remotes` (`git_url: https://github.com/kisev/devbase.git`, `ref: main`, `configs: [remote/lefthook.yml]`), and
  `no_auto_install: true`. Keep the `devbase-guard` job (`task --offline dev:hook-check`) and project jobs.
  Match both refs: default `main`, release tags or full commit SHA. For SHA pins use
  `https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml` with that SHA in `remotes`.
  No local DevBase checkout, symlink or `source` path is required. Self-hosted DevBase uses `source = "."`.
  Before Task loads, CI sets `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` to the verified checkout and its absolute
  `remote/taskfile.yml`. Treat the project and Task include as executable inputs. Review checksums separately.
  `task dev:setup` initializes missing config and gates on adoption. It restores the exact manifest commit on clones
  and installs the Git preflight (`task --offline dev:hook`) before Lefthook. Only `task dev:sync` follows updates.
  Verify executable pre-commit and project pre-push wrappers. Add no commit-msg job beyond project configuration.
  Preserve Git arguments, stdin and project jobs. Test hook installation only in disposable Git repositories.
  Migrate old projects explicitly after replacing both entrypoints, then run setup. Protect edited legacy files.
  Keep only config, gates and manifest under `.devbase/`. Verify the external private runtime before execution.
  `dev:check-*` resolves selected checks only. Project tasks override `fast`, `pre-push` and `full`. Nested tasks
  and staged checks run offline. Fail on missing inputs even for an empty commit. Recover with explicit setup.
- Remote task bodies clear inherited Git bindings. Project hooks invoking Task must isolate that invocation before
  Git include resolution while retaining the original staged index for shared hooks. Serialize Task 3.55.0 loads on
  a shared cache and review changed `remote/taskfile.yml` bytes before updating a pinned checksum. Independent
  online Linux calls can optionally use `python3 scripts/task_isolated.py --list-all` with private cold caches.
  Isolated checks use `DEVBASE_ORIGINAL_CACHE_HOME` for the verified runtime. Keep ordinary setup and
  offline hooks on their usual caches. Keep manifest identifier arrays inline for lines up to 100 columns.
  Zizmor 1.33.1
  reports a full SHA-256 external `uses:` as unpinned. Keep the full revision and the finding visible.
- License inventory preserves root and nested `uv.lock`, `Cargo.lock`, `package-lock.json` and `pnpm-lock.yaml`
  paths. Reconcile every npm target including development and optional records. Exclude only proven local
  identities. Optional `[license.inventory].required_locks` is a minimum set. Keep every discovered lock in
  scope and require external evidence for each listed lock, even with populated siblings.
  Reject conflicting uv source kinds. Distinguish invalid wheel records, absent pins and missing files.
  Require complete reviewed texts and matching classifiers for ambiguous Python grants, backed
  by installed RECORD paths, hashes and sizes or a verified wheel. Never infer OR from classifiers.
  Only `BlueOak-1.0.0` is approved in its family. Distribute copies or portions with its text or a link.
  Only `Unicode-3.0` is approved in its family. Preserve the copyright and permission notice in copies or
  documentation. Normalize only the four reviewed slash pairs in the Cargo adapter.
  Prepare each workspace separately, including installed metadata for alternate Python versions under the lock owner's
  `.venv/<target>`. Alternatively, keep the primary environment and stage every wheel for a missing version
  in that owner's `.venv/devbase-wheels/<sha256>.whl`. Verify all locked hashes and require consistent metadata.
  Never pool environments or skip a lock to make a gate pass.
  Reconcile pnpm v9 project identities against Trivy including development dependencies. Keep package-manager
  documents separate and fail closed on missing licenses. Supplement only missing terms using bounded
  owner-local archives verified against the document's SHA-512 before reading `<root>/package.json`.
  Require one safe top-level directory and unique paths. Never search for nested manifests.
  Show uv marker evidence without pruning versions.
  Treat bundled license references separately from grants, limit legacy slash alternatives to Cargo, and require
  same-environment setuptools RECORD proof before treating a test egg as a fixture.
- **OpenSpec is required**: every behavior change goes through `openspec/changes/<name>/` with delta specs, design
  (for shared behavior), tasks and `openspec validate --all` passing. Read `openspec/config.yaml` and the change
  artifacts before editing. Before archiving or declaring a change ready, agents SHOULD run the advisory
  `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts verification, fix CRITICAL findings and record
  the result; verify does not replace tests, `task fast`, `task pre-push`, `task full` or `openspec validate --all`,
  and never authorizes commit or archive without an explicit operator command. If the skill is missing, enable it via
  `openspec config profile` and `openspec update`. Archive order is foundation first, then `license-policy` after the
  foundation specs exist and its MODIFIED delta specs validate, then future optional packs/changes; do **not** commit
  or archive a change without an explicit operator command.
- Do **not** commit, archive a change, push or rewrite history without an explicit operator command.
- Follow **Conventional Commits 1.0.0** for every subsequent commit in DevBase and in projects generated or run via
  DevBase: `<type>[optional scope]: <description>`.
  - Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`.
  - Use a concise imperative English description with optional body/footer.
  - Mark breaking changes with `!` and/or a `BREAKING CHANGE:` footer.
  - Include no secrets. Existing history is never rewritten.
- Consuming projects inherit the commit rule by copying `templates/planning-rules/commits.md`. Generated projects inherit
  it through composed agent instructions. This is a documented convention, not a new required gate, hook or tool.
  Commits remain explicit-operator-command only.
- Maintain a **multilingual changelog** in DevBase and in projects generated or run via DevBase: top-level
  `changelog/en.md` and `changelog/ru.md` with language-switch links, plus root `CHANGELOG.md` as a language chooser
  linking both (like `docs/README.md`); new locales add `changelog/<locale>.md` with language-switch links and a chooser
  entry. Use Keep a Changelog-style sections (`Unreleased`, version/date when released, `Added`, `Changed`, `Fixed`,
  `Removed`, `Security`) and concise human-written entries for user-visible changes; commit messages follow
  Conventional Commits 1.0.0, but changelog entries are never auto-generated and add no generator, tool, hook, check
  or new required gate. Consuming projects inherit the rule by copying `templates/planning-rules/changelog.md`, and
  generated projects inherit it through bootstrap common skeleton changelog files and composed agent instructions.
  DevBase recorded the foundation and optional packs in `0.1.0`. Keep future changes under `Unreleased` without
  invented release tags or versions.
- Follow `templates/planning-rules/`: every task declares owned paths, dependencies, contract/interface changes,
  acceptance tests, serialization points and verification. Tasks are vertical, independently mergeable slices; parallel
  tasks must have disjoint write sets; shared/generated files have one owner or are sequenced. Small local fixes may use
  the minimal record.
- Components are the first-class attachable units and profiles are presets over them; `.devbase/config.toml` supports
  `profiles`, `components` and non-mandatory `exclude_components`. Profiles are additive (`core`, `docs`, `shell`,
  `python`, `rust`, `node`, `typescript`, `go`, `ci`, `security`) and `core` always applies; the catalog is centralized
  in the foundation engine. `core.sync` and `core.taskfile` are mandatory.
  Docs source templates/checks live only under `stacks/<profile>/`; active root config files are materialized managed
  files recorded in the manifest. DevBase dogfoods its component selection in `.devbase/config.toml`
  (`profiles = ["core", "ci"]` plus explicit `docs.ryl`, `docs.tombi`, `docs.markdownlint`, `docs.mdformat`,
  `python.ruff` and `python.ty` components, no shell components because it has no shell scripts; the explicit docs and
  python set is unchanged).
- `overrides.project_owned_configs = ["tombi.toml"]` requires selected `docs.tombi` and an existing regular
  root file. Keep both checks and offline jobs. Release the manifest entry without deleting or overwriting
  the file, including on forced sync. Omit empty overrides to preserve fingerprints.
  Use Tombi's native `[[overrides]]` for separate lint and format exclusions. Keep both Lefthook matchers
  working at root and nested paths in locked jobs. Preserve native relative paths with active-index
  bytes for staged readers including Tombi and project jobs. Reject missing staged destinations before
  filtering. Keep tree checks on working copies and explicit project stage fixing under Lefthook.
- `overrides.tombi_uv` opts exact `pyproject.toml` paths into one extra offline batch after ordinary
  `docs.tombi` lint. Keep native exclusions, staged scope and default invocation counts. Review the
  original schema, internal references, MIT notices and runtime hashes with each uv pin change.
- `shell.shfmt` uses `check-shfmt` for tracked working copies and `--staged` for active index blobs.
  Keep explicit paths subject to the same global and shfmt exclusions. Test both Lefthook matchers and
  revision-bound staged checks. Project `.editorconfig` settings stay in effect.
- Stack expansion keeps the centralized catalog and adds `python.uv` (`uv lock --check`, `fast`/`full`,
  `python.uv` staged hook), `python.pytest` (`uv run pytest`, `pre-push`/`full`, no hook), optional `typescript`
  (`typescript.oxlint` with `.oxlintrc.json` and hook, `typescript.oxfmt` with `.oxfmtrc.json`, `typescript.tsc`,
  `typescript.vitest`; checks `oxlint .`, `oxfmt --check .`, `tsc --noEmit` in `fast`/`full` and `vitest run` in
  `pre-push`/`full`), `rust.nextest` (`cargo nextest run`, `pre-push`/`full`), `rust.deny` (`deny.toml` limited to
  `[bans]`/`[sources]`, `cargo deny --offline check bans sources`, `pre-push`/`full`, no hook) and optional `go`
  (`go.fmt` with hook, `go.vet`, `go.staticcheck`, and full-only no-hook `go.govulncheck`). `python` and `rust` presets
  are the unions of their four components; legacy `node` stays unchanged. Selecting effective components that cause a
  destination collision (for example `node` plus `typescript` on `.oxlintrc.json`/`.oxfmtrc.json`) fails closed before
  writes naming destination and components; resolve with `exclude_components` or one profile. Prefer `uv`/`ruff`/`ty`/pytest
  for Python, one Oxc stack plus `tsc --noEmit` and Vitest for TypeScript, `clap`/cargo-nextest and cargo-deny for Rust,
  and the Go standard library plus `flag` for Go. `rust.deny` never replaces `core.license-policy`, which remains the
  authoritative license gate; `go.govulncheck` is `full`-only and needs the Go vulnerability database (offline mode
  requires a pre-populated module cache and local database via `-db` or mirror; an unreachable database is a failure).
  Full per-stack checks, tiers, hooks, pins, backends, licenses and guidance live in `docs/en/reference/stacks.md` and
  `docs/ru/reference/stacks.md`.
- GitHub.com consumers can exclude `ci.github` and call the published workflows directly. GitHub supports
  `main` and tags, while `ci.zizmor` requires a full commit SHA for external `uses:`. Only DevBase sets top-level
  `publish_ci = true` to render `@@CI_SETUP@@` as `$/.github/actions/devbase-setup` at the called revision.
  Keep `.github/actionlint.yaml` scoped to the five published workflows and the exact unsupported syntax.
  Consumers retain local `./` setup by default. In CI, `DEVBASE_SOURCE` binds check and sync to the verified
  manifest checkout. Provision the Trivy cache in each job that needs it and check effective security components.
- Optional `ci` profile: `ci` is an additive preset over `ci.actionlint`, `ci.zizmor` and `ci.github` registered in the
  centralized catalog in `scripts/devbase.py` (no declarative `profile.toml`/component fragments); components are
  individually selectable/excludable and unselected ones materialize nothing. `stacks/ci/checks.toml` declares mandatory
  selected-component checks `actionlint` (`actionlint -no-color -shellcheck= -pyflakes=`) and `zizmor`
  (`zizmor --offline --format plain --no-progress --color never .github/workflows`) with tiers `fast` and `full`,
  generated as `dev:check-ci-actionlint` and `dev:check-ci-zizmor`; both must map under `[profile_checks]` and the mapped
  tasks must appear in `full` with no bypass (generic gate validation enforces mapping and `full`; generated bootstrap
  gates and DevBase dogfooding place both in `fast` and `full`) and their tools are required/non-excludable. Hooks
  `templates/hooks/ci.actionlint.yml`
  and `templates/hooks/ci.zizmor.yml` are deterministic, staged-file-scoped and offline with no network or generative
  review. `ghalint` is optional guidance only: no pin, component, check, task, hook or workflow job, and it never
  replaces `actionlint`/`zizmor`. Canonical CI pins are `"aqua:rhysd/actionlint" = "1.7.12"` and
  `"aqua:zizmorcore/zizmor" = "1.33.1"` (both MIT, explicit aqua mise backends, `[profile_tools] ci`); no Bun, VitePress
  or ghalint core pin exists. `ci.github` materializes exactly `.github/workflows/devbase-fast.yml`,
  `devbase-pre-push.yml`, `devbase-full.yml`, `devbase-security.yml`, `devbase-docs-site.yml` and
  `.github/actions/devbase-setup/action.yml` through `task dev:sync`, recording them in the manifest; project-owned
  `.github/workflows/ci.yml` and its triggers are never a template or managed destination and are never written by
  sync. Managed workflows are reusable `workflow_call` contracts only (no direct push/pull_request/schedule/release/tag
  triggers) with least-privilege permissions, concurrency, timeouts, checkout `persist-credentials: false`, third-party
  actions pinned to immutable full 40-character commit SHAs with exact version comments, and local `./` references with
  the `# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support` comment. Mapping: `devbase-fast.yml` ->
  `task fast`, `devbase-pre-push.yml` -> `task pre-push`, `devbase-full.yml` -> complete `task full` plus
  `task dev:check` and tier measurement upload; managed devbase-\*.yml/action outputs are never hand-edited. The
  `devbase-setup` composite action validates manifest `schema_version = 3` `base_source` as canonical public HTTPS
  `https://github.com/kisev/devbase.git` without token/credentials and a full 40/64-character lowercase commit, checks
  out exactly that commit into a cache/temp directory keyed by URL and commit, verifies `HEAD`, and passes
  `--devbase <checkout>` to `dev:check`/`dev:sync`; missing/legacy/malformed provenance fails closed, pinned CI sync
  prints exactly `No changes` or fails closed before writes on commit/fingerprint mismatch or drift, setup never
  auto-syncs, remote setup tasks acquire the selected ref explicitly, and hooks run offline with tool-managed remote
  include caches. `devbase-security.yml` consumes the separate optional security profile's
  generated tasks `dev:check-security-secrets` (gitleaks `8.30.1`) and `dev:check-security-vulnerabilities` (Trivy
  `0.77.0`), fails closed when they/the profile are absent, provisions `.cache/trivy`/`TRIVY_CACHE_DIR` online in a
  separate step then scans offline, prints no secret values, and never replaces/duplicates `core.license-policy`.
  `devbase-docs-site.yml` builds/deploys static GitHub Pages output with Node LTS `26.15.1` + npm (`npm ci`,
  `npm run docs:build` with `VITEPRESS_BASE`, `docs/.vitepress/dist`, split build/deploy permissions, `page_url`) and
  has no Bun dependency/pin, no VitePress core pin and no server runtime; VitePress template/pin and project-owned
  triggers stay in the separate docs-site change/caller. Release policy: immutable full `major.minor.patch` tags only
  after a green `full` gate, move `major.minor` on each patch release, `main` latest, no `v` prefix, consumer SHA
  pinning allowed without weakening gates, and a manual checklist with no automatic tag/release/publishing workflow.
  CI docs live in `docs/en/reference/ci.md`, `docs/ru/reference/ci.md`, `docs/en/how-to/configure-ci.md`,
  `docs/ru/how-to/configure-ci.md` and `stacks/ci/README.md`; dogfooding maps both CI checks in
  `.devbase/gates.toml` `required`/`fast`/`pre-push`/`full`.
- Optional `security` profile: `security` is an additive, opt-in preset over the check-only `security.secrets` and
  `security.vulnerabilities` components in the centralized catalog (`scripts/devbase.py`, `stacks/security/checks.toml`,
  no declarative profile/component manifests); `core` alone never selects it and DevBase dogfooding keeps no security
  selection. `security.secrets` declares `secrets` (`dev:check-security-secrets`,
  `gitleaks dir . --redact --no-banner --exit-code 1`, tool `gitleaks`, tier `full` only) and
  `security.vulnerabilities` declares `vulnerabilities` (`dev:check-security-vulnerabilities`,
  `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`,
  tool `trivy`, tier `full` only). Both checks are absent from `fast`/`pre-push`, have no `pre-commit` hook or hook
  snippet and materialize no artifacts or duplicate secret hook (the staged `secret-scan` hook in `core.lefthook`
  stays the only secret hook). Selected components map `"security.secrets" = "dev:check-security-secrets"` and
  `"security.vulnerabilities" = "dev:check-security-vulnerabilities"` under `[profile_checks]` and MUST appear in `full`;
  excluding a security component removes only its own task and gate requirement. Gitleaks redaction is mandatory and no
  secret values or secret material may appear in output, logs, fixtures, docs or commits. `security.vulnerabilities`
  needs a pre-populated offline Trivy cache (`TRIVY_CACHE_DIR`; provision in a separate online setup step with
  `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`) and fails closed non-zero on a missing/unavailable
  database/cache (never a clean
  scan). `core/tools.toml` adds only `profile_tools.security = ["gitleaks", "trivy"]` reusing existing
  `gitleaks = "8.30.1"` and `trivy = "0.77.0"` pins; no new pin or `mise.toml` change is added, and Trivy `0.77.0`
  stays the single scanner pin. `packs/licenses/` and `core.license-policy` remain authoritative and unchanged; security
  commands never run `--scanners license` or invoke the license pack and never replace/bypass the license gate. CI
  workflow integration (including the separate offline Trivy cache provisioning step) is a `ci-pack` boundary, not core
  or the security profile, and stack-specific security checks belong to `stack-expansion`. Security docs live in
  `docs/en/reference/security.md` and `docs/ru/reference/security.md`.
- Explicit `[license.compatibility]` selects the pack's MIT assessment. Keep `licenses --prepare` read-only
  and non-passing. Separate use from delivery evidence and preserve every inventory record, target and denial.
  Review input pins and compare actual delivery files. Legacy projects keep tier behavior and JSON v1.
- License scope is a separate optional pack under `packs/licenses/` (`license_policy.py` standalone stdlib CLI,
  `license-policy.toml` canonical tier table, `LICENSE.tmpl`). Core has no license-specific logic and renders generic
  `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml`. `core.license` is a light artifact-only component using
  `[license] copyright_holder` and `copyright_year` (no `spdx` field is required or validated). `core.license-policy`
  runs only in `pre-push`/`full` (not `fast`, no `pre-commit` hook), generated as `dev:check-core-license-policy` with
  `python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`; the pack reads
  `[license.policy] allow/deny/exceptions` from `.devbase/config.toml`. Policy tiers, SPDX AND/OR/WITH semantics,
  overrides and
  fail-closed `UNKNOWN`/GPL handling stay unchanged; offline prerequisites are Python `.venv` (`uv sync`), Rust cargo
  metadata/cache (`cargo fetch --locked`) and Trivy `0.77.0` inventory for Node `package-lock.json`. Node LTS `26.15.1`
  with npm and `package-lock.json` is the pinned TypeScript default; Bun is optional, user-installed and not pinned
  (GitHub reports `NOASSERTION` plus statically linked LGPL components, outside the permissive allow-tier rule), and
  `bun.lock`, `bun.lockb` and lockfile-less `package.json` stay unsupported fail-closed. Stack expansion is limited to
  the documented Python/Rust components and TypeScript/Go profiles; unrelated expansion (bootstrap templates, docs-site,
  skills and other optional capabilities) belongs to separate reviewed changes.
- Do not weaken required gates. `full` remains the merge gate; no LLM/OCR review in `pre-commit` or `pre-push`.
  Compact `[tier_end]` gates expand inclusive prefixes of `required` and infer exact selected mappings only.
  Keep explicit arrays independent and run each task in a separate offline process.
  Every required check declared by a selected component in `stacks/<profile>/checks.toml` must map under
  `[profile_checks]` to a task that appears in `full`; validation checks only selected components' checks, and sync
  generates `dev:check-<profile>-<id>` tasks and per-component hook jobs only for selected components. The license
  policy check is a `pre-push`/`full` selected-component check and has no staged `pre-commit` hook.
- Provenance is content-based: manifest `schema_version = 3` records the selected `components`, pinned `base_source`
  (`url = "https://github.com/kisev/devbase.git"` and exact full commit SHA; moving refs are never stored), plus
  `runtime_sha256` over the revision-bound runtime inventory, `check_keys`, `config_fingerprint` and
  `base_fingerprint` over the selected base inputs (template/script sources, selected hook snippets, selected
  `stacks/<profile>/checks.toml`, selected license pack sources/policy, `core/tools.toml`) and diagnostic
  `base_revision` git HEAD only. Legacy `schema_version = 1` and `schema_version = 2` manifests without
  `base_source` and schema 3 without runtime evidence require explicit local sync to upgrade.
  Unknown versions fail closed naming the manifest path and version.
  `dev:check` reports `STALE_BASE`/outdated provenance fail-closed without writes only when `base_fingerprint` or
  provenance differs, never solely because HEAD advanced; local explicit `dev:sync` is the reviewed update flow, while
  pinned CI sync (`--devbase`) fails closed unless commit, fingerprint and tree/manifest form a clean no-op.
- Pin selected tools with explicit mise backend identifiers (for example `"aqua:owenlamont/ryl" = "0.30.1"`,
  `"npm:markdownlint-cli2"`, `"pipx:mdformat"`, `ty = "1.5.0"`, node `26.15.1`, trivy `0.77.0`, `uv = "0.14.0"`,
  `"pipx:pytest" = "9.2.0"`, `"npm:typescript" = "7.1.2"`, `"npm:vitest" = "5.1.2"`, `cargo-nextest = "0.9.154"`,
  `cargo-deny = "0.22.3"`, `go = "1.27.5"`, `staticcheck = "2026.2.2"` and
  `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`, `"aqua:rhysd/actionlint" = "1.7.12"` and
  `"aqua:zizmorcore/zizmor" = "1.33.1"`; no `bun` pin or VitePress/ghalint pin) and verify clean installation plus
  binary start.
  Every new or retained pin must be permissive/allow-tier licensed with its stated backend (`mise registry`, `pipx`,
  `npm`, `go`): `uv` Apache-2.0 OR MIT, `pipx:pytest` MIT, `node` MIT, `npm:oxlint`/`npm:oxfmt`/`npm:vitest` MIT,
  `npm:typescript` Apache-2.0, `cargo-nextest`/`cargo-deny` MIT OR Apache-2.0, `go` BSD-3-Clause, `staticcheck` MIT and
  `go:golang.org/x/vuln/cmd/govulncheck` BSD-3-Clause, and aqua `actionlint`/`zizmor` MIT. Baseline evidence in
  `docs/en/reference/baseline.md` and
  `docs/ru/reference/baseline.md` must record exact commands, exit codes and durations for the selected components
  (including `ty check .` for `python.ty` and clean-install/binary-start evidence for every new pin); unit tests alone
  do not prove toolchain or component gates work. The license pack uses the existing Trivy `0.77.0` pin only;
  Grant/Syft and ecosystem-specific scanners are rejected to avoid toolchain sprawl.
- Do not modify `vibe`, `gitlaw`, `skills` or other consuming repositories from here; DevBase is the template source.
  Their adoption and deviations belong in their own OpenSpec changes. `vibe` adoption is a separate change gated by
  the readiness gate in `docs/en/explanation/governance.md` and `docs/ru/explanation/governance.md`.
- Keep `scripts/devbase.py` Python standard-library only; the engine operates offline on a supplied checkout (remote
  tasks acquire the selected ref explicitly), and hooks work offline against local config. The license pack CLI
  `packs/licenses/license_policy.py` is likewise standard-library only and offline.
- Documentation is localized under `docs/en/` and `docs/ru/` using the Diátaxis structure (`tutorials/`, `how-to/`,
  `reference/`, `explanation/`), with a language-switch link between every page and its counterpart. New locales use
  `docs/<locale>/` with the same structure. Keep runnable examples in sync between locales; OpenSpec artifacts, code,
  comments and commit messages remain English while conversation with the operator stays Russian.
- The DevBase skill package ships in English at `skills/devbase/SKILL.md` with optional English references
  `skills/devbase/references/foundation.md` and `skills/devbase/references/optional-packs.md`, linked from `SKILL.md`
  and discoverable or installable from this repository with `npx skills` only as an explicit operator action. Skill
  guidance requires explicit operator permission before mutating commands and forbids modifying consuming repositories;
  keep it aligned with the current foundation and settled optional packs, free of secrets or unresolved placeholders,
  and preserving `full` as the merge gate. The docs `mdformat` full check and staged hook use `--exclude 'skills/**'`
  so mdformat 1.0.0 on Python 3.12 does not reformat YAML frontmatter; markdownlint coverage and all gates stay intact,
  and the skill adds no profile, component, sync destination, tool pin or commit hook.
- Update docs/examples when behavior changes; keep English/Russian pages, indexes, language-switch links and fenced
  blocks in sync (including `docs/en/reference/skill.md`, `docs/ru/reference/skill.md`, `docs/en/reference/stacks.md`
  and `docs/ru/reference/stacks.md`), document remote includes, the `dev:setup` task and the no-local-checkout
  requirement consistently, and prove documented examples and fixtures with offline tests without network use or
  secrets. Offline stack fixtures never invoke `govulncheck` or depend on network tools.
- During iteration, run each active task's focused checks before marking its box. For DevBase itself, run
  `task full` on final inputs. It can cover local `task fast` or `task pre-push` only when their actual commands
  form an identical ordered prefix, including arguments, working directory, environment and failure behavior.
  Check both public and mapped entrypoints. Exercise changed wrappers and any uncertain paths separately.
  A wrapper failure blocks acceptance even after a successful full run.
- Compare the working tree including uncommitted inputs, relevant index, synced base, tools and environment.
  A failed, interrupted or stale run, or a skipped required check, gives no coverage. Rerun on final inputs.
  Record actual commands, exit codes, durations, test counts, skips and reasons. Label covered tiers with the
  covering run only. Never infer timings or status codes. See `docs/en/reference/gates.md`. This rule leaves
  Git hooks, hosted CI and consuming projects unchanged.
- Only `task dev:setup` installs DevBase hooks. `openspec validate --all` validates specs.
- As an advisory pre-archive review, run `openspec-verify-change` (`opsx verify`) and fix CRITICAL findings. It
  complements and never replaces the required checks or explicit operator approval. Verify does not replace tests,
  `task fast`, `task pre-push`, `task full` or `openspec validate --all`.
