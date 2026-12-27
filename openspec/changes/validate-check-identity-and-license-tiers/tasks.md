# Tasks

## 1. Check identity and license tier validation

- [x] 1.1 Add generic foreign-generated mapping rejection, the optional `strict_tiers` declaration on `ProfileCheck`
  and the license declaration flag in `stacks/core/checks.toml`; update affected gate fixtures and add gate tests
  including the compact/explicit original failure, wrapper integration, separately scheduled own task and zero child
  calls. Owned paths: `scripts/devbase.py`, `stacks/core/checks.toml`, `tests/test_compact_gates.py`, affected gate
  fixtures and `tests/test_templates_hooks.py`. No dependencies. Serialize shared files with other changes. Acceptance:
  targeted gates tests and schema tests pass without weakening negative cases.
- [x] 1.2 Document identity rejection, strict license placement, diagnostics and migration in
  `docs/{en,ru}/reference/{gates,cli,components}.md`, `changelog/{en,ru}.md` and the skill reference if needed; owned
  paths: those docs, both changelogs, `skills/devbase/**`. Acceptance: localized docs tests, markdownlint and
  mdformat pass.
- [x] 1.3 Refresh `.devbase/manifest.json` with standard local sync and run targeted checks plus
  `openspec validate --all` and `mise exec -- task fast`; owned paths: `.devbase/manifest.json` (generated only).
  Acceptance: checks pass; do not run full/pre-push, baseline, advisory verify, commit, archive or consumer changes in
  this step.
- [x] 1.4 Close review findings: address every compact placement violation in stable mapped-then-generated order,
  preserve path/key for foreign generated mappings outside `required`, skip legacy `pre-push` expansion for
  `strict_tiers` in `_default_gates`, document verified target-engine diagnostics without network or gate writes, and
  add a negative wrapper control with temporary missing `required_locks`; owned paths: `scripts/devbase.py`,
  `tests/test_compact_gates.py`, `docs/{en,ru}/reference/{gates,cli}.md`,
  `openspec/changes/validate-check-identity-and-license-tiers/**`. Acceptance: targeted gates/docs tests,
  `openspec validate --all` and `mise exec -- task fast` pass.
