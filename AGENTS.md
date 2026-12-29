# AGENTS.md

Instructions for agents working in the DevBase repository.

- Write OpenSpec artifacts, code, comments and commit messages in **English**. Talk to the operator in Russian.
- **No secrets** in files, fixtures, examples, logs or commits. Secrets belong only in environment variables and must
  never be printed into chat.
- Use the named `devbase` include with `flatten: true` in root `taskfile.yml`. Pin `DEVBASE_REPO`
  to `https://github.com/kisev/devbase.git`, `DEVBASE_COMMIT` to an exact reviewed revision and
  `DEVBASE_TASKFILE_SHA256` to the native include checksum. Prefer the raw GitHub URL at that SHA.
  The self-hosted project uses its own checkout. CI verifies the checkout and sets `DEVBASE_SOURCE` and
  `DEVBASE_TASKFILE` before loading the project. CI sync only validates and never writes project files.
- Keep project settings in Git. Setup fills missing defaults and only setup installs native
  `prek` hooks. Run `task dev:sync -- --dry-run` before an explicit refresh. It can replace committed
  customizations. Review `git status --short` and `git diff`, reconcile edits and verify again. Never
  automatically stage, prune or refresh a different license, existing hook configuration or the Taskfile.
  Do not overwrite work that Git cannot recover. Verify each migrated hook runs once in a disposable clone.
- When runtime inputs change, recompute the reviewed fingerprint in `remote/taskfile.yml` with
  `python3 -c 'from scripts.devbase import runtime_fingerprint, Path; print(runtime_fingerprint(Path.cwd()))'`.
  Review the inputs before changing the digest. The include itself is checked independently by Task.
- Remote task bodies clear inherited Git bindings. Project hooks invoking Task must isolate that invocation before
  Git include resolution while retaining the original staged index for shared hooks. Serialize Task 3.55.0 loads on
  a shared cache and review changed `remote/taskfile.yml` bytes before updating a pinned checksum. Independent
  online Linux calls can optionally use `python3 scripts/task_isolated.py --list-all` with private cold caches.
  Isolated checks use `DEVBASE_ORIGINAL_CACHE_HOME` for the verified runtime. Keep ordinary setup and
  offline hooks on their usual caches.
  Zizmor 1.33.1
  reports a full SHA-256 external `uses:` as unpinned. Keep the full revision and the finding visible.
- The license audit is advisory on this revision. Preserve its selected task and the user's existing license.
  Keep inventory separate from proof of distribution. Never infer compatibility from a lock, a severity category
  or a successful process exit. Keep uncertainty, legacy warnings and gaps in required lock coverage visible.
  Security checks, tests, Git hook requirements and runtime integrity remain independently enforced.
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
- The centralized catalog in `scripts/devbase.py` expands either `DEVBASE_PROFILES` (implicit core,
  also when neither selector is set) or `DEVBASE_PRESETS` (only listed presets, including none).
  Then apply `DEVBASE_COMPONENTS` and `DEVBASE_EXCLUDE_COMPONENTS`. Preserve mandatory
  `core.sync` and `core.taskfile`. DevBase selects CI and explicit docs and Python components.
  Changes to root settings and source templates under `stacks/<profile>/` are distinct.
- `DEVBASE_OVERRIDES.map.project_owned_configs: [tombi.toml]` requires selected `docs.tombi`
  and a regular root file. Keep both checks and offline jobs while excluding the file from refresh.
  Use Tombi's native `[[overrides]]` for separate lint and format exclusions on root and nested paths.
  Staged jobs run only ordinary Tombi lint and format through prek. Tree checks read working copies.
- `DEVBASE_OVERRIDES.map.tombi_uv` opts exact `pyproject.toml` paths into one extra offline batch after successful
  `docs.tombi` lint in `fast` and `full`. Keep native exclusions and default invocation counts. Review the
  original schema, internal references, MIT notices and runtime hashes with each uv pin change.
