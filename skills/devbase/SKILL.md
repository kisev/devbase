---
name: devbase
description: Guide for adopting, syncing, checking, and extending DevBase projects and settled optional packs.
---

# DevBase

DevBase is a thin shared development baseline for consuming repositories. It provides a centralized component catalog,
configuration templates, deterministic hooks, an offline standard-library sync/check engine, a task and gate
contract, and OpenSpec planning rules. Consumers attach it through remote GitHub Taskfile and lefthook includes and
run `task dev:setup`; no local DevBase checkout, symlink or `source` path is required. It is not an orchestrator and
does not replace Paperclip or gitlaw.

The package is tracked in the DevBase repository under `skills/devbase/SKILL.md`. Operators and agents in consuming
repositories discover or install it with `npx skills` only as an explicit operator-approved action from DevBase.
Installing the skill does not modify consuming repositories directly and sync never copies skill files into projects.
The skill is guidance, not a profile, component, sync destination, tool pin or required gate.

## When to use

Use this skill when you:

- adopt or update DevBase in a repository and need the current selection, sync/check and provenance workflow;
- choose additive profiles or attach/remove individual components in `.devbase/config.toml`;
- validate gates, planning records, hooks, license policy, tools or optional-pack boundaries;
- review changes in DevBase or a project generated or launched via DevBase.

Read [Foundation reference](references/foundation.md) for current foundation contracts and
[Optional packs reference](references/optional-packs.md) for settled stack, CI, security, bootstrap, docs-site, Tauri
and skill packs. Inspect the current repository before acting: do not assume files from a planned or optional pack
exist, and never create artifacts that belong to another reviewed change.

## Workflow

1. Read `AGENTS.md`, `openspec/config.yaml` and the active change artifacts before editing. Every behavior change in
   DevBase goes through `openspec/changes/<name>/` with delta specs, design for shared behavior, tasks and passing
   `openspec validate --all`.
2. Inspect `.devbase/config.toml`, `.devbase/manifest.json`, `.devbase/gates.toml`, the root `taskfile.yml` and
   `lefthook.yml`, and the current catalog in `scripts/devbase.py`. Consumers use remote GitHub includes: root
   `taskfile.yml` includes `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`,
   root `lefthook.yml` uses `remotes` on `https://github.com/kisev/devbase.git` with `ref: main` and
   `configs: [remote/lefthook.yml]`. Keep `no_auto_install: true` and the `devbase-guard` job running
   `task --offline dev:hook-check`. See the [foundation reference](references/foundation.md) for both entrypoints.
   Remote adoption omits `source` (self-hosted DevBase uses `source = "."`).
   Components are first-class units and profiles are presets over
   the centralized catalog: core always applies, `profiles` is additive, `components` attaches individual components,
   and non-mandatory `exclude_components` removes selected ones. `core.sync` and `core.taskfile` are mandatory;
   unselected components materialize no files, tasks or hooks.
3. Plan changes with `templates/planning-rules/`: every task declares owned paths, dependencies, contracts,
   acceptance tests, serialization points and verification; tasks are vertical independently mergeable slices with
   disjoint parallel write sets and one owner or sequencing for shared and generated files. A small local fix may use
   the minimal record.
4. With explicit operator permission, run `task dev:setup` to initialize a new project or restore the exact
   manifest commit on a clone. Only setup installs the Git preflight (`task --offline dev:hook`).
   Only `task dev:sync` follows updates. For a legacy project, replace both entrypoints, review the dry run,
   sync explicitly and then run setup. Stop on conflicting hooks or shared checkouts and preserve local work.
   Verify executable `pre-commit` and configured `commit-msg` and `pre-push` with `task --offline dev:hook-check`.
   Follow `docs/en/how-to/update-base.md` in DevBase for stock wrappers.
   Require explicit owner approval and a stopped-Git maintenance window before migration in a shared Git directory.
   Use `task --offline dev:check` to detect drift, stale content or outdated provenance without writes.
5. Keep gates intact. `fast`, `pre-push` and `full` are tiers with `full` as the mandatory merge gate. Every required
   check declared by a selected component in `stacks/<profile>/checks.toml` is available as
   `dev:check-<profile>-<id>`, mapped under `[profile_checks]` in `.devbase/gates.toml`, and its mapped task must
   appear in `full`. Never weaken, drop or bypass a required check.
