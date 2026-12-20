# Design

## Context

DevBase composes projects from additive profiles over first-class components using a centralized Python catalog in
`scripts/devbase.py` (`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`, `CATALOG`). Check contracts live in
`stacks/<profile>/checks.toml`, hook snippets in `templates/hooks/<component>.yml`, and canonical tool pins in
`core/tools.toml` mirrored by `mise.toml`. Sync materializes only selected components, renders
`dev:check-<profile>-<id>` tasks, expands selected hook jobs and records managed files plus content fingerprints in
`.devbase/manifest.json`. Gate validation requires every selected component check to map under `[profile_checks]` to a
task in `full`.

Existing profiles are `core`, `docs`, `shell`, `python` (`python.ruff`, `python.ty`), `rust` (`rust.rustfmt`,
`rust.clippy`) and `node` (`node.oxlint`, `node.oxfmt`). License policy is owned by the standalone `packs/licenses/`
pack and the thin `core.license-policy` component on `pre-push`/`full`, with no hook. The old stack-expansion WIP
proposed declarative `stacks/<profile>/profile.toml` and component fragments, Bun as a default, and a
`core/license-policy.toml` port; this change deliberately keeps the current foundation architecture and narrows scope
to stack components, documentation and evidence.

## Decisions

### D1. Keep the centralized catalog and adapt it in one contract task

`scripts/devbase.py` remains the single catalog. The change adds `"typescript"` and `"go"` to `PROFILES`; adds
`python.uv`, `python.pytest`, `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc`, `typescript.vitest`,
`rust.nextest`, `rust.deny`, `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck` to `COMPONENTS`,
`COMPONENT_TOOLS` and `CATALOG` as appropriate; and extends existing profile presets so `python` equals
`python.ruff` + `python.ty` + `python.uv` + `python.pytest`, and `rust` equals `rust.rustfmt` + `rust.clippy` +
`rust.nextest` + `rust.deny`. `core` always applies; `docs`, `shell`, `node`, `typescript`, `go`, `python` and `rust`
remain optional and additive.

Artifacts remain entries in `CATALOG`: `stacks/typescript/files/.oxlintrc.json.tmpl` and
`stacks/typescript/files/.oxfmtrc.json.tmpl` materialize `.oxlintrc.json`/`.oxfmtrc.json`, and
`stacks/rust/files/deny.toml.tmpl` materializes `deny.toml`. Check definitions stay in `stacks/<profile>/checks.toml`;
hook snippets stay in `templates/hooks/<component>.yml` and are discovered by component name; tool pins stay in
`core/tools.toml` and `mise.toml`, with matching `[profile_tools]` entries. The engine remains standard-library only and
offline. Task `1.1` is the single owner of `scripts/devbase.py`, `core/tools.toml` and `mise.toml`, so stack tasks
`1.2`–`1.5` never edit shared engine files and can run in parallel with disjoint stack trees.

**Rejected alternative: declarative manifest rewrite.** Adopting `stacks/<profile>/profile.toml` plus
`stacks/<profile>/components/*.toml` from the old WIP would add a manifest schema/loader migration, duplicate the
existing catalog contract and split shared behavior across dozens of small files for no stack-expansion benefit.
Keeping the centralized catalog preserves the documented foundation contract and keeps the diff reviewable. The old
`core/license-policy.toml` port is likewise rejected because `packs/licenses/` is already the standalone source of
truth.

### D2. TypeScript profile, legacy node compatibility and fail-closed destination collisions

The legacy `node` preset and `node.oxlint`/`node.oxfmt` components stay unchanged. The new `typescript` profile adds
four components: `typescript.oxlint` (template `.oxlintrc.json`, check `oxlint .`, `fast`/`full`, hook
`templates/hooks/typescript.oxlint.yml`), `typescript.oxfmt` (template `.oxfmtrc.json`, check `oxfmt --check .` via id
`oxfmt-format`, `fast`/`full`, no hook), `typescript.tsc` (check `tsc --noEmit`, `fast`/`full`, no template, no hook)
and `typescript.vitest` (check `vitest run`, `pre-push`/`full`, no template, no hook).

