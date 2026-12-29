# Tasks

## 1. Owner evidence

- [x] 1.1 Enforce required paths, verify colorama and explain missing uv evidence.
  One owner after `require-license-locks` and `reconcile-npm-and-python-evidence` edits
  `packs/licenses/license_policy.py`, `tests/test_pack_license.py`, `tests/fixtures/license-grants/`,
  `AGENTS.md`, `docs/{en,ru}/reference/license-policy.md`, `skills/devbase/references/foundation.md`
  and `changelog/{en,ru}.md` before pnpm changes. Verify empty and populated siblings, four owners,
  false grants and wheel diagnostics with the license unit suite and strict OpenSpec validation.
- [x] 1.2 After 1.1 and the pnpm implementation, one integration owner updates `skills/devbase/SKILL.md`,
  `docs/{en,ru}/reference/{skill,baseline}.md` and the generated `.devbase/manifest.json` via sync.
  Verify the merged runtime and both evidence contracts with serial fast, pre-push, full and OpenSpec
  validation. Record the results before advisory verification.
