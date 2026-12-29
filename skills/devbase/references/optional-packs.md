# Optional packs reference

DevBase optional capabilities ship as focused reviewed changes over the current foundation. Some are implemented in
the current tree. Some remain planned. Always inspect the repository and active OpenSpec changes before assuming a
file, profile, template or check exists.

Never claim unimplemented artifacts exist or create them outside their owning change. Mutating actions require
explicit operator permission.

All packs preserve permissive-only tools, offline standard-library scripts, offline tests, deterministic hooks, no secrets,
the mandatory `full` merge gate for tier adopters and the separate advisory `core.license-policy` report. See
[Foundation reference](foundation.md) for the current foundation contract and Conventional Commits guidance.

## Stack expansion

Stack expansion keeps profile metadata centralized in `scripts/devbase.py` and executable checks in
`stacks/<profile>/checks.toml`. Unselected components materialize nothing.

### Python

`python` is the union of `python.ruff`, `python.ty`, `python.uv` and `python.pytest`.

- `python.uv` runs `uv lock --check` in `fast`/`full` and has a staged `python.uv` hook.
- `python.pytest` runs `uv run pytest` in `pre-push`/`full` with no hook.
- Prefer `uv`, `ruff`, `ty` and pytest.
- The starter includes `python.pytest`. Keep its `argparse` CLI free of third-party runtime dependencies.
- In DevBase and the Python starter, prepare pytest 9.2.0 and pytest-xdist 3.9.0 with `uv sync --locked`
  before type checking or testing. Use `task test` for parallel tests or `uv run --locked --offline pytest -n 0`
  for serial debugging. Preserve other consumers' test choices.
- Mise provides `uv = "0.14.0"` (Apache-2.0 OR MIT). The catalog retains the standalone
  `"pipx:pytest" = "9.2.0"` (MIT) for other projects.

### TypeScript

`typescript` contains:

- `typescript.oxlint` (`.oxlintrc.json`, hook);
- `typescript.oxfmt` (`.oxfmtrc.json`);
- `typescript.tsc` (`tsc --noEmit`);
- `typescript.vitest` (`vitest run` in `pre-push`/`full`, no hook).

Checks `oxlint .`, `oxfmt --check .` and `tsc --noEmit` run in `fast`/`full`.

Prefer one Oxc linter and formatter stack plus `tsc --noEmit` and Vitest. Node LTS `26.15.1` with npm and
`package-lock.json` is the pinned default runtime and package manager. Exact pins:

- `npm:oxlint` `1.99.0` (MIT);
- `npm:oxfmt` `0.84.0` (MIT);
- `npm:typescript` `7.1.2` (Apache-2.0);
- `npm:vitest` `5.1.2` (MIT).

The legacy `node` profile stays unchanged. Selecting `node` with `typescript` on shared destinations fails closed
naming destination and components. Resolve it with `exclude_components` or one profile.

### Bun caveat

Bun is optional and user-installed only, never the default and not pinned. GitHub reports `NOASSERTION` plus statically
linked LGPL components, outside the permissive allow-tier rule. DevBase does not pin Bun in `core/tools.toml` or
`mise.toml`.

`bun.lock`, `bun.lockb` and lockfile-less `package.json` produce incomplete coverage warnings. Use Node LTS
`26.15.1` + npm with `package-lock.json`.

### Rust

`rust` is `rust.rustfmt`, `rust.clippy`, `rust.nextest` and `rust.deny`.

- `rust.nextest` runs `cargo nextest run` in `pre-push`/`full`.
- `rust.deny` manages `deny.toml` limited to `[bans]`/`[sources]` and runs
  `cargo deny --offline check bans sources` in `pre-push`/`full` with no hook.
- `cargo-deny` never replaces or duplicates `core.license-policy` and carries no license or advisory rules.
- Pins include `cargo-nextest = "0.9.154"` and `cargo-deny = "0.22.3"` (both MIT OR Apache-2.0).
- Prefer `clap` for Rust CLI parsing.

### Go

`go` is `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`.

