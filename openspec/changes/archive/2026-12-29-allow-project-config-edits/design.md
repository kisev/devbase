# Design

## Context

After modernize-devbase-testing, DevBase and the Python starter use locked pytest and
pytest-xdist environments. Preserve this setup when moving check selection into the Taskfile.

The earlier runtime change installs prek and delivers a native hook configuration. The 0.3.0
model also stores project choices, task lists and generated provenance under .devbase.
Those records conflate configuration delivery with verification of executable inputs.

## Goals / Non-Goals

Projects can start from a reviewed Task include and maintain their own tool settings in Git.
No replacement registry, implicit upgrade, automatic conflict resolution or new CLI. Keep
the existing license reporting boundary and the public full gate in DevBase itself.

## Decisions

1. The root Taskfile carries the reviewed include and selection. Use Task variables
   DEVBASE_PROFILES, DEVBASE_COMPONENTS and DEVBASE_EXCLUDE_COMPONENTS. Keep historical core
   selection until the optional preset change. Pass typed selections as data. Use ordinary
   project variables or native files for per-tool choices. Never parse caller data as commands.
2. Use the existing component selection for core.gates. Include it in core by default for
   continuity and allow explicit exclusion. Its absence requires no three-tier layout.
   Preserve existing project tasks and CI obligations. Never infer an opt-out from a missing
   task or infer adoption from a task name. A Git pre-push hook is independent of the tier.
   For adopters, define fast, pre-push and full as native tasks. Prefer named checks and existing
   project tasks. Reuse shared sequences through Task composition. Keep validation of selected
   checks, project overrides and full coverage. Verify public task execution and failure as
   well as declarations. Avoid a new Taskfile interpreter or a parallel tier catalog.
   Without tiers, expose selected checks directly. Do not generate placeholder tasks.
   A selected workflow that explicitly invokes a missing tier needs a real binding or
   a different workflow. Report that specific dependency without adding the whole layout.
   Preserve self-hosted and bootstrap defaults. Tier placement in stack, CI, security and
   advisory report examples describes projects using tiers. Standalone checks stay callable.
3. For remote adoption, pin the public source revision and native include checksum in the
   reviewed Taskfile. Bind fetched code to the exact commit and verified include. A cache
   can be discarded. Validate any cached executable or template against its trusted source
   before use. Never trust a checksum supplied solely by that cache. Preserve isolated local
   source pairs in CI and the self-hosted checkout. Avoid a self-referential source pin.
4. Setup fills unoccupied defaults and provisions required tools and hooks through the
   established entrypoints. Checks validate the selected files, tool behavior, required
   tasks and trusted inputs. Keep project code such as the root Taskfile under review.
   Neither setup nor validation refreshes existing settings. CI performs read-only checks.
5. On explicit local sync, preview the selected destinations using the same revision and
   options as apply. Report new paths too. Refresh only safe, selected template destinations.
   Refuse all writes on a conflict. Reuse Git and existing path checks. Check HEAD, index,
   working bytes and modes, including deletions, links and cases where filters hide edits.
   Unrelated changes do not prevent an update. No auto-stage, cleanup of deselected files,
   rewrite of the controlling Taskfile, or automatic takeover of an existing LICENSE.
6. Review git status and git diff, restore project choices, then run the checks. No last-offer
   record survives. Repeating explicit sync can offer the same defaults after a customization
   is committed. A repeat with identical bytes does nothing. Setup, checks and CI must never
   require a user to resolve that diff again. Use the existing Tombi opt-out where selected.

## Risks / Trade-offs

- A committed customization can be temporarily replaced. Show that in preview and test Git
  recovery. Without prior state, never infer deletions or first-party ownership from file names.
- A moving source or unverified cache could change executable behavior. Use exact reviewed
  inputs. Test wrong revisions, stale bytes, damaged caches and absent CI bindings.
- Arbitrary task scripts cannot prove their own coverage by declaration. Preserve project
  checks during migration, validate the supported mappings and record real executions.

## Migration Plan

First prove a disposable minimal project, then convert the self-hosted project and generated
examples. Inventory existing selection, overrides, gates, tools, workflow inputs and provenance
from the old checkout. Transfer each to its standard location and review the diff before
removing retired files. A project still using legacy inputs needs an explicit transition.
No automatic import or deletion. Restore the earlier reviewed Git snapshot and matching pin
together for rollback. Existing consumers remain unchanged.
