# Select components

**Language:** English | [Русский](../../ru/how-to/adopt-components.md)

Start with the [reviewed include](../tutorials/getting-started.md). Add the following values to
the existing `vars` in `taskfile.yml`, preserving the source pin and checksum. This project has a
regular root `tombi.toml`, maintains it independently and uses its own test command.

```yaml
vars:
  DEVBASE_PROFILES: [python]
  DEVBASE_COMPONENTS: [docs.tombi]
  DEVBASE_EXCLUDE_COMPONENTS: [core.gates, core.license, python.pytest]
  DEVBASE_OVERRIDES:
    map:
      paths:
        ruff: ['vendor/**']
      project_owned_configs: [tombi.toml]
```

Replace the tutorial's `DEVBASE_PRESETS` with `DEVBASE_PROFILES`, which implies `core`.
This example adds Python and Tombi, keeps the project license and skips
DevBase tiers. Run the project's own tests separately. Excluding `python.pytest` removes only the
shared pytest command. The Ruff path filter affects the offered defaults.
Both Tombi checks use your original rules, including `[[overrides]]` and `[files]`.
Only `tombi.toml` supports this delivery opt-out, and only with `docs.tombi` selected.

Review [tool pins](install-toolchain.md) and [Git protections](update-base.md) before applying.

```bash
task dev:sync -- --dry-run
task dev:sync
git status --short
git diff
task --offline dev:check
task --offline dev:check-docs-tombi-lint
task --offline dev:check-docs-tombi-format
```

Check new files separately. Reconcile `.pre-commit-config.yaml` with the selected snippets in
`templates/hooks/`, preserve local jobs and run `task dev:setup` after reviewing active hooks.
Run the selected checks and existing CI requirements. A removed component stops offering files.
Retire obsolete jobs and settings explicitly after review.

For native tiers, keep `core.gates` and define `fast`, `pre-push` and `full` in the root Taskfile.
See [tier coverage](../reference/gates.md). The optional `ci.github` workflows require those tasks
even when the tiers are project-owned. For direct checks alone, choose `ci.actionlint` and `ci.zizmor`.
The `node` and `typescript` presets overlap on Oxc settings. Select one or exclude the conflicting
components. See [the catalog](../reference/components.md).

## Task caches

Serialize Task 3.55.0 loads sharing a Git include cache. Even `task --list-all` can conflict with
a concurrent checkout. Review a new include checksum before changing the YAML anchor. When using
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main`, a changed include can fail
verification before commands run. The reviewed `DEVBASE_COMMIT` remains the acquisition target.

### Parallel Task calls on Linux

Normal setup and sequential commands use plain `task` without any extra files.

Serialize all Task 3.55.0 loads that share a Git cache, even across projects. An ordinary
`--offline` hook can overlap an online clone and the clone can lose its staging directory.
Use the launcher below for online checks that must run alongside warm offline hooks.

For independent online commands, copy `scripts/task_isolated.py` from a reviewed DevBase commit
that contains it. Open `https://raw.githubusercontent.com/kisev/devbase/<SHA>/scripts/task_isolated.py`
with the full commit ID, review the file and save it under the same path in your project.
The standalone script needs Python 3 and Task. It requires no DevBase checkout or sync changes.

```sh
python3 scripts/task_isolated.py --list-all
python3 scripts/task_isolated.py dev:check
```

Use one launcher per process. It isolates the Git and remote Taskfile caches before loading includes
and removes them on exit. Each run starts cold and may prompt again. Pin a reviewed `checksum`
for unattended runs. Keep ordinary `task dev:setup` and offline hooks serialized with their usual
caches. Never run simultaneous writes to the same project or parallel nested Task processes.

Run ordinary `task dev:setup` first for `dev:check`. The updated include uses the original
cache home captured by the launcher in `DEVBASE_ORIGINAL_CACHE_HOME` for the DevBase runtime.
Leave this variable unset in your shell. The check verifies the locked revision and runtime
contents before execution. If verification fails, inspect the cache and repeat ordinary setup.
The launcher starts with empty Task caches and cannot warm the ordinary offline include.

Child tools inherit temporary `XDG_CACHE_HOME`. Set tool-specific cache paths in advance or use
`XDG_CACHE_HOME="$DEVBASE_ORIGINAL_CACHE_HOME"` on an individual tool command that needs the
original cache. Keep the private XDG path for Task itself.

## Calling Task from a project hook

Git can export `GIT_DIR` for a linked worktree. Task may then resolve `main` in the project
and report `invalid ref` or attempt checkout in the wrong tree. Task loads Git includes before
the remote command can isolate its own checkout.

If a project hook invokes Task, scope the cleanup to each invocation in the hook script.
This POSIX shell function forwards the original task and arguments:

```sh
project_task() (
  unset GIT_DIR GIT_COMMON_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_IMPLICIT_WORK_TREE
  unset GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_QUARANTINE_PATH
  unset GIT_PREFIX GIT_GRAFT_FILE GIT_SHALLOW_FILE GIT_REPLACE_REF_BASE GIT_NAMESPACE
  exec task "$@"
)
```

In a project script call `project_task --offline pre-push`. Prepare the ordinary Task cache first.
For pushes selected by prek use `stages: [pre-push]`, `always_run: true` and `pass_filenames: false`.
Add `pre-push` to `default_install_hook_types` before setup. Keep staged linting independent of Task.
