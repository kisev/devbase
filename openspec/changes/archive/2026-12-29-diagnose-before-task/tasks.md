# Tasks

## 1. Frozen contract and implementation

- [x] 1.0 Freeze the JSON v1 wire contract, CLI arguments, statuses/exit codes, unknown boundaries, safe path limits
  and external rejection rule in `openspec/changes/diagnose-before-task/design.md` before code. Owned path:
  `openspec/changes/diagnose-before-task/**`. No dependencies. Acceptance:
  `openspec validate diagnose-before-task --strict` passes and the parallel docs/protocol owner can consume the contract.
- [x] 1.1 Implement `scripts/diagnose.py` as a standalone Python standard-library entry runnable with `python3 -I -B`:
  controlled argument parsing, one UTF-8 JSON v1 document per handled case, required/requested/available/checked
  separation, static 0.2.0 capability/tool knowledge, safe bounded no-follow reads of known files, simultaneous missing
  Taskfile/invalid manifest/missing tool/static provable sibling hooks-path conflict causes, trusted-root/reciprocal
  neighbor bounds, unknown boundaries, secret-safe diagnostics and exit codes. Owned path: `scripts/diagnose.py`.
  Depends on 1.0. Contract: exactly the envelope/diagnostics/exit rules frozen in `design.md`; byte differences of the
  four shared files are not incompatibility proof. Acceptance: targeted unit/protocol tests and negative controls pass.
- [x] 1.2 Add isolated tests in `tests/test_diagnose.py` for envelope/version/request-id/status/exit validation,
  handled argument and malformed-file errors, verbose single-document output, required/requested/available/checked,
  four simultaneous causes, real registered nested sibling with reciprocal proof and direct conflicting
  `core.hooksPath` versus byte-difference-only unknown and external/opaque metadata unknown, unsafe paths/special
  files/oversize, secret redaction, and real negative controls with self-tests (audit hook plus trap PATH verified to
  catch deliberate violations, post-run byte/mtime/inode/link/directory snapshots, synthetic split-index base
  untouched, no Git/Task/runtime/network execution). Owned path: `tests/test_diagnose.py`. Depends on 1.1. Acceptance:
  isolated tests pass with private HOME/XDG/TMP and disposable synthetic projects only.

## 2. Parallel documentation and protocol work (separate owner, after contract freeze)

- [x] 2.1 Protocol owner finished `tests/test_diagnose_protocol.py` against the frozen contract: success/failure/absence
  of producer, malformed/duplicate/truncated documents, unknown fields/version, foreign request ID, verbose, real CLI
  `ok`/`issues` documents and 0 false successes for external interruption/error paths. The duplicate mutation regression
  uses a found entry for the missing conflict and asserts conflicting states differ. Owned path:
  `tests/test_diagnose_protocol.py`. Depends on 1.0 contract. Verified with 13 protocol tests and the targeted duplicate
  regression.
- [x] 2.2 Documentation owner finished EN/RU diagnostics guides and reference contract pages plus localized doc
  examples/tests against the frozen contract, documenting invocation, exit codes, fields, unknown boundaries, safe
  actions, non-execution and external fail-closed validation. Owned paths: EN/RU docs and their doc tests only. Depends
  on 1.0 contract. Verified with `tests.test_diagnose_docs` (5 tests), including real CLI example comparison and
  identical EN/RU fenced blocks; protocol and docs checks provide 18 tests total.

## 3. Deferred integrator work

- [x] 3.1 Integrator updated shared README/indexes, CLI references, skill references and EN/RU Unreleased changelog and
  verified common links/whitespace plus targeted docs tests. Sync assessment: standalone `scripts/diagnose.py` is not
  in `runtime_inputs`, base fingerprint inputs, managed destinations or remote Taskfile commands, so no runtime
  inclusion, manifest or sync changes are required. Owned paths: common documentation, skill, changelogs and change
  tasks only.
- [x] 3.2 Integrator completed aggregate verification (`openspec validate --all`, `task fast`, `task pre-push`,
  `task full`, advisory `openspec-verify-change`), recorded the baseline and verification report, and confirmed the
  standalone script is not part of runtime sync. Commit was separately authorized; archive remains out of scope.
  Owned paths: EN/RU baseline, this change's task tracking and verification report.
