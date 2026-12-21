# Meta-spec governance

**Language:** English | [Русский](../../ru/explanation/governance.md)

DevBase develops itself through OpenSpec. Its `openspec/specs/` are **meta-specifications** for consuming projects.

This page explains how projects adopt shared requirements by reference, record deviations, track base content, and how
DevBase verifies its own changes and gates adoption by other repositories.

## Meta-spec relationship

DevBase capabilities (`profiles`, `sync`, `gates`, `planning-rules`, `governance`, `licenses`, `ci`) live in DevBase's
`openspec/specs/`.

A consuming project keeps its own `openspec/specs/` for project-specific behavior. It MUST NOT copy or duplicate shared
DevBase requirements. Instead it references the applicable DevBase capability and records its local mapping and any
intentional deviation in its own OpenSpec change.

### Provenance link

`task dev:sync` records a pinned `base_source` and `base_fingerprint` in `.devbase/manifest.json`.

Manifest `schema_version = 3` records:

- `base_source` with the public HTTPS `url = "https://github.com/kisev/devbase.git"` (no credentials or tokens) and the
  exact full 40-character lowercase `commit` SHA of the supplied DevBase checkout (64-character for SHA-256
  repositories).
- `base_fingerprint`, a deterministic content hash of selected base inputs: template and script sources, selected hook
  snippets, selected `stacks/<profile>/checks.toml` contracts, selected license pack sources and policy table under
  `packs/licenses/`, and `core/tools.toml`.
- Effective selected `components`, so the project knows which DevBase meta-spec content and component selection its
  synced files and generated check tasks correspond to.
- `base_revision`, the git HEAD of the DevBase source at sync time.

Tags may resolve to a full commit at sync time. Only the resolved commit is stored and moving refs are never stored.
`base_revision` is diagnostic metadata only. Advancing git HEAD without changing base content does not change
`base_fingerprint` and does not make a project stale.

Components are the first-class attachable units. Profiles are presets over the centralized foundation catalog. Profile
presets in `.devbase/config.toml` and `components`/`exclude_components` resolve to the recorded effective component
list.

### Remote adoption and engine boundaries

Consumers adopt DevBase through remote GitHub includes:

- root `taskfile.yml` includes
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`.
- root `lefthook.yml` has a `remotes` entry with `git_url: https://github.com/kisev/devbase.git`, `ref: main` and
  `configs: [remote/lefthook.yml]`.
- `task dev:setup` obtains the selected ref temporarily and syncs the project.

No local DevBase checkout, symlink or `source` path is required. The default ref is `main`. Release tags become normal
after a release, and a full commit SHA is optional.

Before reporting a result, the engine resolves the supplied base checkout (`source`, `--devbase DIR` or `DEVBASE_HOME`)
and recomputes `base_fingerprint`.

Remote `dev:setup`/`dev:sync`/`dev:check` fetch the selected ref into a temporary directory or tool cache and pass
`--devbase <checkout>` with `--remote`.

Remote `dev:check` still reports modified or missing managed files and fails closed on gate errors. A newer upstream
`main` commit is normal and does not fail the check by itself. Explicit `task dev:sync` is the reviewed update flow
that writes updated managed files and provenance.

For a pinned ref or explicit local checkout, `dev:check` reports `STALE_BASE` or outdated provenance fail-closed without
writes. Pinned CI sync (`--devbase` without remote semantics) fails closed before writes on fingerprint or commit
mismatch or on drift, and requires a clean no-op.

An offline manifest-only check is rejected because it cannot detect base drift or recompute the fingerprint. Legacy
`schema_version = 1` and `schema_version = 2` manifests without `base_source` are read as outdated and require explicit
`task dev:sync` to upgrade. Unknown or unsupported versions fail closed naming the manifest path and version.

Local self-hosted DevBase keeps `source = "."`. Its local checkout supplies the exact commit and fingerprint.

The engine operates on a supplied checkout and does not fetch `base_source` itself. Remote setup tasks acquire the
selected ref explicitly. Hooks run offline against local config with lefthook's tool-managed remote config cache.

Example delta-spec reference in a project change (reference, do not duplicate shared requirements):

