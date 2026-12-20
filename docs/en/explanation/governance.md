# Meta-spec governance

**Language:** English | [Русский](../../ru/explanation/governance.md)

DevBase develops itself through OpenSpec, and its `openspec/specs/` are **meta-specifications** for consuming projects.
This page defines how projects adopt those shared requirements by reference, record deviations, track the shared base
content, and how DevBase verifies its own changes and gates adoption by other repositories.

## Meta-spec relationship

DevBase capabilities (`profiles`, `sync`, `gates`, `planning-rules`, `governance`, `licenses`, `ci`) live in DevBase's
`openspec/specs/`. A consuming project keeps its own `openspec/specs/` for project-specific behavior and MUST NOT copy
or duplicate shared DevBase requirements into it. Instead the project references the applicable DevBase capability and
records its local mapping and any intentional deviation in its own OpenSpec change.

The provenance link is the pinned `base_source` and `base_fingerprint` recorded in `.devbase/manifest.json` by
`task dev:sync`. Manifest `schema_version = 3` records `base_source` with the public HTTPS
`url = "https://github.com/kisev/devbase.git"` (no credentials or tokens) and the exact full 40-character lowercase
`commit` SHA of the supplied DevBase checkout (64-character for SHA-256 repositories); tags may be resolved to a
full commit at sync time, but only the resolved commit is stored and moving refs are never stored.
`base_fingerprint` is a deterministic content hash of the selected
base inputs: template and script sources, selected hook snippets, selected `stacks/<profile>/checks.toml` contracts,
selected license pack sources and policy table under `packs/licenses/`, and `core/tools.toml`. The manifest also records
the effective selected `components`, so it tells the project which DevBase meta-spec content and component selection its
synced files and generated check tasks correspond to. Components are the first-class attachable units and profiles are
presets over the centralized foundation catalog; profile presets in `.devbase/config.toml` and
`components`/`exclude_components` resolve to the recorded effective component list. The manifest also records
`base_revision`, the git HEAD of the DevBase source at sync time, but that value is diagnostic metadata only: advancing
git HEAD without changing base content does not change `base_fingerprint` and does not make a project stale.

Before reporting a result, the engine resolves the supplied local base checkout (`source` or `--devbase DIR`) and
recomputes `base_fingerprint`. `dev:check` reports `STALE_BASE`/outdated provenance fail-closed without writes; local
explicit `dev:sync` is the reviewed update flow that writes updated managed files/provenance; pinned CI sync
(`--devbase`) fails closed before writes on fingerprint/commit mismatch or drift and requires a clean no-op. An offline
manifest-only check is rejected because it cannot detect base drift or recompute the fingerprint. Legacy
`schema_version = 1` and `schema_version = 2` manifests without `base_source` are read as outdated requiring explicit
local `task dev:sync` to upgrade, and unknown or unsupported versions fail closed naming the manifest path and version.
Local self-hosted DevBase keeps `source = "."`; its local checkout supplies the exact commit and fingerprint, and engine
and hooks never fetch `base_source` or configuration over the network.

Example delta-spec reference in a project change (reference, do not duplicate shared requirements):

```markdown
## Adoption notes

- Shared behavior: references DevBase capability `gates` at base fingerprint `<manifest base_fingerprint>` (diagnostic
  base revision `<manifest base_revision>`).
- Local tier mapping: `fast` = `fmt lint`, `pre-push` = `unit`, `full` = `fmt lint unit e2e build`.
- Shared behavior: references DevBase capability `sync`; managed files and generated `dev:check-<profile>-<id>` tasks
  for selected components come from `task dev:sync`.
- Deviation: none.
```

## Recording deviations

A project MAY use `.devbase/config.toml` overrides for path filters, exclusions, `components`/`exclude_components`
selection and extensions, but overrides MUST NOT silently remove required checks or change shared gate semantics.
Selecting individual components instead of a profile preset is an explicit component choice, not a weakened gate:
selected components' checks remain required. Any intentional deviation from a shared DevBase requirement MUST be recorded
in the project's OpenSpec change with:

- the DevBase capability/spec requirement it deviates from and the recorded `base_fingerprint`;
- the reason the shared requirement cannot be followed;
- the compensating local behavior and its verification;
- confirmation that no required pre-adoption check or selected component check is dropped and `full` remains the merge
  gate.

