# DevBase

**Language:** English | [Русский](docs/ru/README.md)

DevBase shares development tools, components, presets and verification gates across repositories.

No local DevBase checkout, symlink or `source` path is required. Add the remote include to your project `taskfile.yml`:

```yaml
version: '3'
includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE | default "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main"}}'
    flatten: true
```

Point `lefthook.yml` at the remote lefthook config:

```yaml
no_auto_install: true
remotes:
  - git_url: https://github.com/kisev/devbase.git
    ref: main
    configs: [remote/lefthook.yml]
pre-commit:
  jobs:
    - name: devbase-guard
      run: task --offline dev:hook-check
```

Review the Task include before trusting it. In Git with Python 3.12+, Task 3.55 and Lefthook 2.3.3, run
`task dev:setup` to initialize or restore the locked runtime and install hooks. Keep tool caches out of Git.
Run `task --offline dev:check` and `task --offline full`. [Migrate or update](docs/en/how-to/update-base.md) with
`task dev:sync`. The default ref is `main`. Use matching release tags or a full commit SHA in Lefthook and
`https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml` for a SHA in Task.

## What ships

Call [published workflows](docs/en/how-to/configure-ci.md) directly by excluding `ci.github`. GitHub accepts
`main` and tags. `ci.zizmor` requires a full commit SHA for external `uses:`.

- **Python/Rust/Go:** `python.uv`, `python.pytest`, `rust.nextest`, `rust.deny` (`cargo-deny` limited to
  `[bans]`/`[sources]`), `go.fmt` and full-only `govulncheck`.
- **TypeScript:** `typescript.oxlint` and `typescript.vitest` on Node LTS with npm. Colliding legacy `node` profiles
  fail closed. Bun is optional, user-installed and not pinned. Its metadata is `NOASSERTION`/LGPL, and
  `bun.lock`/`bun.lockb` fail closed.
- **CI and docs-site:** `ci.actionlint`, `ci.zizmor`, `ci.github`, `actionlint`/`zizmor` (`aqua:rhysd/actionlint`
  1.7.12, `aqua:zizmorcore/zizmor` 1.33.1), `ghalint` guidance only, managed workflows, `devbase-setup`, project-owned
  `ci.yml`, `major.minor.patch`/`major.minor`/full commit SHA policy, and the static Pages docs-site template.
- **Security and license:** `security.secrets`/`security.vulnerabilities` run full-only with offline Trivy
  (`TRIVY_CACHE_DIR`) behind a `ci-pack` boundary. `packs/licenses/` owns `core.license-policy`.

DevBase dogfoods its tools, follows [Conventional Commits 1.0.0](docs/en/explanation/governance.md#commit-conventions)
and uses `openspec-verify-change` (`opsx verify`) for advisory review.

- [chooser](docs/README.md) · [English index](docs/en/README.md) · [Русский](docs/ru/README.md) ·
  [stacks](docs/en/reference/stacks.md) · [security](docs/en/reference/security.md) · [CI](docs/en/reference/ci.md)
- [Getting started](docs/en/tutorials/getting-started.md) · [Configuration](docs/en/reference/config.md) ·
  [CLI](docs/en/reference/cli.md) · [Skill](docs/en/reference/skill.md) (`skills/devbase/SKILL.md`, `npx skills`) ·
  [changelog](CHANGELOG.md) · [AGENTS.md](AGENTS.md)
