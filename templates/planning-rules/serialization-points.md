# Serialization points for shared and generated files

Shared files and generated artifacts MUST have a single owning task or be explicitly ordered before dependent tasks.
The task record names each serialization point and who owns it.

## Rules

- Treat any file written by more than one task, any generated file, and any central registration surface as a
  serialization point.
- Typical serialization points: CLI command registration, route/task registries, configuration schemas, package
  manifests and lockfiles, generated clients, database migrations, index files, shared documentation tables, and
  `tasks.md` itself.
- Assign the serialization point to **one owning task**. Other tasks that need a change there MUST wait or hand the
  edit to the owner. Only the owner edits the file.
- If the shared surface is a schema or contract, make it a preceding contract task and have consumers depend on it.
- Generated artifacts are never hand-edited by parallel tasks; run the generator from the owning task and commit the
  deterministic output.
- A task with no shared or generated file writes MUST still state `Serialization points: none`.

## Example

```markdown
- Serialization points: `pyproject.toml` console entrypoint is owned by task `1.1`; no other task writes it.
```
