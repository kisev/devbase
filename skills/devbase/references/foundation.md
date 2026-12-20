# DevBase foundation reference

This reference summarizes the current DevBase foundation contract. Treat the repository specs, engine and active
OpenSpec changes as authoritative and inspect the current tree before editing. All guidance is for agents; mutating
commands require explicit operator permission. See [Optional packs reference](optional-packs.md) for settled stack, CI,
security, bootstrap, docs-site, Tauri and skill packs.

## Components, profiles and configuration

DevBase uses a centralized component catalog in `scripts/devbase.py` (`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`,
`CATALOG`). Components are the first-class attachable units; profiles are additive presets over them. core always
applies, and its mandatory runtime components are `core.sync` and `core.taskfile`. Optional profiles are `docs`,
`shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci` and `security`.

`.devbase/config.toml` selects effective components:

```toml
[devbase]
profiles = ["core", "docs"]
components = ["python.ruff"]
exclude_components = ["docs.tombi"]
source = "."
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = []
deny = []

[overrides]
exclude = []

[overrides.paths]
ruff = []
```

- `profiles` is additive and `core` is implicit; selecting a profile is equivalent to selecting its components.
- `components` attaches individual components; `exclude_components` removes selected non-mandatory components.
  Excluding `core.sync` or `core.taskfile` is rejected before any write.
- Unselected components materialize no configuration, generated check tasks or hook jobs.
- Colliding destinations from effective components (for example `node` plus `typescript` on shared configuration
  files) fail closed before writes naming the destination and components; resolve with `exclude_components` or one
  profile.
- Profile and component metadata is centralized; there are no per-profile metadata files or component fragments.
  Source templates and executable checks live only under `stacks/<profile>/`; selected artifacts are
  materialized as managed files and recorded in the manifest.
- `.devbase/gates.toml`, root `taskfile.yml`, `lefthook.yml`, `AGENTS.md`, docs, `mise.toml` and
  `.devbase/config.toml` are project-owned and never written by sync.

Every behavior change in DevBase goes through `openspec/changes/<name>/` with delta specs, design for shared behavior,
tasks and `openspec validate --all`. Consuming projects reference DevBase capabilities in their own OpenSpec changes
rather than duplicating shared requirements.

## Offline sync and check

The engine `scripts/devbase.py` is standard-library only, works offline against a local checkout, and never fetches
the base source or configuration over the network.

- `task dev:sync` is the explicit reviewed update flow. It resolves the local base checkout, computes provenance,
  updates selected managed files and writes `.devbase/manifest.json`. It runs only with explicit operator permission.
- `task dev:check` writes nothing and validates managed files and provenance fail-closed. Drift, outdated content or
  provenance mismatch reports `STALE_BASE`/outdated provenance non-zero. An offline manifest-only check is rejected
  because it cannot recompute the base fingerprint.
- `--devbase DIR` overrides the local checkout, and pinned CI sync (`dev:sync --devbase <checkout>`) fails closed
  before writes unless commit, fingerprint and tree/manifest form a clean no-op (`No changes`). Any drift or mismatch
  requires the explicit reviewed local update flow.
- Local explicit sync upgrades legacy manifest versions; hooks and the engine stay offline.

## Manifest and provenance

`.devbase/manifest.json` uses `schema_version = 3` and records:

- `components`: the effective selected component list, so the project knows which DevBase specs and checks apply.
- `base_source`: pinned public HTTPS `url = "https://github.com/kisev/devbase.git"` with no credentials or tokens,
  and an exact full commit SHA (40 lowercase hex characters, or 64 for SHA-256 repositories). Tags may resolve to a
  full commit at sync time, but only the resolved commit is stored; moving refs are never stored.
- `base_fingerprint`: a deterministic content hash over selected base inputs, including template and script sources,
  selected hook snippets, selected `stacks/<profile>/checks.toml` contracts, selected license pack sources and policy
  table, and `core/tools.toml`.