- `go.fmt` runs `files=$(gofmt -l .) && test -z "$files"` in `fast`/`full` with a hook, so unformatted files, `gofmt`
  syntax errors and a missing binary fail with stderr preserved.
- `go.vet` runs `go vet ./...`.
- `go.govulncheck` runs `govulncheck ./...` in `full` only with no pre-push entry and no hook.
- Offline use needs a pre-populated module cache and a local vulnerability database via `-db` or mirror.
- An unreachable database is a failure rather than a passing scan.
- Prefer the Go standard library and `flag`.
- Pins include `go = "1.27.5"` (BSD-3-Clause), `staticcheck = "2026.2.2"` (MIT) and
  `go:golang.org/x/vuln/cmd/govulncheck = "1.11.0"` (BSD-3-Clause).

Node LTS `26.15.1` with npm and a committed `package-lock.json` is the pinned default for node-based templates
(`typescript`, `docs-site` and `tauri-rust-gui`), not for `python`, `rust` or `go` templates. Templates do not pin Bun
and contain no Bun lockfile.

## CI pack

The optional `ci` profile contains `ci.actionlint`, `ci.zizmor` and `ci.github`.

Zizmor 1.33.1 reports `unpinned-uses` on external full 64-digit SHA-256 references. Keep the complete commit
and report this limitation without suppressing the finding.

Direct GitHub.com callers can exclude `ci.github`. Use a full commit SHA for external `uses:` with
`ci.zizmor`, even though GitHub accepts `main` and tags. Only DevBase enables `publish_ci = true` for
`$/.github/actions/devbase-setup` at the called workflow revision. Local copies retain `./` setup.
The verified `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` enforce pinned check and sync. With `CI=true`, a missing,
incomplete or mismatched local pair fails before engine source or runtime access and before writes for DevBase tasks and
direct engine invocations; direct operations require matching `--devbase`, reject `--remote` and refuse `setup`, while
Task include loading and project tasks that do not invoke DevBase remain separate. Select both security components for
the security job. Full provisions its own Trivy cache when `security.vulnerabilities` is selected.

### Checks and pins

Selected ci.actionlint and ci.zizmor checks are directly callable without tiers.
Use the mandatory fast and full mappings for tiered starters.

`ci.actionlint` and `ci.zizmor` are both mandatory selected checks in `fast`/`full`. `ghalint` is optional guidance only
with no pin, component, check, task or workflow job. It never replaces, supplements or bypasses them.

Pins:

- `"aqua:rhysd/actionlint" = "1.7.12"` (MIT);
- `"aqua:zizmorcore/zizmor" = "1.33.1"` (MIT).

`ci.zizmor` runs offline. CI hooks are deterministic, file-scoped and offline for staged workflow YAML and composite
action files. They make no hook-time base fetch and add no generative review.

### Managed files and setup

`ci.github` materializes only managed reusable workflows:

- `devbase-fast.yml`;
- `devbase-pre-push.yml`;
- `devbase-full.yml`;
- `devbase-security.yml`;
- `devbase-docs-site.yml`.

It also materializes the composite `devbase-setup` action. The project-owned caller `.github/workflows/ci.yml` is
never managed or written by sync.

Managed workflows use:

- `workflow_call`;
- least-privilege permissions;
- concurrency groups and explicit timeouts;
- `persist-credentials: false`;
- third-party actions pinned to immutable full commit SHAs with exact version comments.

Fast maps to `task fast`. Pre-push maps to `task pre-push`. Full maps to `task full` plus `task dev:check` and
measurements without weakening local `full`.

The setup action validates the Taskfile's public HTTPS `DEVBASE_REPO` without tokens and requires an exact full
lowercase `DEVBASE_COMMIT`. It verifies HEAD and the include checksum before execution.
Before Task loads, export `DEVBASE_SOURCE` as the verified checkout and `DEVBASE_TASKFILE` as the absolute path
to its `remote/taskfile.yml`. Both check and sync use `--devbase <checkout>`. Missing, legacy or malformed
provenance fails closed before writes. Pinned CI sync must print `No changes`. Never use CI to update the lock.

### Release policy