```markdown
## Adoption notes

- Shared behavior: references DevBase capability `gates` at base fingerprint `<manifest base_fingerprint>` (diagnostic
  base revision `<manifest base_revision>`).
- Local tier mapping: `fast` = `fmt lint`, `pre-push` = `unit`, `full` = `fmt lint unit e2e build`.
- Shared behavior: references DevBase capability `sync`.
  Managed files and generated `dev:check-<profile>-<id>` tasks for selected components come from `task dev:sync`.
- Deviation: none.
```

## Recording deviations

A project MAY use `.devbase/config.toml` overrides for path filters, exclusions, `components`/`exclude_components`
selection and extensions. Overrides MUST NOT silently remove required checks or change shared gate semantics.

Selecting individual components instead of a profile preset is an explicit component choice, not a weakened gate.
Selected components' checks remain required.

Record every intentional deviation from a shared DevBase requirement in the project's OpenSpec change with:

- the DevBase capability or spec requirement it deviates from and the recorded `base_fingerprint`.
- the reason the shared requirement cannot be followed.
- the compensating local behavior and its verification.
- confirmation that no required pre-adoption check or selected component check is dropped, and that `full` remains the
  merge gate.

Projects reference the shared `base_source` (`url` and exact full commit) and `base_fingerprint` provenance semantics
in their own OpenSpec change. They record any intentional pin or update deviation, such as a different reviewed base
checkout policy. Public HTTPS no-token resolution is the shared default.

Remote tasks acquire the selected ref explicitly. Engine commands operate on a supplied checkout without fetching
`base_source` themselves. Hooks run offline against local config with tool-managed remote config caches. Intentional
updates use the explicit reviewable sync flow instead of automatic CI sync on mismatch.

### License policy deviations

License policy deviations are explicit and reviewable. Record the reason and verification in the project's OpenSpec
change when:

- keeping an existing project license by excluding `core.license`.
- excluding `core.license-policy`.
- adding `[license.policy] allow/deny` entries.
- adding `[[license.policy.exceptions]] package/license/reason` entries.

Project `deny` wins over allow and exceptions. Exceptions require a non-empty reason. Overrides can never remove the
selected license-policy check from `full` or move it from `pre-push`/`full` into `fast` or a commit hook.

`core.license` is light and artifact-only. Its template uses `[license] copyright_holder` and `copyright_year` with no
`spdx` validation.

The separate `packs/licenses/` pack reads `[license.policy]` from `.devbase/config.toml` and owns the standalone
evaluator, policy table and license CLI.

Future DevBase toolchain additions must have a verified permissive or allow-tier license (Trivy `0.77.0` is Apache-2.0)
and be recorded in toolchain and baseline evidence before pinning. Non-permissive tools are not admitted. Grant/Syft or
ecosystem-specific license scanners are rejected to avoid toolchain sprawl.

## Adoption workflow

Adopting DevBase is a normal OpenSpec change in the consuming project:

1. Create an OpenSpec change in the project. Reference DevBase capabilities by name, the current DevBase `base_source`
   (`url` and exact full commit SHA) and `base_fingerprint`. Do not duplicate DevBase requirements as new project specs.
   Record any pin or update deviation explicitly.

2. Add project files described in the
   [getting-started tutorial](../tutorials/getting-started.md):

   - `.devbase/config.toml` with the `[license]` table and deterministic `copyright_holder` and `copyright_year` for the
     default MIT `LICENSE`. Use `exclude_components = ["core.license"]` to keep an existing license. A `spdx` field is
     not required. Remote adoption omits `source`.
   - `.devbase/gates.toml`.
   - root `taskfile.yml` remote include
     `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`.
   - root `lefthook.yml` `remotes` entry with `git_url: https://github.com/kisev/devbase.git`, `ref: main` and
     `configs: [remote/lefthook.yml]`.

   Existing unmanaged `LICENSE` files are protected by sync conflict handling. Record any license-policy override or
   exception as a deviation.

3. Run `task dev:setup`. It fetches the selected ref into a temporary directory or tool cache and syncs the project.

   - The default ref is `main`. Release tags become normal after a release, and a full commit SHA is optional.
   - No local DevBase checkout, symlink or `source` path is required.
   - `DEVBASE_SOURCE` is an optional override for offline tests and DevBase development.
   - `--devbase DIR` or `DEVBASE_HOME` overrides a supplied CI checkout.
   - A tag may resolve to a full commit at sync time. Only the resolved commit SHA is stored.

