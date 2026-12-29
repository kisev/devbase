# Add Ruff to a new Git project

**Language:** English | [Русский](../../ru/tutorials/getting-started.md)

Start with an empty Git repository and a Python file. Prepare Git, Python 3.12+, Task 3.55.0,
prek 0.6.2, Gitleaks 8.30.1 and Ruff 0.17.8. The implicit core preset also includes the
advisory license audit with Trivy 0.77.0 and jq 1.8.2. See [tool installation](../how-to/install-toolchain.md).
Check [existing Git hooks](../how-to/update-base.md) before installation.

## Pin the reviewed include

Choose a reviewed DevBase commit supporting Taskfile selection. Replace both `<SHA>` values with
its full lowercase Git ID. Review `remote/taskfile.yml` at that revision and replace `<SHA256>`
with the output digest of `sha256sum remote/taskfile.yml` on those exact bytes.
Save this as `taskfile.yml` at the project root.

```yaml
version: '3'
vars:
  DEVBASE_REPO: https://github.com/kisev/devbase.git
  DEVBASE_COMMIT: "<SHA>"
  DEVBASE_TASKFILE_SHA256: &digest "<SHA256>"
  DEVBASE_COMPONENTS: [python.ruff]
  DEVBASE_EXCLUDE_COMPONENTS: [core.gates, core.license]
includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE | default "https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml"}}'
    flatten: true
    checksum: *digest
```

The project keeps its own license and verification process. No `fast`, `pre-push` or `full` tasks
are needed here. The checksum anchor supplies the exact same value to Task and DevBase.

## Install and check

```bash
task dev:setup
task --offline dev:check
task --offline dev:check-python-ruff-check
task --offline dev:check-python-ruff-format
git status --short
```

Setup downloads the pinned source temporarily, fills missing settings and installs the selected
local hooks through prek. The project keeps `ruff.toml`, `.editorconfig` and `.pre-commit-config.yaml`.
The verified runtime stays in an external cache. Review new files before adding them to Git.

Change `line-length` from 100 to 120 in `ruff.toml` and repeat the commands. Setup preserves 120.
Ruff uses the project setting. For updates follow [the Git review workflow](../how-to/update-base.md).
For a complete starter with tools and tiers, [render a project](../how-to/bootstrap-project.md).
