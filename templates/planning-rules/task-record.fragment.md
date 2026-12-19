# Copy-pasteable task record fragment

Copy this into `openspec/changes/<change>/tasks.md` and replace the placeholders. It is valid OpenSpec task syntax
and carries every DevBase planning field.

```markdown
- [ ] 1.1 <vertical slice outcome>

  - Owned paths: `<path/a>`, `<path/b>`
  - Dependencies: none | `<task-id>` (<why>)
  - Contract: adds | changes | removes | unchanged — `<interface/config/file-format contract and consumers>`
  - Acceptance tests: `<test file/class/case>` covers `<behavior>`
  - Serialization points: none | `<shared/generated file>` owned by task `<task-id>`; no other task writes it
  - Verification: `<command>` passes
```

Keep the task vertical and independently mergeable. Parallel tasks MUST have disjoint **Owned paths**.

Change closeout is advisory and is not a task gate: before archive run `openspec-verify-change` (`opsx verify`), fix
CRITICAL findings and record the result. `task full` and `openspec validate --all` remain mandatory; verify never
replaces them or authorizes commit/archive without explicit operator approval. If the skill is missing, enable it with
`openspec config profile` and `openspec update`. These copyable fragments are the inherited-project channel because sync
does not manage `AGENTS.md`, docs or `openspec/config.yaml`.
