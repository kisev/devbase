# Changelog

**Language:** English | [Русский](ru.md)

All notable changes to DevBase are recorded in this file. The format follows Keep a Changelog-style sections:
`Unreleased` for pending changes and a version/date heading when a release is made, with `Added`, `Changed`, `Fixed`,
`Removed` and `Security` subsections as applicable. Entries are human-written for user-visible changes; commit messages
follow [Conventional Commits 1.0.0](../templates/planning-rules/commits.md). The canonical changelog rule lives in
[changelog.md](../templates/planning-rules/changelog.md). Language chooser: [CHANGELOG.md](../CHANGELOG.md).

## [Unreleased]

## [0.4.3] - 2026-12-30

### Security

- **Breaking**. [Repeat setup](../docs/en/how-to/update-base.md) to protect every installed
  POSIX hook against permission changes by prek. Risky edits can now block pre-push even
  without new commits. A post-event refusal cannot undo the completed Git operation.

## [0.4.2] - 2026-12-30

### Added

- `task dev:setup` can install [private Git hooks](../docs/en/how-to/update-base.md) in a
  prepared linked worktree, including on Git 2.53. The main checkout keeps its hooks.

## [0.4.1] - 2026-12-30

### Security

- **Breaking**. On POSIX, [repeat setup](../docs/en/how-to/update-base.md) to stop commits
  before prek can change permissions on tracked files with unstaged edits. Safe partial
  commits still work. Direct `prek run` is outside this protection.

## [0.4.0] - 2026-12-29

### Added

- Select individual practices without the core preset using [`DEVBASE_PRESETS: []`](../docs/en/reference/config.md).
  Existing profile settings and projects without a selector keep their defaults.

### Changed

- **Breaking**. Move selection, exact source pin and verification tasks to the root Taskfile.
  [Migrate existing settings](../docs/en/how-to/update-base.md) before retiring `.devbase/`.
  Setup preserves project edits. Explicit sync can replace committed defaults for review in Git.
  Exclude `core.gates` to run selected checks directly with your own verification tasks.
- **Breaking**. DevBase and new Python projects now run pytest in parallel with pytest-xdist.
  Run `uv sync --locked` before `task fast` or `task test`. For serial debugging, run
  `uv run --locked --offline pytest -n 0`. Existing projects keep their test settings.
- **Breaking**. [Migrate from Lefthook](../docs/en/how-to/update-base.md) to prek 0.6.2 before setup.
  Projects own `.pre-commit-config.yaml`. The hook launcher, `dev:hook`, `dev:hook-check` and `dev:staged` are gone.
  Staged Tombi runs lint and format only. The optional uv schema check remains in `fast` and `full`.
- **Breaking**. Removed `scripts/diagnose.py` and its JSON v1 interface.
  See [troubleshooting](../docs/en/reference/cli.md).
- Checks with literal arguments now run directly in the project root without a second Task process.
- **Breaking**. The license task reports evidence, possible conflicts and missing coverage without blocking.
  Trivy identifies licenses and jq reads the bundled OSADL snapshot for single identifiers.
  The old policy table, exceptions, MIT evaluator and JSON verdicts are retired.
  [Review the migration](../docs/en/reference/license-policy.md).
- DevBase contributors can use a successful local `task full` run to cover equivalent shorter tiers.
  Project gates, hooks and CI jobs keep their existing behavior.

## [0.3.0] - 2026-12-29

### Added

