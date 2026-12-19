# Acceptance tests

Every task MUST declare the acceptance tests that prove its behavior, plus the verification commands that run them.
Acceptance tests are the merge gate for the slice, not an afterthought for the whole change.

## Rules

- Name concrete test cases, files or test classes (for example `tests/test_sync.py::SyncDryRunTests`).
- Map each new or changed requirement to at least one acceptance test.
- Include the verification command(s) and expected result (for example `task fast`, `python3 -m unittest ...`,
  `openspec validate --all`).
- Tests MUST be runnable offline in the repository checkout; no network-dependent acceptance test is allowed.
- Tests and fixtures MUST NOT contain secret material. Secrets belong only in environment variables.
- For a behavior-preserving change, state the regression test or existing test suite that protects it.
- For docs/config-only tasks, name the check that validates rendering, schema or documented examples.
- Closeout records `task full` and `openspec validate --all` as mandatory verification plus the advisory
  `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts result; fix CRITICAL findings before archive.
  Verify is advisory, not a required task gate or CI step, and never replaces the required checks. If the skill is
  missing, enable it with `openspec config profile` and `openspec update`; copyable fragments pass this guidance to
  inherited projects because sync does not manage `AGENTS.md`, docs or `openspec/config.yaml`.

## Example

```markdown
- Acceptance tests: `tests/test_greeting.py::GreetingContractTests` covers default locale, explicit locale and
  empty-name rejection.
- Verification: `task fast`; `python3 -m unittest tests.test_greeting -v`.
```
