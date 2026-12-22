# Verification report: verify-required-license-evidence

Advisory review on 2026-12-22 after recording the [baseline](../../../docs/en/reference/baseline.md).

| Dimension | Result |
| --- | --- |
| Completeness | 2/2 tasks complete, 3/3 added requirements located |
| Correctness | 3/3 requirements and 4/4 scenarios traced to implementation and tests |
| Coherence | Preserved offline per-owner reconciliation, decision policy and output structure |

- Populated sibling: `packs/licenses/license_policy.py:2290-2311,2400-2458` and
  `tests/test_pack_license.py:1722-1882`. Sorted empty paths appear in text and JSON.
  An unrelated installed tool cannot satisfy a local-only uv lock. Discovery still covers additional locks.
- Four Windows dependencies and changed notice: `packs/licenses/license_policy.py:386-484,1575-1613`
  and `tests/test_pack_license.py:366-526`. Both evidence paths verify the distribution identity and
  complete reviewed grant. The cached RECORD matched the original bytes. The Windows layout was
  simulated and the wheel fixtures were built locally. No Windows host was required.
- Unavailable targets: `packs/licenses/license_policy.py:1615-1647,1722-1765` and
  `tests/test_pack_license.py:934-1058`. Distinct reasons survive aggregation, including conflicting
  incoming conditions. Evidence failure still stops inventory before policy decisions.

No critical issues, warnings or suggestions remain. Verification covers the pack and isolated inputs.
No downstream gate result is inferred.