Because `node.oxlint`/`node.oxfmt` and `typescript.oxlint`/`typescript.oxfmt` materialize the same root destinations
`.oxlintrc.json` and `.oxfmtrc.json`, selecting both profiles (or the conflicting individual component pairs) would
collide. The engine MUST validate the effective selected artifacts before writes and fail closed with a clear error
naming the colliding destination and both components/profiles. It MUST NOT silently overwrite, merge or share the
destination, and it MUST NOT silently pick one profile. A project resolves the collision by selecting one profile or
excluding the conflicting components with `exclude_components`; non-conflicting selections continue to work. This is a
contract change in task `1.1` and is covered by shared and stack tests.

**Rejected alternative: merging or aliasing both profiles.** Silently collapsing `node` into `typescript`, rewriting
legacy `node` behavior, or allowing last-writer-wins would hide the ownership conflict and break existing projects.
Legacy `node` stays preserved and the collision is a deterministic validation error.

### D3. Node LTS with npm is the pinned default; Bun is optional and unpinned

TypeScript uses existing `node = "22.24.0"` (mise registry backend, MIT) with npm and `package-lock.json` as the
pinned/default runtime and package manager. No `bun` key is added to `core/tools.toml`, `mise.toml` or
`[profile_tools]`, and no template, hook or check depends on Bun. Documentation may describe Bun only as an optional
user-installed tool with a license caveat: GitHub reports `NOASSERTION` for Bun's license and statically linked LGPL
components, so it does not meet DevBase's permissive/allow-tier pinned-tool rule. License policy is unchanged:
`bun.lock`, `bun.lockb` and lockfile-less `package.json` remain unsupported and fail closed; no Bun lockfile support is
added.

**Rejected alternative: Bun as the default runtime or a pinned tool.** Pinning Bun would require a non-permissive
license exception and would also pull Bun lockfile inventory into license policy, both outside this change and
incompatible with the permissive-only toolchain rule. Node LTS/npm already matches the existing `node` pin and
`package-lock.json` inventory path.

### D4. Exact pins, backends and permissive licenses

New and retained stack pins are explicit in `core/tools.toml` and mirrored in `mise.toml`; `[profile_tools]` gains the
new entries. All are permissive/allow-tier; no new scanner or non-permissive tool is added.

| Component(s) | Canonical pin key | Version | Backend | License |
| --- | --- | --- | --- | --- |
| `python.uv` | `uv` | `0.14.0` | mise registry | Apache-2.0 OR MIT |
| `python.pytest` | `pipx:pytest` | `9.2.0` | pipx | MIT |
| `typescript.oxlint` | `npm:oxlint` (existing) | `1.95.0` | npm | MIT |
| `typescript.oxfmt` | `npm:oxfmt` (existing) | `0.80.0` | npm | MIT |
| `typescript.tsc` | `npm:typescript` | `7.1.2` | npm | Apache-2.0 |
| `typescript.vitest` | `npm:vitest` | `5.1.2` | npm | MIT |
| TypeScript runtime | `node` (existing) | `22.24.0` | mise registry | MIT |
| `rust.nextest` | `cargo-nextest` | `0.9.154` | mise registry | MIT OR Apache-2.0 |
| `rust.deny` | `cargo-deny` | `0.22.3` | mise registry | MIT OR Apache-2.0 |
| `go.fmt`, `go.vet` | `go` | `1.27.5` | mise registry | BSD-3-Clause |
| `go.staticcheck` | `staticcheck` | `2026.2.2` | mise registry | MIT |
| `go.govulncheck` | `go:golang.org/x/vuln/cmd/govulncheck` | `1.11.0` | go | BSD-3-Clause |

Existing `rust = "1.88.0"`, `ruff = "0.17.8"`, `ty = "1.5.0"`, `node = "22.24.0"`, `npm:oxlint` and `npm:oxfmt` pins
stay unchanged. `[profile_tools]` becomes: `python = ["ruff", "ty", "uv", "pipx:pytest"]`;
`rust = ["rust", "cargo-nextest", "cargo-deny"]`;
`typescript = ["node", "npm:oxlint", "npm:oxfmt", "npm:typescript", "npm:vitest"]`;
`go = ["go", "staticcheck", "go:golang.org/x/vuln/cmd/govulncheck"]`; `node` stays
`["node", "npm:oxlint", "npm:oxfmt"]`. Logical check tool names (`uv`, `pytest`, `oxlint`, `oxfmt`, `tsc`, `vitest`,
`cargo-nextest`, `cargo-deny`, `go`, `staticcheck`, `govulncheck`) map in `COMPONENT_TOOLS` and `tests/test_toolchain.py`
to these canonical pins and binaries.