- A reviewed standalone standard-library `scripts/diagnose.py` can inspect known 0.2.0 project files before Task and
  emit one UTF-8 JSON v1 document with separate required/requested/available/checked facts, simultaneous provable
  causes and explicit unknown boundaries. Running it from a cold checkout executes that checkout's bytes and is not
  automatically trusted; it is not auto-installed, does not prove full hook compatibility, perform repairs or provide
  OS isolation. See the [diagnose guide](https://github.com/kisev/devbase/blob/0.3.0/docs/en/how-to/diagnose.md) and
  [diagnostics reference](https://github.com/kisev/devbase/blob/0.3.0/docs/en/reference/diagnostics.md).
- The [architecture guide](../docs/en/explanation/architecture.md) now distinguishes the current rules for managed
  files and mandatory `core` from the proposed changes to component selection and local configuration.

### Changed

- **Breaking:** When adopting or updating from a branch or tag, review the Task include checksum and supply
  the full `--target-commit`. Without it, an existing project keeps its locked commit and a fresh setup stops.
  Raw SHA includes require a matching Lefthook ref. See the [upgrade steps](../docs/en/how-to/update-base.md).
- Runtime setup reuses valid cached records unchanged and serializes same-key publishers with a ten-second bounded lock.
  It strictly inventories records, repairs missing expected files/directories, and preserves unknown or unsafe damaged
  records without automatic cleanup. Replacing an
  existing damaged record requires Linux `renameat2(RENAME_EXCHANGE)`; without atomic exchange it fails before
  changing that record, while a missing key is published by same-filesystem rename. Readers do not take the publisher
  lock: the remote Task wrapper checks the full runtime digest immediately before engine launch, including during a
  controlled exchange. Failed post-exchange verification never exchanges damaged bytes back. See the
  [base update guide](../docs/en/how-to/update-base.md) for interruption, retry and filesystem limits.

### Fixed

- Active stock Git hook migration now verifies separate backups of each old wrapper's bytes and mode and atomically
  replaces one tested Linux x86-64 path at a time after explicit maintenance-window confirmation, accepting only exact
  stock bytes with the independently verified pinned Lefthook 2.3.3 binary path, owner-only write modes and a hooks
  directory on verified local ext4-family or tmpfs storage. Interruption or a started failure retains the setup lock
  and owner review steps while preflight refusal leaves no new lock, so every prior hook remains executable with exact
  old or new bytes. Foreign files and backups are preserved, repeats require explicit owner lock removal, and DevBase
  claims neither multi-file atomicity nor protection from arbitrary writers. See the
  [update guide](../docs/en/how-to/update-base.md).
- Shared hook inventory now anchors Git/Lefthook lookup to absolute paths of the initiating worktree, refuses
  ambient `LEFTHOOK_CONFIG`, mandatory-job `exclude_tags` suppression and duplicate actual Git directory/index
  neighbors, verifies staged snapshots through the private `_pre_commit` marker/index identity rather than copied
  `.git` trees, checks duplicate existing path/device/inode identities, protects mandatory dispatcher/tag/nested-job
  exclusion, and bounds managed wrapper inspection without following links or touching foreign events and files. See
  the [update guide](../docs/en/how-to/update-base.md).
- Shared setup and offline `hook-check` verify every affected worktree's actual Git hooks directory, effective
  `core.hooksPath` origin/scope, merged Lefthook hook groups, personal configuration, launcher conflicts and extra
  known wrappers before shared writes and again under the setup lock. Incompatible or unresolved state refuses with
  exact path/reason and no shared changes; user hooks for unmanaged events stay untouched and single compatible
  projects keep working. See the [update guide](../docs/en/how-to/update-base.md).
- Simple unconditional `pre-push` `commands` and equivalent `jobs` from the effective merged Lefthook dump now
  run on every push, including empty diffs, with unchanged single invocation, arguments, stdin, order and failures.
  Mixed, filtered, conditional and personally filtered groups keep native file selection; boundaries follow the
  effective dump, so fields Lefthook omits are invisible while visible unsupported keys disable forcing. Projects
  with such `commands` can see new failures or extra work on empty pushes; see the
  [CLI reference](../docs/en/reference/cli.md).
- Gate validation rejects empty, NUL-containing, flag-like, assignment-like and recursive task names in explicit
  arrays and selected mappings before any task starts, naming the gates file, key and position or mapping key without
  the value. Legal explicit and compact declarations keep their order, repetition, mappings and independent tiers.
- Gate validation rejects mapping a selected check to another check's generated `dev:check-*` task in compact and
  explicit forms, and enforces `strict_tiers` for the selected `core.license-policy` mapping and separately scheduled
  generated task in `pre-push`/`full`, outside `fast`. Project wrappers and independent explicit tiers stay valid;
  violations are listed without rewriting gates.
- License policy validation rejects the reserved `UNKNOWN` marker, including whitespace-padded forms, in project and
  custom `--policy` table `allow` before scanning and names the field. Explicit per-package exceptions with reasons,
  deny precedence, reviewed additional identifiers, schema version 1 and JSON v1 output stay unchanged. See the
  [license policy reference](../docs/en/reference/license-policy.md).
- Generated `go.fmt` checks now run `files=$(gofmt -l .) && test -z "$files"`, preserving `gofmt` exit status and
  stderr. Unformatted files, Go syntax errors and a missing `gofmt` binary fail `fast` and `full`; Task returns its own
  `201` status and shows the underlying `gofmt` status in the diagnostic. See the
  [stack reference](../docs/en/reference/stacks.md).
- `dev:check` compares string pins and table `version` pins with exactly three ASCII numeric components against
  `core/tools.toml`. Mismatches report non-fatal `TOOL_DRIFT`; ranges, `latest`, incomplete versions and other
  non-comparable forms report `TOOL_AMBIGUOUS` without echoing the pin value. Both warnings preserve the exit status
  and never rewrite `mise.toml`. See the [drift guide](../docs/en/how-to/manage-drift.md).
- `CI=true` DevBase tasks and direct engine invocations now require matching local `DEVBASE_SOURCE` and
  `DEVBASE_TASKFILE` paths and fail before source acquisition, runtime cache access, engine launch or writes when the
  pair is missing, incomplete or mismatched. Direct operations require matching `--devbase`, reject `--remote` and
  refuse `setup`; verified sync stays pinned to `No changes` or fails closed on drift, while Task include loading and
  project tasks without DevBase stay separate. See the [CI reference](../docs/en/reference/ci.md).
- Shared Lefthook remote launchers now use native Lefthook 2.3.3 ref encoding, doubling every `-` so `test-ref` maps to
  `devbase-test--ref`; `main`, `0.2.0` and full commit SHA paths stay unchanged, unsupported refs fail before shared
  writes, and stale single-hyphen paths are preserved. See the [update guide](../docs/en/how-to/update-base.md).

## [0.2.0] - 2026-12-22

### Added

- MIT projects can [preview dependency use](../docs/en/reference/license-policy.md#opt-in-mit-compatibility)
  before building and opt into offline verification of a source-copy delivery.
- `docs.tombi` can [check `tool.uv` offline](../docs/en/reference/stacks.md) on selected
  `pyproject.toml` files even with an empty schema cache.
- `dev:measure` now measures `[tier_end]` levels in one pass and reports the first failure per tier.
- Offline pnpm checks can fill missing project and package-manager license terms from
  [verified local archives](../docs/en/how-to/choose-license-policy.md).
- Projects with nested [verification tiers](../docs/en/reference/gates.md) can list tasks once in
  `required` and name the last task of each shorter tier in `[tier_end]`.
- License checks accept `Unicode-3.0` and recognize four reviewed legacy Cargo license pairs.
- License checks can require specific workspace locks with `license.inventory.required_locks`.
- `docs.tombi` can now use a [project-owned `tombi.toml`](../docs/en/reference/stacks.md) while keeping both
  offline checks and staged hooks. Sync preserves the file when ownership changes.

### Changed

- Setup explains why a [shared hook migration](../docs/en/how-to/update-base.md) stopped and rejects
  linked inputs in either worktree. The DevBase skill now guides updates of existing consumers.
- DevBase's `dev:fast`, `dev:pre-push` and `dev:full` follow the public task order.
  [Tier measurement](../docs/en/reference/gates.md) runs 16 tasks instead of 45.
- New Tauri 2 projects use supported Vite 7.3.8 with Vitest 5.1.2. The generated npm lock passes the
  default license policy on all recorded platforms.
- Sync keeps short manifest lists inline for Oxfmt. Isolated Linux checks reuse the verified runtime from
  ordinary setup. Review the [updated Task include](../docs/en/how-to/adopt-components.md) before syncing.
- The [license check](../docs/en/reference/license-policy.md) verifies each npm lock separately, including
  development and optional dependencies. It checks full license texts for ambiguous Python grants and
  accepts `BlueOak-1.0.0` with its distribution notice requirement.
- **Breaking:** DevBase now keeps its engine, hooks and license policy outside the project.
  [Migrate the project entrypoints](../docs/en/how-to/update-base.md), run `task dev:sync`, then `task dev:setup`.
  Setup installs hooks and restores the locked revision on each clone.
- **Breaking:** `shell.shfmt` checks tracked scripts only. Add new scripts to the Git index before checking them.
  Its task and staged hook share path exclusions, including nested
  paths with spaces. The hook checks indexed content even when the working copy differs.

### Fixed

- `LEFTHOOK_VERBOSE=1` keeps [hook diagnostics](../docs/en/reference/cli.md) without breaking JSON inspection.
- Shared hook setup now rejects hard-linked configuration and entrypoint files in
  either worktree before proposing or applying a migration.
- Read-only pre-commit jobs now check staged content during partial commits and report
  missing working files before Lefthook filters them out.
- Each required lock must contribute external dependencies. License checks now verify the BSD grant for
  colorama 0.4.6 and distinguish malformed uv wheel records, absent pins and missing cached files.
- Setup installs configured `commit-msg` and `pre-push` hooks alongside `pre-commit`.
  Offline hook verification now detects missing, modified and non-executable wrappers.
- Both Tombi hooks now reach nested TOML files with Lefthook's `doublestar` matcher.
  [Native overrides](../docs/en/reference/stacks.md) let projects lint vendored files without checking their layout.
- License checks reconcile pnpm development, transitive and platform packages per lock and report package-manager
  dependencies separately. Missing uv metadata now shows incoming markers and wheel availability.
- License findings distinguish bundled notices from grants, recognize Cargo's legacy `MIT/Apache-2.0` alternative
  and identify setuptools test eggs only after verifying ownership, path, size and hash.

## [0.1.0] - 2026-12-22

### Added

- License checks can read missing uv platform versions from a complete set of cached wheels verified against
  the owning `uv.lock`, without installing those versions.
- Optional Linux launcher `scripts/task_isolated.py` gives independent online Task processes private caches
  before Git includes load.
- Multilingual changelog convention with `changelog/en.md`, `changelog/ru.md` and root `CHANGELOG.md` language
  chooser, copyable rule in `templates/planning-rules/changelog.md`, bootstrap common skeleton files, skill guidance
  and documentation, with no automatic generator, tool or new required gate.
- OpenSpec-driven DevBase foundation with meta-specifications, additive profile presets, first-class components,
  centralized catalog, deterministic hooks, offline standard-library sync/check engine, `fast`/`pre-push`/`full`
  gates, content-based `base_fingerprint`, pinned `base_source` and `schema_version = 3` manifest provenance.
- License policy pack under `packs/licenses/` with standalone offline `license_policy.py`, canonical
  `license-policy.toml`, MIT `core.license` artifact component and `core.license-policy` check in `pre-push`/`full`
  with no commit hook.
- Stack expansion: Python (`python.uv`, `python.pytest`), TypeScript (`typescript.oxlint`, `typescript.oxfmt`,
  `typescript.tsc`, `typescript.vitest` on Node LTS `26.15.1` with npm), Rust (`rust.nextest`, bans/sources-only
  `rust.deny`) and Go (`go.fmt`, `go.vet`, `go.staticcheck`, full-only `go.govulncheck`).
- Optional `ci` profile over `ci.actionlint`, `ci.zizmor` and `ci.github` with managed reusable workflows, composite
  `devbase-setup` action, project-owned CI caller and documented release policy.
- Optional `security` profile over `security.secrets` and `security.vulnerabilities` with redacted gitleaks and offline
  Trivy checks in `full` only, mapping into `[profile_checks]` and keeping `core.license-policy` authoritative.
- Offline standard-library bootstrap renderer `scripts/bootstrap.py` with common skeleton, Python/TypeScript/Rust/Go
  templates and optional docs-site and Tauri 2 Rust GUI templates, including composed `AGENTS.md` guidance.
- English DevBase skill package `skills/devbase/SKILL.md` with foundation and optional-packs references.
- Conventional Commits 1.0.0 commit convention for DevBase and inherited projects as a documented convention without a
  new required hook, task, CI check or tool.

### Changed

- New projects use Python 3.15.3 and, where selected, Node LTS 26.15.1, Rust 1.100.1, Tombi 1.12.1,
  markdownlint-cli2 0.25.0, Oxlint 1.99.0 and Oxfmt 0.84.0. The docs workflow requires Node 26.15.1.
- GitHub.com callers can reuse the published workflows without local copies. Setup follows the called revision
  and exports the verified project base. The full gate provisions Trivy when vulnerability checks are selected.
- Remote setup initializes missing gates and preserves existing tasks. The include selects the fetched ref.
  Floating checks detect local configuration changes even when `main` advances.
- Documentation is organized by Diátaxis in English and Russian with language-switch links, shared fenced blocks and
  offline docs tests.
- DevBase dogfoods its component selection with root configuration and `LICENSE` materialized as managed files recorded
  in `.devbase/manifest.json`.

### Fixed

- License checks now report each `uv.lock`, `Cargo.lock` and `pnpm-lock.yaml` separately. Prepare metadata for
  every workspace and locked Python platform version before running the offline check.
- Remote tasks isolate Git checkout operations from hook settings. Review any pinned checksum for the changed
  `remote/taskfile.yml`. Project hooks must isolate Task before it loads Git includes.
- Remote tasks and CI can fetch a SHA-256 DevBase repository when Git defaults to SHA-1.

### Security

- Secrets belong only in environment variables and must not appear in files, fixtures, examples, logs, docs or commits.
- Hooks stay deterministic, file-scoped and offline with no network fetch or generative LLM/OCR review.
- Optional security checks redact findings and require a pre-populated offline Trivy cache; the license policy check
  remains the authoritative dependency license gate.
