# stacks Specification

## Purpose

Defines the expanded Python and Rust profiles and the new optional TypeScript and Go profiles over the centralized
DevBase component catalog, including executable checks, hooks, tiers, exact permissive pins, compatibility,
preferred-dependency guidance, offline tests and baseline evidence.

## Requirements

### Requirement: Python profile includes uv and pytest components

The `python` profile MUST include `python.uv` and `python.pytest` alongside `python.ruff` and `python.ty`.
`python.uv` MUST pin `uv = "0.14.0"` and declare `uv lock --check` in `fast`/`full` with a `python.uv` hook.
`python.pytest` MUST declare `uv run pytest` in pre-push/full without a hook.
DevBase and its Python starter MUST use pytest 9.2.0 and compatible pytest-xdist
from their uv locks. The standalone `"pipx:pytest" = "9.2.0"` pin remains available
for other projects.

#### Scenario: Python preset generates uv and pytest checks

- **WHEN** a tiered project selects the `python` profile and runs `dev:sync`
- **THEN** generated tasks include `dev:check-python-uv-lock` (`uv lock --check`, `fast`/`full`) and
  `dev:check-python-pytest` (`uv run pytest`, `pre-push`/`full`), each selected check maps in the root Taskfile to a
  task in `full`, and the `python.uv` hook job is present
- **AND** the Python starter uses one test execution per longer tier even with both task names available

#### Scenario: Python pytest stays out of fast and commit hooks

- **WHEN** gates and pre-commit configuration are rendered for a project selecting `python.pytest`
- **THEN** `dev:check-python-pytest` is absent from `fast`, no `pytest` hook job exists, and the hook set stays
  deterministic and file-scoped

#### Scenario: Python components are individually selectable

- **WHEN** a project selects only `python.uv` or excludes `python.pytest` from the `python` preset
- **THEN** only selected component artifacts, generated tasks and hook jobs are materialized and unselected components
  produce none

#### Scenario: Locked project tools are sufficient

- **WHEN** DevBase or a fresh Python starter runs tests with no standalone pytest on PATH
- **THEN** the prepared uv environment provides both the runner and plugin
- **AND** selecting the generic Python component in another project neither forces
  xdist flags nor rewrites that project's dependencies

### Requirement: TypeScript profile provides Oxc, tsc and Vitest components