4. Review and commit generated managed files and `.devbase/manifest.json` (`schema_version = 3`, `base_source` URL and
   exact full commit, `base_fingerprint` and diagnostic `base_revision`).

   - Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are outdated and require this
     explicit sync to upgrade.
   - Unknown or unsupported versions fail closed naming the manifest path and version.
   - Project-owned files stay untouched by sync: source, docs, root `taskfile.yml`, root `lefthook.yml`,
     `.devbase/config.toml`, `.devbase/gates.toml` and `mise.toml`.
   - Sync writes only selected components' artifacts, hook jobs and `dev:check-<profile>-<id>` tasks in the managed
     `.devbase/taskfile.yml`.
   - Source templates and checks live only under `stacks/`.
   - The license pack lives under `packs/licenses/` and is materialized under `.devbase/packs/licenses/` for selected
     license components.
   - Root config files are materialized managed files recorded in the manifest.

5. Map existing required checks into `fast`/`pre-push`/`full` in `.devbase/gates.toml`, preserving every previously
   required check in `full`.

   - Map every required check of a selected component under `[profile_checks]` to a task that runs in `full`. Keys keep
     the `<profile>.<check_id>` form.
   - Include `"core.license-policy" = "dev:check-core-license-policy"` when the component is selected.
   - With the optional `ci` profile/components, include
     `"ci.actionlint" = "dev:check-ci-actionlint"` and `"ci.zizmor" = "dev:check-ci-zizmor"`, with both tasks in
     `fast`/`full`.
   - The license policy check runs in `pre-push` and `full` only, not `fast`, and has no `pre-commit` hook.
   - Validation checks only selected components' checks and fails naming any missing profile check.
   - Run `task dev:measure` before and after for repeatable timings.

6. Install the selected toolchain from explicit mise backend pins in a clean environment and verify each selected binary
   starts, including Trivy `0.77.0` (Apache-2.0) for the offline license inventory. Record exact commands, exit codes
   and durations in the project adoption evidence. Unit tests alone do not prove that profile tools install or run.

   - Run `python3 .devbase/packs/licenses/license_policy.py licenses --project .` in the `pre-push`/`full` context and
     record the offline license-policy outcome, including any explicit exception.
   - Missing Python `.venv` (`uv sync`) or Rust cargo cache (`cargo fetch --locked`) metadata does not affect commit or
     `fast`. It fails `pre-push`/`full` with an explicit prerequisite and never reports a false green.
   - `bun.lock`/`bun.lockb` remain unsupported fail-closed.

7. Record the change's planning fields per `templates/planning-rules/` when it involves parallel implementation work.

