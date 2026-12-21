# Tasks

## 1. Remote source isolation

- [x] 1.1 Reproduce inherited Git bindings in disposable repositories. Own `remote/taskfile.yml`,
  `tests/test_remote_includes.py` and `docs/{en,ru}/how-to/adopt-components.md`. No dependencies.
  Isolate source access, show the caller boundary and verify correct provenance with intact consumer
  HEAD and index via `python3 -m unittest discover -s tests -p test_remote_includes.py`.
  Finish these shared paths before 2.1.

## 2. Tool compatibility

- [x] 2.1 After 1.1, own the same tests and adoption pages. Exercise Task 3.55.0 in a private cache
  with concurrent and serial invocations. Verify reviewed and mismatched checksums on `main` with
  the remote test suite. Document results and safe usage without changing trust or adding a lock.
- [x] 2.2 Independently own `docs/{en,ru}/{how-to/configure-ci,reference/ci}.md`. Compare offline
  zizmor 1.33.1 diagnostics on external full 40/64-character references. Verify both locales describe
  the limitation without suppressions, truncation or changes to gates.

## 3. Integration

- [x] 3.1 After 1.1, 2.1 and 2.2, record focused evidence in this change and validate it strictly.
  The integration owner serializes shared changelogs, generated files, `openspec validate --all`,
  final gates and advisory verification across the pilot changes before declaring merge readiness.