Projects reference the shared `base_source` (`url` and exact full commit) and `base_fingerprint` provenance semantics
in their own OpenSpec change and record any intentional pin or update deviation (for example a different reviewed base
checkout policy); public HTTPS no-token resolution is the shared default. Hooks and engine commands never fetch the base
source, and intentional updates use the explicit reviewable sync flow instead of automatic CI sync on mismatch.

License policy deviations are explicit and reviewable: keeping an existing project license by excluding `core.license`,
excluding `core.license-policy`, or adding `[license.policy] allow/deny` entries or
`[[license.policy.exceptions]] package/license/reason` entries MUST be recorded in the project's OpenSpec change with
the reason and verification. Project `deny` wins over allow/exceptions, exceptions require a non-empty reason, and
overrides can never remove the selected license-policy check from `full` or move it from `pre-push`/`full` into `fast`
or a commit hook. `core.license` is light and artifact-only: its template uses `[license] copyright_holder` and
`copyright_year` with no `spdx` validation, while the separate `packs/licenses/` pack reads `[license.policy]` from
`.devbase/config.toml` and owns the standalone evaluator, policy table and license CLI. Future DevBase toolchain
additions must have a verified permissive/allow-tier license (Trivy `0.77.0` is Apache-2.0) and be recorded in toolchain
and baseline evidence before pinning; non-permissive tools are not admitted, and Grant/Syft or ecosystem-specific
license scanners are rejected to avoid toolchain sprawl.

## Adoption workflow

Adopting DevBase is a normal OpenSpec change in the consuming project:

1. Create an OpenSpec change in the project referencing DevBase capabilities by name and the current DevBase
   `base_source` (`url` and exact full commit SHA) and `base_fingerprint`. Do not duplicate DevBase requirements as new
   project specs; record any pin or update deviation explicitly.
2. Add `.devbase/config.toml` (including the `[license]` table with deterministic `copyright_holder` and
   `copyright_year` for the default MIT `LICENSE`, or `exclude_components = ["core.license"]` to keep an existing
   license; no `spdx` field is required), `.devbase/gates.toml`, the root `taskfile.yml` include (`flatten: true`) and
   `lefthook.yml` extend entrypoint as described in the
   [getting-started tutorial](../tutorials/getting-started.md). Existing unmanaged `LICENSE` files are protected by
   sync conflict handling; record any license-policy override or exception as a deviation.
3. Bootstrap once with the supplied local checkout:
   `python3 ../devbase/scripts/devbase.py sync --project .` (`source` in `.devbase/config.toml` resolves the local
   checkout; `--devbase DIR` overrides it with another local/CI checkout). The engine never fetches the base source over
   the network; a tag may be resolved to a full commit at sync time, but only the resolved commit SHA is stored.
4. Review and commit generated managed files and `.devbase/manifest.json` (`schema_version = 3`, `base_source` URL and
   exact full commit, `base_fingerprint` and diagnostic `base_revision`). Legacy `schema_version = 1` and
   `schema_version = 2` manifests without `base_source` are outdated and require this explicit sync to upgrade; unknown
   or unsupported versions fail closed naming the manifest path and version. Project-owned files (source, docs, root
   `taskfile.yml`, root `lefthook.yml`, `.devbase/config.toml`, `.devbase/gates.toml`, `mise.toml`) stay untouched by
   sync. Sync writes only selected components' artifacts, hook jobs and `dev:check-<profile>-<id>` tasks in the managed
   `.devbase/taskfile.yml`; source templates and checks live only under `stacks/`, the license pack lives under
   `packs/licenses/` and is materialized under `.devbase/packs/licenses/` for selected license components, while root
   config files are materialized managed files recorded in the manifest.
