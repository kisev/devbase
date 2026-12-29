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
`task dev:setup -- --target-commit <full SHA>` for fresh adoption (or restore an existing manifest runtime), then
`task --offline dev:check` and `task --offline full`. Keep tool caches out of Git; update with `task dev:sync`. Use
matching release tags or a full commit SHA in Lefthook and the raw SHA URL in Task; default ref is `main`.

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

Pre-Task diagnostics: reviewed `scripts/diagnose.py` reports static facts/unknown ([guide](docs/en/how-to/diagnose.md));
no auto-install, full compatibility proof or OS isolation; checkout untrusted ([ref](docs/en/reference/diagnostics.md)).

- [chooser](docs/README.md) · [English](docs/en/README.md) · [Русский](docs/ru/README.md)
- [stacks](docs/en/reference/stacks.md) · [CLI](docs/en/reference/cli.md) · [CI](docs/en/reference/ci.md)
- [skill](docs/en/reference/skill.md) · [SKILL.md](skills/devbase/SKILL.md) · [changelog](CHANGELOG.md)
- [AGENTS.md](AGENTS.md) · `openspec-verify-change` · `opsx verify` · npx skills