8. Validate with `openspec validate --all`. Before archiving or declaring the change ready, run the advisory
   `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts check, fix CRITICAL findings and record the
   result. Verify is advisory and does not replace tests, `task full` or `openspec validate --all`. Archive the project
   change only on explicit operator command.

### CI integration

The optional `ci` profile's `ci.github` component materializes `.github/actions/devbase-setup/action.yml`.

The action resolves the canonical public HTTPS `base_source.url` with no token or secret. It validates the exact full
commit, checks out `base_source.commit` into a cache/temp directory keyed by URL and commit, verifies the commit, and
passes `--devbase <checkout>` to `dev:check` and `dev:sync`.

Missing, legacy or malformed provenance, and commit or fingerprint mismatches, fail closed before writes. Pinned CI
sync is a clean no-op printing `No changes` or fails closed before writes. Any drift requires the explicit reviewed
update flow instead of auto-sync.

Managed `.github/workflows/devbase-*.yml` and the setup action are never hand-edited. Project-owned
`.github/workflows/ci.yml` and its triggers are never written by sync.

The security workflow requires the optional security profile's generated secret and offline vulnerability tasks with an
explicit Trivy cache boundary. It never duplicates `core.license-policy`.

The docs-site workflow builds static Node LTS/npm Pages output without a Bun pin, VitePress core pin or server runtime.

Release tags follow the manual immutable full `major.minor.patch` and moving `major.minor` policy, with no `v` prefix.
Consumer SHA pinning is allowed.

## Updating the base content

`task dev:check` obtains the selected base for remote checks. In non-remote mode, it recomputes `base_fingerprint` from
the supplied local/CI checkout before reporting and fails closed on mismatch with recorded and current fingerprints
before any write or `OK`.

With remote semantics, a newer upstream `main` commit is normal and does not fail the check by itself. Modified or
missing managed files still fail closed.

In non-remote mode, the command reports
`STALE_BASE recorded <fingerprint> current <fingerprint>` when the project's recorded `base_fingerprint` differs from
the current selected DevBase inputs. It stops there and never rewrites files.

A different `base_revision` alone is never stale. A self-source commit with unchanged content leaves `dev:check` clean
and `dev:sync` a no-op.

Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are outdated and require explicit
sync. Unknown or unsupported versions fail closed naming the manifest path and version. An offline manifest-only check
is rejected because it cannot detect base drift or recompute the fingerprint.

Updating changed base content or the pinned base source requires an explicit, reviewable sync. Run
`task dev:sync -- --dry-run`, review the diff, then run `task dev:sync`. See
[Update the base content](../how-to/update-base.md).

The sync writes `schema_version = 3`, `base_source` with the public HTTPS URL and exact full commit SHA resolved from
the checkout, the new `base_fingerprint` and diagnostic `base_revision`.

Local self-hosted DevBase uses `source = "."` and resolves from its local checkout offline. Remote setup tasks acquire
the selected ref explicitly. Engine commands operate on a supplied checkout without fetching `base_source` themselves.
Hooks run offline with tool-managed remote include caches.

## Change order and core scope

DevBase archives its own OpenSpec changes in dependency order, and only on an explicit operator command:

1. Archive `devbase-foundation` first so the foundation capability specs exist as the baseline for consumers.
2. Archive `license-policy` only after the foundation specs exist and its `MODIFIED` delta specs validate against them.
3. Archive `base-source` only after `license-policy` archives and its `MODIFIED` deltas validate against the archived
   foundation requirements.
4. Only after that accept optional packs or other separate changes in dependency order.

Go/TypeScript/Python/Rust test tools, CI workflows and composite setup, security, VitePress docs-site, bootstrap,
Tauri and `npx skills` are separate reviewed packs or changes, not core.

Do not commit or archive a change without an explicit operator command.

This repository stays a thin core plus the separate `packs/licenses/` license pack. Changes here do not expand core for
new stacks, bootstrap templates, docs-site generation, skills or other optional capabilities as part of the
license-policy or base-source changes. Optional capabilities belong in separate reviewed packs or changes launched
after the foundation, license-policy and base-source specs exist.

## DevBase's own governance and gates

Every behavior change in DevBase goes through an OpenSpec change under `openspec/changes/<name>/` (proposal, delta
specs, design, tasks) and archives into `openspec/specs/` with `openspec validate --all` passing before and after. Pure
hygiene changes record `skip_specs: true` with a reason. Shared behavior changes require full delta specs and design
review. Small local fixes may use a minimal planning record.

### Advisory verification

Before archiving or declaring a change ready, run the advisory `openspec-verify-change` (`opsx verify`)
implementation-vs-artifacts verification. Fix CRITICAL findings and record the result.

Verify is advisory only. It does not replace tests, `task fast`, `task pre-push`, `task full` or
`openspec validate --all`. It does not become a required gate or CI step. It never authorizes commit or archive without
explicit operator confirmation.

If the skill is missing, enable it with `openspec config profile` and `openspec update`. DevBase ships this closeout
guidance in copyable `templates/planning-rules/` fragments, `AGENTS.md` and documentation. Consuming projects copy it
into their own `AGENTS.md` and OpenSpec workflow because sync does not manage `AGENTS.md`, docs or `openspec/config.yaml`.

### Component dogfooding

DevBase dogfoods component selection. Its own `.devbase/config.toml` selects:

```toml
profiles = ["core", "ci"]
components = ["docs.ryl", "docs.tombi", "docs.markdownlint", "docs.mdformat", "python.ruff", "python.ty"]
exclude_components = []
source = "."
```

Shell components are omitted because the repository has no shell scripts. Consumers instead adopt the remote Taskfile
and lefthook includes and run `task dev:setup` with no local DevBase checkout.

Its manifest uses `schema_version = 3` with `base_source` (`url = "https://github.com/kisev/devbase.git"` and the exact
full commit SHA from its local checkout), content-based `base_fingerprint` and diagnostic `base_revision`.

The engine operates on a supplied checkout without fetching `base_source` itself. Hooks run offline against local
config. Local uncommitted content is represented by the fingerprint while `base_source.commit` remains the exact HEAD.

The `core` preset also supplies the non-mandatory `core.license` and `core.license-policy` components. DevBase
materializes its own MIT `LICENSE` from the `[license]` holder/year configuration (without an `spdx` field) and runs the
offline license policy check through the `packs/licenses/` pack.

Source templates and checks live only under `stacks/`. The license pack lives under `packs/licenses/`. Active root
config files and `LICENSE` are materialized managed files recorded in `.devbase/manifest.json`, not template sources.

Component checks are declared in `stacks/<profile>/checks.toml` with a `component` field. Sync generates them as
`dev:check-<profile>-<id>` tasks in `.devbase/taskfile.yml` only for selected components.

The DevBase-owned task mapping is:

| Task | Tier(s) | Actual command |
| --- | --- | --- |
| `devbase-check` | `fast`, `pre-push`, `full` | `task dev:check` (maps `core.sync-check`) |
| `lefthook-validate` | `fast`, `pre-push`, `full` | `lefthook validate` (maps `core.lefthook-validate`) |
| `dev:check-core-license-policy` | `pre-push`, `full` | `python3 .devbase/packs/licenses/license_policy.py licenses --project .` (maps `core.license-policy`) |
| `dev:check-ci-actionlint` | `fast`, `pre-push`, `full` | `actionlint -no-color -shellcheck= -pyflakes=` (maps `ci.actionlint`) |
| `dev:check-ci-zizmor` | `fast`, `pre-push`, `full` | `zizmor --offline --format plain --no-progress --color never .github/workflows` (maps `ci.zizmor`) |
| `dev:check-docs-ryl-check` | `fast`, `pre-push`, `full` | `ryl check .` |
| `dev:check-docs-ryl-format` | `fast`, `pre-push`, `full` | `ryl format --check .` |
| `dev:check-docs-tombi-lint` | `fast`, `pre-push`, `full` | `tombi lint --offline .` |
| `dev:check-docs-tombi-format` | `fast`, `pre-push`, `full` | `tombi format --check --offline .` |
| `dev:check-docs-markdownlint` | `fast`, `pre-push`, `full` | `markdownlint-cli2 "**/*.md" "#.agents/**" "#.git/**" "#.devbase/**"` |
| `dev:check-docs-mdformat` | `fast`, `pre-push`, `full` | `find . -type d \( -name .git -o -name .agents -o -name .devbase -o -name node_modules \) -prune -o -type f -name '*.md' -print0 \| xargs -0 -r mdformat --check --exclude 'skills/**'` |
| `dev:check-python-ruff-check` | `fast`, `pre-push`, `full` | `ruff check .` |
| `dev:check-python-ruff-format` | `fast`, `pre-push`, `full` | `ruff format --check .` |
| `dev:check-python-ty` | `fast`, `pre-push`, `full` | `ty check .` |
| `test` | `pre-push`, `full` | `python3 -m unittest discover -s tests -p 'test_*.py' -v` |
| `openspec-validate` | `pre-push`, `full` | `openspec validate --all` |

`task fast` is the inner-loop gate. It runs `devbase-check`, `lefthook-validate`, selected docs and python component
checks, and mandatory CI checks `dev:check-ci-actionlint`/`dev:check-ci-zizmor`. It does not run the license policy
check.

`task pre-push` adds unit tests, OpenSpec validation and `dev:check-core-license-policy` to the fast checks.

`task full` is the complete merge gate: fast, license policy, tests and OpenSpec validation. It remains mandatory before
merge.

The `[profile_checks]` table maps:

- `"core.sync-check"` to `devbase-check`.
- `"core.lefthook-validate"` to `lefthook-validate`.
- `"core.license-policy"` to `dev:check-core-license-policy`.
- `"ci.actionlint"` to `dev:check-ci-actionlint`.
- `"ci.zizmor"` to `dev:check-ci-zizmor`.
- every required check of the selected docs and python components to its generated `dev:check-<profile>-<id>` task.

Validation checks only the selected components' checks. Keys keep the `<profile>.<component_id>` form, and every mapped
task must appear in `full`.

### Skill package boundary

The English DevBase skill package lives at `skills/devbase/SKILL.md`, with optional references under
`skills/devbase/references/`. It is discoverable with `npx skills` only as an explicit operator action.

The skill is guidance only. It adds no profile, component, sync destination, tool pin or required gate.

The docs `mdformat` full check and staged hook use `--exclude 'skills/**'` so mdformat 1.0.0 on Python 3.12 preserves
YAML frontmatter. Markdownlint still validates Markdown and all required gates stay intact. See
[Skill](../reference/skill.md) and the [Russian counterpart](../../ru/reference/skill.md).

### Verification commands

DevBase verifies itself with:

```bash
task hooks                 # install local lefthook hooks in the DevBase checkout
task fast                  # fast inner-loop gate
task pre-push              # pre-push gate
task full                  # full merge gate
openspec validate --all    # validate all specs and changes
```

Tier repartitioning may move checks, but it must never drop a required check. `full` is mandatory before merge. No
LLM/OCR review runs as a blocking commit or push hook.

## Commit conventions

Every subsequent commit in DevBase and in projects generated or run via DevBase follows Conventional Commits 1.0.0.

- Format: `<type>[optional scope]: <description>`.
- Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`.
- Use a concise imperative English description, with optional body and footer.
- Use `!` and/or a `BREAKING CHANGE:` footer for breaking changes.
- Include no secrets.

