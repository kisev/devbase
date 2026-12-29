# Verification report: encode-lefthook-ref-cache

Advisory `openspec-verify-change` review on 2026-12-28 of the implemented change against
`proposal.md`, `specs/remote-includes/spec.md`, `design.md` and `tasks.md`. This review is advisory and does not
replace tests, gates, `openspec validate --all` or operator approval.

## Summary

| Dimension | Status |
| --- | --- |
| Completeness | 4/4 tasks complete; 3 ADDED requirements and 6 scenarios |
| Correctness | 3/3 requirements mapped; 6/6 scenarios covered |
| Coherence | Design followed; 0 issues |

## Completeness

- Tasks: 4/4 complete (`openspec instructions apply --change encode-lefthook-ref-cache --json`, state `all_done`).
- `remote-includes`: three ADDED requirements with 6 scenarios: native ref encoding, unsupported-form refusal before
  shared writes and real setup/dump/hook-check/staged execution for a hyphenated ref.
- No REMOVED or RENAMED requirements.

## Correctness and scenario mapping

- Native key: `scripts/devbase_hooks.py:206-210` validates `[a-zA-Z0-9_][a-zA-Z0-9._-]*` and doubles every `-`;
  `:212-225` builds `info/lefthook-remotes/devbase-<key>` for all hook paths. `tests/test_runtime_hooks.py:146` covers
  `main`, `0.2.0`, `test-ref`, leading underscore, dotted/underscored refs, repeated hyphens and 40/64-character SHAs,
  with the legacy path absent for hyphenated refs.
- Unsupported refs: `scripts/devbase_hooks.py:207-208` rejects invalid forms before path inspection or shared writes.
  `tests/test_runtime_hooks.py:178` checks install, hook, hook-check and staged for path-like, malformed, leading
  hyphen, dot-leading, whitespace and newline refs with unchanged hooks, no cache and no lock.
- Real hyphenated setup: `tests/test_runtime_hooks.py:193` uses a disposable local upstream branch `test-ref`, real
  `dev:setup`, native `lefthook dump --format json`, `dev:hook-check` and `dev:staged`, with a decoy at
  `devbase-test-ref` proving it is ignored and unchanged while native `devbase-test--ref` is published.
- Documentation and changelog: EN/RU CLI, update guide, skill guidance and `Unreleased` changelog describe native
  hyphen encoding, preserved `main`/`0.2.0`/SHA paths and unsupported-form refusal.

## Coherence

- Design followed: the helper is shared by setup, hook, hook-check, staged and shared-worktree checks; legacy state is
  neither inspected nor migrated; sibling loader and engine files are unchanged by this change. Tests use isolated
  HOME/XDG/TMP and disposable repositories without external network or real checkout hooks.

## Issues

- CRITICAL: none.
- WARNING: none.
- SUGGESTION: none.

## Gate evidence

- Serial `mise exec -- task pre-push` and `mise exec -- task full` both exited 0 on the stable tree; each ran 557
  unittest tests with 0 skipped (`426.770 s` and `469.388 s` unittest time) and 48 OpenSpec items. See the
  [baseline](../../../docs/en/reference/baseline.md#ci-guard-and-lefthook-ref-cache-package-on-2026-12-28).
- Standard local sync after the final tree reported `No changes`; `mise exec -- task fast`, final docs checks,
  `openspec validate --all` (48 passed, 0 failed) and `git diff --check` passed.

## Final Assessment

All checks passed. Ready for review/archive under the advisory process; archive requires a separate explicit operator
command.