### D5. Tier mapping and hooks

| Profile / check id | Component | Command | Tiers | Hook |
| --- | --- | --- | --- | --- |
| `python.uv-lock` | `python.uv` | `uv lock --check` | `fast`, `full` | `python.uv` on `pyproject.toml`/`uv.lock` |
| `python.pytest` | `python.pytest` | `uv run pytest` | `pre-push`, `full` | none |
| `typescript.oxlint` | `typescript.oxlint` | `oxlint .` | `fast`, `full` | `typescript.oxlint` on JS/TS staged files |
| `typescript.oxfmt-format` | `typescript.oxfmt` | `oxfmt --check .` | `fast`, `full` | none |
| `typescript.tsc` | `typescript.tsc` | `tsc --noEmit` | `fast`, `full` | none |
| `typescript.vitest` | `typescript.vitest` | `vitest run` | `pre-push`, `full` | none |
| `rust.nextest` | `rust.nextest` | `cargo nextest run` | `pre-push`, `full` | none |
| `rust.deny` | `rust.deny` | `cargo deny --offline check bans sources` | `pre-push`, `full` | none |
| `go.gofmt` | `go.fmt` | `test -z "$(gofmt -l .)"` | `fast`, `full` | `go.fmt` on `*.go` staged files |
| `go.vet` | `go.vet` | `go vet ./...` | `fast`, `full` | none |
| `go.staticcheck` | `go.staticcheck` | `staticcheck ./...` | `fast`, `full` | none |
| `go.govulncheck` | `go.govulncheck` | `govulncheck ./...` | `full` | none |

Existing rustfmt/clippy/ruff/ty/node checks and their tiers remain intact. Every new check is a selected-component
check rendered as `dev:check-<profile>-<id>`, must map under `[profile_checks]` and must appear in `full`; excluding a
component removes only its task, artifacts and hook. Hooks stay deterministic, file-scoped, local and free of network or
generative review. `python.pytest`, `typescript.vitest`, `rust.nextest`, `rust.deny`, `typescript.tsc`,
`typescript.oxfmt`, `go.vet`, `go.staticcheck` and `go.govulncheck` have no commit hook.

### D6. `cargo-deny` boundary

`rust.deny` runs `cargo deny --offline check bans sources` in `pre-push`/`full` and manages `deny.toml` from
`stacks/rust/files/deny.toml.tmpl`. The template configures only:

- `[bans]` with `multiple-versions = "warn"` and `wildcards = "allow"`;
- `[sources]` with `unknown-registry = "deny"`, `unknown-git = "deny"`, crates.io in `allow-registry` and no allowed
  Git sources.

The template MUST NOT contain `[licenses]` or `[advisories]` sections, license allow/deny rules or an advisory database
URL, and the check MUST NOT fetch an advisory database. `core.license-policy` remains the authoritative dependency
license gate: selecting `rust.deny` never replaces, relaxes or duplicates its check, and if `core.license-policy` is
selected its mapped task stays required in `full`. Excluding `rust.deny` removes only the bans/sources check and
artifact.

**Rejected alternative: `cargo-deny` licenses/advisories duplication.** Configuring `[licenses]` in `deny.toml` would
create a second policy engine that can drift from `packs/licenses/license-policy.toml` and project overrides, while
`[advisories]` needs a network-fetched database that violates offline hooks/checks and belongs to the out-of-scope
security stage. Keeping `cargo-deny` to bans/sources avoids both.

### D7. Go profile and `govulncheck` caveat

The optional `go` profile includes `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`. `gofmt` and `go vet` are
bundled with the pinned Go toolchain (`go = "1.27.5"`, BSD-3-Clause); `staticcheck` (`2026.2.2`, MIT) and
`govulncheck` (`go:golang.org/x/vuln/cmd/govulncheck = "1.11.0"`, BSD-3-Clause) are pinned tooling dependencies, not
application runtime dependencies. Preferred-dependency guidance recommends the Go standard library first, minimal
third-party packages and the standard-library `flag` package as the default Go CLI choice unless a concrete constraint
justifies a framework.

