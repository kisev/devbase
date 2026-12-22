# DevBase foundation reference

This reference summarizes the current DevBase foundation contract. Treat repository specs, the engine and active
OpenSpec changes as authoritative. Inspect the current tree before editing.

All guidance is for agents. Mutating commands require explicit operator permission. See
[Optional packs reference](optional-packs.md) for settled stack, CI, security, bootstrap, docs-site, Tauri and skill
packs.

## Components, profiles and configuration

DevBase uses a centralized component catalog in `scripts/devbase.py` (`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`,
`CATALOG`).

Components are the first-class attachable units. Profiles are additive presets over them. Core always applies, and its
mandatory runtime components are `core.sync` and `core.taskfile`.

Profile groups:

- Core and docs presets: `core`, `docs`.
- Shell, Python and Rust presets: `shell`, `python`, `rust`.
- Node and TypeScript presets: `node`, `typescript`.
- Go, CI and security presets: `go`, `ci`, `security`.

Profiles are additive (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci`, `security`).
Optional profiles are `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci` and `security`.

`.devbase/config.toml` selects effective components. Remote adoption omits `source` and uses remote Taskfile and
lefthook includes with `task dev:setup`. Local self-hosted DevBase uses `source = "."`. `--devbase`/`DEVBASE_HOME` or
the remote-task `DEVBASE_SOURCE` override are optional for CI, tests and DevBase development:

```toml
[devbase]
profiles = ["core", "docs"]
components = ["python.ruff"]
exclude_components = ["docs.tombi"]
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

- `profiles` is additive and `core` is implicit. Selecting a profile is equivalent to selecting its components.
- `components` attaches individual components. `exclude_components` removes selected non-mandatory components.
  Excluding `core.sync` or `core.taskfile` is rejected before any write.
- Unselected components materialize no configuration, generated check tasks or hook jobs.
- Colliding destinations from effective components fail closed before writes. The error names the destination and
  components. Resolve with `exclude_components` or one profile. An example collision is `node` plus `typescript` on
  shared configuration files.
- Profile and component metadata is centralized. There are no per-profile metadata files or component fragments.
  Source templates and executable checks live only under `stacks/<profile>/`. Selected artifacts are materialized as
  managed files and recorded in the manifest.
- `.devbase/gates.toml`, root `taskfile.yml`, `lefthook.yml`, `AGENTS.md`, docs, `mise.toml` and
  `.devbase/config.toml` are project-owned and never written by sync.

Every behavior change in DevBase goes through `openspec/changes/<name>/` with delta specs, design for shared behavior,
tasks and `openspec validate --all`. Consuming projects reference DevBase capabilities in their own OpenSpec changes
rather than duplicating shared requirements.

## Remote adoption and sync/check

Consumers attach DevBase from GitHub:

- root `taskfile.yml` includes
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`;
- root `lefthook.yml` uses `remotes` with `git_url: https://github.com/kisev/devbase.git`, `ref: main` and
  `configs: [remote/lefthook.yml]`;
- `task dev:setup` obtains the selected ref temporarily and syncs managed files.

No local DevBase checkout, symlink or `source` path is required. The default ref is `main`. Release tags become
normal after a release. A full commit SHA is optional. Tool-managed Task and lefthook caches are not project-owned
files.

The engine `scripts/devbase.py` is standard-library only. It operates offline on a supplied checkout without fetching
`base_source` itself.

- `task dev:setup` creates a default config when missing. It fetches the selected ref in a temporary directory or tool
  cache and syncs. `task dev:sync` is the explicit reviewed update flow. Both update selected managed files and write
  `.devbase/manifest.json`. They run only with explicit operator permission.
- `task dev:check` writes nothing and validates managed files and provenance fail-closed. Remote checks obtain the
  selected base temporarily. A newer upstream `main` commit is normal and does not fail the check by itself. Modified
  or missing managed files still fail closed. Drift, outdated content or provenance mismatch in non-remote mode
  reports `STALE_BASE` or outdated provenance non-zero. An offline manifest-only check is rejected because it cannot
  recompute the base fingerprint.
- `--devbase DIR` or `DEVBASE_HOME` overrides the optional `[devbase] source`. Local self-hosted DevBase uses
  `source = "."`.
- Pinned CI sync (`dev:sync --devbase <checkout>` without remote semantics) fails closed before writes unless commit,
  fingerprint and tree/manifest form a clean no-op (`No changes`). Any drift or mismatch requires the explicit reviewed
  update flow.
- Explicit sync upgrades legacy manifest versions. Hooks stay offline against local config. The engine stays offline
  against the supplied checkout.

## Manifest and provenance

`.devbase/manifest.json` uses `schema_version = 3` and records:

- `components`: the effective selected component list, so the project knows which DevBase specs and checks apply.
- `base_source`: pinned public HTTPS `url = "https://github.com/kisev/devbase.git"` with no credentials or tokens, and
  an exact full commit SHA (40 lowercase hex characters, or 64 for SHA-256 repositories). Tags may resolve to a full
  commit at sync time, but only the resolved commit is stored. Moving refs are never stored.
- `base_fingerprint`: a deterministic content hash over selected base inputs. Inputs include template and script
  sources, selected hook snippets, selected `stacks/<profile>/checks.toml` contracts, selected license pack sources and
  policy table, and `core/tools.toml`.
- `base_revision`: the git HEAD of the DevBase source at sync time as diagnostic metadata only. Advancing git HEAD
  without changing base content does not change `base_fingerprint` and never makes a project stale by itself.
- `files`: managed destinations with source, tool, profile and content hash.

Legacy v1/v2 manifests without `base_source` are outdated and require explicit local sync to upgrade. Unknown or
unsupported manifest versions fail closed naming the manifest path and version.

Pinned CI setup validates the public HTTPS URL and full lowercase commit. It checks out exactly that commit into a cache
keyed by URL and commit, verifies HEAD, and rejects legacy, missing, malformed or credential-bearing provenance before
writing.

## License pack and core boundary

The license domain is a standalone optional pack under `packs/licenses/`:

- `packs/licenses/license_policy.py` is a standard-library offline CLI and the dependency license evaluator.
- `packs/licenses/license-policy.toml` is the canonical policy tier table.
- `packs/licenses/LICENSE.tmpl` is the canonical MIT license artifact template.

Core has no license-specific logic. It renders generic config placeholders using the exact `@@CONFIG:<path>@@` syntax
from `.devbase/config.toml`. When a required path is missing or non-scalar, rendering fails closed before writes.

`core.license` is a light artifact-only component in the `core` preset. It materializes `LICENSE` from
`packs/licenses/LICENSE.tmpl` using `[license] copyright_holder` and `copyright_year` only.

No separate SPDX identifier field is required or validated. Core does not validate holder shape or year format and
never infers the year from the clock or git.

Existing unmanaged `LICENSE` files conflict instead of being overwritten. Keep one by excluding `core.license` or
approve an overwrite resolution.

`core.license-policy` is a non-mandatory component in the `core` preset:

- Generated task `dev:check-core-license-policy` runs
  `python3 .devbase/packs/licenses/license_policy.py licenses --project .` in `pre-push` and `full` (not `fast`). It
  has no `pre-commit` hook and no commit hook.
- It maps under `[profile_checks]` as `"core.license-policy" = "dev:check-core-license-policy"`. That task must
  appear in `full`.
- Tiers are `allow`, `deny-strong`, `deny-weak` and `unknown`. Missing, unparseable or unlisted licenses fail closed as
  `UNKNOWN`.
- SPDX AND/OR/WITH evaluation requires every `AND` branch allowed and one allowed `OR` branch. `WITH` exceptions need
  an exact match. Malformed expressions become `UNKNOWN`.
- Project `[license.policy] allow`/`deny` and `[[license.policy.exceptions]]` override policy only explicitly.
- Exceptions require non-empty `package`, `license` and `reason`. Project `deny` wins. Every override or exception is a
  project deviation recorded in the project's OpenSpec change with reason and verification.
- Trivy `0.77.0` is the only inventory scanner pin. Grant/Syft and ecosystem-specific license scanners are rejected.
  The evaluator is standard-library only and offline.
- Offline prerequisites are a populated Python `.venv` (`uv sync`) for Python metadata, `cargo fetch --locked` cargo
  metadata/cache for Rust, and the Trivy inventory for Node `package-lock.json`. Missing prerequisites fail the
  `pre-push`/`full` check non-zero and never report a false green.
- Read the `lock` path on findings for `uv.lock`, `Cargo.lock` and `pnpm-lock.yaml`. Prepare each workspace once
  at its lock root. Stage installed dist-info for additional platform versions under that owner's `.venv/<target>`
  with the original site-packages layout. Alternatively, keep the primary environment and stage every wheel
  for a missing version as `.venv/devbase-wheels/<sha256>.whl` under that owner. The offline check verifies
  all locked hashes and matching metadata. Missing or conflicting evidence fails the check.
- Check incoming uv markers before requesting missing target metadata. If no wheels are locked, review the
  resolution with the lock owner. Preserve every version. Review ambiguous bundled terms separately from grants.
  Only a verified setuptools test egg with matching path, RECORD hash and size appears under `bundled_fixtures`.
- For pnpm v9, reconcile development, transitive and platform project entries with Trivy. Review the separate
  `package-manager` scope even when project coverage is complete. Absent licenses remain `UNKNOWN`.
  The legacy `MIT/Apache-2.0` alternative applies only to Cargo declarations.
- Bun is not supported by the license policy. `bun.lock`, `bun.lockb` and lockfile-less `package.json` fail closed.
  Use Node LTS `26.15.1` with npm and `package-lock.json`.

Excluding `core.license-policy` removes its task, pack files and gate requirement. It never removes or weakens other
selected checks. No security or stack component replaces or duplicates this authoritative license policy.

## Gates and hooks

`.devbase/gates.toml` maps project tasks into `fast`, `pre-push` and `full`:

- `fast` is the inner-loop format, lint and type checks. It has no license policy, heavy tests or network work.
- `pre-push` adds scoped unit tests, static checks and the offline license policy check.
- `full` is the complete mandatory merge gate and includes every required check mapped from selected components.
- Moving a check to a heavier tier is allowed. Dropping or weakening a required check is not.
- Every required check declared by a selected component in `stacks/<profile>/checks.toml` is generated as
  `dev:check-<profile>-<id>`. It must map under `[profile_checks]`, keyed `<profile>.<check_id>`, to a task that
  appears in `full`.
- Validation checks only selected components' checks. It fails naming missing mappings or checks absent from `full`.

Hooks are rendered per selected component into `.devbase/lefthook.yml`. Consuming projects point their project-owned
root `lefthook.yml` at the remote DevBase `remotes` config (`configs: [remote/lefthook.yml]`).

Remote lefthook jobs are deterministic and file-scoped. They check selected components before running and skip
unselected tools, including core jobs when `core.lefthook` is excluded. They run offline against local config with
lefthook's tool-managed remote config clone. They contain no generative LLM/OCR review and no license policy hook. The
existing staged `secret-scan` job in `core.lefthook` remains the only commit-level secret hook.

## Tool admission

Every new or retained tool pin uses an explicit backend identifier in `core/tools.toml` and mirrored `mise.toml`, with
a verified permissive/allow-tier license. Examples include mise registry, aqua, npm, pipx and go backends.

Each selected pin must install cleanly in a clean environment and start its binary. Record exact commands, exit codes
and durations in bilingual baseline pages before treating it as evidence. Unit tests alone do not prove toolchain
behavior.

Non-permissive tools are not admitted. No tool pin is added for the skill itself.

## Planning rules and advisory verification

Copyable planning fragments live in `templates/planning-rules/`. Every task in
`openspec/changes/<change>/tasks.md` declares owned paths, dependencies, contracts/interface changes, acceptance tests,
serialization points and verification.

Tasks are vertical, independently mergeable slices. Parallel tasks have disjoint write sets. Shared or generated files
have one owner or explicit sequencing. Shared behavior changes need delta specs and design review with rejected
alternatives recorded. A small local fix may use the minimal record.

### Commits

Commit messages follow Conventional Commits 1.0.0: `<type>[optional scope]: <description>`.

- Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`.
- Scope is optional. Body and footer are optional.
- Use a concise imperative English description.
- Mark breaking changes with `!` and/or a `BREAKING CHANGE:` footer.
- Use no secrets.
- Do not rewrite history without explicit operator permission.

The rule applies to DevBase and consuming/generated projects through the copyable
[commits.md](../../../templates/planning-rules/commits.md) fragment. It adds no commit-msg hook, validator, CI gate or
tool. See [Optional packs reference](optional-packs.md) for pack boundaries.

### Multilingual changelog

Every project also maintains a multilingual changelog:

- `changelog/en.md` and `changelog/ru.md` with language-switch links;
- root `CHANGELOG.md` as a language chooser linking both, like `docs/README.md`;
- `changelog/<locale>.md` with language-switch links and a chooser entry for new locales.

Use Keep a Changelog-style sections: `Unreleased`, version/date when released, `Added`, `Changed`, `Fixed`, `Removed`
and `Security`.

Changes use concise human-written user-visible entries. Commit messages follow Conventional Commits 1.0.0, but entries
are never auto-generated.

Consuming projects copy the canonical
[changelog.md](../../../templates/planning-rules/changelog.md) fragment. Generated projects receive initial files
from the bootstrap `_common` skeleton and inherit the rule through composed `AGENTS.md`.

The convention adds no automatic changelog generator, hook, task, CI check, tool pin or new required gate. It does not
rewrite history. Sync does not manage `CHANGELOG.md` or `changelog/`.

### Closeout

Closeout requires `task fast`, `task pre-push`, `task full` and `openspec validate --all`.

Before archive, run the advisory `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts check. Fix
CRITICAL findings and record the result.

Verify is advisory only and not a required gate or CI step. It never replaces tests or the required tiers and never
authorizes commit or archive. Commit and archive require explicit operator approval. If the verify skill is missing,
enable it with `openspec config profile` and `openspec update`.

## Offline, safety and secret rules

No secrets belong in files, fixtures, examples, docs, logs or commits. Keep credentials only in environment variables
and never print them. Tests and fixtures must run offline without network dependencies or secret material.

Hooks stay offline against local config with no hook-time base fetch or generative review. Remote setup tasks acquire
the selected ref explicitly and only with operator permission.

Do not weaken gates, bypass checks or manipulate provenance. Do not modify consuming repositories (`vibe`, `gitlaw`,
`skills` or others) from DevBase. Ask the operator before any mutating command, commit, push, tag, resolution/overwrite
flow or OpenSpec archive.