- `base_revision`: the git HEAD of the DevBase source at sync time as diagnostic metadata only. Advancing git HEAD
  without changing base content does not change `base_fingerprint` and never makes a project stale by itself.
- `files`: managed destinations with source, tool, profile and content hash.

Legacy v1/v2 manifests without `base_source` are outdated and require explicit local sync to upgrade. Unknown or
unsupported manifest versions fail closed naming the manifest path and version. Pinned CI setup validates the public
HTTPS URL and full lowercase commit, checks out exactly that commit into a cache keyed by URL and commit, verifies
HEAD, and rejects legacy, missing, malformed or credential-bearing provenance before writing.

## License pack and core boundary

The license domain is a standalone optional pack under `packs/licenses/`:

- `packs/licenses/license_policy.py` is a standard-library offline CLI and the dependency license evaluator.
- `packs/licenses/license-policy.toml` is the canonical policy tier table.
- `packs/licenses/LICENSE.tmpl` is the canonical MIT license artifact template.

Core has no license-specific logic. It renders generic config placeholders using the exact `@@CONFIG:<path>@@` syntax
from `.devbase/config.toml`; when a required path is missing or non-scalar, rendering fails closed before writes.

`core.license` is a light artifact-only component in the `core` preset. It materializes `LICENSE` from
`packs/licenses/LICENSE.tmpl` using `[license] copyright_holder` and `copyright_year` only. No separate SPDX
identifier field is required or validated; core does not validate holder shape or year format and never infers the
year from the clock or git. Existing unmanaged `LICENSE` files conflict instead of being overwritten; keep one by
excluding `core.license` or approve an overwrite resolution.

`core.license-policy` is a non-mandatory component in the `core` preset:

- Generated task `dev:check-core-license-policy` runs
  `python3 .devbase/packs/licenses/license_policy.py licenses --project .` in `pre-push` and `full` tiers only. It is
  not in `fast` and has no `pre-commit` hook.
- It maps under `[profile_checks]` as `"core.license-policy" = "dev:check-core-license-policy"` and that task must
  appear in `full`.
- Tiers are `allow`, `deny-strong`, `deny-weak` and `unknown`; missing, unparseable or unlisted licenses fail closed
  as `UNKNOWN`. SPDX AND/OR/WITH evaluation requires every `AND` branch allowed, one allowed `OR` branch, and exact
  `WITH` exception matching; malformed expressions become `UNKNOWN`.
- Project `[license.policy] allow`/`deny` and `[[license.policy.exceptions]]` override policy only explicitly.
  Exceptions require non-empty `package`, `license` and `reason`; project `deny` wins; every override or exception is
  a project deviation recorded in the project's OpenSpec change with reason and verification.
- Trivy `0.77.0` is the only inventory scanner pin; Grant/Syft and ecosystem-specific license scanners are rejected.
  The evaluator is standard-library only and offline.
- Offline prerequisites: a populated Python `.venv` (`uv sync`) for Python metadata, `cargo fetch --locked` cargo
  metadata/cache for Rust, and the Trivy inventory for Node `package-lock.json`. Missing prerequisites fail the
  `pre-push`/`full` check non-zero and never report a false green.
- Bun is not supported by the license policy: `bun.lock`, `bun.lockb` and lockfile-less `package.json` fail closed.
  Use Node LTS `22.24.0` with npm and `package-lock.json`.

Excluding `core.license-policy` removes its task, pack files and gate requirement; it never removes or weakens other
selected checks. No security or stack component replaces or duplicates this authoritative license policy.

## Gates and hooks

`.devbase/gates.toml` maps project tasks into `fast`, `pre-push` and `full`:

- `fast` is the inner-loop format, lint and type checks; no license policy, heavy tests or network work.
- `pre-push` adds scoped unit tests, static checks and the offline license policy check.
- `full` is the complete mandatory merge gate and includes every required check mapped from selected components.
- Moving a check to a heavier tier is allowed; dropping or weakening a required check is not.
- Every required check declared by a selected component in `stacks/<profile>/checks.toml` is generated as
  `dev:check-<profile>-<id>` and must map under `[profile_checks]`, keyed `<profile>.<check_id>`, to a task that
  appears in `full`. Validation checks only selected components' checks and fails naming missing mappings or checks
  absent from `full`.