6. During iteration, run targeted tests for the changed behavior. On the final tree, verify once with
   relevant offline unit tests, `task fast`, `task pre-push`, `task full` for merge-ready work, and
   `openspec validate --all`. Run the advisory `openspec-verify-change` (`opsx verify`) before archive, fix CRITICAL
   findings and record the result; verify is advisory only, is not a required gate or CI step, and never authorizes
   commit or archive. If the skill is missing, enable it with `openspec config profile` and `openspec update`.
   Record commands, revision, inputs, environment, outcomes and timings in the baseline. Reuse that evidence
   in Verify and subsequent reviews. Repeat affected checks for changed inputs, failures or missing evidence.
   Review alone requires no rerun. Reserve `dev:measure` for timing investigations. Its compact prefix
   observations include diagnostic work after `first_failure` and cannot certify a merge gate.
   In DevBase itself, a successful final `task full` may cover a proven identical local prefix. Follow the
   [local evidence rules](references/foundation.md#closeout). Keep consumer gates, hooks and CI unchanged.

## Update an existing consumer

Use this sequence in the consumer's own approved change. Obtain explicit permission before mutations,
including setup previews. Never update a consumer from the DevBase checkout.

1. **Record the baseline.** Capture project HEAD and local changes, tool versions, selected components,
   gates and project-only jobs. Compare the manifest's `base_source.url` and full `base_source.commit`
   to the trusted upstream and the intended revision. Resolve moving refs independently. Review both
   executable includes at that revision, their matching refs and checksums before Task loads them.
   Record the old and target commits separately. Stop on unreviewed bytes or a moving target.
2. **Check shared state.** Inspect `git worktree list --porcelain`, `git rev-parse --git-common-dir`,
   `git rev-parse --git-path hooks`, local overrides and existing Lefthook checkouts. Compare
   `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml` and `.devbase/manifest.json` byte for byte
   across linked trees. Stop on missing, linked or differing inputs, unknown hooks or old checkouts.
   Require regular files with `st_nlink == 1` on both sides. Check for symlink parents too.
   Preserve conflicts for owner review. Use an independent clone with no shared Git directory.
   Freeze WIP. Transfer reviewed staged and unstaged changes separately, including deletions,
   then copy approved untracked additions privately. Exclude secrets, ignored data and external links.
   Compare the complete wrapper to the pinned Linux template rendered without extra roots in scratch
   space. Project roots add binary lookups. Never install over live hooks to identify a variant.
   Follow the [rehearsal guide](https://github.com/kisev/devbase/blob/main/docs/en/how-to/update-base.md).
   Pin one literal YAML anchor digest in root `vars.DEVBASE_TASKFILE_SHA256` and reuse it as
   `checksum: *alias`; pass the reviewed full `--target-commit` to dry-run, apply and fresh setup for
   moving refs. Restore existing manifests without applying a newer target (old 0.2.0 CLI restore stays
   compatible); transition only through reviewed new sync then locked check, never rely on old cached loaders.
   Perform steps 3–5 in the disposable project first.
3. **Review and sync.** Serialize Task calls. Compare `task dev:sync -- --dry-run` with the intended
   component changes. Preserve project jobs and local edits. After approval run `task dev:sync`,
   inspect the diff, manifest commit, fingerprints and runtime digest, then repeat the actual sync.
   Require exit 0 and `No changes`. A dry run alone is insufficient. Recheck every sibling before setup.
   A fresh clone restoring the recorded revision
   uses `task dev:setup` alone. Setup does not select an update.
4. **Install safely.** Only on compatible trees, run `DEVBASE_HOOK_MIGRATION=preview task dev:setup`
   in each. Preview can populate caches. For reviewed stock migration, stop all Git operations in every
   affected worktree, obtain all owners' approval and confirm that maintenance window before
   `DEVBASE_HOOK_MIGRATION=approve DEVBASE_HOOK_MAINTENANCE=all-git-stopped task dev:setup` once. Migration
   requires an exact pinned Lefthook 2.3.3 stock wrapper with the independently verified binary path, owner-owned
   hooks and executable files without group/other write, and a tested Linux x86-64 ext4-family or tmpfs hooks
   directory. It verifies backups and switches one path atomically at a time without promising a whole-set transition.
   Retain every backup. After interruption, owners verify that no installer or Git operation is active and remove the
   empty `.git/devbase-setup.lock` explicitly before repeating; a started failure retains that lock while preflight
   refusal before backup leaves no new lock. Otherwise use
   ordinary `task dev:setup` for missing or current wrappers without the maintenance confirmation. Verify each
   tree with `task --offline dev:hook-check`, `task --offline dev:check` and `task --offline dev:gates`.
5. **Reproduce targeted regressions.** Compare old and new results on identical inputs. In disposable
   clones test both partial staging directions, alternate indexes, project jobs, hook arguments, stdin
   and a failing push job with aligned HEAD. Check selected schema exclusions, per-lock license evidence
   and CI revision binding where applicable. Keep project coverage until parity is proven. Distinguish
   upstream defects from missing evidence and real policy denials. Stop rollout on regressions.
   Review [staged inputs](https://github.com/kisev/devbase/blob/main/docs/en/reference/stacks.md).
   Only split destinations are replaced. Ignored links can be writable. Keep `TMPDIR` and logs
   outside the checkout. Explicit `stage_fixed` uses native Lefthook handling. A staged deletion
   needs no working copy, but another job may still require that path.
6. **Promote only after independent verification.** Collect and reconcile all regression owners'
   results. Keep the live manifest and CI pins frozen on pending, failed or interrupted runs.
   With authorization, repeat the reviewed update on compatible trees and verify CI binding.
7. **Accept and report.** Freeze inputs, run each required final gate once in project order, and record
   failures and skipped work. Follow workflow step 6 for baseline and Verify. Do not add a duplicate
   full suite or `dev:measure` for reporting. List centralized fixes by DevBase revision, remaining
   project work, blockers and owners. Report agent costs using elapsed time, command counts, retries,
   manual interventions and measured token usage if available. Separate cold acquisition, warm checks
   and final gates. Mark unavailable measurements explicitly. Avoid line counts as a cost proxy.

## Current foundation summary

- With `docs.tombi`, use `overrides.tombi_uv` only for explicitly selected project-relative
  `pyproject.toml` files. Review lint exclusions and conflicting schema or Tombi directives.
  Keep both ordinary checks. The extra offline batch validates `tool.uv` against the pinned uv
  schema on working files in tree checks and active-index bytes in staged jobs.
  Restore missing staged destinations or stage their deletion. Other schemas still use ordinary lint.
- Review changed `remote/taskfile.yml` bytes before updating any pinned checksum. Serialize Task 3.55.0 calls
  sharing an include cache. Project hooks must isolate Git bindings before Task loads includes and
  preserve the original staged index for shared checks.
  Independent online Linux calls can opt into `scripts/task_isolated.py` with cold private caches.
  Use ordinary Task for setup and offline hooks. See the adoption guide before copying the optional launcher.
- For licenses, prepare each uv, Cargo, npm and pnpm lock owner separately. Each explicitly required lock
  must contribute external packages. See the foundation reference for cross-platform Python metadata and
  offline pnpm archives.
- Setup seeds missing `.devbase/gates.toml` from selected checks. Preserve existing mappings and project tasks.
  Task aliases provide `fast`, `pre-push` and `full` unless the project defines them. Use `dev:full` to run the
  mapped tier directly. Change `main` in both includes for tags. For a SHA use the raw GitHub URL for
  `remote/taskfile.yml` at that commit and set the same full SHA in Lefthook `remotes`.

- **Remote adoption:** add the remote Taskfile include and lefthook `remotes` config, then run `task dev:setup`; no
  local DevBase checkout, symlink or `source` path is required. The default ref is `main`, release tags become normal
  after a release, and a full commit SHA is optional. Task and lefthook caches are tool-managed and never committed.
- **Config and selection:** `.devbase/config.toml` supports `profiles`, `components`, `exclude_components`,
  optional `source`, `extensions`, `[license] copyright_holder`/`copyright_year`,
  `[license.policy] allow`/`deny`/exceptions and `[overrides]`. Remote adoption omits `source`; local self-hosted
  DevBase uses `source = "."`; `--devbase`/`DEVBASE_HOME`/`DEVBASE_SOURCE` are overrides, not required project
  configuration. Profiles are additive (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`,
  `ci`, `security`); catalog metadata lives only in `scripts/devbase.py`, checks live in
  `stacks/<profile>/checks.toml`, and hooks live in
  `templates/hooks/<component>.yml`. There are no per-profile metadata files; the catalog is centralized.
- **Manifest and provenance:** Keep only `config.toml`, `gates.toml` and `manifest.json` under `.devbase/`.
  `.devbase/manifest.json` uses `schema_version = 3` and records `runtime_sha256`, `config_fingerprint`,
  `check_keys`, selected `components`,
  pinned `base_source` with public HTTPS `url = "https://github.com/kisev/devbase.git"` and exact full commit SHA,
  content-based `base_fingerprint` over selected base inputs, and diagnostic `base_revision` git HEAD only. Moving refs
  are never stored, and advancing HEAD alone never makes a project stale. Legacy v1/v2 manifests and schema 3
  without runtime evidence require explicit local sync. Unknown or unsupported versions fail closed
  naming the manifest path and version. Pinned CI sync (`--devbase`) fails closed unless commit, fingerprint and
  tree/manifest form a clean no-op (`No changes`).
- **License pack:** the standalone `packs/licenses/` pack owns the standard-library offline CLI `license_policy.py`,
  canonical `license-policy.toml` tier table and `LICENSE.tmpl`. Core has no license-specific logic and only renders
  generic config placeholders from project config. `core.license` is artifact-only MIT using `copyright_holder` and
  `copyright_year` with no separate SPDX identifier field required or validated. `core.license-policy` runs only in
  `pre-push` and `full` (not `fast`) with no commit hook, generated as `dev:check-core-license-policy`. Policy tiers,
  SPDX AND/OR/WITH semantics, explicit overrides/exceptions with reasons and OpenSpec deviations, fail-closed
  `UNKNOWN` (the reserved marker is rejected in project and `--policy` allow arrays), and fail-closed Bun manifests stay
  intact; Trivy `0.77.0` is the only scanner.
- **Compatibility:** keep legacy policy unless migration is explicitly approved. For a reviewed MIT project,
  use the verified license pack's `licenses --prepare` before building. Expect a nonzero preview. Review
  private execution, original sources, notices, target coverage and generated pins before changing config.
  Follow the localized license reference. Check the actual single delivery in the normal gates. Keep every
  lock. Never infer non-conveyance from a dev dependency or turn missing evidence into a conflict or waiver.
- **Tool admission:** every new or retained tool pin needs an explicit backend, a verified permissive/allow-tier
  license and recorded clean-install and binary start baseline evidence; unit tests alone do not prove readiness.
  Non-permissive tools are rejected. `dev:check` reports non-fatal `TOOL_DRIFT` for mismatched exact string/table pins
  with three ASCII numeric components and `TOOL_AMBIGUOUS` for non-comparable forms without echoing the value or
  rewriting `mise.toml`.
- **Hooks and safety:** remote lefthook jobs are deterministic, file-scoped, check selected components and skip
  unselected tools; they run offline against local config with lefthook's tool-managed remote config cache and no
  generative LLM/OCR review runs in `pre-commit` or `pre-push`. Native cache keys double every `-` in the devbase ref
  (`test-ref` becomes `devbase-test--ref`); `main`, `0.2.0` and full SHAs keep their paths, unsupported refs fail
  before shared writes and stale single-hyphen paths stay untouched. No secrets belong in files, fixtures, examples,
  logs or commits; secrets stay only in environment variables. Tests and fixtures run offline without secrets.

Pre-Task diagnostics use a reviewed copy of standalone `scripts/diagnose.py` (`python3 -I -B`) to read known 0.2.0
project files and emit one JSON v1 document before Task or runtime. It is not auto-installed or run by DevBase tasks, and
running from a checkout executes that checkout's bytes, so review the script first. Its bounded static report separates
facts from `unknown` and does not prove full hook compatibility, repair files or provide OS isolation. See the
[diagnose guide](../../docs/en/how-to/diagnose.md) and
[diagnostics reference](../../docs/en/reference/diagnostics.md).

## Optional packs summary

For GitHub.com callers, exclude `ci.github` when using published workflows directly. GitHub accepts `main` and
tags, while `ci.zizmor` requires a full SHA for external `uses:`. Keep `publish_ci` unset in consumers.
Before Task loads, CI sets `DEVBASE_SOURCE` to the verified checkout and `DEVBASE_TASKFILE` to its absolute
`remote/taskfile.yml` path for strict CI checks and sync. With `CI=true`, DevBase tasks and direct engine invocations
reject a missing, incomplete or mismatched local pair before engine source or runtime access and before writes; direct
operations also require matching `--devbase`, reject `--remote` and refuse `setup`, while Task include loading and
project tasks without DevBase remain separate.

Settled optional packs are described in [Optional packs reference](references/optional-packs.md). They cover stack
expansion (Python `uv`/pytest, TypeScript on Node LTS `26.15.1` + npm, Rust `nextest`/bans-sources `cargo-deny`, Go
`gofmt` failure/stderr propagation, `vet`/`staticcheck`/full-only `govulncheck`, and the Bun `NOASSERTION`/LGPL caveat),
mandatory CI
`actionlint` + `zizmor` with managed workflows, setup and release policy, the optional `security` profile with
full-only redacted gitleaks and offline Trivy, the offline standard-library bootstrap renderer and templates,
VitePress `1.6.4` bilingual docs-site, Tauri 2 Rust GUI with no Electron and Rune as a future stack, and this
DevBase skill.

Node LTS `26.15.1` with npm and `package-lock.json` is pinned/default only for the Node-based templates
(`typescript`, `docs-site` and `tauri-rust-gui`), not for the Python, Rust or Go templates. In bootstrap, the `_common`
skeleton selects `core` and `ci`, each template overlay adds its selected stack profile and overrides, and the final
Tauri template selects `core`, `ci`, `rust` and `typescript`. Bun is optional and user-installed only, never the default
and not pinned: GitHub reports `NOASSERTION` plus statically linked LGPL components, outside the permissive-only rule,
and Bun manifests fail closed.
VitePress belongs to the docs-site template without a DevBase core pin. Tauri 2 is the default Rust GUI stack with a
minimal TypeScript + Vite frontend; Electron is not used, and Rune is a future stack not shipped now.

## Conventional Commits 1.0.0

Every future commit in DevBase and in projects generated or launched via DevBase MUST follow Conventional Commits
1.0.0:

```text
<type>[optional scope]: <description>
```

- Use a type from `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`,
  with an optional parenthesized scope, for example `feat(sync): ...`.
- Write a concise English imperative summary in the description (for example `add`, not `added`), with no trailing
  period; an optional body and footer follow after a blank line.
- Mark breaking changes with `!` after the type or scope before the colon and/or with a `BREAKING CHANGE:` footer
  describing the break, for example `feat(api)!: remove legacy flag` or `BREAKING CHANGE: config key renamed`.
- No secrets: never put secrets, tokens, credentials or private keys in commit messages, files, fixtures, examples or
  history.
- No history rewrite: do not amend, rebase or force-push existing commits without explicit operator permission.
- This is a documented convention copied from `templates/planning-rules/commits.md`; it adds no commit-msg hook,
  commit lint, CI gate or tool, and existing history is never rewritten.

## Multilingual changelog

Every project in DevBase, consuming repositories and projects generated or launched via DevBase MUST maintain a
multilingual changelog:

- Keep top-level `changelog/en.md` and `changelog/ru.md` with explicit language-switch links, plus root `CHANGELOG.md`
  as a language chooser linking both (mirroring `docs/README.md`). New locales add `changelog/<locale>.md` with
  language-switch links and a chooser entry.
- Use Keep a Changelog-style sections: `Unreleased`, a version/date heading when released, and `Added`, `Changed`,
  `Fixed`, `Removed`, `Security` as applicable. Keep section headings consistent across locales and localize entries.
- For each change with user-visible impact, add concise human-written entries under `Unreleased`. Commit messages
  follow Conventional Commits 1.0.0, but changelog entries are human-written and never auto-generated.
- Copy the canonical rule from `templates/planning-rules/changelog.md` for consuming projects; generated projects
  receive initial `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` from the bootstrap `_common` skeleton and
  inherit the rule through composed `AGENTS.md` core rules.
- This is a documented convention only: it adds no automatic changelog generator, release tool, hook, task, CI gate,
  tool pin or new required gate, and existing history is never rewritten.

## Safety and operator boundaries

This skill guides agents; it contains no instruction to mutate anything autonomously. Ask the operator for explicit
permission before running any mutating command, including `task dev:setup`, `task dev:sync`, conflict resolution or
overwrite flows such as `task dev:sync -- --resolve overwrite`, bootstrap `render` or `--force`, `npx skills`
installation, git `commit`, `push` or `tag`, or OpenSpec archive. Any command shown here or in the references is an
operator-approved workflow action, not an automatic agent action.

- Do not modify consuming repositories such as `vibe`, `gitlaw`, `skills` or others from DevBase; DevBase is the
  template source and their adoption belongs in their own OpenSpec changes.
- Do not write secrets, credentials or private keys into files, fixtures, examples, logs or commits; use environment
  variables only and never print secret values.
- Do not weaken, drop or bypass gates, required checks or the mandatory `full` merge gate, and do not add hook-time
  base fetches or generative LLM/OCR review to hooks or offline tests; hooks stay offline against local config and
  tests stay network-free.
- Do not modify `AGENTS.md`, docs, root `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml`, `.devbase/gates.toml`
  or `mise.toml` through sync; they remain project-owned.
- Do not present planned or optional-pack files as existing; inspect the repository and follow the owning OpenSpec
  change instead.
