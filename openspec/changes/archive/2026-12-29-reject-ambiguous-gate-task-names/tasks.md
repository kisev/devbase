# Tasks

## 1. Explicit gate task name validation

- [x] 1.1 Validate all explicit gate arrays and selected mappings in `scripts/devbase.py` before any child Task process
  and prove early refusal, diagnostics and preserved legal declarations in gates tests including an isolated real Task
  run; owned paths: `scripts/devbase.py`, `tests/test_compact_gates.py` and gates tests. No dependencies. Serialize
  transfer of shared files with other changes. Acceptance: targeted gates tests and regression cases for every entry
  point, invalid second position, unrequested tier, active mapping and zero task starts.
- [x] 1.2 Document explicit name validation and diagnostics in `docs/en/reference/gates.md`,
  `docs/ru/reference/gates.md`, `docs/en/reference/cli.md`, `docs/ru/reference/cli.md`, both changelogs and the skill
  if needed; owned paths: those docs, `changelog/en.md`, `changelog/ru.md`, `skills/devbase/**`. Acceptance: localized
  pages and changelog entries stay consistent and targeted docs checks pass.
- [x] 1.3 Refresh the self-hosted manifest with standard local sync and run targeted gates tests,
  `openspec validate --all` and `task fast` subject to the Git-operation restrictions; owned paths:
  `.devbase/manifest.json` (generated only). Acceptance: manifest diff contains only standard sync output and checks
  pass or are reported with the exact remaining limitation.
- [x] 1.4 Reject TOML-escaped NUL task names in every explicit array and selected mapping before argv, with review
  regressions and synchronized OpenSpec, docs, skill and manifest updates; owned paths: `scripts/devbase.py`,
  `tests/test_compact_gates.py`, `openspec/changes/reject-ambiguous-gate-task-names/**`, localized reference docs,
  changelogs, `skills/devbase/**` and generated `.devbase/manifest.json`. Acceptance: NUL in a second entry and active
  mapping fails every entry point with zero task calls and targeted checks pass.