The rule applies from adoption to subsequent commits only. Existing history is never rewritten, and commits still
require an explicit operator command.

It is a documented convention, not a new required task, hook, CI check or tool. Existing gates remain unchanged.

Consuming projects copy the canonical rule from
[commits.md](../../../templates/planning-rules/commits.md) into their own `AGENTS.md` or OpenSpec workflow; generated
projects receive the same rule through composed agent instructions. Sync does not manage `AGENTS.md`, docs or
`openspec/config.yaml`, so this copyable fragment is the inheritance channel, just as with the advisory verify guidance.

## Multilingual changelogs

Every project in DevBase, consuming repositories and projects generated or run via DevBase keeps a multilingual
changelog:

- per-locale `changelog/en.md` and `changelog/ru.md` with language-switch links.
- a root `CHANGELOG.md` language chooser linking both (like `docs/README.md`).
- for each new locale, `changelog/<locale>.md` with language-switch links and a chooser entry.

Changelog files use Keep a Changelog-style sections: `Unreleased`, version/date when released, `Added`, `Changed`,
`Fixed`, `Removed` and `Security`.

Entries for user-visible changes are concise and human-written. Commit messages follow Conventional Commits 1.0.0, but
changelog entries are never auto-generated.

The changelog rule adds no automatic generator, tool, hook, task, CI check or new required gate. Existing history is
not rewritten.