5. Map existing required checks into `fast`/`pre-push`/`full` in `.devbase/gates.toml`, preserving every previously
   required check in `full`, and map every required check of a selected component under `[profile_checks]` to a task
   that runs in `full` (keys keep the `<profile>.<check_id>` form), including
   `"core.license-policy" = "dev:check-core-license-policy"` when the component is selected and
   `"ci.actionlint" = "dev:check-ci-actionlint"`/`"ci.zizmor" = "dev:check-ci-zizmor"` with both tasks in `fast`/`full`
   when the optional `ci` profile/components are selected. The license policy check runs in `pre-push` and `full` only,
   not `fast`, and has no `pre-commit` hook. Validation checks only selected components' checks and fails naming any
   missing profile check. Run `task dev:measure` before and after for repeatable timings.
6. Install the selected toolchain from explicit mise backend pins in a clean environment and verify each selected
   binary starts, including Trivy `0.77.0` (Apache-2.0) for the offline license inventory. Record the exact commands,
   exit codes and durations in the project adoption evidence; unit tests alone do not prove that the profile tools
   install or run. Run `python3 .devbase/packs/licenses/license_policy.py licenses --project .` in the `pre-push`/`full`
   context and record the offline license-policy outcome, including any explicit exception. Missing Python `.venv`
   (`uv sync`) or Rust cargo cache (`cargo fetch --locked`) metadata does not affect commit/`fast`; it fails
   `pre-push`/`full` with an explicit prerequisite and never reports a false green. `bun.lock`/`bun.lockb` remain
   unsupported fail-closed.
