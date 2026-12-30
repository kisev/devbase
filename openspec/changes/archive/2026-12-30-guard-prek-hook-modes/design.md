# Design

## Context

The [proposal](proposal.md) covers the defect. On DevBase 0.4.2
(`3876dc20ca0544665df32364161b40985f064bb22e952645d2fb4ae74b6af420`), Git 2.53.0
and 2.56.1, the existing check protected pre-commit and commit-msg. Installed-hook probes
with valid arguments and input reproduced mode changes for pre-push, prepare-commit-msg,
pre-merge-commit, pre-rebase, post-commit, post-checkout, post-merge and post-rewrite.

A first push to an empty bare repository left an unstaged edit visible. A later push with
a nonzero remote tip hid it and restored the bytes with changed permissions. Testing only
a first push missed the defect.

## Goals / Non-Goals

Reuse the existing temporary protection on POSIX. Leave event selection, ref handling,
file selection and job execution with prek. Preserve the active index, offline operation
and private worktree support. Exclude new hooks, changes to Git settings, mode repair,
worktree snapshots and automated release actions.

## Decisions

- Remove the event filter from the installed mode check. Inspect once before every invocation
  and keep the existing diagnostic and refusal behavior. Preserve arguments, environment,
  standard input and return status. Keep non-POSIX installation unchanged.
- Do not inspect push lines to predict a skip. Reading or replaying input would duplicate
  prek logic. A risky worktree can therefore block even a deletion-only push. For a safe
  worktree, use the project's unconditional pre-push job with native scheduling.
- Exercise a named remote with up-to-date tracking refs. A new empty commit is still a commit.
  A mixed push containing outgoing commits must trigger the job once. A new branch at a
  known remote commit, deletion-only updates and no updates need no extra run. Advancing
  an existing branch to a commit already on another branch can still trigger a native run.
  Keep it. A single invocation does not certify every ref in a multi-ref push.
- Separate permission protection from verification evidence. When prek hides edits,
  the job may see an earlier Taskfile from the index. Use a clean, fixed candidate to
  demonstrate the intended project checks. Never treat a skipped job or a zero exit
  alone as proof that a release revision passed its full gate.

## Risks / Trade-offs

- A post-event failure cannot undo the preceding Git operation. Report the skipped job
  and review its effects before continuing. Never try to roll back Git automatically.
- The check can conservatively refuse safe operations. Keep actionable recovery guidance.
  A blanket umask change, automatic staging or an unguarded retry could lose work or
  weaken checks. A job inside the YAML still runs too late.
- Keep the 0.4.2 limitations for ACLs, filters, concurrent edits and arbitrary jobs.
  Direct invocations of prek bypass the installed command.

## Migration Plan

Update the reviewed pin, raw URL and digest together. Repeat setup on a prepared checkout.
Rehearse ordinary and private installations in disposable clones with a named local bare remote.
For rollback restore the prior pin and installation only after reviewing the original exposure.
Before retiring the check, verify the upstream fix with native prek across all supported events,
including updates to an existing branch. Keep successful full verification of the exact release
revision as a separate requirement.
