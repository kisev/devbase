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
lefthook includes with `task dev:setup`. Local self-hosted DevBase uses `source = "."`.
Example consumer selection:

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

Review the project and Task include as executable inputs before running Task. Review checksum changes separately.
Merge this into root `taskfile.yml`, preserving project tasks:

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

Keep project jobs alongside the guard in root `lefthook.yml`:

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

No local DevBase checkout, symlink or `source` path is required. The default ref is `main`. Release tags become
normal after a release. Match both refs. For a full commit SHA, use
`https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml` as the Task default and the same
SHA as the Lefthook ref. Keep tool caches outside Git.

The engine `scripts/devbase.py` is standard-library only. It operates offline on a supplied checkout without fetching
`base_source` itself.

- On first adoption, `task dev:setup` initializes missing config and gates, syncs the selected ref and installs
  the Git preflight. On a clone, setup restores the exact manifest commit without changing tracked files.
  If that commit is unavailable or conflicts with a SHA pin, stop. Never substitute a newer `main`.
- Run setup again to recover a missing Task include, launcher or damaged runtime. The include checks the private
  `$XDG_CACHE_HOME/devbase/<commit>/<runtime_sha256>` inventory before executing cached code.
  Use an absolute external cache root (default `~/.cache`). Links, unexpected files or changed bytes block execution.
- Migrating active stock Lefthook wrappers requires preview and approval with
  `DEVBASE_HOOK_MIGRATION=approve DEVBASE_HOOK_MAINTENANCE=all-git-stopped` after every owner has stopped all Git
  operations in affected worktrees. DevBase verifies separate old-byte/mode backups and atomically replaces one
  tested Linux x86-64 path at a time when the hook and hooks directory are owner-only writable, the hook has one link,
  the hooks directory is on verified local ext4-family or tmpfs storage, the target identity still matches, the
  trusted pinned Lefthook 2.3.3 binary path is independently verified and the setup lock and confirmed window hold.
  Only exact stock bytes with that verified binary path qualify; DevBase never executes a path from the candidate
  wrapper and refuses unconfirmed paths without changing modes or files. Ordinary setup without an active replacement
  needs no confirmation. Interruption leaves each hook with old or new bytes, not a missing hook, but does not make a
  multi-hook set atomic and does not protect against arbitrary writers. Keep backups. An interrupted process or any
  failure after backups/replacements began leaves `.git/devbase-setup.lock` with owner review steps; preflight
  refusal before migration starts leaves no new lock. An owner who verified no installer or Git operation is active
  must remove the empty lock explicitly, never by PID or age. DevBase has no automatic whole-set or stale-lock
  recovery.
- Only `task dev:sync` follows updates. Review `task dev:sync -- --dry-run --target-commit <full SHA>` first and
  apply the same explicit target commit; fresh `task dev:setup -- --target-commit <full SHA>` also needs an exact
  target. Keep one reviewed YAML anchor for `DEVBASE_TASKFILE_SHA256` and native `checksum: *alias`.
  Existing-manifest setup restores only the manifest commit (old 0.2.0 CLI compatible); report old cached loaders as
  requiring review and cache warm-up.
- `task dev:check` writes nothing. Use `task --offline dev:check` with the locked runtime.
  Modified or missing managed files still fail closed. Drift, outdated content or provenance mismatch in pinned mode
  reports `STALE_BASE` or outdated provenance non-zero. An offline manifest-only check is rejected because it cannot
  recompute the base fingerprint.
- `--devbase DIR` or `DEVBASE_HOME` overrides the optional `[devbase] source`. Local self-hosted DevBase uses
  `source = "."`.
- Pinned CI sync (`dev:sync --devbase <checkout>` without remote semantics) fails closed before writes unless commit,
  fingerprint and tree/manifest form a clean no-op (`No changes`). Any drift or mismatch requires the explicit reviewed
  update flow.

### Migrate a pilot project

