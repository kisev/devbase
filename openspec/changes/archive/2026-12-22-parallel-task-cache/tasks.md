# Tasks

## 1. Optional Linux launcher

- [x] 1.1 Add `scripts/task_isolated.py`, `tests/test_task_isolated.py` and matching instructions in
  `docs/{en,ru}/how-to/adopt-components.md`. One owner edits both pages after existing pilot edits.
  During integration, select the documented `project_task()` block by name in `tests/test_remote_includes.py`
  and exercise both Git formats without the optional launcher.
  No engine dependency. Verify private caches before discovery, real concurrent Git includes, failure
  cleanup, checksum rejection, offline isolation, argument forwarding and child cache guidance with
  `python3 -m unittest discover -s tests -p test_task_isolated.py` and targeted format checks.

## Workflow follow-up

- The integration owner sequences shared changelog updates, OpenSpec verification and repository gates.
