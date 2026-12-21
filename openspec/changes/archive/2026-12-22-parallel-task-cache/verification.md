# Verification Report: parallel-task-cache

Advisory `openspec-verify-change` review on 2026-12-22 after the joint pilot baseline.

| Dimension | Status |
| --- | --- |
| Completeness | 1/1 task, 1/1 requirement |
| Correctness | 1/1 requirement mapped, 3/3 scenarios covered |
| Coherence | Standalone launcher and delivery follow the design |

- `scripts/task_isolated.py:10-35` isolates both caches before include resolution and propagates Task status.
  `tests/test_task_isolated.py:95-146` exercises parallel discovery, checksum rejection, offline isolation,
  cleanup and child arguments. A separate local fixture preserved a sentinel `base_source.commit` and
  the entire manifest on successful discovery and offline failure.
- `docs/{en,ru}/how-to/adopt-components.md` distinguishes optional Linux delivery from ordinary setup.
  `tests/test_remote_includes.py:287-306` exercises the documented hook without the launcher in both Git
  formats. The shared baseline records the original positional fixture failure and passing reruns.

No critical issues, warnings, suggestions or skipped checks. All checks passed. Ready for archive
subject to explicit operator approval.
