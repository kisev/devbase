# Tasks

## 1. License pack

- [x] 1.1 License owner, no dependencies: update `packs/licenses/` and `tests/test_pack_license.py` together.
  Preserve uv, Cargo and pnpm lock paths through discovery, Trivy reconciliation, installed metadata and output.
  Verify independent Cargo workspaces and missing or conflicting pnpm findings. Verify the offline
  pack suite with independent versions, nested workspace, alternate platforms, missing and conflicting evidence,
  denied and unknown licenses. Keep these paths under one owner until the focused checkpoint.
- [x] 1.2 License owner after 1.1: update both `docs/{en,ru}/reference/license-policy.md` and
  `docs/{en,ru}/how-to/choose-license-policy.md` together. Verify matching examples, prerequisites and remediation
  against the offline fixtures. Leave shared files for integration.

## 2. Integration

- [x] 2.1 Integration owner after 1.2 and parallel changes: serialize `changelog/{en,ru}.md`, managed outputs via
  sync and `docs/{en,ru}/reference/baseline.md`. Confirm the synced pack and unchanged gate contract with unit tests,
  sync/check, `task fast`, `task pre-push`, `task full`, `openspec validate --all` and advisory verification.
