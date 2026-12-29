# Design

## Context

The preceding delivery change moved selection into the root Taskfile. An existing profile
selection, even an empty one, still opts into core. Treating every empty selection as a
request to drop core could remove required checks.

## Goals / Non-Goals

Allow any combination of practices without another settings file, package resolver, custom
hook runner or silent changes to existing projects.

## Decisions

- Add DEVBASE_PRESETS as an alternative to DEVBASE_PROFILES in the root Taskfile. Preserve
  the difference between an omitted key and an explicit empty list across the include.
  In a local flattened include with Task 3.55.0, native JSON rendering preserved omission as null,
  an explicit empty list as [] and a nonempty list as an array. Test this over the remote path too.
  Reject mixed choices, unknown names and invalid exclusions before writes.
- Form the ordered union of preset members and DEVBASE_COMPONENTS, subtract
  DEVBASE_EXCLUDE_COMPONENTS, then validate the technical prerequisites. Use existing
  catalog entries. Hook delivery requires prek and the selected tools. This alone must
  never add secret scanning, licensing, editor settings or other core practices.
- Resolve membership at the reviewed include revision. Show the effective selection,
  required tools and affected paths in preview. Compare against an earlier reviewed
  revision only when available from Git. Never invent a previous selection.
- Treat core.gates as an ordinary optional component. Explicit empty presets plus python.ruff
  select no tiers. Adding core.gates enables the layout without pulling in the core preset.
  Existing core users retain the layout unless they explicitly exclude it. Never install a
  Git pre-push hook merely because a Task tier has the same name.
- Keep project-owned tier tasks and native hook settings. For adopters show suggested calls for
  missing duties and fail incomplete required coverage. Do not silently rewrite the
  project Taskfile. Exclusion limits new deliveries. Keep existing files and require review
  of previously integrated tasks and hooks, including project-owned changes.
  No .devbase directory, inventory lock or replacement manifest.

## Risks / Trade-offs

Task defaults can collapse an empty list into omission. Test both forms through the real
include and inspect installed files, executed checks and jobs. An older include may ignore
a new variable. Upgrade the reviewed include before opting in.

## Migration Plan

Keep the existing self-hosted selection. A project on 0.3.0 first migrates its settings
and hooks using the preceding changes. Adding DEVBASE_PRESETS is a separate, explicit
project choice. For rollback restore the prior Taskfile, native settings and tool pins
together in Git. Do not edit live consumers.
