# Tasks

## 1. Required lock inventory

- [x] 1.1 After npm reconciliation, own `packs/licenses/license_policy.py`, `tests/test_pack_license.py`,
  `packs/licenses/README.md`, `docs/{en,ru}/reference/license-policy.md` and `changelog/{en,ru}.md` together.
  Implement and document optional canonical `required_locks`, aggregate nonempty evidence and mixed uv source
  rejection. Run focused offline tests for six exact owner inventories, individual deletions, malformed paths,
  empty inputs, missing npm and Python evidence, additional denied or unknown locks and default behavior.
  Verify changed files with Ruff, Markdown formatting and `openspec validate --all`. Serialize transfer after
  the preceding pack changes and leave manifest sync and merge gates to the integration owner.
