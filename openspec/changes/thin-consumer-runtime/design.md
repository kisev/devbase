# Design

## Context

The current wildcard reads a generated Taskfile. Remote jobs guard on the existence of a copied script.
CI trusts an existing checkout by HEAD and starts project copies. Native Lefthook 2.3.3 loses a remote
silently: with acquisition enabled it attempts a clone, with `--no-auto-install` it still returns zero.
An ordinary local guard job can skip an empty index. In isolated Git fixtures, Task `--offline` loaded
a warm include without Git and failed with code 106 on a cold cache.

## Goals / Non-Goals

Keep native includes, a single setup, deterministic offline hooks and explicit updates. Preserve project
jobs, selected checks, tiers, policies and root tool configurations. Avoid a daemon, global package install,
per-project interpreter copies, a second catalog, persistent DevBase source checkout or legacy execution path.
Native tool caches remain tool-owned. No automatic changes in consumer repositories.

## Decisions

### Source and trust

The project Taskfile flattens the existing Git URL for main or tags, or the raw URL for a full SHA.
Allow `DEVBASE_TASKFILE` to select the local absolute include before parsing in CI. Trust the project
and reviewed Task include as executable inputs. Document Task checksum review and cache serialization.
Keep native trust checks. A runtime digest cannot authenticate code which has already loaded.

New `dev:setup` acquires the requested ref temporarily, verifies the full commit, initializes missing
config and gates, syncs and installs hooks. With a thin manifest, setup acquires the recorded commit,
verifies all evidence, restores caches and installs hooks without touching tracked files. Check explicit
SHA pins for consistency. Resolve moving refs again only on `dev:sync`. Use matching Git object formats,
isolate acquisition from inherited Git bindings and clean up even on failure. Keep the engine offline.
Pass the consumer index through unchanged for staged checks.

Retain schema 3 with a required `runtime_sha256` and strict canonical `base_source`. Build a single
deterministic inventory of regular source files: engine, both remote entrypoints, runtime templates,
selected artifacts, checks and hook snippets, tool metadata and selected license CLI and policy. Cover
these explicitly in `base_fingerprint` after removing runtime destinations from the catalog. Hash the
sorted relative paths and file digests with unambiguous framing. Bind the runtime digest to the commit.
Record no absolute paths. Publish only these inputs in a private external XDG cache under
`devbase/<commit>/<runtime_sha256>` by staging beside the target and atomic rename. Reject unsafe paths,
links, non-regular entries, unexpected content and cache roots within the project. Verify existing entries
before reuse. Recovery replaces only a known invalid cache entry through explicit setup.

The trusted Task include runs a minimal isolated `python3 -I -B` verifier over the entire entry before
executing its engine. Derive fixed paths from validated lowercase hex, never executable names from the
manifest. Reject missing, corrupt and stale selection evidence with a setup or sync diagnostic. Supply
the recorded revision to the engine explicitly for non-Git inputs. Recompute desired outputs, gate
selection and fingerprints for check. No manifest-only success. Only explicit migration retires the five
known old destinations after ownership, regular-file, containment and old hash checks. Conflicts abort
before writes even with force. Preserve unrelated paths. No recursive project cleanup.

### Checks and hooks

`dev:check-*` selects one exact effective catalog entry. Use the existing Task renderer with stdin or
direct argument dispatch for declared commands. Bind script paths to the verified source, keep the project
as working directory, reject unknown names, preserve exit status and run nested tier and measurement
Task calls with `--offline`. Use existing profile selection and hook snippets as the single source of jobs.
Run uv hooks offline. Keep the standalone license pack and its relative policy together.

Keep root `lefthook.yml` project-owned with `no_auto_install: true`, native `remotes`, matching ref and
`configs: [remote/lefthook.yml]`. The remote is a stable single job invoking `task --offline dev:staged`.
It contains no revision-specific jobs. Setup places only that verified regular YAML in the native cache
under Git's common directory. Isolate the 2.3.3 path convention in one adapter and confirm effective
resolution via `lefthook dump --format json`. Never replace an unrelated checkout or follow a link.
Reject incompatible shared bytes instead of breaking another worktree. Main on two worktrees can use the
same launcher and different runtime digests. No clone is needed even for a SHA.

Install a small revision-independent Git pre-commit entrypoint `exec task --offline dev:hook` in the
resolved local hooks directory. Refuse unrelated hooks or custom shared hook directories before writes.
Preserve project Lefthook jobs and other Git hooks. Preflight verifies the runtime, native remote bytes
and effective launcher before `lefthook run pre-commit --no-auto-install`. Include a project guard for
direct Lefthook runs on staged files. `dev:staged` renders selected jobs to a private temporary local
config and runs Lefthook with `LEFTHOOK_CONFIG`, no auto-install, no recursive project loading or second
LFS invocation. Validate both matchers, alternate index, exclusions and exact job counts. A missing
dependency must fail even before an empty commit. Keep Git bindings in both Task calls.

### CI and self-hosting

Start CI with a fresh verified exact checkout. Set `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` to the checkout
and its `remote/taskfile.yml` before Task loads anything. Invoke its isolated engine with pinned
`--devbase` for check and sync. Check security selection using validated `components` and `check_keys`
instead of grepping YAML. Preserve reusable workflows, Trivy provisioning and `No changes` enforcement.

DevBase includes `remote/taskfile.yml` locally and extends its own `remote/lefthook.yml`. `source = "."`
uses live local inputs and no network. A different HEAD alone remains diagnostic. Commit actual runtime
source before the manifest refresh so pinned CI can fetch a revision containing those exact inputs.
Verify the self-hosted tree independently against pinned content. No environment override may silently
turn a consumer CI run into developer mode.

## Risks / Trade-offs

- Native remote loss rules out bare `lefthook install`, a guard job alone or relying on `validate`.
  The one-file cache adapter depends on 2.3.3. Test the actual binary before upgrades. A resolved dump
  alone cannot prove the source YAML bytes or eliminate a retained remote checkout. Absolute `extends`
  alone skips missing files. Direct Lefthook execution cannot enforce empty-index preflight.
- Different projects trust their own Taskfiles and manifests. Verify the cache against those reviewed
  inputs, not a checksum stored alongside executable cache bytes. External cache integrity does not defend
  against a malicious local user who can rewrite the trusted project or running process.
- Old pilot entrypoints need manual replacement. Rollback restores the reviewed project revision and its
  corresponding setup. Never run two runtime layouts concurrently.
- Apply `fix-license-inventory-evidence`, `scope-shell-shfmt`, `retain-project-tombi-config` and
  `scope-tombi-checks` before this delta at archive time. The stacks replacement and removal target
  pending requirements. Keep those changes untouched. Update skill guidance alongside the pilot migration.
