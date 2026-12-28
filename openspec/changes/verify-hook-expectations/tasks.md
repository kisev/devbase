# Tasks

## 1. Declaration and lifecycle oracle

- [x] 1.1 **Owned paths:** `tests/hook_expectations.py`; `tests/test_hook_expectations.py`; this
  task file. **Dependencies:** none. **Contract:** compare the complete
  `git rev-parse --local-env-vars` list; remove config count/key/value variables and global/system
  config overrides; reject unsupported mixed conditions with any mandatory participant and reject
  empty declarations as incomplete. **Acceptance:** before any repository is initialized, a
  synthetic poison env including `GIT_CONFIG` is cleared; poison config, source
  HEAD/refs/index/config, synthetic global config, and host global config are unchanged after
  cleanup. Focused negative controls prove missing-finish, duplicate execution, mandatory skip,
  out-of-order events, and empty declarations fail. **Serialization:** owns helper/oracle behavior;
  no concurrent edits to these files.

## 2. Real synthetic hook-path coverage

- [x] 2.1 **Owned paths:** `tests/test_hook_expectations.py`; this task file. **Dependencies:** 1.1.
  **Contract:** use real installed `git hook run` for all three groups and one external documented
  `project_task verify` job whose body calls `full`, then included child Taskfile → nested Git.
  Carry ordinary, partial, second-clone, content-distinct alternate, and split-index cases through
  the chain. One shared assertion validates every fresh hook-index/verify/full/nested report's root,
  HEAD, staged OID/bytes, disk bytes, and run ID against independent per-boundary expectations,
  retaining the alternate-versus-default-index distinction. Keep `stage_fixed` separate.
  **Acceptance:** exact ordered trace is verify start < full start < nested Git < full finish \<
  verify finish. Negative controls prove missing `full` invocation, ignored alternate index, stale
  report, nested HEAD substitution in the second clone, full staged-OID substitution in the ordinary
  run, and invalid ordering are rejected. Direct raw-command controls match all hook output except
  elapsed-time fields; preflight refusal creates no lifecycle trace. **Serialization:** owns
  synthetic fixture only; no production runtime, common docs, or №14 paths.

## 3. Scoped verification

- [x] 3.1 **Owned paths:** target files from 1.1 and 2.1 plus this OpenSpec change.
  **Dependencies:** 1.1, 2.1. **Contract:** align proposal, design, spec, and acceptance tasks with
  the observed controls. **Acceptance:** synthetic target unittest suite (started with `env -i`),
  targeted Ruff, `openspec validate verify-hook-expectations`, and scoped `git diff --check` pass;
  every criterion has a named test and observed result recorded in the operator response.
  **Serialization:** final scoped verification only; do not run general gates or modify №14 files,
  shared docs, manifests, caches, staging, or history.