`govulncheck ./...` runs only in `full`, never in `pre-push` or a commit hook. By default it consults the Go
vulnerability database, so a clean run may require network access or a locally available database/cache. Docs MUST
record that offline/air-gapped environments need a pre-populated module cache and local vulnerability database (for
example `-db` or an internal mirror), and that an unreachable database is a failure rather than a passing scan. Unit
fixtures never invoke `govulncheck` and never require network. Only `go.fmt` ships a hook (`gofmt -l {staged_files}` on
`*.go`).

### D8. Documentation, tests and baseline evidence

Bilingual docs under `docs/en/` and `docs/ru/` with language-switch links, stack READMEs and README/AGENTS updates
document every new/expanded component, check id, tier, hook, pin/backend/license, preset equivalence, TypeScript/Node
collision rejection, Node LTS/npm default and Bun optional caveat, `cargo-deny` boundary, Go stdlib-first guidance and
`govulncheck` network/database caveat. Python guidance also records explicit rejected higher-sprawl alternatives: no
duplicate environment/lockfile manager (`Poetry`, Conda, `pip-tools`) alongside `uv`, no second lint/format stack
(`Black`, `isort`, `Flake8`, `Pylint`) alongside `ruff`, no second type checker (`mypy`, `pyright`) alongside `ty`, no
second test runner/stack alongside `pytest`, and no third-party runtime dependencies for standard-library starters
(`argparse`/`unittest`). Runnable examples stay equivalent across locales and are verified offline by
`tests/test_docs_examples.py`.

Each stack gets an offline test file (`tests/test_stack_python.py`, `tests/test_stack_typescript.py`,
`tests/test_stack_rust.py`, `tests/test_stack_go.py`) covering preset equivalence, component selection/exclusion,
generated task names and tiers, hook snippets, gate mappings and missing-`full` rejection, template rendering,
pin/backend metadata, collision behavior and isolated fixture sync/check. Shared tests
(`tests/test_devbase_core.py`, `tests/test_toolchain.py`, `tests/test_templates_hooks.py`,
`tests/test_offline_project.py`) and docs tests are updated without network or secrets.

Both baseline pages record exact commands, exit codes and wall-clock durations for: clean isolated toolchain install
and binary starts of all new pins; stack checks/fixtures; `task dev:sync -- --dry-run`; `task dev:check`; gate
validation; `task fast`, `task pre-push`, `task full`; `task dev:measure`; the full unit suite; lint/format/type checks;
and `openspec validate --all`. The advisory `openspec-verify-change` (`opsx verify`) closeout is recorded before any
archive with CRITICAL findings fixed; it does not replace required checks or authorize commit/archive.

## Risks and mitigations

- **Node/TypeScript destination collision corrupts configs**: validation rejects conflicting effective selections
  before writes and names destination plus components; tests cover both profiles and conflicting individual components.
- **Bun sneaks into pins or policy**: toolchain tests assert no `bun` key, no Bun profile tool and unchanged fail-closed
  Bun manifest behavior; docs tests reject stale Bun-default/lockfile-support claims.
- **`cargo-deny` duplicates or bypasses license policy**: template test asserts only `[bans]`/`[sources]`, engine tests
  assert `core.license-policy` remains required in `full`, and the pack is untouched.
- **Go `govulncheck` turns offline hooks red**: it is full-only with no hook; docs state the database/network caveat and
  unit fixtures never invoke it.
- **Shared catalog edits conflict in parallel work**: task `1.1` owns `scripts/devbase.py`, `core/tools.toml`,
  `mise.toml` and shared engine tests; stack tasks `1.2`–`1.5` own disjoint stack/hook/test paths and depend on `1.1`.
- **Non-permissive or unverified pins**: every pin is allow-tier listed with backend/version; clean-install and
  binary-start evidence is recorded in both baselines before completion.
- **Gate weakening**: every new check is selected-component and mapped in `full`; existing gates remain mapped and any
  missing mapping fails validation.
