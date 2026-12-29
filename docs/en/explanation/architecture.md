# Architecture

**Language:** English | [Русский](../../ru/explanation/architecture.md)

## Product charter

DevBase shares configuration templates and reusable engineering practices through a Task include.
Projects keep editable files at native paths. Git retains prior versions and approvals.
Task, prek and each tool handle execution. Prefer their supported behavior before adding custom logic.
Agent coordination and general skill distribution belong in Skills.

## What projects choose

The root `taskfile.yml` selects profiles, individual components and exclusions.
With `DEVBASE_PRESETS`, only listed presets apply. Otherwise `core` is implicit.
`core.sync` and `core.taskfile` are technical prerequisites. Excluding `core.gates` permits
direct component checks without tiers. A project can add a Python preset, omit pytest and keep
its existing test command. Check the [catalog](../reference/components.md) when changing a pin,
since a newer preset may include additional components.

Native tasks define verification. Projects using tiers and DevBase itself retain `full` as the
merge gate. Security checks block on failure. The [license audit](../reference/license-policy.md)
reports gaps and possible conflicts without blocking. Choosing the MIT template is independent.

## Updates belong to the project

`task dev:setup` fills missing files. `task dev:check` verifies the selected settings and required
tasks without refreshing them. Only explicit local `task dev:sync` offers new defaults for existing
editable files. There is no delivery manifest. The same offer can return after customization.

Suppose a project commits `line-length = 120` instead of the default 100. A new Ruff template changes
`target-version` from `py312` to `py313`. Preview the update and inspect new paths with `git status`.
After sync, compare `git diff`, restore 120 and keep `py313` if the project supports Python 3.13.
Verify the result with Ruff. A local difference alone is valid. [Conflict checks](../how-to/manage-drift.md)
protect unrecoverable work before writing.

## What authenticates the runtime

Review the project Taskfile and include as executable inputs. The project pins the exact public commit
and native include checksum. The include carries a fingerprint covering the engine, templates, checks,
hook snippets, tool definitions and packs. The external cache is disposable. Each offline invocation
checks its bytes against this independent value before launch. The [CI setup](../how-to/configure-ci.md)
uses a verified checkout and never refreshes project settings. Older pins retain their original contract.
