# Copy-pasteable change planning record fragment

Use this header inside `openspec/changes/<change>/tasks.md` (or a minimal record for a small local fix). It is
compatible with OpenSpec and summarizes the plan before the first task.

```markdown
# Tasks

## Planning record

- Owned paths: `<task-id>` owns `<paths>`; `<task-id>` owns `<paths>`
- Dependencies: `<task-id>` depends on `<task-id>` because `<reason>`; `<task-id>` has none
- Contract/interface changes: `<task-id>` adds/changes `<contract>` for `<consumer tasks>`
- Acceptance tests: `<task-id>` → `<test target>`; full verification `<command>`
- Serialization points: `<shared/generated file>` owned by `<task-id>`; other tasks wait or do not edit it
- Parallelism: `<task-id>` and `<task-id>` have disjoint write sets and may run in parallel
- Ceremony: full record (shared behavior) | minimal record (small local fix)
- Closeout: `task full` and `openspec validate --all` are required; advisory `openspec-verify-change` (`opsx verify`)
  result recorded before archive, CRITICAL findings fixed; verify is not a required task gate or CI step; enable the
  skill with `openspec config profile` and `openspec update` if missing

## Tasks

- [ ] 1.1 <vertical slice outcome>

  - Owned paths: `<paths>`
  - Dependencies: none
  - Contract: adds `<contract>`
  - Acceptance tests: `<tests>`
  - Serialization points: none
  - Verification: `<command>`
```

For a small local fix, the minimal record in [ceremony.md](ceremony.md) is sufficient. For any shared behavior
change, include delta specs and a design document as well.
