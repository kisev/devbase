# Design

## Context

Lefthook 2.3.3 supplies filenames, drops missing files and couples its partial-change
stash to stage fixing. The stash needs a commit and touches the user's checkout.

## Goals / Non-Goals

Share one input contract across Git pre-commit and `dev:staged`. Preserve empty
preflight, native matchers, Git bindings for the active index and offline Task loads.
Do not redesign commit-msg, pre-push, project checks or whole-tree selection.

## Decisions

Inspect the active cached diff with NUL delimiters and rename detection off. Report
missing destinations before filtering. Require matching raw blob content and executable
mode for the fast path. For divergence, use a temporary Git view with the original
worktree's Git directory, a private index and staged bytes at their relative paths.
Keep configuration and local tools available. Run the existing launcher once there.
The nested staged runner also checks inputs when invoked directly. Explicit project
fixers retain Lefthook's native transaction in the original checkout. Read-only jobs
must fail if they unexpectedly change entries in a temporary index.

## Risks / Trade-offs

Temporary views cost more on partial commits and disposable job output stays private.
Never swap files, reset, stash, apply patches or download objects. Propagate failures
and clean temporary files on exit. Test both directions on unborn and linked branches.
