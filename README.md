# DevBase

**Language:** English | [Русский](docs/ru/README.md)

DevBase shares tool settings, presets and checks through a Task include. It dogfoods those components
and follows [Conventional Commits 1.0.0](docs/en/explanation/governance.md#commit-conventions).
This example adds Ruff to a Git project without requiring a local DevBase checkout or tier tasks.
Use a revision supporting `DEVBASE_PRESETS`. Without it, the core preset remains enabled.

In `taskfile.yml` replace both `<SHA>` values with the same reviewed full Git revision and `<SHA256>`
with the SHA-256 of `remote/taskfile.yml` at that revision. See [configuration](docs/en/reference/config.md).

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

Prepare Git, Python 3.12+, Task 3.55, prek 0.6.2 and Ruff 0.17.8.
[Review existing hooks](docs/en/how-to/update-base.md) before `task dev:setup` installs local jobs.
Run `task --offline dev:check` and `task --offline dev:check-python-ruff-check`.
Edit `ruff.toml` in your project. Setup preserves it. To refresh committed defaults, preview with
`task dev:sync -- --dry-run`, apply with `task dev:sync` and reconcile changes in Git.

## What ships

Call [workflows](docs/en/how-to/configure-ci.md) directly by excluding `ci.github`; zizmor needs full SHA `uses:`.

- **Python/Rust/Go:** `python.uv`, `python.pytest`, `rust.nextest`, `rust.deny` (cargo-deny), `go.fmt`, `govulncheck`.
- **TypeScript:** `typescript.oxlint` and `typescript.vitest` on Node LTS with npm; colliding legacy `node` profiles
  fail closed. Optional Bun has a `NOASSERTION`/LGPL caveat. The audit flags `bun.lock`/`bun.lockb` as unsupported.
- **CI and docs-site:** `ci.actionlint`, `ci.zizmor`, `ci.github`, `aqua:rhysd/actionlint` 1.7.12,
  `aqua:zizmorcore/zizmor` 1.33.1, guidance-only `ghalint`, managed workflows, `devbase-setup`, project-owned
  `ci.yml`, `major.minor.patch`/`major.minor`/full commit SHA policy, and the static Pages docs-site template.
- **Security:** `security.secrets`/`security.vulnerabilities` full-only offline Trivy (`TRIVY_CACHE_DIR`) behind `ci-pack`.
- **Licenses:** `packs/licenses/` runs advisory `core.license-policy` ([security boundary](docs/en/reference/security.md)).

Before running Task, [inspect the entrypoint and tools](docs/en/reference/cli.md).

- [chooser](docs/README.md) · [English](docs/en/README.md) · [Русский](docs/ru/README.md)
- [stacks](docs/en/reference/stacks.md) · [CLI](docs/en/reference/cli.md) · [CI](docs/en/reference/ci.md)
- [skill](docs/en/reference/skill.md) · [SKILL.md](skills/devbase/SKILL.md) · [changelog](CHANGELOG.md)
- [AGENTS.md](AGENTS.md) · `openspec-verify-change` · `opsx verify` · npx skills

## Testing DevBase

From this checkout, run `mise install` and activate mise. Run `uv sync --locked` before the first check and after
changes to `uv.lock`. This prepares pytest and pytest-xdist for both type checking and offline tests.

Run `task test` for the parallel suite or `uv run --locked --offline pytest -n 0` for serial debugging.
Use [`task full`](docs/en/how-to/dogfood-devbase.md) for merge verification.
