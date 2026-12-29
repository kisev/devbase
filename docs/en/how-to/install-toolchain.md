# Install the toolchain

**Language:** English | [Русский](../../ru/how-to/install-toolchain.md)

Start with Git and mise. The starters ship `mise.toml`. For an existing project, review the selected
tools in `core/tools.toml` at the pinned revision and merge their pins into the project's `[tools]`.
This example covers [Ruff with the default hooks and advisory audit](../tutorials/getting-started.md).

```toml
[tools]
task = "3.55.0"
python = "3.15.3"
"aqua:j178/prek" = "0.6.2"
gitleaks = "8.30.1"
ruff = "0.17.8"
trivy = "0.77.0"
"aqua:jqlang/jq" = "1.8.2"
```

Review and trust the local mise configuration before installation. Verify the tools in a clean environment.

```bash
mise install
mise exec -- task --version
mise exec -- python3 --version
mise exec -- prek --version
mise exec -- gitleaks version
mise exec -- ruff --version
mise exec -- trivy --version
mise exec -- jq --version
```

Activate mise so Task and Git hooks use the installed binaries. Review every new or retained pin for a
permissive license, explicit backend and successful clean installation. Record exact commands, exit codes
and durations in the [baseline](../reference/baseline.md). `dev:check` reports tool version differences
without rewriting pins. Missing audit tools result in coverage warnings.

For DevBase and the Python starter, prepare uv and run `uv sync --locked` before ty and pytest.
The lock supplies pytest and pytest-xdist. A separate standalone pytest pin is optional for other projects.
See [toolchain details](../reference/toolchain.md) and [stack requirements](../reference/stacks.md).