- `shell.shfmt` uses `check-shfmt` for tracked working copies. Keep explicit paths subject to global and
  shfmt exclusions. Pass matching staged paths directly to shfmt through native filters. Preserve `.editorconfig`.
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
  and the Go standard library plus `flag` for Go. `rust.deny` never replaces `core.license-policy`, which remains an
  advisory report. `go.govulncheck` is `full`-only and needs the Go vulnerability database (offline mode
  requires a pre-populated module cache and local database via `-db` or mirror; an unreachable database is a failure).
  Full per-stack checks, tiers, hooks, pins, backends, licenses and guidance live in `docs/en/reference/stacks.md` and
  `docs/ru/reference/stacks.md`.
- GitHub.com consumers can exclude `ci.github` and call the published workflows directly. GitHub supports
  `main` and tags, while `ci.zizmor` requires a full commit SHA for external `uses:`. Only DevBase sets top-level
  `DEVBASE_PUBLISH_CI: 'true'` to render `@@CI_SETUP@@` as `$/.github/actions/devbase-setup`.
  Preserve scoped actionlint and zizmor exceptions, local consumer `./` references, SHA-pinned actions,
  read-only checkout and locked test preparation. See `stacks/ci/README.md`.
  The `ci` profile includes `ci.actionlint`, `ci.zizmor` and `ci.github`. Keep both linters in fast and full
  for DevBase and bootstrap projects. No ghalint substitution. Only `ci.github` supplies the five reusable
  workflows and setup action. Never overwrite the caller. Preserve the project's workflow obligations.
  Release only after a green full gate and explicit approval. Keep immutable `major.minor.patch` tags,
  moving `major.minor` and latest `main`, without a v prefix or automated publication.
- Optional `security` profile: `security` is an additive, opt-in preset over the check-only `security.secrets` and
  `security.vulnerabilities` components in the centralized catalog (`scripts/devbase.py`, `stacks/security/checks.toml`,
  no declarative profile/component manifests); `core` alone never selects it and DevBase dogfooding keeps no security
  selection. `security.secrets` declares `secrets` (`dev:check-security-secrets`,
  `gitleaks dir . --redact --no-banner --exit-code 1`, tool `gitleaks`, tier `full` only) and
  `security.vulnerabilities` declares `vulnerabilities` (`dev:check-security-vulnerabilities`,
  `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`,
  tool `trivy`, tier `full` only). Both checks are absent from `fast`/`pre-push`, have no `pre-commit` hook or hook
  snippet and materialize no artifacts or duplicate secret hook (the staged `secret-scan` hook in `core.prek`
  stays the only secret hook). Both selected checks must run in an adopted `full` tier.
  Excluding a security component removes only its own task and gate requirement. Gitleaks redaction is mandatory and no
  secret values or secret material may appear in output, logs, fixtures, docs or commits. `security.vulnerabilities`
  needs a pre-populated offline Trivy cache (`TRIVY_CACHE_DIR`; provision in a separate online setup step with
  `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`) and fails closed non-zero on a missing/unavailable
  database/cache (never a clean
  scan). `core/tools.toml` adds only `profile_tools.security = ["gitleaks", "trivy"]` reusing existing
  `gitleaks = "8.30.1"` and `trivy = "0.77.0"` pins; no new pin or `mise.toml` change is added, and Trivy `0.77.0`
  stays the single scanner pin. `packs/licenses/` and `core.license-policy` provide advisory reporting; security
  commands never run `--scanners license` or invoke the license pack and never replace the report. CI
  workflow integration (including the separate offline Trivy cache provisioning step) is a `ci-pack` boundary, not core
  or the security profile, and stack-specific security checks belong to `stack-expansion`. Security docs live in
  `docs/en/reference/security.md` and `docs/ru/reference/security.md`.
- The optional pack in `packs/licenses/` keeps the standalone `license_policy.py` adapter and `LICENSE.tmpl`.
  Core renders generic `@@CONFIG:<path>@@` placeholders from Taskfile inputs. `core.license` uses
  `DEVBASE_LICENSE.map.copyright_holder` and `copyright_year` for the optional MIT template. No spdx setting is required.
  The selected `core.license-policy` task runs only in `pre-push` and `full` as `dev:check-core-license-policy`
  with `python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`.
  Trivy 0.77.0 supplies the offline inventory. Pin `"aqua:jqlang/jq" = "1.8.2"` for lookups in the
  bundled OSADL snapshot. Look up only exact single identifiers, project first. Treat AND, OR, WITH
  and ambiguous inputs as unknown. Do not fetch data in a gate. Review the data and checksum together.
  Preserve `DEVBASE_LICENSE.map.inventory.required_locks` as coverage expectations. Ignore retired policy and MIT settings
  with a diagnostic. Report missing tools, unsupported expressions or manifests and possible conflicts without
  blocking. Require offline fixtures and bilingual evidence for coverage and failure handling.
