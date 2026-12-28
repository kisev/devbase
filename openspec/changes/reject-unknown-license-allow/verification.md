# Verification Report: reject-unknown-license-allow

Advisory `openspec-verify-change` (`opsx verify`) review of the implemented change against proposal, delta spec, design
and tasks. Verification is advisory and does not replace tests, `task fast`, `task pre-push`, `task full`,
`openspec validate --all` or explicit operator approval.

## Summary

| Dimension | Status | | --- | --- | | Completeness | 4/4 tasks complete; 1/1 ADDED requirement present | | Correctness
| 1/1 requirement mapped; 3/3 scenarios covered | | Coherence | Design decisions followed; no issues found |

## Completeness

- Tasks: 4/4 complete (`openspec instructions apply --change reject-unknown-license-allow --json`, state `all_done`).
- Delta spec: `licenses` adds one requirement, "Reserved UNKNOWN marker is rejected in allow configuration", with 3
  scenarios.
- No REMOVED or RENAMED requirements.

## Correctness and scenario mapping

- Project allow rejection: `load_project_config` in `packs/licenses/license_policy.py:2359` parses
  `[license.policy] allow` and rejects any entry whose trimmed value equals `UNKNOWN` at `:2399-2401`, naming
  `license.policy.allow`. `cmd_licenses` (`:3182`) calls it before policy loading, mode branching or inventory scanning.
  Covered by `tests/test_pack_license.py:2815` for text/JSON and legacy/`mit-v1`/`--prepare` modes with a sentinel
  proving no scan.
- Policy table rejection: `load_license_policy` in `packs/licenses/license_policy.py:2080` rejects `UNKNOWN` in the
  stripped `allow` set at `:2101-2104` naming `'allow'`, keeping `schema_version = 1` handling unchanged. Covered by
  `tests/test_pack_license.py:2849` with whitespace variants, JSON mode, no scanner call and accepted `Custom-1.0`.
- Explicit exceptions and precedence preserved: evaluator paths `_classify_license_leaf`, tree evaluation, raw exception
  matching and deny priority were not changed. `tests/test_pack_license.py:2881` covers missing metadata, malformed
  expressions, AND/OR/WITH, reviewed additional IDs, package exceptions with reason, package specificity and
  `deny = ["UNKNOWN"]` precedence. Existing tests `:642`, `:662`, `:691`, `:2419`, `:2717` and `:2777` remain green.
- Documentation: EN/RU license, config, CLI and how-to pages, `packs/licenses/README.md`, skill references and changelog
  describe the reserved-marker rejection and preserved exception path.

## Coherence

- Implementation follows design: validation runs in both configuration loaders after blank/array checks and before
  scanning; the evaluator is untouched; no JSON field, flag, network path or automatic migration is added. Error
  messages name the exact field and reuse the existing fail-closed CLI path.
- Code pattern consistency: standard `DevbaseError` validation and existing test style are used.

## Issues

- CRITICAL: none.
- WARNING: none.
- SUGGESTION: none.

## Gate evidence

- Targeted #6 tests: 9 tests passed in 4.260 s; related documentation, template and skill tests: 14 passed in 2.126 s.
- `mise exec -- task fast`: exit 0, 12 s.
- `mise exec -- task pre-push`: exit 0, 469 s, 547 passed, 0 skipped, 46 OpenSpec items.
- `mise exec -- task full`: exit 0, 466 s, 547 passed, 0 skipped, 46 OpenSpec items.
- `mise exec -- openspec validate --all`: 46 passed, 0 failed.

## Final Assessment

All checks passed. Ready for archive review under the advisory process; archive requires a separate explicit operator
command.
