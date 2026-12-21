# Tasks

## 1. Checkout compatibility

- [x] 1.1 Own `remote/taskfile.yml` and `tests/test_remote_includes.py` first. Exercise branch, tag and raw
  pins on SHA-1 and SHA-256 upstreams with clean defaults, verifying exact provenance, check and cleanup.
- [x] 1.2 After 1.1 own `stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl` and
  `tests/test_ci_workflows.py`. Verify pinned checkouts in both formats and rejection of mismatches.
  Run `task dev:sync` as sole owner of the generated action and `.devbase/manifest.json`.

## 2. Integration

- [x] 2.1 After both checkout paths pass, update `README.md`, `docs/{en,ru}/reference/{ci,baseline}.md`,
  `changelog/{en,ru}.md` and `tests/test_docs_examples.py` for automatic format selection. Verify the local
  candidate against the public source, then run fast, pre-push, full, OpenSpec validation and advisory verification.

## Advisory openspec-verify-change report

| Dimension | Result |
| --- | --- |
| Completeness | 3/3 tasks and 2/2 added requirements |
| Correctness | All four scenarios covered for both object formats |
| Coherence | Shallow named clones, exact pins, cleanup and synced action follow the design |

`remote/taskfile.yml:14-59` negotiates the format for named refs and checks detached pins.
`tests/test_remote_includes.py:136-280` covers setup, tags, older raw commits, provenance and cleanup.
`stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl:99-134` validates the checkout before export.
`tests/test_ci_workflows.py:1156-1339` covers both formats, cache reuse, strict no-op sync and mismatch rejection.
The local candidate and the rendered action steps also passed against public `c1ff141` with clean Git defaults.
No hosted workflow was run. Both localized baselines record the corrected README failure and passing gates.
No critical issues, warnings or suggestions. All checks passed. Ready for archive.
