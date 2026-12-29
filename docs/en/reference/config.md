# Configuration

**Language:** English | [Русский](../../ru/reference/config.md)

Use the root `taskfile.yml` to select shared components and the reviewed source. The project owns
its native settings, tasks, hooks and CI caller. For Ruff alone, prepare Git, Task, Python 3.12+,
prek and Ruff. Use a reviewed revision supporting `DEVBASE_PRESETS` before switching selectors.

```yaml
version: '3'
vars:
  DEVBASE_REPO: https://github.com/kisev/devbase.git
  DEVBASE_COMMIT: "<SHA>"
  DEVBASE_TASKFILE_SHA256: &digest "<SHA256>"
  DEVBASE_PRESETS: []
  DEVBASE_COMPONENTS: [python.ruff]
includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE | default "https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml"}}'
    flatten: true
    checksum: *digest
```

Use the same lowercase 40- or 64-character commit in both places. Compute `sha256sum remote/taskfile.yml`
in the reviewed revision and put the 64 hexadecimal digits in `DEVBASE_TASKFILE_SHA256`. The YAML anchor
also supplies Task's native `checksum`. Keep `includes.devbase`, `flatten: true` and the local CI override.
A Git include such as `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` still needs
the exact commit and checksum. A moving tag cannot select a new target for setup or sync.

## Selecting components

Use literal Task lists and maps. Avoid computed values for source and selection.

- `DEVBASE_PRESETS` selects exactly the listed [presets](components.md). An empty list adds none.
  `DEVBASE_PROFILES` alone (even empty) or neither selector keeps implicit `core`. Never mix them.
- `DEVBASE_COMPONENTS` adds individual components. `DEVBASE_EXCLUDE_COMPONENTS` removes selections
  last. It cannot remove `core.sync` or `core.taskfile`. Unknown names and destination collisions fail.
- `core` includes `core.gates`. Exclude it for direct checks or add it independently for
  [native tier tasks](gates.md). Keep existing project duties and hooks intact.
- `DEVBASE_REQUIRED_TASKS: [test]` requires an existing project task in `full` when using tiers.
  List all pre-existing project requirements and keep their implementations under review.

For the Python preset plus shell formatting without pytest, replace the selection above with
these entries under `vars`. The project supplies its own Python environment and lockfile.

```yaml
vars:
  DEVBASE_PRESETS: [python]
  DEVBASE_COMPONENTS: [shell.shfmt]
  DEVBASE_EXCLUDE_COMPONENTS: [python.pytest]
```

Only a reviewed source update changes preset membership. Explicit components stay independent.
With `DEVBASE_PRESETS`, `task dev:sync -- --dry-run` lists the resulting components, required
executables and destinations, even when no files would change. Compare with the prior revision
in Git when available. Reconcile existing hook entries and calls to deselected checks manually.

## Native settings

Merge the following into the existing `vars` block. Select `core.license` only when deliberately
adopting the MIT template. Replace the sample holder, year and coverage expectations.

```yaml
vars:
  DEVBASE_LICENSE:
    map:
      copyright_holder: Fixture
      copyright_year: '2026'
      inventory:
        required_locks: [uv.lock]
  DEVBASE_OVERRIDES:
    map:
      paths:
        ruff: ['vendor/**']
```

`DEVBASE_LICENSE.map.inventory.required_locks` records expected [audit](license-policy.md) coverage.
`DEVBASE_OVERRIDES.map.exclude` adds global template exclusions and `paths` adds tool-specific ones.
They affect rendered defaults. Edit native files to tune installed tools. See [Tombi and shfmt](stacks.md)
for `project_owned_configs` and `tombi_uv`. Never suppress a required check with an override.

To take new defaults, [preview and reconcile](../how-to/update-base.md) the Git diff.
Projects with a [legacy manifest](manifest.md) need an explicit migration.
