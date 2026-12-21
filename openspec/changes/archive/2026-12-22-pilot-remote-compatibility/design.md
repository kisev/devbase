# Design

## Context

Task resolves Git includes before executing `remote/taskfile.yml`. The shared Lefthook entrypoint
only runs staged jobs. The pilot's pre-push command belongs to the project.

## Goals / Non-Goals

Protect source acquisition and provenance across named and exact refs. Preserve native includes,
project gates and offline staged jobs. No new hook, engine interface, cache management or tool pin.

## Decisions

- Clear repository bindings within the shared remote command before any source access, including
  paths that reuse a checkout. Retain transport configuration required for offline local mirrors.
- Show a scoped shell invocation in adoption guidance. Only the caller can isolate Git before
  include resolution. Clearing variables globally could make staged checks inspect the wrong index.
- Reproduce Task 3.55.0 cache contention in a disposable local cache. Recommend serial execution:
  a lock inside the included task would start too late. Keep timing-dependent races out of required tests.
- Check the checksum against reviewed bytes and changed bytes. A checksum cannot pin the entire repository.
  Do not auto-trust a changed include or fetch from staged hooks.
- Compare zizmor 1.33.1 offline results for 40 and 64 hex digits. Preserve full commit IDs and
  report limitations without adding exceptions or claiming GitHub runtime compatibility.

## Risks / Trade-offs

Existing checksum users need a reviewed update when the entrypoint changes. Native Git resolution
still depends on the caller's environment. Keep fixtures disposable so a misdirected checkout
cannot touch the actual consumer or the development repository.