Hooks are rendered per selected component into `.devbase/lefthook.yml` and extended locally by the project-owned root
`lefthook.yml`. They are deterministic, file-scoped and run offline against local config files. There are no remote
includes, no network fetches, no generative LLM/OCR review and no license policy hook. The existing staged
`secret-scan` job in `core.lefthook` remains the only commit-level secret hook.

## Tool admission

Every new or retained tool pin uses an explicit backend identifier in `core/tools.toml` and mirrored `mise.toml`,
with a verified permissive/allow-tier license. Examples include mise registry, aqua, npm, pipx and go backends.
Each selected pin must install cleanly in a clean environment, start its binary and be recorded with exact commands,
exit codes and durations in bilingual baseline pages before it is treated as evidence; unit tests alone do not prove
toolchain behavior. Non-permissive tools are not admitted, and no tool pin is added for the skill itself.

## Planning rules and advisory verification

Copyable planning fragments live in `templates/planning-rules/`. Every task in `openspec/changes/<change>/tasks.md`
declares owned paths, dependencies, contracts/interface changes, acceptance tests, serialization points and
verification. Tasks are vertical, independently mergeable slices; parallel tasks have disjoint write sets; shared or
generated files have one owner or explicit sequencing. Shared behavior changes need delta specs and design review with
rejected alternatives recorded; a small local fix may use the minimal record.

Commit messages follow Conventional Commits 1.0.0: `<type>[optional scope]: <description>` with type `feat`, `fix`,
`docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`; concise imperative English description,
optional scope/body/footer, `!` and/or a `BREAKING CHANGE:` footer for breaking changes, no secrets, and no history
rewrite without explicit operator permission. The rule applies to DevBase and consuming/generated projects through the
copyable [commits.md](../../../templates/planning-rules/commits.md) fragment and adds no commit-msg hook, validator, CI
gate or tool. See [Optional packs reference](optional-packs.md) for pack boundaries.

Every project also maintains a multilingual changelog: `changelog/en.md` and `changelog/ru.md` with language-switch
links plus root `CHANGELOG.md` as a language chooser linking both (like `docs/README.md`); new locales add
`changelog/<locale>.md` with language-switch links and a chooser entry. Use Keep a Changelog-style sections
(`Unreleased`, version/date when released, `Added`, `Changed`, `Fixed`, `Removed`, `Security`) and concise
human-written user-visible entries on changes; commit messages follow Conventional Commits 1.0.0, but entries are never
auto-generated. Consuming projects copy the canonical
[changelog.md](../../../templates/planning-rules/changelog.md) fragment; generated projects receive initial files from
the bootstrap `_common` skeleton and inherit the rule through composed `AGENTS.md`. The convention adds no automatic
changelog generator, hook, task, CI check, tool pin or new required gate and does not rewrite history; sync does not
manage `CHANGELOG.md` or `changelog/`.

Closeout requires `task fast`, `task pre-push`, `task full` and `openspec validate --all`. Before archive, run the
advisory `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts check, fix CRITICAL findings and record
the result. Verify is advisory only and not a required gate or CI step; it never replaces tests or the required tiers
and never authorizes commit or archive. Commit and archive require explicit operator approval. If the verify skill is
missing, enable it with `openspec config profile` and `openspec update`.

## Offline, safety and secret rules

No secrets belong in files, fixtures, examples, docs, logs or commits; keep credentials only in environment variables
and never print them. Tests and fixtures must run offline without network dependencies or secret material. Hooks and
tests never fetch the network or call generative review. Do not weaken gates, bypass checks or manipulate provenance.
Do not modify consuming repositories (`vibe`, `gitlaw`, `skills` or others) from DevBase. Ask the operator before any
mutating command, commit, push, tag, resolution/overwrite flow or OpenSpec archive.