1. Save edits and replace both project-owned entrypoints as shown above. Inspect the Git common directory
   shared by linked worktrees. If an existing `pre-commit` hook, custom `core.hooksPath` or Lefthook checkout
   conflicts, stop. Coordinate with all owners, preserve their jobs and resolve ownership before retrying setup.
   Never delete or overwrite a shared checkout or hook automatically.
2. With explicit operator permission, run `task dev:sync -- --dry-run` and inspect the planned removals.
   Sync retires only regular, manifest-owned legacy engine, Taskfile, hook and license files matching recorded
   hashes. Edited, linked or unowned legacy files require manual reconciliation even with `--resolve overwrite`.
3. Run `task dev:sync`, then `task dev:setup`. Keep only `config.toml`, `gates.toml` and `manifest.json`
   under `.devbase/`. Preserve unrelated files and review the diff.
4. Verify with `task --offline dev:hook-check`, `task --offline dev:check` and `task --offline full`.
   To roll back, restore the reviewed project revision and its matching setup together.

## Manifest and provenance

`.devbase/manifest.json` uses `schema_version = 3` and records:

- `components`: the effective selected component list, so the project knows which DevBase specs and checks apply.
- `check_keys` and `config_fingerprint`: selected checks and the effective configuration fingerprint.
- `runtime_sha256`: the revision-bound digest of the private runtime inventory.
- `base_source`: pinned public HTTPS `url = "https://github.com/kisev/devbase.git"` with no credentials or tokens, and
  an exact full commit SHA (40 lowercase hex characters, or 64 for SHA-256 repositories). Tags may resolve to a full
  commit at sync time, but only the resolved commit is stored. Moving refs are never stored.
- `base_fingerprint`: a deterministic content hash over selected base inputs. Inputs include template and script
  sources, selected hook snippets, selected `stacks/<profile>/checks.toml` contracts, selected license pack sources and
  policy table, and `core/tools.toml`.
- `base_revision`: the git HEAD of the DevBase source at sync time as diagnostic metadata only. Advancing git HEAD
  without changing base content does not change `base_fingerprint` and never makes a project stale by itself.
- `files`: managed destinations with source, tool, profile and content hash.

Legacy v1/v2 manifests and schema 3 without runtime evidence require explicit local sync to upgrade. Unknown or
unsupported manifest versions fail closed naming the manifest path and version.

Pinned CI setup validates the public HTTPS URL and full lowercase commit. It checks out exactly that commit into a cache
keyed by URL and commit, verifies HEAD, and rejects legacy, missing, malformed or credential-bearing provenance before
writing. Before Task loads, CI sets `DEVBASE_SOURCE` to this verified checkout and `DEVBASE_TASKFILE`
to its absolute `remote/taskfile.yml` path. With `CI=true`, DevBase tasks and direct engine invocations require both
as a matching local pair and fail before source acquisition, runtime access, engine launch or writes when the pair is
missing, incomplete or mismatched; direct operations require matching `--devbase`, reject `--remote` and refuse
`setup`. Task include loading and project tasks that do not invoke DevBase remain separate. CI never runs local hook
setup.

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

- Run `dev:check-core-license-policy` through the selected gate mapping.
  It runs in `pre-push` and `full` (not `fast`) with no commit hook.
  The verified runtime supplies the command:
  `python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`
- It maps under `[profile_checks]` as `"core.license-policy" = "dev:check-core-license-policy"`. That task must
  appear in `full`.
- Tiers are `allow`, `deny-strong`, `deny-weak` and `unknown`. Missing, unparseable or unlisted licenses fail closed as
  `UNKNOWN`.
- SPDX AND/OR/WITH evaluation requires every `AND` branch allowed and one allowed `OR` branch. `WITH` exceptions need
  an exact match. Malformed expressions become `UNKNOWN`.
- Project `[license.policy] allow`/`deny` and `[[license.policy.exceptions]]` override policy only explicitly. The
  reserved `UNKNOWN` marker is rejected in project and `--policy` allow arrays before scanning.
