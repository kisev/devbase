# Tasks

## 1. Self-hosted tiers

- [x] 1.1 After `measure-compact-tiers-once`, one owner serially updates `taskfile.yml`,
  `.devbase/gates.toml`, `tests/test_{dogfood_gates,ci_contracts,offline_project,planning_rules}.py`,
  `docs/{en,ru}/reference/gates.md` and `changelog/{en,ru}.md`. Preserve public order and separate
  gates. Verify real offline resolution, failure, diagnostics and 45 to 16 measured calls with safe
  fixtures, targeted contracts and strict OpenSpec validation.
