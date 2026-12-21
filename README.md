# DevBase

**Language:** English | [Русский](docs/ru/README.md)

DevBase shares development tools, components, presets and verification gates across repositories.

## Adopt from GitHub

No local DevBase checkout, symlink or `source` path is required. Add the remote include to your project `taskfile.yml`:

```yaml
version: '3'
includes:
  devbase:
    taskfile: https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main
    flatten: true
```

Point `lefthook.yml` at the remote lefthook config:

```yaml
remotes:
  - git_url: https://github.com/kisev/devbase.git
    ref: main
    configs: [remote/lefthook.yml]
```

Run `task dev:setup` in a Git repo with SHA-256 support, Python 3.12+, Task 3.55 and Lefthook 2.3.3. It fetches the base
temporarily and creates missing config and gates. Review the license, run `lefthook install`, then `task dev:gates`,
`task fast`, `task pre-push` and `task full`. Project tasks take precedence. Keep tool caches out of Git.
The default ref is `main`. Use matching release tags (`0.1.0` or `0.1` for patches). For a full commit SHA use
`https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml` and after setup replace `remotes`
with `extends: [.devbase/lefthook.yml]`. Apply reviewed updates with `task dev:sync`.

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

## Documentation

- [chooser](docs/README.md) · [English index](docs/en/README.md) · [Русский](docs/ru/README.md) ·
  [stacks](docs/en/reference/stacks.md) · [security](docs/en/reference/security.md) · [CI](docs/en/reference/ci.md)
- [Getting started](docs/en/tutorials/getting-started.md) · [Configuration](docs/en/reference/config.md) ·
  [CLI](docs/en/reference/cli.md) · [Skill](docs/en/reference/skill.md) (`skills/devbase/SKILL.md`, `npx skills`) ·
  [changelog](CHANGELOG.md) · [AGENTS.md](AGENTS.md)
