---
name: devbase
description: Guide for adopting, syncing, checking, and extending DevBase projects and settled optional packs.
---

# DevBase

DevBase is a thin shared development baseline for consuming repositories. It provides a centralized component catalog,
configuration templates, deterministic hooks, an offline standard-library sync/check engine, a task and gate
contract, and OpenSpec planning rules. Consumers attach it through the remote GitHub Taskfile include and
run `task dev:setup`; no local DevBase checkout, symlink or `source` path is required. It is not an orchestrator and
does not replace Paperclip or gitlaw.

The package is tracked in the DevBase repository under `skills/devbase/SKILL.md`. Operators and agents in consuming
repositories discover or install it with `npx skills` only as an explicit operator-approved action from DevBase.
Installing the skill does not modify consuming repositories directly and sync never copies skill files into projects.
The skill is guidance, not a profile, component, sync destination, tool pin or required gate.

## When to use

Use this skill for a DevBase adoption, update, native configuration change or verification issue.
Start with the project’s reviewed revision. A project on 0.3.0 still needs the old manifest and
its matching tools. Never mix loaders or silently change versions.

## Workflow

1. Read the project's OpenSpec change and current Git status. Confirm scope and ownership before
   modifying anything. Consult [foundation](references/foundation.md) and
   [optional packs](references/optional-packs.md) for the applicable contracts.
