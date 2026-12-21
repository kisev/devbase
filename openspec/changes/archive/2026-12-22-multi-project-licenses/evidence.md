# Verification report: multi-project-licenses

| Dimension | Result |
| --- | --- |
| Completeness | 3/3 tasks, 3 added requirements |
| Correctness | 3/3 requirements, 6/6 scenarios |
| Coherence | Standalone offline adapter and lock ownership match the design |

- `packs/licenses/license_policy.py:488`, `:694`, `:1143` and `:1548` retain lock paths from discovery to output.
  `tests/test_pack_license.py:551` covers three independent installations, including conflicting versions and a
  denial on one copy. A real offline Trivy 0.77.0 run with the three temporary uv projects reported both
  `httpx@0.28.1` script lock paths and the separate root `httpx@0.29.0` finding.
- `packs/licenses/license_policy.py:324` and `:844` reconcile all locked versions with owner metadata.
  `tests/test_pack_license.py:581` and `:609` verify nested workspace members, missing platform metadata,
  conflicting licenses, unknown targets and cross-owner links.
- `packs/licenses/license_policy.py:934`, `:1083` and `:1143` handle Cargo and pnpm evidence per lock.
  `tests/test_pack_license.py:627` and `:655` verify sibling inventory gaps, unknown licenses, distinct workspace
  metadata and missing Cargo cache. Synthetic reports keep these cases offline.

The initial task check left integration open pending this review. The sync, gates and baseline evidence are
complete in `docs/{en,ru}/reference/baseline.md`. The managed CLI matches its source byte for byte.
No remaining critical issues, warnings or suggestions. All advisory checks passed. No archive performed.

This verifies the local pack. It does not establish compliance of any consumer's dependencies. Alternate
platforms still need installed metadata, and the pack does not verify each wheel independently.
