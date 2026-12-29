# Configure GitHub Actions

**Language:** English | [Русский](../../ru/how-to/configure-ci.md)

Start with the [reviewed include](../tutorials/getting-started.md). Add `ci.actionlint` and
`ci.zizmor` to `DEVBASE_COMPONENTS` to check workflows directly without copying any.
Pin `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"` in `mise.toml`.
Run `task --offline dev:check-ci-actionlint` and `task --offline dev:check-ci-zizmor`.
Keep selected checks in `full` when adopting `core.gates`.

## Remote workflows

Define each task your chosen workflow invokes. This project has a `full` task.
Use the following caller in `.github/workflows/ci.yml`. Replace `DEVBASE_SHA` with the reviewed
workflow revision. GitHub.com accepts `main`, release tags and full SHAs. Zizmor requires a full
SHA for external references. Version 1.33.1 can still report `unpinned-uses` on 64-character
IDs. Keep the whole ID and finding visible. Use local workflows if necessary.

```yaml
name: CI
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  full:
    uses: kisev/devbase/.github/workflows/devbase-full.yml@DEVBASE_SHA
```

## Local workflows

Select the `ci` profile to include both linters and `ci.github`. Provide the required `fast`,
`pre-push` and `full` tasks, then run `task dev:setup` on a prepared project. Review five
`devbase-*.yml` workflows and `.github/actions/devbase-setup/action.yml`. DevBase never writes
the caller. To run all three levels use this example.

```yaml
name: CI
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  fast:
    uses: ./.github/workflows/devbase-fast.yml  # zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support
  pre-push:
    uses: ./.github/workflows/devbase-pre-push.yml  # zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support
  full:
    uses: ./.github/workflows/devbase-full.yml  # zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support
```

Published workflows use the setup action at the workflow revision. The action verifies the caller's
`DEVBASE_REPO`, `DEVBASE_COMMIT` and `DEVBASE_TASKFILE_SHA256`, fetches the exact commit without
credentials and checks the loader before exporting `DEVBASE_SOURCE` and `DEVBASE_TASKFILE`.
CI validates without refreshing templates. A pinned sync reports `No changes` or fails.
`prepare-tests` prepares locked Python dependencies before offline checks when selected.

The full job measures tiers only with `core.gates` selected. The security workflow requires
both security components and prepares Trivy online before offline scans. The docs-site workflow
builds static files with npm and publishes through Pages. See [CI details](../reference/ci.md).

## Release checklist

DevBase releases are manual. Verify `task full`, `task dev:check` and `openspec validate --all` on
the release commit. After approval, create the immutable `major.minor.patch` tag without a `v` prefix
and move `major.minor` to the same commit. `main` remains the latest development branch.
