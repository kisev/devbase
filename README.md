# DevBase

**Language:** English | [Русский](docs/ru/README.md)

DevBase shares tools, components, presets and gates, dogfoods its tools and follows
[Conventional Commits 1.0.0](docs/en/explanation/governance.md#commit-conventions). No local DevBase checkout, symlink
or `source` path is required; add the remote include to your project `taskfile.yml`:

```yaml
version: '3'
vars:
  DEVBASE_TASKFILE_SHA256: &devbase_include_sha256 "<sha256-of-reviewed-remote-taskfile>"
includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE | default "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main"}}'
    flatten: true
    checksum: *devbase_include_sha256
```

Replace the digest with `sha256sum remote/taskfile.yml` for the reviewed target commit; `dev:setup` and `dev:sync`
refuse an unconfirmed moving include. Local CI uses a verified `DEVBASE_TASKFILE`/`DEVBASE_SOURCE` pair.

The default ref is `main`. Use release tags in `?ref=` or pin a full commit SHA with
`https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml`. Keep tool caches out of Git.

Prepare Git, Python 3.12+, Task 3.55, prek 0.6.2 and selected tools. [Review existing hooks](docs/en/how-to/update-base.md)
first. Installing over them can run checks twice. On a prepared project run `task dev:setup -- --target-commit <full SHA>`
for fresh adoption or `task dev:setup` to restore the manifest commit. Only setup runs `prek install`.
Review the project-owned `.pre-commit-config.yaml`, then run `task --offline dev:check` and `task --offline full`.
Update with `task dev:sync` and reconcile hook changes manually.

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