7. Record the change's planning fields per `templates/planning-rules/` when it involves parallel implementation work.
8. Validate with `openspec validate --all`. Before archiving or declaring the change ready, run the advisory
   `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts check, fix CRITICAL findings and record the
   result; verify is advisory and does not replace tests, `task full` or `openspec validate --all`. Archive the project
   change only on explicit operator command.

For CI, the optional `ci` profile's `ci.github` component materializes `.github/actions/devbase-setup/action.yml`,
which resolves the canonical public HTTPS `base_source.url` with no token or secret, validates the exact full commit,
checks out `base_source.commit` into a cache/temp directory keyed by URL and commit, verifies the commit, and passes
`--devbase <checkout>` to `dev:check` and `dev:sync`. Missing/legacy/malformed provenance and commit or fingerprint
mismatches fail closed before writes. Pinned CI sync is a clean no-op printing `No changes` or fails closed before
writes; any drift requires the explicit reviewed update flow instead of auto-sync. Managed `.github/workflows/devbase-*.yml`
and the setup action are never hand-edited, while project-owned `.github/workflows/ci.yml` and its triggers are never
written by sync. The security workflow requires the optional security profile's generated secret/offline vulnerability
tasks with an explicit Trivy cache boundary and never duplicates `core.license-policy`; the docs-site workflow builds
static Node LTS/npm Pages output without a Bun pin, VitePress core pin or server runtime. Release tags follow the manual
immutable full `major.minor.patch` / moving `major.minor` policy with no `v` prefix and allowed consumer SHA pinning.

## Updating the base content

`task dev:check` recomputes `base_fingerprint` from the supplied local/CI checkout before reporting and fails closed on
mismatch with recorded and current fingerprints before any write or `OK`; it also reports
`STALE_BASE recorded <fingerprint> current <fingerprint>` when the project's recorded `base_fingerprint` differs from
the current selected DevBase inputs, and stops there; it never rewrites files. A different `base_revision` alone is
never stale, so a self-source commit with unchanged content leaves `dev:check` clean and `dev:sync` a no-op. Legacy
`schema_version = 1` and `schema_version = 2` manifests without `base_source` are outdated and require explicit sync;
unknown or unsupported versions fail closed naming the manifest path and version. An offline manifest-only check is
rejected because it cannot detect
base drift or recompute the fingerprint. Updating changed base content or the pinned base source requires an explicit,
reviewable sync: run `task dev:sync -- --dry-run`, review the diff, then `task dev:sync` as described in
[Update the base content](../how-to/update-base.md). The sync writes `schema_version = 3`, `base_source` with the public
HTTPS URL and exact full commit SHA resolved from the checkout, the new `base_fingerprint` and diagnostic
`base_revision`; local self-hosted DevBase uses `source = "."` and resolves from its local checkout offline. The engine
and hooks never fetch the base source.

## Change order and core scope

DevBase archives its own OpenSpec changes in dependency order, and only on an explicit operator command:

1. Archive `devbase-foundation` first so the foundation capability specs exist as the baseline for consumers.
2. Archive `license-policy` only after the foundation specs exist and its `MODIFIED` delta specs validate against them.
3. Archive `base-source` only after `license-policy` archives and its `MODIFIED` deltas validate against the archived
   foundation requirements.
4. Only after that accept optional packs or other separate changes in dependency order: Go/TypeScript/Python/Rust test
   tools, CI workflows/composite setup, security, VitePress docs-site, bootstrap, Tauri and `npx skills` are separate
   reviewed packs/changes, not core.

Do not commit or archive a change without an explicit operator command. This repository stays a thin core plus the
separate `packs/licenses/` license pack; do not expand core for new stacks, bootstrap templates, docs-site generation,
skills or other optional capabilities as part of the license-policy or base-source changes. Optional capabilities
belong in separate reviewed packs or changes launched after the foundation, license-policy and base-source specs exist.

## DevBase's own governance and gates

Every behavior change in DevBase goes through an OpenSpec change under `openspec/changes/<name>/` (proposal, delta
specs, design, tasks) and archives into `openspec/specs/` with `openspec validate --all` passing before and after. Pure
hygiene changes record `skip_specs: true` with a reason. Shared behavior changes require full delta specs and design
review; small local fixes may use a minimal planning record.

Before archiving or declaring a change ready, run the advisory `openspec-verify-change` (`opsx verify`)
implementation-vs-artifacts verification, fix CRITICAL findings and record the result. Verify is advisory only: it
does not replace tests, `task fast`, `task pre-push`, `task full` or `openspec validate --all`, does not become a
required gate or CI step, and never authorizes commit or archive without explicit operator confirmation. If the skill
is missing, enable it with `openspec config profile` and `openspec update`. DevBase ships this closeout guidance in
copyable `templates/planning-rules/` fragments, `AGENTS.md` and documentation; consuming projects copy it into their own
`AGENTS.md` and OpenSpec workflow because sync does not manage `AGENTS.md`, docs or `openspec/config.yaml`.

DevBase dogfoods component selection: its own `.devbase/config.toml` selects `profiles = ["core", "ci"]`,
`components = ["docs.ryl", "docs.tombi", "docs.markdownlint", "docs.mdformat", "python.ruff", "python.ty"]`,
`exclude_components = []` and self-hosted `source = "."`, omitting shell components because the repository has no shell
scripts. Its manifest uses `schema_version = 3` with `base_source` (`url = "https://github.com/kisev/devbase.git"` and
the exact full commit SHA from its local checkout), content-based `base_fingerprint` and diagnostic `base_revision`; the
engine and hooks never fetch the network, and local uncommitted content is represented by the fingerprint while
`base_source.commit` remains the exact HEAD. The `core` preset also supplies the non-mandatory `core.license` and
`core.license-policy` components, so DevBase materializes its own MIT `LICENSE` from the `[license]` holder/year
configuration (without an `spdx` field) and runs the offline license policy check through the `packs/licenses/` pack.
Its source templates and checks live only under `stacks/`, the license pack
lives under `packs/licenses/`, and active root config files and `LICENSE` are materialized managed files recorded in
`.devbase/manifest.json`, not template sources. Component checks are declared in `stacks/<profile>/checks.toml` with a
`component` field and generated by sync as `dev:check-<profile>-<id>` tasks in `.devbase/taskfile.yml` only for
selected components. The DevBase-owned task mapping is:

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

`task fast` is the inner-loop gate and runs `devbase-check`, `lefthook-validate`, the selected docs and python
component checks and mandatory CI checks `dev:check-ci-actionlint`/`dev:check-ci-zizmor`; it does not run the license
policy check. `task pre-push` adds unit tests, OpenSpec validation and `dev:check-core-license-policy` to the fast
checks, and `task full` is the complete merge gate (fast, license policy, tests and OpenSpec validation) and remains
mandatory before merge. The `[profile_checks]` table maps `"core.sync-check"` to `devbase-check`,
`"core.lefthook-validate"` to `lefthook-validate`, `"core.license-policy"` to `dev:check-core-license-policy`,
`"ci.actionlint"` to `dev:check-ci-actionlint`, `"ci.zizmor"` to `dev:check-ci-zizmor` and every required check of the
selected docs and python components to its generated `dev:check-<profile>-<id>` task; validation checks only the
selected components' checks, keys keep the `<profile>.<check_id>` form, and every mapped task must appear in `full`.

The English DevBase skill package lives at `skills/devbase/SKILL.md` with optional references under
`skills/devbase/references/`, discoverable with `npx skills` only as an explicit operator action. It is guidance only
and adds no profile, component, sync destination, tool pin or required gate. The docs `mdformat` full check and staged
hook exclude `skills/**` so mdformat 1.0.0 on Python 3.12 preserves YAML frontmatter; markdownlint still validates
Markdown and all required gates stay intact. See [Skill](../reference/skill.md) and the
[Russian counterpart](../../ru/reference/skill.md).

DevBase verifies itself with:

```bash
task hooks                 # install local lefthook hooks in the DevBase checkout
task fast                  # fast inner-loop gate
task pre-push              # pre-push gate
task full                  # full merge gate
openspec validate --all    # validate all specs and changes
```

Tier repartitioning may move checks heavier but must never drop a required check; `full` is mandatory before merge. No
LLM/OCR review runs as a blocking commit or push hook.

## Commit conventions

Every subsequent commit in DevBase and in projects generated or run via DevBase follows Conventional Commits 1.0.0:
`<type>[optional scope]: <description>` with type `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`,
`ci`, `chore` or `revert`; concise imperative English description; optional body/footer; `!` and/or
`BREAKING CHANGE:` footer for breaking changes; and no secrets. The rule applies from adoption to subsequent commits
only: existing history is never rewritten, and commits still require an explicit operator command. It is a documented
convention, not a new required task, hook, CI check or tool, and existing gates remain unchanged.

Consuming projects copy the canonical rule from
[commits.md](../../../templates/planning-rules/commits.md) into their own `AGENTS.md` or OpenSpec workflow; generated
projects receive the same rule through composed agent instructions. Sync does not manage `AGENTS.md`, docs or
`openspec/config.yaml`, so this copyable fragment is the inheritance channel, just as with the advisory verify
guidance.

## Multilingual changelogs

Every project in DevBase, consuming repositories and projects generated or run via DevBase keeps a multilingual
changelog: per-locale `changelog/en.md` and `changelog/ru.md` with language-switch links, plus a root `CHANGELOG.md`
language chooser linking both (like `docs/README.md`). New locales add `changelog/<locale>.md` with language-switch
links and a chooser entry. Changelog files use Keep a Changelog-style sections (`Unreleased`, version/date when
released, `Added`, `Changed`, `Fixed`, `Removed`, `Security`) and require concise human-written entries for
user-visible changes. Commit messages follow Conventional Commits 1.0.0, but changelog entries are never auto-generated
and add no automatic generator, tool, hook, task, CI check or new required gate; existing history is not rewritten.

Consuming projects copy the canonical rule from
[changelog.md](../../../templates/planning-rules/changelog.md) into their own `AGENTS.md` or OpenSpec workflow;
generated projects receive initial `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` from the bootstrap
`_common` skeleton and inherit the rule through composed agent instructions. Sync does not manage `CHANGELOG.md` or
`changelog/`. DevBase's own initial changelog records the foundation and current optional packs under `Unreleased`
without invented release tags or versions. See [Changelog](../reference/changelog.md).

## Evidence-based baseline

DevBase records its baseline in [Baseline](../reference/baseline.md) with exact commands, exit codes and durations from
real executions, which must cover every required command of its selected components: `ruff check`,
`ruff format --check`, `ty check .`, `markdownlint-cli2`, `mdformat --check`, `ryl check .` and `ryl format --check .`,
`tombi lint`/`tombi format --check`, `actionlint -no-color -shellcheck= -pyflakes=` and
`zizmor --offline --format plain --no-progress --color never .github/workflows` for selected CI checks, the offline
license policy check through
`python3 .devbase/packs/licenses/license_policy.py licenses --project .` (in `pre-push`/`full`), the unit test suite,
`openspec validate --all`, `lefthook validate` and the sync/check no-op check (shellcheck/shfmt are recorded when shell
components are selected). A green baseline requires every required command to have succeeded; passing unit tests alone
cannot hide a failed lint, format, type or license-policy check. `ty = "1.5.0"`, `trivy = "0.77.0"` and the selected
CI pins `actionlint` `1.7.12`/`zizmor` `1.33.1` must be verified by a clean installation and binary start before the
baseline is recorded, and the license-policy evidence must record
allow/deny/unknown/exception outcomes, offline Python/Rust/Node prerequisites, unsupported manifest fail-closed
behavior (including `bun.lock`/`bun.lockb`) and Trivy's Apache-2.0 license.

The selected toolchain is pinned with explicit mise backend identifiers (`"aqua:owenlamont/ryl"`,
`"npm:markdownlint-cli2"` `0.24.2`, `"pipx:mdformat"` `1.0.0`, `"aqua:rhysd/actionlint"` `1.7.12`,
`"aqua:zizmorcore/zizmor"` `1.33.1`, `ty = "1.5.0"`, node `22.24.0`, trivy `0.77.0` Apache-2.0 and the node-profile
`npm:*` tools) and must install in a clean environment and start each selected binary.
The `docs.markdownlint` component manages `.markdownlint-cli2.jsonc` instead of `.markdownlint.json`, and the generated
`ty.toml` configures Python 3.12 type checking and excludes `.devbase/`.

## Readiness gate for separate `vibe` adoption

The readiness gate for the separate `vibe` adoption change requires all of the following:

1. **Green evidence-based baseline**: every required command of the selected components has an executed result with exit
   code and duration in [Baseline](../reference/baseline.md) — ruff check and format, `ty check .`, markdownlint,
   mdformat, ryl, tombi, the license pack check in `pre-push`/`full`, tests (including base-source schema/loader/CLI/
   check/sync, CI profile/workflow and setup fixture tests), `openspec validate --all`, `lefthook validate`, selected
   `actionlint`/`zizmor` checks and the sync check for the current `core`/`ci`/docs/python selection, plus
   shellcheck/shfmt when shell components are selected — and all pass. The
   baseline records the MIT `LICENSE` dogfooding, Trivy `0.77.0` Apache-2.0 evidence and license policy
   allow/deny/unknown/exception outcomes plus absent/unsupported manifest behavior, and base-source manifest v3,
   tag-resolution, fingerprint fail-closed, local `source = "."` and hooks no-fetch evidence.
2. **Clean toolchain**: the selected toolchain (including `ty = "1.5.0"` for `python.ty`) installs from the explicit
   mise backend pins in a clean environment and every selected binary starts with no unresolved registry entry or unset
   shim.
3. **Content-fingerprint and base-source sync/check no-op**: `task dev:check` recomputes `base_fingerprint` from the
   supplied local/CI checkout and is clean, and `task dev:sync` is a no-op using `schema_version = 3`, exact
   `base_source` URL/full commit, content-based `base_fingerprint` and diagnostic `base_revision`; a git revision change
   with unchanged content does not produce `STALE_BASE`, while changed base inputs or fingerprint mismatch fail closed
   before writes. Offline manifest-only checks are rejected; legacy v2 manifests are outdated requiring explicit sync,
   and hooks/engine never fetch the network.
4. **No consuming repository modified**: no change in this hardening modifies `vibe`, `gitlaw`, `skills` or any other
   consuming repository.
5. **Separate adoption change in `vibe`**: `vibe` records adoption in its own OpenSpec change referencing the DevBase
   `base_source` (`url` and exact full commit SHA) and `base_fingerprint` plus its selected `components`, maps its
   `[profile_checks]` for selected components and tiers without dropping any pre-adoption check from `full`, includes the
   license pack check in `pre-push`/`full` (not `fast` or a commit hook), and includes before/after `task dev:measure`
   results.

Advisory note: before archiving or declaring the `vibe` adoption change ready, running `openspec-verify-change`
(`opsx verify`) is recommended, with CRITICAL findings fixed and the result recorded. This advisory review keeps the
green evidence-based baseline, `task full`, tests and `openspec validate --all` authoritative; it does not add a
required gate or CI step and does not replace explicit operator approval. The archive order `devbase-foundation` ->
`license-policy` -> `base-source` remains unchanged.
