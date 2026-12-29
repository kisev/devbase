# Design

## Context

The remote Taskfile embeds a Python command entrypoint that chooses between a local `DEVBASE_SOURCE` pair, cached
runtime and remote ref acquisition. The engine CLI independently resolves `--devbase`, `DEVBASE_HOME` or project
`source`, and can write project files in `sync` and `setup`. CI checks previously existed only in one source branch of
the remote entrypoint; direct CLI invocation could still resolve and write with `CI=true` and no pair. Task include
loading remains outside DevBase command control.

## Goals / Non-Goals

**Goals:**

- Reject `CI=true` operations with a missing, incomplete, foreign or mismatched local source pair before source or
  runtime access, engine launch or project writes.
- Require explicit `--devbase` matching `DEVBASE_SOURCE`, reject `--remote`, and reject `setup` in CI for direct
  engine operations.
- Keep sync with a verified pair strictly pinned: exactly `No changes` on clean state, including with
  `--resolve overwrite` or `--dry-run` applied separately, and refusal without writes on drift, template/fingerprint
  mismatch or any pending change under any option. Preserve direct composite check/sync with a verified pair,
  self-hosted Task behavior, project tasks without the engine and non-CI local behavior.
- Isolate synthetic local test fixtures from inherited host CI variables while retaining explicit real CI tests.

**Non-Goals:**

- Changing Task's include acquisition or cache behavior, which happens before the remote command executes.
- Changing the composite action, hooks, root Taskfile checksums or the #5 commit/digest/root-checksum validation.
- Modifying consumer repositories, documentation release metadata or archive state.

## Decisions

- Put the Task guard at the start of the remote entrypoint, after command/argument normalization and before ref
  parsing, source lookup, runtime cache inspection or `launch`.
- Put the matching engine guard in `main()` before project path checks and any command dispatch. Under truthy `CI`,
  require both `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` to be non-empty local paths (no URL scheme) resolving to
  `<DEVBASE_SOURCE>/remote/taskfile.yml`; require the source directory and non-symlink include file to exist. Reject
  missing, incomplete and mismatched pairs before reading configuration source or writing project state.
- For engine operations subject to CI, reject `setup`, reject `--remote`, require explicit `--devbase` resolving to
  `DEVBASE_SOURCE`, and reject a different `--devbase`. Read-only helper subcommands `check-shfmt` and
  `component-enabled` remain callable by generated checks without their own `--devbase`, as they neither resolve the
  base source nor write project files.
- Keep source-branch validation after the guard: root checksum, include digest, exact Git checkout for
  `sync`/`setup`/`check`, CI setup rejection and pinned launch. With a verified pair `cmd_sync` uses pinned-checkout
  semantics, so clean state prints exactly `No changes` even with `--resolve overwrite` or `--dry-run` separately,
  while drift, fingerprint/commit mismatch or pending changes fail before writes under any option.
- Keep project tasks untouched: the guard belongs to the embedded DevBase command and engine CLI, not the root
  Taskfile or Task include configuration. Keep direct composite-action invocations working because they pass the
  verified pair and matching `--devbase`.
- Synthetic local tests isolate the inherited host environment by removing `CI`, `DEVBASE_SOURCE` and
  `DEVBASE_TASKFILE` in their fixture env builders; explicit CI tests set them deliberately. This preserves real CI
  checks without making local fixtures depend on the host workflow environment.

## Risks / Trade-offs

- Task may fetch a remote include before running the guarded command. This is an explicit boundary: DevBase prevents
  engine source acquisition, runtime access and writes, not Task's pre-command include loading.
- A direct engine invocation in CI now requires `--devbase` and rejects `--remote`; local non-CI callers and explicit
  tests retain the old local resolution behavior.
- Existing developer shells that export `CI=true` without a pair fail closed with a clear pair requirement. This is
  intentional under the CI contract and does not affect local runs with `CI` unset.
- Synthetic test harnesses that omit their environment cleanup would see new refusals under a CI host; the affected
  helpers explicitly remove host CI bindings while CI-specific tests keep setting them.
- Changing `remote/taskfile.yml` changes its SHA-256. The root checksum is intentionally left unchanged here; the
  integrator and independent review must verify the reviewed checksum through the normal update flow.
