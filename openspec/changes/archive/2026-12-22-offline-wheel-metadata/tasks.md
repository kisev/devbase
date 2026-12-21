# Tasks

## 1. Verified wheel fallback

- [x] 1.1 Extend `packs/licenses/license_policy.py`, `packs/licenses/README.md`, `tests/test_pack_license.py`
  and both `docs/{en,ru}/{how-to/choose-license-policy,reference/license-policy}.md` after
  `multi-project-licenses`. Keep one writer until the checkpoint. Document per-lock setup and check
  complete verified caches for missing versions. Run `python3 -m unittest discover -s tests -p test_pack_license.py`
  for platform variants, lock isolation, conflicts, invalid archives, policy and installed precedence.

## 2. Shared integration

- [x] 2.1 After 1.1 and concurrent pilot work, serialize shared guidance, changelogs, baseline pages and
  managed `.devbase` outputs with the integration owner. Verify sync/check, `openspec validate --all`,
  `task fast`, `task pre-push`, `task full` and advisory verification against the combined tree.
