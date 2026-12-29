# Design

## Context

At 0.3.0 the remote include selects a verified runtime. A simple check then passes through
scripts/devbase.py, a synthetic YAML task and Task reading standard input. The obsolete
stacks/core/files/.devbase/taskfile.yml.tmpl is absent. Tests still use the renderer as a proxy
for execution. The separate pre-Task diagnostic duplicates selection and Git metadata handling.
On a disposable 0.3.0 checkout it detected a missing taskfile.yml, reported a malformed one as
passed and returned NEIGHBOR_UNKNOWN on a healthy sibling layout outside the project root.
The bounded static contract explains both limits. No Task, hook or CI entrypoint depends on it.

## Goals / Non-Goals

Shorten check dispatch and retire the separate static diagnostic. Keep one trusted catalog,
the existing loader, verified source pair in CI, hardware-independent offline tests and real
Git hook tests. Use prek as the only DevBase hook manager. Keep configuration portable to pre-commit.
No generic migration tool, second catalog, replacement doctor or new hook dispatch layer.

## Decisions

- After the existing selection, integrity and check-name checks, launch a simple fixed command from
  the reviewed catalog as literal arguments with inherited output and project cwd. Limit this to
  plain program and argument tokens separated by single spaces. A conservative allowlist of plain
  characters suffices for Ruff and Tombi. Fall back for quoting, expansion, assignments,
  operators, unusual whitespace or any ambiguity. Never interpolate caller data into commands.
- Preserve native Task execution for genuine shell expressions using a minimal single-command
  representation. Do not implement shell parsing, add shell=True, or change pipeline behavior.
  Keep core.sync-check, project wrappers and the successful tree Tombi lint
  follow-up intact. Preserve duplicate and collision diagnostics where they protect real inputs.
- Remove obsolete production rendering of lists of tasks and the unused template placeholder
  after replacing synthetic tests with calls through the current public path. Preserve recognition
  and protected retirement of tracked legacy files during migration. Do not remove a working public
  entrypoint because its name resembles an old template.
- Compare process traces, success and failure with a pinned 0.3.0 fixture. Count the nested Task
  below the selected public check separately from legitimate gate and wrapper calls. Record removed
  branches and net production dispatch code. Reject a second general execution framework even if faster.
- Remove the standalone script, its protocol, tests and guides together. Retain the actual errors
  from Task, setup, sync, dev:check and prek. Existing measurement JSON stays independent.
  Reimplementing the pre-Task tool as a Task command would still require loading the broken input.
- For missing or malformed entrypoints, document checking the reviewed files and tool availability
  before executing anything. Only on a trusted, prepared checkout use the existing offline commands.
  Never imply that loading Task in an untrusted repository provides a read-only inspection.
- Replace the root Lefthook file, remote launcher, generated nested jobs and `scripts/devbase_hooks.py`
  with a root `.pre-commit-config.yaml`. Render selected local hook entries at delivery time. Use
  `repo: local`, `language: unsupported` for preinstalled mise tools, native regex filters and explicit
  stages. Keep the existing component catalog. Include core checks only when selected. Keep
  pre-commit compatibility as a fixture check without installing another manager in consumer projects.
- Pin prek and replace `core.lefthook` and `core.lefthook-validate` with `core.prek` and
  `core.prek-validate`. Use `prek validate-config .pre-commit-config.yaml` because implicit discovery
  can succeed with zero files. Explicit setup uses `prek install` on a prepared project. No forced
  installation, automatic removal or discovery of other worktrees. Do not install during sync or CI.
- Use `default_install_hook_types` for declared events. Keep project commit-msg checks opt-in.
  An unconditional pre-push gate can invoke the project Task target with `always_run: true`
  and `pass_filenames: false`. Use native arguments for shfmt and preserve gofmt failures using the
  existing shell expression with quoted positional filename arguments. Keep custom checks in Task.
- Retire `dev:hook`, `dev:hook-check`, `dev:staged`, old wrapper options, migration, preflight,
  shared hook cache and raw-SHA coupling to a second remote. Preserve Task source verification.
  Do not reproduce these mechanisms in Task, shell, tests or a background process.

## Risks / Trade-offs

- Direct invocation can change shell behavior. Use a deliberately narrow literal subset and keep
  tests for Go substitution, markdown globs, pipeline errors, runtime paths and optional Tombi rules.

- Task or the host may mask a missing binary. Exercise the installed Task release with local tool
  doubles and the real offline tool, including a nonzero result and a missing executable.

- Direct JSON callers lose their interface. Announce the removal in both changelogs. Keep historical
  evidence and archived plans intact. No compatibility shim or automatic repairs.

- prek can temporarily hide unstaged edits. Use separate worktrees for concurrent writers.
  Accept native limits for file filters, unsupported configurations and interrupted runs.

- Imported jobs need reviewed translations from Lefthook globs and groups. Running both managers
  can execute a check twice. Trigger each event through Git and compare outcomes and invocation counts.

- Projects using `overrides.tombi_uv` lose the extra staged schema batch. Document the change in
  both languages. Keep explicit offline validation in fast and full, including corrupt-schema failures.

## Migration Plan

Inventory existing hooks and customizations during the project's reviewed upgrade. Reconcile local jobs,
Task mappings and pins in Git. For confirmed stock Lefthook use its native uninstall before prek installation.
For custom or legacy DevBase wrappers, require explicit owner-led retirement of identified hooks.
Native installation may move an existing script to a legacy path and run both. Document this risk
before setup. On an existing installation, reconcile event ownership first. Do not run setup on a
checkout with unresolved hook ownership. Leave unrelated hooks untouched. Never pass --force. Verify each event
and preserve a rollback path using the previous reviewed configuration and native installation.

Queue position 3 retains existing Task and sync metadata. The next change removes the project state
directory. Native lint hooks must already run independently of that state.

Run in disposable local clones and refresh DevBase self-hosted provenance through normal sync.
Existing pins keep their loader. Roll back by restoring the previous reviewed dispatch and its
matching provenance together. For the retired diagnostic, use the previously
reviewed release if an existing caller still requires JSON v1.
Never edit a live consumer or a shared cache to prove compatibility.
