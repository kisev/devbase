# Tasks

## 1. Owner-local archives

- [x] 1.1 Verify missing pnpm terms from bounded archives and retain Trivy coverage.
  One owner after `verify-required-license-evidence` task 1.1 and `fix-license-inventory-evidence` edits
  `packs/licenses/license_policy.py`, `tests/test_pack_license.py`, `AGENTS.md`,
  `docs/{en,ru}/{reference/license-policy,how-to/choose-license-policy}.md`,
  `skills/devbase/references/foundation.md` and `changelog/{en,ru}.md` serially.
  Verify both scopes, sibling isolation, missing and hostile inputs, policy and incomplete Trivy
  with the license unit suite and strict OpenSpec validation.
- [x] 1.2 After 1.1, the same owner updates the same paths for npm's single-directory convention.
  Verify alternate roots, duplicate paths and nested manifests with offline tests and strict validation.
- [x] 1.3 After 1.2, share the serial integration checks and documentation owner with
  `verify-required-license-evidence` task 1.2. Record both real and synthetic pnpm coverage in
  `docs/{en,ru}/reference/baseline.md` and confirm strict validation before advisory verification.
