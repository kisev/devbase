# Design

## Context

`remote-includes` supplies tasks and hooks. Workflow identity and the last synced consumer base can differ.

## Goals / Non-Goals

Support direct GitHub.com reuse and preserve local copies. Keep caller triggers, gates and release policy intact.
No new workflow inputs, release jobs or consumer-side configuration are required for existing local copies.

## Decisions

- Render one setup reference per workflow from a closed pair of literals. DevBase explicitly opts into publishing
  `$/` with top-level `publish_ci = true` in its own config. `@@CI_SETUP@@` defaults to the workspace reference
  and its existing zizmor explanation for every other value.
  `@@CONFIG:...@@` alone fails on absent keys, so the engine owner must supply a safe default. Never interpolate
  an arbitrary action URL. A fixed `@main` inside a tagged workflow would silently switch setup revisions.
- Use `actions/checkout` for the caller. GitHub.com resolves `$/` from the called file at its running commit.
  Export `DEVBASE_SOURCE` only after verifying the separate manifest checkout. Keep strict pinned checks and sync.
- Use selected components from the verified manifest. Remote wildcard tasks delegate to the generated Taskfile.
  Each full job that needs the Trivy database provisions it separately because runners do not share files.
- Run both CI checks through fast. Scope the actionlint 1.7.12 compatibility rule to the exact setup diagnostic
  in the five published workflows. Test rejection of unrelated errors. Retain the original commands and hook scope.

## Risks / Trade-offs

GitHub accepts branches and tags. The selected zizmor 1.33.1 `unpinned-uses` policy requires a full SHA in
external caller references, so the example uses the verified manifest SHA. Keep this policy intact.
GitHub Enterprise Server lacks `$/`, so local copies keep `./`. Remove the project exception after actionlint
supports the syntax. Explicit sync updates the generated files after engine and template integration. Reverting to
local callers requires restoring `ci.github` and syncing before switching callers.