- Immutable full `major.minor.patch` tags are created only after a green `full` gate.
- The moving `major.minor` tag moves on each patch release.
- `main` tracks the latest release.
- Tags have no `v` prefix.
- Consumer SHA pinning is allowed without weakening gates.
- Releases follow a manual checklist with no automatic tag, release or publishing workflow.

The security workflow consumes the optional security tasks with a separately provisioned offline Trivy cache.
Docs-site deployment never replaces required gates.

## Security pack

The optional `security` profile contains `security.secrets` and `security.vulnerabilities`. It is additive and opt-in.
A `core`-only project sees no security components, tasks, hooks or requirements. Security components are never part of
mandatory core.

- `security.secrets` generates `dev:check-security-secrets` with `gitleaks = "8.30.1"` and command
  `gitleaks dir . --redact --no-banner --exit-code 1` in `full` only. Redaction is mandatory. Findings fail non-zero
  without echoing secret values. There is no duplicate secret hook: the existing `core.prek` staged `secret-scan`
  job stays the only commit hook.
- `security.vulnerabilities` generates `dev:check-security-vulnerabilities` with existing Trivy `0.77.0` and command
  `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`
  in `full` only. A pre-populated vulnerability database/cache is an explicit offline prerequisite. `TRIVY_CACHE_DIR`
  can be provisioned in a separate online setup step. A missing or unavailable database fails closed non-zero and never
  reports a clean scan.
- Neither check runs in `fast` or `pre-push`. Neither has a hook. Tier adopters place both in
  `full`. Excluding one component removes only its own task and requirement.
- Security checks never modify `packs/licenses/`, add license rules, use license scanning flags, duplicate or replace
  `core.license-policy`, or add a new pin or alternative scanner.

## Bootstrap pack

`scripts/bootstrap.py` is an offline standard-library Python 3.12+ CLI. It renders project-owned starter skeletons
from local DevBase templates and writes no network resources.

- `list` discovers template directories dynamically under `templates/bootstrap/`, skipping common and hidden entries.
- `render TEMPLATE --project NAME --holder HOLDER --year YEAR --devbase-source PATH --output DIR [--force]` collects
  the `_common` skeleton first and overlays the selected template.
- Rendering is deterministic. Files use UTF-8. `.tmpl` suffixes are stripped. Binary files pass through. Four
  deterministic placeholders are substituted for project name, copyright holder, copyright year and DevBase source.
- Unknown or unresolved placeholder tokens and invalid input fail closed before any write.
- Existing planned destinations conflict and abort before changes. The renderer never overwrites without explicit
  `--force`. `--force` overwrites only planned destinations while preserving unrelated project files. Mutating render or
  `--force` requires explicit operator permission.
- `_common` provides a pinned source, selection and native tiers in
  `taskfile.yml` with the remote GitHub include and `flatten: true`, `mise.toml`,
  a project-owned `.github/workflows/ci.yml` caller, bilingual `docs/en/` and
  `docs/ru/` indexes, root `CHANGELOG.md` language chooser and `changelog/en.md`/`changelog/ru.md` initial changelog
  files with language-switch links.
- Generated projects run `task dev:setup` and need no local DevBase checkout, symlink or `source` path.
  Rendering creates the project's `.pre-commit-config.yaml`. Only setup runs `prek install`.
- It selects `core` and `ci` by default. Each template overlay adds its selected stack profile and overrides.
  Examples include `core`, `ci`, `python`, `core`, `ci`, `rust`, and `core`, `docs`, `ci` for docs-site. The final
  tauri template selects `core`, `ci`, `rust` and `typescript`.
- It maps both mandatory CI checks in `fast` and `full`, and the selected license report in `pre-push` and
  `full` only. It keeps `full` mandatory.
- `AGENTS.md` is composed from mandatory `templates/agents/core.md` plus an optional `templates/agents/<template>.md`
  with deterministic H1 demotion. Template trees must not define `AGENTS.md`.
- Templates are `python`, `typescript`, `rust`, `go`, `docs-site` and `tauri-rust-gui`.
- Node LTS `26.15.1` + npm with `package-lock.json` is the pinned default for node-based templates (`typescript`,
  `docs-site` and `tauri-rust-gui`), not for `python`, `rust` or `go` templates.
