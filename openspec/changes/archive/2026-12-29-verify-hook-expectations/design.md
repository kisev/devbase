# Design

## Context

See `proposal.md` for motivation and `specs/gates/spec.md` for observable requirements. Existing
runtime hook tests exercise Git hooks and staged-index behavior, but the prior expectation helper
did not sit in the project-command path and accepted unordered or incomplete records.

## Goals / Non-Goals

**Goals:**

- Keep declarations and expectation matching in test-only support code.
- Observe real synthetic Lefthook project commands launched by installed Git hooks while preserving
  their output bytes.
- Make result classification deterministic and include stable ID/command context in failures.
- Prove the nested `verify → full → child Taskfile → Git` path and source-repository isolation.

**Non-Goals:**

- Adding a consumer-facing configuration format, hook job, CI job, or runtime output.
- Editing `scripts/devbase.py`, runtime manifests, shared docs, or global Task caches.
- Expanding to every compatibility scenario in the larger audit plan; this assignment is limited to
  item 12's stated files and acceptance cases.

## Decisions

1. **Use a test-only declaration and preflight.** Each declaration names group, ID, exact argv,
   condition, and mandatory status. Preflight runs before any hook process; absent declarations
   preserve execution but report incomplete coverage. Mandatory mixed conditions unsupported by a
   fixture are rejected before launch.

   - Alternative: infer expected IDs from rendered YAML. Rejected because inference could silently
     bless an unintended removal and cannot declare obligation conditions.

2. **Instrument commands in the fixture, not runtime dispatch.** The synthetic Lefthook config wraps
   each actual project command with the test module, which writes JSONL lifecycle events out-of-band
   and runs the child without capturing its stdout/stderr. Existing `scripts/devbase_hooks.py`
   production paths remain unchanged.

   - Alternative: add observer hooks to the DevBase launcher. Rejected because it would instrument
     an artificial wrapper rather than the project commands dispatched by Lefthook and would change
     runtime code for a test-only contract.

3. **Validate ordered event sequences.** Only `start → finish`, `start → exec-failure`, or a
   standalone explicit `skip` are valid. Missing events, command mismatches, duplicates, unknown
   IDs, and mixed skip/execution sequences fail. An optional declaration without an explicit skip is
   not considered skipped.

   - Alternative: count event types without order. Rejected because it accepts finish-before-start
     and skip-after-success false positives.

4. **Close the environment before the fixture's first Git command.** The fixture seeds only
   synthetic `GIT_*` poison values, including `GIT_CONFIG`, `GIT_CONFIG_PARAMETERS`, count/key/value
   variables, path bindings, and object/index bindings. It cleans those values, then the first Git
   subprocess asks `git rev-parse --local-env-vars`; the result is compared to the full cleanup
   list. Global and system config overrides are separately removed and replaced only by a synthetic
   global config path. Host global config candidates, synthetic global config, poison config, and
   source repository state are snapshotted for the entire fixture lifecycle.

   - Alternative: clean only the paths known to current tests. Rejected because new Git local
     bindings could silently make fixture Git commands operate on an external repository or config
     file.

5. **Use one documented `project_task verify` boundary.** The pre-push hook has exactly one external
   `project_task verify` job. Its Task body invokes the cheap `full` task; `full` invokes the
   included child Taskfile's nested Git command. Instrumentation must observe
   `verify start < full start < nested Git start < nested Git finish < full finish < verify finish`.
   A negative fixture removes the `full` invocation from `verify` and proves the lifecycle oracle
   reports missing `full`/nested observations.

   - Alternative: wrap the Task command with a test-only `--isolate-git` flag. Rejected because that
     would prove the helper's behavior rather than the documented project boundary and could mask an
     early-bound Task include.

6. **Check every report through one shared assertion.** One helper validates all fresh
   `hook-index.json`, `verify.json`, `full.json`, and `nested.json` reports for ordinary, partial,
   second-clone, alternate-index, and split-index runs. Each boundary's expected root, HEAD, staged
   blob OID/bytes, disk bytes, and run ID are derived independently from fixture state, never from
   another report. The hook-index expectation preserves the live alternate index and its distinct
   staged blob; Task/full/nested expectations use the default project index after the documented
   function clears `GIT_INDEX_FILE`. Adversarial mutations of nested HEAD in the second clone and
   full staged OID in the ordinary run must be rejected.

   - Alternative: copy the ordinary index for the alternate-index test or check only report
     existence. Rejected because either permits an ignored alternate index or stale report to pass.

7. **Compare output against raw commands.** Control Lefthook configs run raw project commands and
   raw Taskfile commands without `tests/hook_expectations.py`; `pre-commit`, `commit-msg`, and
   `pre-push` output is compared byte-for-byte after normalizing only elapsed-time text and its
   padding.

   - Alternative: run the same observer wrapper in the control. Rejected because output added or
     suppressed by the observer would change both sides and evade the assertion.

## Risks / Trade-offs

- [A test helper can itself encode an incorrect model] → Add focused tests for every outcome
  category and adversarial duplicate/unknown records.
- [Lefthook output includes variable elapsed times and redirects hook output streams] → Compare the
  concatenated output bytes to a control run after normalizing only elapsed-time fields; separately
  assert exact `hook-check` bytes.
- [Lefthook hides unstaged changes while a pre-commit command runs] → Assert the hook observes the
  staged blob and that original disk bytes are restored after it finishes.
- [A stale or cross-boundary report can look plausible] → Clear report files before every run,
  attach a unique run ID, and compare every report field against independent expectations for that
  exact boundary and index variant.
- [Alternate indexes and split-index files may look like ordinary indexes] → Give alternate/default
  indexes distinct staged blobs and compare staged entries and blob OIDs; assert split-index entries
  and OID are unchanged.

## Migration Plan

No consumer migration is required. Run the synthetic hook expectation suite only; every Git
repository and Task cache is private to its test's temporary directory. Rollback consists of
removing the test oracle and its tests; no generated or managed artifact changes.
