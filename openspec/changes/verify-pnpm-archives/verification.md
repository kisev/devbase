# Verification report: verify-pnpm-archives

Advisory review on 2026-12-22 after recording the [baseline](../../../docs/en/reference/baseline.md).

| Dimension | Result |
| --- | --- |
| Completeness | 3/3 tasks complete, 2/2 added requirements located |
| Correctness | 2/2 requirements and 5/5 scenarios traced to implementation and tests |
| Coherence | Preserved exact project reconciliation, separate scopes and offline standard-library operation |

- Platform and manager, missing target: `packs/licenses/license_policy.py:1047-1184,1317-1331`
  and `tests/test_pack_license.py:1210-1281,1374-1479`. The same identity can carry different hashes
  and terms across documents. Trivy must cover every project identity before fallback.
- Directory conventions and nested manifests: `packs/licenses/license_policy.py:1192-1243`
  and `tests/test_pack_license.py:1283-1308`. Only a direct manifest in the single root supplies terms.
  All 14 alternate-directory occurrences were verified using original tarballs.
- Substitution: `packs/licenses/license_policy.py:1245-1315` and `tests/test_pack_license.py:1310-1372`.
  The check bounds input, verifies the compressed bytes before parsing, and rejects conflicting or
  ambiguous terms. The offline fixture covers a legacy declaration, links and resource limits.

The task ordering now names the prerequisite implementation slice explicitly so joint verification
can follow both implementations. No critical issues, warnings or suggestions remain.
The partial project cache left 982 unknown occurrences. All 17 real manager archives matched both
the public registry and locked integrity values. No consumer installation or package code ran.
