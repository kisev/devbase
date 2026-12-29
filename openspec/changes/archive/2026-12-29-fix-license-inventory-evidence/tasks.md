# Tasks

## 1. Inventory and policy

One owner serializes these slices in order. Each owns `packs/licenses/license_policy.py`,
`tests/test_pack_license.py` and its sections in `docs/{en,ru}/reference/license-policy.md`.
Each depends on the preceding slice for shared files only. Run the corresponding offline pack tests per slice.

- [x] 1.1 Reconcile pnpm scopes. Verify mixed, development, manager, empty and incomplete locks with Trivy fixtures.
- [x] 1.2 Explain uv failures. Verify multiple incoming edges, absent cache, target wheels and hash failures.
- [x] 1.3 Separate Python grants and notices. Verify installed and wheel bundles, genuine GPL and compound denials.
- [x] 1.4 Normalize legacy Cargo alternatives. Verify Cargo-only handling and unchanged expression semantics.
- [x] 1.5 Verify setuptools artifact ownership. Test valid, altered, linked and separately installed eggs.
- [x] 1.6 After 1.5 align `packs/licenses/README.md`, `docs/{en,ru}/how-to/choose-license-policy.md`,
  `skills/devbase/`, `AGENTS.md` and `changelog/{en,ru}.md`. Verify bilingual parity and documented CLI usage.

## 2. Integration

- [x] 2.1 After 1.6 regenerate `.devbase/` exclusively via sync. Verify no-op sync, check and pack suite.
- [x] 2.2 After 2.1 run `task fast`, `task pre-push`, `task full` and `openspec validate --all`.
  Record commands, durations and outcomes in `docs/{en,ru}/reference/baseline.md`, then record advisory
  verification in this change and resolve critical findings.

## Advisory verification

`openspec-verify-change` reviewed the proposal, design, delta, tasks, implementation and tests on 2026-12-22.
The only outstanding checklist item was this verification record. All checks now have evidence.

| Dimension | Result |
| --- | --- |
| Completeness | 8/8 tasks and 5/5 added requirements |
| Correctness | All 10 scenarios covered |
| Coherence | Standalone offline pack, existing policy and scanner, generated copy matches source |

Implementation references in `packs/licenses/license_policy.py`, with tests in `tests/test_pack_license.py`:

- pnpm: lines 740–904 and 992, tests 931–1055. Mixed, development-only, partial, sibling and empty projects.
- uv: lines 1233–1310, tests 712–853. Contradictions, multiple edges, missing targets and wheel checks.
- Grants: lines 141–187 and 319–392, tests 327–369. Installed and wheel evidence, notices and denials.
- Cargo: lines 1332–1345, tests 1056–1080. Legacy alternatives and unchanged SPDX operators.
- Test eggs: lines 912–977, 1561–1601 and 1969, tests 624–711. Same-name installation and invalid proof.

Additional read-only evidence: four installed pnpm projects yielded 22, 560, 138 and 519 project identities
plus 17 tool identities each. Both 843-byte eggs matched setuptools 81.0.0. The independent uv checks still
blocked on seven versions without wheels per script lock. No complete consumer policy verdict is claimed.
The [English baseline](../../../docs/en/reference/baseline.md) and
[Russian baseline](../../../docs/ru/reference/baseline.md) record the DevBase gates.

No unresolved critical findings, warnings or suggestions. Archive requires explicit approval.