- Exceptions require non-empty `package`, `license` and `reason`. Project `deny` wins. Every override or exception is a
  project deviation recorded in the project's OpenSpec change with reason and verification.
- Trivy `0.77.0` is the only inventory scanner pin. Grant/Syft and ecosystem-specific license scanners are rejected.
  The evaluator is standard-library only and offline.
- Offline prerequisites are a populated Python `.venv` (`uv sync`) for Python metadata, `cargo fetch --locked` cargo
  metadata/cache for Rust, and the Trivy inventory for Node `package-lock.json`. Missing prerequisites fail the
  `pre-push`/`full` check non-zero and never report a false green.
- Each `[license.inventory].required_locks` path must contribute external packages. Empty and local-only
  locks fail when listed. Other discovered locks remain in scope.
- Read the `lock` path on findings for `uv.lock`, `Cargo.lock`, `package-lock.json` and `pnpm-lock.yaml`.
  Prepare each workspace once at its lock root. Stage installed dist-info for additional platform versions
  under that owner's `.venv/<target>`
  with the original site-packages layout. Alternatively, keep the primary environment and stage every wheel
  for a missing version as `.venv/devbase-wheels/<sha256>.whl` under that owner. The offline check verifies
  all locked hashes and matching metadata. Missing or conflicting evidence fails the check.
- Check incoming uv markers before requesting missing target metadata. If no wheels are locked, review the
  resolution with the lock owner. Preserve every version. Review ambiguous bundled terms separately from grants.
  Only a verified setuptools test egg with matching path, RECORD hash and size appears under `bundled_fixtures`.
- For pnpm v9, reconcile development, transitive and platform project entries with Trivy. Review the separate
  `package-manager` scope even when project coverage is complete. For missing terms, stage original tarballs
  under each owner's `node_modules/.devbase-archives/<sha512-hex>.tgz` after installation. The local check
  verifies lock integrity and `<root>/package.json` identity under a single top-level directory.
  Absent licenses remain `UNKNOWN`.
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
- Every required check declared by a selected component in `stacks/<profile>/checks.toml` is available as
  `dev:check-<profile>-<id>`. It must map under `[profile_checks]`, keyed `<profile>.<check_id>`, to a task that
  appears in `full`.
- Validation checks only selected components' checks. It fails naming missing mappings or checks absent from `full`.
- Explicit `required`, `fast`, `pre-push` and `full` entries and selected `[profile_checks]` values are validated before
  any task starts. Empty, NUL-containing, flag, assignment and recursive gate names fail with the gates file, key and
  position or mapping key. A selected check cannot map to another generated `dev:check-*` task; project wrappers and the
  check's own generated task remain valid. `strict_tiers = true` on `core.license-policy` requires its mapped task and
  any separately scheduled own generated task in `pre-push`/`full`, outside `fast`; other explicit tiers stay independent.

`dev:check-*` resolves only selected checks from the verified catalog. Project tasks override `fast`, `pre-push`
and `full` aliases. Nested Task calls run offline.

