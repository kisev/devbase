# Dependencies

Every task MUST declare its dependencies: the task IDs that must land first, or `none`. Dependencies express ordering
that cannot be avoided by disjoint paths — most often a contract produced by an earlier task.

## Rules

- Use the task IDs from `tasks.md` (for example `1.1`, `2.1`).
- Dependencies MUST form an acyclic graph. A change with a dependency cycle is not ready to implement.
- Depend on a **contract or prerequisite slice**, not on an arbitrary task that happens to be nearby.
- A task that only needs the existing shared contract declares `none` or names the external contract instead of adding
  a false dependency.
- Independent tasks MUST be dispatchable in parallel: no dependency and disjoint owned paths.
- If a shared file or interface forces ordering, state the dependency on the task that owns the contract or
  serialization point.

## Example

```markdown
- Dependencies: `1.1` (uses the `format_greeting` contract introduced by `1.1`).
```
