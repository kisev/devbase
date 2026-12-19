# Contract and interface changes

Every task MUST declare its contract impact. A task either adds, changes or removes a contract, or states which
existing contract it relies on unchanged.

## Rules

- Name the public surface precisely: function/class signatures, CLI arguments and exit codes, HTTP/API payloads,
  config keys, environment variables, task names, file formats or manifest fields.
- State whether the change is **adds**, **changes**, **removes** or **unchanged**, and name the producer and consumer
  tasks.
- State compatibility expectations (for example defaults preserved, old callers still valid, migration required).
- If a task relies on a contract produced by another task, declare a dependency on that task and cite the contract.
- Contract changes are shared surfaces: when they touch a shared file or generated schema, also declare the
  serialization point.
- Do not let a consumer invent an implicit contract. If the interface is not written in the contract field or an
  existing spec, it is not ready to implement.

## Example

```markdown
- Contract: adds `format_greeting(name: str, locale: str = "en") -> str`; existing callers keep the default `en`
  locale. Consumer: task `1.2` (depends on `1.1`).
```