The new optional `typescript` profile MUST include `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and
`typescript.vitest`, materialize `.oxlintrc.json`/`.oxfmtrc.json` templates, and declare checks `oxlint .`,
`oxfmt --check .` and `tsc --noEmit` in `fast`/`full`, `vitest run` in `pre-push`/`full`, plus a `typescript.oxlint`
hook.

#### Scenario: TypeScript preset generates checks, templates and hook

- **WHEN** a tiered project selects the `typescript` profile and runs `dev:sync`
- **THEN** tasks for `oxlint .`, `oxfmt --check .`, `tsc --noEmit` (`fast`/`full`) and `vitest run`
  (`pre-push`/`full`) are generated, `.oxlintrc.json` and `.oxfmtrc.json` are rendered without leftover placeholders,
  the `typescript.oxlint` hook job is present, and every selected check maps in `full`

#### Scenario: TypeScript components are selectable and excludable

- **WHEN** a project selects an individual `typescript.*` component or excludes `typescript.vitest`
- **THEN** only selected artifacts, generated tasks and hook jobs are materialized and unselected components produce
  none

#### Scenario: Vitest stays out of fast and commit hooks

- **WHEN** gates and pre-commit configuration are rendered for the `typescript` preset
- **THEN** `dev:check-typescript-vitest` is absent from `fast` and no hook exists for `typescript.oxfmt`,
  `typescript.tsc` or `typescript.vitest`

### Requirement: TypeScript toolchain pins Node LTS with npm

The `typescript` profile MUST use existing `node = "26.15.1"` with npm as the pinned default runtime and MUST pin
`"npm:typescript" = "7.1.2"`, `"npm:vitest" = "5.1.2"`, `"npm:oxlint" = "1.99.0"` and `"npm:oxfmt" = "0.84.0"` in the
canonical tool table and project toolchain mirror, without pinning Bun.

#### Scenario: TypeScript toolchain pins are canonical and Bun-free

- **WHEN** `core/tools.toml`, `mise.toml` and `[profile_tools]` are inspected for the `typescript` profile
- **THEN** `node = "26.15.1"` and the four npm tool pins match between canonical and project toolchain metadata, the
  profile tool list contains those five tools, and no `bun` pin or Bun profile tool exists

### Requirement: Legacy node profile and TypeScript collisions fail closed

The existing `node` profile and `node.oxlint`/`node.oxfmt` components MUST remain unchanged. Selecting effective
components that materialize the same destination, including `node` with `typescript`, `node.oxlint` with
`typescript.oxlint`, or `node.oxfmt` with `typescript.oxfmt`, MUST fail closed before writing with an error naming the
colliding destination and components, never silently overwriting, merging or sharing.

#### Scenario: Legacy node preset continues independently

- **WHEN** a project selects only the `node` profile
- **THEN** its `.oxlintrc.json`, `.oxfmtrc.json`, `oxlint`/`oxfmt` checks, tiers and `node.oxlint` hook are unchanged

#### Scenario: Selecting node and TypeScript together is rejected before writes

- **WHEN** a project selects both `node` and `typescript` profiles (or the conflicting individual components) and runs
  sync or check
- **THEN** the command exits non-zero before writing, names the colliding destination (`.oxlintrc.json` or
  `.oxfmtrc.json`) and both components, and leaves project files unchanged

#### Scenario: Excluding conflicting components resolves the selection

- **WHEN** a project excludes the conflicting component from one side, for example `node.oxlint`/`node.oxfmt`, so the
  effective selection has unique destinations
- **THEN** sync succeeds with the remaining components and no duplicate destination is materialized

### Requirement: Bun is not pinned and remains unsupported by license policy

Bun MUST NOT be pinned in `core/tools.toml` or `mise.toml`, MUST NOT be a default runtime or dependency of DevBase
templates, hooks or checks, and `bun.lock`, `bun.lockb` and lockfile-less `package.json` MUST yield an incomplete
audit on supporting revisions after 0.3.0.
Documentation MAY describe Bun only as an optional user-installed tool with its license caveat:
GitHub reports `NOASSERTION` and statically linked LGPL components.

#### Scenario: Toolchain tables stay Bun-free

- **WHEN** `core/tools.toml`, `mise.toml` and `[profile_tools]` are inspected
- **THEN** no `bun` pin or Bun profile tool exists and the `typescript` profile uses `node` with `npm:typescript`,
  `npm:vitest`, `npm:oxlint` and `npm:oxfmt`

#### Scenario: Bun manifests still fail closed

- **WHEN** the 0.3.0 and advisory revisions inspect Bun locks or a lockfile-less `package.json`
- **THEN** the 0.3.0 pin fails closed, while the advisory revision names the gap and continues

#### Scenario: TypeScript docs state Node LTS default and Bun caveat

- **WHEN** a reader opens the TypeScript stack guidance in either locale
- **THEN** Node LTS with npm is documented as the pinned/default runtime, Bun is optional and user-installed with the
  license caveat, and no Bun lockfile support is claimed

### Requirement: License policy remains unchanged

Stack selection MUST leave the advisory license task in pre-push and full when selected,
outside fast and hooks. Stack components MUST NOT change findings into a pass condition,
introduce their own license policy or duplicate the audit.

#### Scenario: License pack and check semantics stay unchanged

- **WHEN** the change is reviewed or tested
- **THEN** `packs/licenses/` and `core.license-policy` retain advisory behavior, `dev:check-core-license-policy` remains
  in `pre-push`/`full`, absent from `fast`, and has no hook job

#### Scenario: Stack additions do not alter license policy

- **WHEN** `rust.deny` or any TypeScript/Python/Go component is selected
- **THEN** no new license rules, scanner or policy tier are introduced and the license pack fixtures still pass
  with nonblocking outcomes

### Requirement: Rust profile includes nextest and cargo-deny bans/sources

The `rust` profile MUST include `rust.nextest` (pin `cargo-nextest = "0.9.154"`, `cargo nextest run` in
`pre-push`/`full`) and `rust.deny` (pin `cargo-deny = "0.22.3"`, `cargo deny --offline check bans sources` in
`pre-push`/`full`). `rust.deny` MUST manage `deny.toml` from a template containing `[bans]` and `[sources]` only,
without `[licenses]` or `[advisories]`, while `core.license-policy` reports separately.

#### Scenario: Rust preset generates nextest and deny checks

- **WHEN** a tiered project selects the `rust` profile and runs `dev:sync`
- **THEN** generated tasks include `dev:check-rust-nextest` (`cargo nextest run`, `pre-push`/`full`) and
  `dev:check-rust-deny` (`cargo deny --offline check bans sources`, `pre-push`/`full`), both map in `full`, and
  `deny.toml` is rendered

#### Scenario: deny.toml stays limited to bans and sources

- **WHEN** the rendered `deny.toml` and `rust.deny` hook coverage are inspected
- **THEN** it parses as TOML with `[bans]` and `[sources]` only, contains no `[licenses]` or `[advisories]` section or
  advisory database URL, and neither `rust.nextest` nor `rust.deny` has a hook

#### Scenario: Rust license policy remains authoritative

- **WHEN** `cargo-deny` reports a finding or passes and `core.license-policy` is selected
- **THEN** `core.license-policy` reports separately from cargo-deny and remains mapped in `full` for tier adopters
- **AND** excluding `rust.deny` removes only its bans/sources check and artifact

### Requirement: Go profile provides gofmt, go vet, staticcheck and govulncheck

The new optional `go` profile MUST include `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`. It MUST pin
`go = "1.27.5"`, `staticcheck = "2026.2.2"` and `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`. Checks MUST be
`gofmt -l` (`fast`/`full`, with a `go.fmt` hook), `go vet ./...` (`fast`/`full`), `staticcheck ./...`
(`fast`/`full`) and
`govulncheck ./...` (`full` only, no hook or `pre-push`).

#### Scenario: Go preset generates checks and the gofmt hook

- **WHEN** a tiered project selects the `go` profile and runs `dev:sync`
- **THEN** tasks for `gofmt`, `go vet`, `staticcheck` and `govulncheck` are generated with their declared tiers and
  mapped in `full`, and `go.fmt` runs `gofmt -l` on staged `*.go` files

#### Scenario: Missing Go check mapping is rejected

- **WHEN** a tier adopter’s selected Go component check is omitted from the Taskfile or its mapped task is
  missing from `full`
- **THEN** gate validation fails non-zero and names the missing Go check key

#### Scenario: govulncheck is full-only with a documented database caveat

- **WHEN** gates, hooks and Go documentation are inspected
- **THEN** `govulncheck ./...` appears in `full` only, has no hook or `pre-push` entry, docs state the vulnerability
  database/network caveat and offline cache/mirror behavior, and an unreachable database is treated as a failure
  rather than a passing scan; offline unit fixtures do not invoke `govulncheck` or require network

#### Scenario: Go components are selectable and Go basics are documented

- **WHEN** a project selects or excludes individual Go components, or reads Go guidance in either locale
- **THEN** only selected components materialize tasks/hooks, and docs state that `gofmt` and `go vet` ship with Go and
  recommend standard-library-first dependencies

### Requirement: Preferred dependency guidance is documented in both locales

Documentation under `docs/en/` and `docs/ru/` with language-switch links and stack READMEs MUST record preferred
dependencies and higher-sprawl alternatives per stack with matching runnable examples, and license review plus
clean-install/binary-start/baseline evidence for each new DevBase pin, separate from advisory consumer results.

#### Scenario: Both locales describe per-stack preferred guidance

- **WHEN** a reader opens the stack guidance and reference pages in either locale
- **THEN** they find equivalent guidance covering Python `uv`/`ruff`/`ty`/`pytest` with explicit rejected
  higher-sprawl alternatives (no duplicate environment/lockfile manager, lint/format stack, type checker or test
  runner, and no third-party runtime dependencies for standard-library starters), one TypeScript Oxc stack plus `tsc`
  and Vitest on Node LTS/npm with the Bun optional caveat, Rust `clap`/`cargo-nextest` and the `cargo-deny` boundary,
  Go standard-library-first guidance and the `govulncheck` caveat, runnable examples and language-switch links,
  verified offline by documentation tests

#### Scenario: Documentation has no stale Bun default or lockfile claims

- **WHEN** English and Russian stack documentation is checked
- **THEN** Node LTS/npm is described as the pinned/default runtime, Bun is only optional and user-installed with the
  license caveat, and no `bun.lock` support or Bun pin claim appears

### Requirement: Stack expansion has offline tests and baseline evidence

Each expanded or new stack MUST have offline tests covering preset equivalence, component selection/exclusion,
generated task names and tiers, hooks, gate mappings, template rendering, pin/backend metadata, collision behavior and
documented examples without network or secrets. Both baseline pages MUST record exact commands, exit codes and
durations for clean install/binary starts of new tools, stack checks, sync/check, gates, tiers and validation.

#### Scenario: Offline stack suites cover all four stacks

- **WHEN** the unit suite runs offline in the repository checkout
- **THEN** Python, TypeScript, Rust and Go stack fixtures verify profiles, components, checks, hooks, templates, pins
  and collision behavior without network access or secrets

#### Scenario: Both baselines record executed evidence

- **WHEN** the change is verified before archive
- **THEN** both baseline pages record exact commands, exit codes and durations for clean toolchain install and binary
  starts of new pins, stack checks, `task dev:sync -- --dry-run`, `task dev:check`, gates, `task fast`,
  `task pre-push`, `task full`, `task dev:measure`, the full unit suite, lint/format/type checks and
  `openspec validate --all`, with no failed command hidden and unchanged required gates in `full`

#### Scenario: Advisory verify closeout is recorded

- **WHEN** the change is ready for archive
- **THEN** the advisory `openspec-verify-change` (`opsx verify`) result is recorded and CRITICAL findings are fixed;
  `task full` and `openspec validate --all` remain required and commit/archive still requires explicit operator
  approval

### Requirement: Shell format checks share tracked file selection

With `shell.shfmt` selected, `dev:check-shell-shfmt` directly and in any adopted `fast` and `full` tiers MUST
check existing
regular tracked `.sh` working copies once each. Tree checks MUST exclude
`.git` and `.agents` directories and honor the project exclusion rules
from Taskfile inputs and native hook filters. Explicit paths MUST only narrow the selection. Empty selections
MUST pass without invoking shfmt. Git, configuration and tool failures MUST block the check.

#### Scenario: Installation and explicit paths

- **WHEN** `root.sh`, `a/b/c/two words.sh` and `vendor/tool.sh` are tracked with `vendor/**`
  excluded and untracked scripts appear in `.venv` and `node_modules`
- **THEN** only the first two scripts are checked, including when all paths are explicitly
  supplied with duplicates

#### Scenario: Project indentation

- **WHEN** a consumer excludes `core.editorconfig`, uses four spaces in `.editorconfig`
  and syncs twice at the same base revision
- **THEN** the config bytes survive, the second sync makes no changes and two-space
  indentation in a tracked conditional fails

### Requirement: Shell hooks check staged script content

Selected shell formatting hooks MUST pass matching staged scripts directly to shfmt in check
mode. Selection MUST use native file filters, including the delivered exclusions. No staged
Python file reader or alternate index manager is required. Tree checks retain their own selection.

#### Scenario: Partial staging in an alternate index

- **WHEN** a project invokes its hook with an alternate index and partial edits
- **THEN** native selection and restoration apply without an additional DevBase index reader

#### Scenario: Nested paths and project indentation

- **WHEN** a staged `a/b/c/two words.sh` conflicts with the project's indentation
- **THEN** the hook reports the formatting error without applying a fix

#### Scenario: Excluded changes only

- **WHEN** the staged list contains only deletions, excluded scripts and unrelated files
- **THEN** the formatter does not run

### Requirement: Tombi respects native per-check overrides

Selected `docs.tombi` MUST retain direct offline lint and format checks and include both in adopted fast and
full tiers. Tree and staged
checks MUST honor native `[[overrides]]` and `[files]` exclusions in project-owned `tombi.toml`.
The native manager MUST pass matching root and nested files to each selected check.

#### Scenario: Preserve vendored formatting

- **WHEN** formatting is disabled for `vendor/**/pyproject.toml` and a matching file violates lint
- **THEN** lint fails and format passes in both scopes without writes

#### Scenario: Reverse the selection and mix files

- **WHEN** a root file disables only lint and a commonly excluded file is staged with it
- **THEN** the root file still fails formatting and the excluded path fails neither check

#### Scenario: Remote advances before resync

- **WHEN** the remote advances after setup
- **THEN** the delivered jobs keep handling nested paths with spaces offline

### Requirement: Optional offline uv schema validation

`overrides.tombi_uv` MUST accept only unique exact project-relative `pyproject.toml`
paths with `docs.tombi` selected. Ordinary lint and format MUST retain their coverage.
After successful lint the tree check MUST retain the additional offline Tombi batch for
opted-in paths in fast and full, respecting file and lint exclusions. Staged hooks MUST
use native Tombi lint and format only. Empty selections MUST add no invocation.

#### Scenario: Explicit scope and filters

- **WHEN** a root file and a nested path with spaces are opted in and format alone is disabled
- **THEN** a string `tool.uv.package` fails and a Boolean passes regardless of cache state
- **AND** files excluded from lint remain outside the extra validation

#### Scenario: Partial stage

- **WHEN** only the nested file is staged and it violates a rule exclusive to the extra uv schema
- **THEN** the staged jobs run ordinary Tombi checks and invoke no schema helper
- **AND** fast and full still detect that violation on the corresponding working copy

### Requirement: Verified uv schema input

The synced runtime MUST bind the original uv 0.14.0 schema, MIT notice and provenance to
the DevBase revision and tool pin. Missing or corrupt evidence, unsafe paths and conflicting
directives MUST fail closed without fetching replacements.

#### Scenario: Broken evidence

- **WHEN** the verified schema is removed or altered after sync
- **THEN** offline validation fails even with a populated user cache

#### Scenario: Conflicting schema

- **WHEN** a selected file redirects validation to a permissive schema
- **THEN** the check fails without accepting that schema as evidence

### Requirement: Staged path readers see indexed content

For ordinary partially staged text files that pass the temporary permission check,
the native manager MUST run eligible checks against the staged version and restore pending
edits on normal success or failure. DevBase MUST expose the manager's limitations, including
temporary worktree changes. Tree jobs MUST retain working-copy semantics. The check MUST NOT
attempt to restore files, alter the index or repair permissions.

#### Scenario: Split edits

- **WHEN** an ordinary Python file with safe permissions has a lint failure only in its staged version
- **THEN** the commit fails and the pending fix is restored
- **AND** reversing the inputs permits commit while the tree linter still sees the pending error

### Requirement: Go formatting check propagates gofmt failures

The generated `go.fmt` check MUST execute `files=$(gofmt -l .) && test -z "$files"` without redirecting stderr into
stdout. It MUST succeed only when `gofmt -l .` exits zero and prints no unformatted file names. A non-zero `gofmt`
status MUST fail the check with its diagnostic on stderr, and a non-empty formatted-file list at exit zero MUST fail the
check.

#### Scenario: Formatted sources pass

- **WHEN** `gofmt -l .` exits zero with empty stdout and the generated `dev:check-go-gofmt` task runs through native
  Task
- **THEN** the task exits zero and reports no formatting failure

#### Scenario: Unformatted sources fail

- **WHEN** `gofmt -l .` exits zero and lists an unformatted Go file on stdout
- **THEN** the task exits non-zero

#### Scenario: Syntax error preserves failure and stderr

- **WHEN** `gofmt -l .` exits with status 2, writes a syntax diagnostic to stderr and leaves stdout empty
- **THEN** the task exits non-zero with the `gofmt` status and the diagnostic remains visible on stderr

#### Scenario: Missing gofmt preserves failure and stderr

- **WHEN** `gofmt` is absent from the task environment so the shell reports command not found on stderr with empty
  stdout
- **THEN** the task exits non-zero and the command-not-found diagnostic remains visible on stderr

#### Scenario: Tiers preserve gofmt failures in a synthetic consumer

- **WHEN** a synthetic project maps `go.gofmt` to `dev:check-go-gofmt` in `fast` and `full` and runs those tiers for
  each of the four cases
- **THEN** only the formatted case passes and every failing case exits non-zero with its stderr diagnostic preserved

#### Scenario: Standard Go hook remains unchanged

- **WHEN** staged Go files include a path with spaces
- **THEN** the configured hook passes each matching path as one argument to `gofmt -l`
- **AND** both tool errors and listed formatting violations block the commit

### Requirement: Stack checks are independent of tier adoption

On the supporting revision after 0.3.0, all stack tier placements and mappings MUST apply
only to consumers using core.gates. Each selected stack check MUST remain directly callable
without tiers, with its documented tool, options, inputs and failure behavior.

#### Scenario: Standalone stack

- **WHEN** a project selects Python, Tombi and CI linters without core.gates
- **THEN** check validation needs no full task and direct checks run without tier definitions
- **AND** a bad source file or missing required executable still fails its check

### Requirement: Prevent mode changes during unstaged file handling

After DevBase 0.4.2, every installed POSIX hook MUST stop before prek 0.6.2 if recreating
any tracked regular file with unstaged edits under the current umask could change its permissions
or inspection fails. They MUST use the active index regardless of job filters. Refusal MUST
preserve the worktree and index, explain the risk or error and name the path when known
without disclosing file contents.

#### Scenario: Unrelated tracked file would gain permissions

- **WHEN** only a Python file is staged and an unrelated tracked text file with unstaged
  edits has mode `0600` under umask `002` or `022`
- **THEN** the commit stops before prek hides edits, even if the Python job would pass
- **AND** the diagnostic identifies the text file and suggests a safe way to proceed

#### Scenario: Partial edit would gain or lose permissions

- **WHEN** a partially staged file has mode `0644` or `0755` under umask `002`,
  or mode `0664` under umask `022`
- **THEN** the hook refuses the operation before invoking prek
- **AND** the staged and unstaged bytes and the original permissions remain intact

#### Scenario: Ordinary work can proceed

- **WHEN** the affected regular files have modes compatible with their indexed executable
  bits and the current umask, including `0644` and `0755` under umask `022`
- **THEN** the hook passes control to prek and preserves native file selection and exit status
- **AND** untracked files, unchanged tracked files and fully staged files with no pending
  edits do not independently trigger a refusal

#### Scenario: Inspection fails

- **WHEN** the hook cannot determine the affected paths or read a required file's metadata
- **THEN** it reports an inspection error and stops before prek starts

#### Scenario: An existing remote branch would trigger a mode change

- **WHEN** a local branch advances an existing remote branch while a tracked file outside
  the job filters has unstaged edits and mode `0600` under umask `002`
- **THEN** pre-push fails before launching prek and identifies the path without changing its mode
- **AND** no project job runs and the remote branch stays at its previous commit

#### Scenario: Protection precedes native event selection

- **WHEN** Git invokes a protected hook with an unsafe worktree, even for an update
  that would otherwise trigger no project job
- **THEN** the guard refuses the hook without reading its standard input or starting prek
- **AND** the guide makes clear that this can stop a push without new commits

#### Scenario: An event occurs after a Git operation

- **WHEN** a selected post-event hook detects a mode risk
- **THEN** it reports the refusal and leaves the pending edit untouched by prek
- **AND** the guide explains that refusal cannot reverse the completed Git operation