2. Identify the reviewed Taskfile source and selection. With neither selector or with
   `DEVBASE_PROFILES` alone (even empty), core is implicit. On a supporting revision,
   `DEVBASE_PRESETS` selects only the listed presets. Never combine both selectors.
   Apply `DEVBASE_COMPONENTS` additions and then `DEVBASE_EXCLUDE_COMPONENTS` exclusions.
   See [minimal Ruff and mixed selection](references/foundation.md#explicit-presets).
   Keep the project's tests, native settings, Git hooks and CI requirements.
3. For an approved fresh install, prepare selected tools and inspect existing hooks. Use
   `task dev:setup` to fill missing settings and provision the runtime. Repeated setup keeps
   existing settings. Use `task --offline dev:check` to verify without refreshing them.
4. For an upgrade, follow the procedure below. A committed customization can reappear in
   every explicit refresh. An empty preview after reconciliation is unnecessary.
5. Run direct selected `dev:check-` tasks and required project checks. With `core.gates`, verify
   the native Taskfile mappings and run `fast`, `pre-push` and the mandatory `full` merge gate.
   Excluding this component leaves project verification and independent hooks in place.
6. Run `openspec validate --all`. Before archive use advisory `openspec-verify-change`
   (`opsx verify`), fix CRITICAL findings and record the result. It is not a required gate or CI
   step. Keep `task full` mandatory for DevBase. Follow the [local evidence rules](references/foundation.md#closeout).

## Update an existing consumer

Use this sequence in the consumer's own approved change. Obtain explicit permission before mutations,
including setup previews. Never update a consumer from the DevBase checkout.

1. **Record the baseline.** Capture project HEAD and local changes, tool versions, selected components,
   gates and project-only jobs. Compare the Taskfile's `DEVBASE_REPO` and full `DEVBASE_COMMIT`
   to the trusted upstream and intended revision. Resolve moving refs independently. Review the Task
   include and checksum before loading it. Record the old and target commits separately.
2. **Check shared state.** Inspect `git worktree list --porcelain`, `git rev-parse --git-common-dir`,
   `git rev-parse --git-path hooks`, `core.hooksPath` and local overrides. Identify active hooks,
   event ownership and affected worktrees. Save prior configuration and scripts with their modes.
   Stop on unresolved ownership. Check for links and writable ignored paths before transferring inputs.
   Preserve conflicts for owner review. Use an independent clone with no shared Git directory.
   Freeze WIP. Transfer reviewed staged and unstaged changes separately, including deletions,
   then copy approved untracked additions privately. Exclude secrets, ignored data and external links.
   Identify old scripts by inspection. Never install over live hooks to identify a variant.
   Follow the [rehearsal guide](https://github.com/kisev/devbase/blob/main/docs/en/how-to/update-base.md).
   Move old selection, tool overrides, license inputs, checks and project tasks into native files.
   Preserve any pre-existing merge requirements. Retire the old local state only after review.
   Review the exact public commit, raw URL and `DEVBASE_TASKFILE_SHA256` checksum anchor together.
   Perform steps 3–5 in the disposable project first.
3. **Review and sync.** Serialize Task calls. Compare `task dev:sync -- --dry-run` with the intended
   settings. After approval run `task dev:sync`. Review `git status --short` for new paths and
   `git diff` for replacements. With unchanged offered bytes, repeat the actual sync and expect
   `No changes`. Reconcile project choices and local jobs in `.pre-commit-config.yaml` manually.
   Never force an overwrite when Git cannot restore the old bytes.
4. **Install safely.** Get all owners' approval. For confirmed stock Lefthook use `lefthook uninstall`.
   Owners must explicitly retire identified legacy DevBase wrappers or custom hooks. Leave unrelated hooks
   intact. Never force installation. Installing over a prior script may move and chain it, duplicating jobs.
   On a prepared checkout run `prek validate-config .pre-commit-config.yaml`, then `task dev:setup`,
   `task --offline dev:check` and `task --offline dev:gates`. For rollback restore the prior reviewed files,
   pins and matching installation together.
5. **Reproduce targeted regressions.** Verify through Git that each migrated check runs once. In disposable
   clones test both partial staging directions, project jobs, rejected messages and a failing push job
   with an empty commit where configured. Check selected schema exclusions, per-lock license evidence
   and CI revision binding where applicable. Keep project coverage until parity is proven. Distinguish
   upstream defects from advisory findings, missing evidence and independent project blockers.
   Review [staged inputs](https://github.com/kisev/devbase/blob/main/docs/en/reference/stacks.md).
   Ignored links can be writable. Keep logs outside the checkout. Use separate worktrees for concurrent
   edits because prek can temporarily hide unstaged changes.
6. **Promote only after independent verification.** Collect and reconcile all regression owners'
   results. Keep the live Taskfile and CI pins frozen on pending, failed or interrupted runs.
   With authorization, repeat the reviewed update on compatible trees and verify CI binding.
7. **Accept and report.** Freeze inputs, run each required final gate once in project order, and record
   failures and skipped work. Follow workflow step 6 for baseline and Verify. Do not add a duplicate
   full suite or `dev:measure` for reporting. List centralized fixes by DevBase revision, remaining
   project work, blockers and owners. Report agent costs using elapsed time, command counts, retries,
   manual interventions and measured token usage if available. Separate cold acquisition, warm checks
   and final gates. Mark unavailable measurements explicitly. Avoid line counts as a cost proxy.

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
permission before running any mutating command, including `task dev:setup`, `task dev:sync`, conflict resolution,
bootstrap `render` or `--force`, `npx skills`
installation, git `commit`, `push` or `tag`, or OpenSpec archive. Any command shown here or in the references is an
operator-approved workflow action, not an automatic agent action.

- Do not modify consuming repositories such as `vibe`, `gitlaw`, `skills` or others from DevBase; DevBase is the
  template source and their adoption belongs in their own OpenSpec changes.
- Do not write secrets, credentials or private keys into files, fixtures, examples, logs or commits; use environment
  variables only and never print secret values.
- Do not weaken, drop or bypass gates, required checks or the mandatory `full` merge gate, and do not add hook-time
  base fetches or generative LLM/OCR review to hooks or offline tests; hooks stay offline against local config and
  tests stay network-free.
- Do not modify `AGENTS.md`, docs, root `taskfile.yml`, an existing `.pre-commit-config.yaml`
  or `mise.toml` through sync; they remain project-owned.
- Do not present planned or optional-pack files as existing; inspect the repository and follow the owning OpenSpec
  change instead.