- Node LTS `26.15.1` with npm and `package-lock.json` remains the TypeScript default. Bun stays optional
  and user-installed. Report `bun.lock`, `bun.lockb` and lockfile-less `package.json` as incomplete coverage.
  Pin admission remains a separate permissive-license review.
- Do not weaken required gates. `full` remains the merge gate; no LLM/OCR review in `pre-commit` or `pre-push`.
  Projects may explicitly exclude `core.gates` and use direct `dev:check-<profile>-<id>` calls.
  Tier adopters must map every selected check to a native Task call in full. Keep project tasks,
  including test and OpenSpec validation here. Preserve advisory scheduling only in pre-push and full.
  Measure with `task --offline dev:measure`. Reused results never substitute for required public gates.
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
  do not prove toolchain or component gates work. The license audit uses Trivy `0.77.0` and jq `1.8.2`.
  Preserve source attribution and the CC BY 4.0 notice when updating the OSADL data.
- Do not modify `vibe`, `gitlaw`, `skills` or other consuming repositories from here; DevBase is the template source.
  Their adoption and deviations belong in their own OpenSpec changes. `vibe` adoption is a separate change gated by
  the readiness gate in `docs/en/explanation/governance.md` and `docs/ru/explanation/governance.md`.
- Keep `scripts/devbase.py` Python standard-library only; the engine operates offline on a supplied checkout (remote
  tasks acquire the selected ref explicitly), and hooks work offline against local config. The license pack CLI
  `packs/licenses/license_policy.py` stays offline and reports unavailable providers without installing them.
- Documentation is localized under `docs/en/` and `docs/ru/` using the Diátaxis structure (`tutorials/`, `how-to/`,
  `reference/`, `explanation/`), with a language-switch link between every page and its counterpart. New locales use
  `docs/<locale>/` with the same structure. Keep runnable examples in sync between locales; OpenSpec artifacts, code,
  comments and commit messages remain English while conversation with the operator stays Russian.
- The DevBase skill package ships in English at `skills/devbase/SKILL.md` with optional English references
  `skills/devbase/references/foundation.md` and `skills/devbase/references/optional-packs.md`, linked from `SKILL.md`
  and discoverable or installable from this repository with `npx skills` only as an explicit operator action. Skill
  guidance requires explicit operator permission before mutating commands and forbids modifying consuming repositories;
  keep it aligned with the current foundation and settled optional packs, free of secrets or unresolved placeholders,
  and preserving `full` as the merge gate. Use `--exclude 'skills/**'` for the docs `mdformat` full check
  and `exclude: '^skills/'` for its staged hook
  so mdformat 1.0.0 on Python 3.12 does not reformat YAML frontmatter; markdownlint coverage and all gates stay intact,
  and the skill adds no profile, component, sync destination, tool pin or commit hook.
- Update docs/examples when behavior changes; keep English/Russian pages, indexes, language-switch links and fenced
  blocks in sync (including `docs/en/reference/skill.md`, `docs/ru/reference/skill.md`, `docs/en/reference/stacks.md`
  and `docs/ru/reference/stacks.md`), document remote includes, the `dev:setup` task and the no-local-checkout
  requirement consistently, and prove documented examples and fixtures with offline tests without network use or
  secrets. Offline stack fixtures never invoke `govulncheck` or depend on network tools.
- In DevBase and the Python starter, use the mise Python and uv. Prepare the development environment
  with `uv sync --locked` before type checking or testing. The dev group includes `devbase-tests`
  with pytest 9.2.0 and pytest-xdist 3.9.0. Keep the standalone pipx pin for other consumers.
  Use native pytest fixtures, isolate writable state across workers and keep tests offline. Run
  `task test` for the parallel suite or `uv run --locked --offline pytest -n 0` for serial debugging.
  Each longer tier runs tests once. Keep them out of `fast` and commit hooks.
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
