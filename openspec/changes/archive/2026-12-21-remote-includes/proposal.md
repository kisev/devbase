# Change: Remote GitHub includes and on-demand project setup

## Why

Consuming projects must adopt DevBase through remote `Taskfile` and `lefthook` includes from the
GitHub repository, not through a persistent local DevBase checkout, symlink, or
`source = "../devbase"` path. The user wants an agent or project owner to add the remote includes and
then run a DevBase task that obtains the selected ref temporarily and uses existing DevBase templates,
components, and scripts to configure the project. The repository itself and its skill must explain
this flow; the skill is helpful guidance, not a prerequisite for integration.

Foundation decision D1 prohibited remote includes and required local materialization and local
checkout. That decision was not an operator-approved requirement and is superseded here. The default
consumer ref is `main`, which automatically receives updates while DevBase is under development.
Release tags will become the normal released form later, and commit SHAs remain optional when the
tools support them. No ref mode is forbidden.

## What Changes

- Add stable remote entrypoints in the DevBase repository for Taskfile and lefthook consumers.
- Expose DevBase setup/sync/check/gates/measure tasks through the remote Taskfile include so a project
  can run setup immediately after adding the include.
- Add a `dev:setup` flow that explicitly obtains the selected DevBase ref in a temporary directory or
  private cache, then reuses the existing templates/components/scripts to configure the project. No
  DevBase checkout is kept in the consuming repository and no symlink is required.
- Support refs `main` (default), release tags, and optional commit SHAs through the include URL and
  setup configuration without making commit pinning mandatory.
- Make remote lefthook jobs respect selected components so optional tools are not forced on projects
  that did not select their components.
- Update documentation, bootstrap templates, skill guidance, specs, tests, and baseline evidence to
  describe the remote-include adoption flow and remove the local-checkout requirement for consumers.
- Record the reworked Vibe integration after DevBase itself supports this flow.

## Capabilities

### New Capabilities

- `remote-includes`: remote Taskfile/lefthook entrypoints, temporary/cache base acquisition, setup
  task, floating-ref behavior, component-aware remote hooks, and self-describing adoption docs.

### Modified Capabilities

- `sync`: provenance and drift semantics for floating refs versus optional pinned refs, and setup from
  a temporarily acquired base instead of a required local checkout.
- `governance`: consumer adoption workflow uses remote includes and setup tasks, not a local clone path.
- `skill`: skill guidance and repository documentation both describe the remote-include workflow.

## Impact

- DevBase remote entrypoints, `scripts/devbase.py`, `scripts/bootstrap.py`, templates, docs EN/RU,
  skill package, tests, OpenSpec specs and baseline evidence.
- Consuming projects: root `taskfile.yml` and `lefthook.yml` use remote includes; no local DevBase
  checkout, symlink, or `source` path is required.
- No commit, archive, or push is created by this planning change. Existing Vibe worktree changes are
  not modified until this DevBase change is implemented.