Consuming projects copy the canonical rule from
[changelog.md](../../../templates/planning-rules/changelog.md) into their own `AGENTS.md` or OpenSpec workflow. Generated
projects receive initial `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` from the bootstrap `_common` skeleton
and inherit the rule through composed agent instructions.

Sync does not manage `CHANGELOG.md` or `changelog/`.

DevBase released the foundation and optional packs in `0.1.0`. Keep future changes under `Unreleased` without
invented release tags or versions. See [Changelog](../reference/changelog.md).

## Local OpenSpec skills

From the DevBase root, review local edits before using `--force` to regenerate the project skills.
Git ignores `.agents/` and the eight generated Claude aliases. The command leaves global configuration intact.

```bash
mise exec npm:@fission-ai/openspec@2.4.2 -- openspec init --force --scope project --tools opencode,codex,claude
```

## Evidence-based baseline

DevBase records its baseline in [Baseline](../reference/baseline.md) with exact commands, exit codes and durations from
real executions.

The baseline covers every required command of its selected components:

- `ruff check` and `ruff format --check`.
- `ty check .`.
- `markdownlint-cli2`, `mdformat --check`.
- `ryl check .` and `ryl format --check .`.
- `tombi lint` and `tombi format --check`.
- `actionlint -no-color -shellcheck= -pyflakes=` and
  `zizmor --offline --format plain --no-progress --color never .github/workflows` for selected CI checks.
- the offline license policy check through
  `python3 .devbase/packs/licenses/license_policy.py licenses --project .` in `pre-push`/`full`.
- the unit test suite, `openspec validate --all`, `lefthook validate` and the sync/check no-op check.
- shellcheck/shfmt when shell components are selected.

A green baseline requires every required command to have succeeded. Passing unit tests alone cannot hide a failed
lint, format, type or license-policy check.

