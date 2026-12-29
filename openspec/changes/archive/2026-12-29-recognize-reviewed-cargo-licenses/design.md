# Design

## Context

The generated Cargo lock contains 18 Unicode-only declarations, one Unicode conjunction and four unrecognized
slash pairs. The offline pack already reads each owner's Cargo metadata and evaluates SPDX expressions.

## Goals / Non-Goals

Resolve those declarations without changing lock ownership, graph coverage, tool pins or the Tauri stack.
Retain every real denial and the nonzero exit.

## Decisions

- Add only the reviewed [Unicode license](https://spdx.org/licenses/Unicode-3.0.html) to the central allow table.
  Keep the permission notice and the restrictions on promotion visible in consumer guidance.
- Match ordered pairs inside the Cargo metadata adapter before ordinary SPDX evaluation. Cargo historically
  used `/` for alternatives. A general replacement would reinterpret compound expressions or other ecosystems.
- Compare decisions by lock and package against the same offline Cargo snapshot. Avoid network lookups,
  exceptions, scanner suppression and changes to the lock.

## Risks / Trade-offs

Unreviewed spellings remain unknown. The canonical grant applies across ecosystems and projects can still
deny it. Five MPL dependencies continue to block the generated project.