- Templates contain no Bun lockfile or Electron dependency and do not pin Bun.
- Generated projects inherit Conventional Commits 1.0.0 and the multilingual changelog rule through composed
  `AGENTS.md` and the common skeleton files. This covers `changelog/en.md`, `changelog/ru.md`, root `CHANGELOG.md`
  chooser, Keep a Changelog-style sections, human-written user-visible entries and no automatic generator or new
  required gate.

## Docs-site pack

The `docs-site` bootstrap template ships a static bilingual documentation site rendered from
`templates/bootstrap/docs-site/` with the shared common skeleton.

- VitePress `1.6.4` is exactly pinned in the template on Node LTS `26.15.1` with npm and committed
  `package-lock.json`. DevBase core adds no VitePress pin. VitePress development-server advisories stay local. The
  static build output under `docs/.vitepress/dist/` is the production artifact.
- Bilingual `docs/en/` and `docs/ru/` trees follow the Diátaxis structure: tutorials, how-to, reference, explanation.
  Every page has a matching counterpart and an explicit language-switch link. The locale index is `index.md` with
  localized navigation and local search.
- The build is static and deploys to GitHub Pages through the project-owned caller and managed docs-site workflow with
  least-privilege permissions and immutable action pins. Local dead links fail the build.
- Optional `llms.txt` output is generated offline by a Node ESM helper (`npm run docs:llms`) into the static output. It
  is optional, opt-in and never replaces checks or gates.
- Compare the VitePress `1.6.4` inventory with the actual static output. Keep the advisory license report
  separate from build checks. Fumadocs, Docusaurus and Electron are rejected.

## Tauri 2 Rust GUI pack

The `tauri-rust-gui` bootstrap template is the default Rust GUI starter over the common skeleton. It selects `core`,
`ci`, `rust` and `typescript`. The final template adds `ci` to the common skeleton selection.

- Tauri 2 is the default Rust GUI stack with a minimal TypeScript + Vite frontend on Node LTS `26.15.1` + npm and
  `package-lock.json`.
- Frontend and CLI pins are permissive: `@tauri-apps/cli` `2.13.1`, `oxfmt` `0.84.0`, `oxlint` `1.99.0`,
  `typescript` `7.1.2`, `vite` `7.3.8` and `vitest` `5.1.2`.
- Rust crates pin `tauri` `2.13.1` (Tauri 2 line) and `tauri-build` `2.8.1`.
- The template includes a Rust workspace, Tauri 2 configuration schema, deny-by-default capabilities limited to
  `core:default`, icon generation notes without committed placeholder binaries, and signing guidance that uses
  environment variables only.
- Electron is explicitly excluded. There is no Electron dependency, configuration or file.
- Rune is a future stack to revisit later only and is not shipped now. No Rune crates, files, scripts or dependencies
  exist.
- The template selects `core`, `ci`, `rust` and `typescript`. It maps every selected check in the Taskfile
  into mandatory `full`, keeps `core.license-policy` in `pre-push`/`full` only with no hook, and uses bans/sources-only
  `deny.toml` without license or advisory rules.
- It inherits agent guidance composed from core plus Rust. Templates do not pin Bun or VitePress and carry no Electron
  or Bun dependency.

## DevBase skill pack

This skill package is tracked in DevBase under `skills/devbase/SKILL.md` with optional English references
`skills/devbase/references/foundation.md` and `skills/devbase/references/optional-packs.md`.

It uses valid YAML frontmatter with `name: devbase` and one non-empty description matching the package directory. It is
discoverable and installable with `npx skills` from the DevBase repository only as an explicit operator-approved
action.

Sync never copies skill files into consuming projects. No profile, component, catalog entry, sync destination, tool
pin or gate is added.

The docs `mdformat` full check and staged hook exclude `skills/**` so mdformat on Python 3.12 does not reformat YAML
frontmatter. Markdownlint and dedicated offline tests still validate the content.

No commit-msg hook, validator or history rewrite is added for Conventional Commits 1.0.0. The rule is carried in skill
guidance, localized docs and offline tests.