`ty = "1.5.0"`, `trivy = "0.77.0"` and the selected CI pins `actionlint` `1.7.12`/`zizmor` `1.33.1` must be verified
by a clean installation and binary start before the baseline is recorded.

License-policy evidence must record allow, deny, unknown and exception outcomes. It must also record offline
Python/Rust/Node prerequisites, unsupported manifest fail-closed behavior (including `bun.lock`/`bun.lockb`) and
Trivy's Apache-2.0 license.

### Toolchain pins and managed config

The selected toolchain is pinned with explicit mise backend identifiers:

- `"aqua:owenlamont/ryl"`.
- `"npm:markdownlint-cli2"` `0.25.0`.
- `"pipx:mdformat"` `1.0.0`.
- `"aqua:rhysd/actionlint"` `1.7.12`.
- `"aqua:zizmorcore/zizmor"` `1.33.1`.
- `ty = "1.5.0"`.
- node `26.15.1`.
- trivy `0.77.0` (Apache-2.0).
- the node-profile `npm:*` tools.

The toolchain must install in a clean environment and start each selected binary.

The `docs.markdownlint` component manages `.markdownlint-cli2.jsonc` instead of `.markdownlint.json`. The generated
`ty.toml` configures Python 3.12 type checking and excludes `.devbase/`.

## Readiness gate for separate `vibe` adoption

The readiness gate for the separate `vibe` adoption change requires all of the following.

1. **Green evidence-based baseline**. Every required command of the selected components has an executed result with exit
   code and duration in [Baseline](../reference/baseline.md) and passes.
   - Covered checks include ruff check and format, `ty check .`, markdownlint, mdformat, ryl, tombi, the license pack
     check in `pre-push`/`full`, and tests.
   - Tests cover base-source schema, loader, CLI, check, sync, CI profile, workflow and setup fixture behavior, plus
     `openspec validate --all`, `lefthook validate`, selected `actionlint`/`zizmor` checks and the sync check for the
     current `core`/`ci`/docs/python selection.
   - Shellcheck/shfmt are covered when shell components are selected.
   - The baseline records MIT `LICENSE` dogfooding, Trivy `0.77.0` Apache-2.0 evidence and license policy
     allow/deny/unknown/exception outcomes plus absent or unsupported manifest behavior.
   - It also records base-source manifest v3, tag-resolution, fingerprint fail-closed, local `source = "."`, remote
     include/setup and hooks offline evidence.
2. **Clean toolchain**. The selected toolchain, including `ty = "1.5.0"` for `python.ty`, installs from explicit mise
   backend pins in a clean environment. Every selected binary starts with no unresolved registry entry or unset shim.
3. **Content-fingerprint and base-source sync/check no-op**. `task dev:check` recomputes `base_fingerprint` from the
   supplied local/CI checkout and is clean. `task dev:sync` is a no-op using `schema_version = 3`, exact `base_source`
   URL and full commit, content-based `base_fingerprint` and diagnostic `base_revision`.
   - A git revision change with unchanged content does not produce `STALE_BASE`.
   - Changed base inputs or fingerprint mismatch fail closed before writes.
   - Offline manifest-only checks are rejected.
   - Legacy v2 manifests are outdated and require explicit sync.
   - Remote setup tasks acquire the base explicitly.
   - Hooks and engine stay offline against the supplied checkout.
4. **No consuming repository modified**. No change in this hardening modifies `vibe`, `gitlaw`, `skills` or any other
   consuming repository.
5. **Separate adoption change in `vibe`**. `vibe` records adoption in its own OpenSpec change referencing the DevBase
   `base_source` (`url` and exact full commit SHA) and `base_fingerprint` plus its selected `components`.
   - It maps `[profile_checks]` for selected components and tiers without dropping any pre-adoption check from `full`.
   - It includes the license pack check in `pre-push`/`full`, not `fast` or a commit hook.
   - It includes before/after `task dev:measure` results.

Advisory note: before archiving or declaring the `vibe` adoption change ready, running `openspec-verify-change`
(`opsx verify`) is recommended. Fix CRITICAL findings and record the result.

This advisory review keeps the green evidence-based baseline, `task full`, tests and `openspec validate --all`
authoritative. It does not add a required gate or CI step and does not replace explicit operator approval.

The archive order remains `devbase-foundation` -> `license-policy` -> `base-source`.
