# Tasks

## 1. Pack validation and regressions

- [x] 1.1 Own `packs/licenses/license_policy.py` and `tests/test_pack_license.py`. No dependencies. Reject the exact
  reserved `UNKNOWN` marker after strip in `[license.policy] allow` and custom policy table `allow` before scanning,
  naming the invalid field. Add regressions for whitespace, missing license, malformed input, AND/OR/WITH, deny
  precedence, package exceptions with reason, additional reviewed IDs, schema version 1, legacy JSON v1 and legacy plus
  `mit-v1`/preview modes. Verify with isolated focused pack tests via `mise exec`,
  `git diff --check -- packs/licenses/license_policy.py tests/test_pack_license.py` and
  `mise exec -- openspec validate reject-unknown-license-allow`.

## 2. Integration work

- [x] 2.1 Integrator updated related EN/RU license docs, `packs/licenses/README.md`, skill references and
  `changelog/{en,ru}.md` for the reserved `UNKNOWN` rejection while preserving exceptions and precedence.
- [x] 2.2 Integrator ran standard local sync and repeated `No changes`, `task fast`, `openspec validate --all`, related
  documentation tests and `git diff --check` for the combined changes.
- [x] 2.3 Integrator recorded measured gate and targeted test results in both baseline pages and completed advisory
  `openspec-verify-change` with `verification.md`.

## Workflow follow-up

- Archive, push, tags or history changes require a separate explicit operator command after the reviewed local commit.