Only `task dev:setup` installs the Git preflight. Never run Lefthook's installer separately.
The installed `pre-commit` runs `task --offline dev:hook` before Lefthook, even for empty commits.
Setup installs configured `commit-msg` and `pre-push` too. Run `task --offline dev:hook-check`
to verify the actual executable wrappers. Use `use_stdin: true` for jobs that consume push input.
It checks the runtime, selection, cached launcher bytes and effective jobs. Missing inputs block the commit.
Shared setup and `hook-check` verify all affected worktrees' actual hooks paths, `core.hooksPath` origin/scope,
merged Lefthook groups, personal configuration, launcher conflicts and extra known wrappers before shared writes
and under the setup lock; incompatible state refuses with zero shared changes and preserves user hooks. Inventory
anchors tool lookup to the initiating tree, refuses `LEFTHOOK_CONFIG` and mandatory dispatcher/tag/nested-job
suppression, verifies staged snapshots through the private `_pre_commit` marker, rejects duplicate actual git-dir/index
identities, and avoids following links or touching unmanaged hook events/files.
Simple unconditional `pre-push` groups made only of allowlisted `commands` and/or `jobs` are forced on every
push; mixed, filtered, conditional and personal-filtered groups keep native Lefthook file selection.
Direct Lefthook runs retain `devbase-guard`, which can be skipped on an empty index.
The native remote cache holds only the shared YAML launcher. It calls `task --offline dev:staged`.
Its key follows native Lefthook 2.3.3 ref encoding by doubling each `-` (`test-ref` becomes `devbase-test--ref`);
`main`, `0.2.0` and full 40/64-character SHAs keep their paths, unsupported refs fail before shared writes, and stale
single-hyphen paths are left untouched.
DevBase renders selected jobs into a private temporary config with `DEVBASE_RUNTIME` set to the absolute source.
Keep the original Git bindings and active staged index during checks. Never fetch at hook time.

Remote Lefthook jobs are deterministic and file-scoped. Excluding `core.lefthook` skips its core jobs while
retaining other selected components. Hooks contain no generative LLM/OCR review and no license policy hook. The
existing staged `secret-scan` job in `core.lefthook` remains the only commit-level secret hook.

## Tool admission

Every new or retained tool pin uses an explicit backend identifier in `core/tools.toml` and mirrored `mise.toml`, with
a verified permissive/allow-tier license. Examples include mise registry, aqua, npm, pipx and go backends.

`dev:check` compares exact string or table `version` pins of three ASCII numeric components with `core/tools.toml`.
Mismatches print non-fatal `TOOL_DRIFT`; non-comparable forms such as ranges, `latest`, incomplete versions and other
ambiguous shapes print `TOOL_AMBIGUOUS <tool>` without the pin value. Neither warning changes the check exit status or
rewrites `mise.toml`.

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

Only in DevBase itself, a successful final `task full` can cover a local tier with an identical ordered prefix.
Compare actual commands, arguments, working directory, environment, overrides and failure behavior. Run changed
wrappers and uncertain paths separately. A wrapper failure blocks acceptance. Match the synced base, working tree
including uncommitted files, relevant index and tool versions. Repeat full after changed inputs, interruption,
failure or a skipped required check. Record skips and reasons. List executed commands with exits, durations and
test counts. Label a covered tier with the covering run, without a separate exit code or time. Keep consumer
requirements, Git hooks and hosted CI jobs intact. Use `dev:measure` only for diagnostics or a separate requirement.

Before archive, run the advisory `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts check. Fix
CRITICAL findings and record the result.

Verify is advisory only and not a required gate or CI step. It never replaces tests or the required tiers and never
authorizes commit or archive. Commit and archive require explicit operator approval. If the verify skill is missing,
enable it with `openspec config profile` and `openspec update`.

## Offline, safety and secret rules

No secrets belong in files, fixtures, examples, docs, logs or commits. Keep credentials only in environment variables
and never print them. Tests and fixtures must run offline without network dependencies or secret material.

The pre-Task diagnostic is a standalone reviewed copy of `scripts/diagnose.py` (`python3 -I -B`). Running it from a
checkout executes that checkout's bytes and is not automatically trusted; it is not auto-installed, does not prove full
hook compatibility, repair files or provide OS isolation, and reports only bounded static facts and unknown boundaries.
See the [diagnose guide](../../../docs/en/how-to/diagnose.md) and
[diagnostics reference](../../../docs/en/reference/diagnostics.md).

Hooks stay offline against local config with no hook-time base fetch or generative review.

Do not weaken gates, bypass checks or manipulate provenance. Do not modify consuming repositories (`vibe`, `gitlaw`,
`skills` or others) from DevBase. Ask the operator before any mutating command, commit, push, tag, resolution/overwrite
flow or OpenSpec archive.
