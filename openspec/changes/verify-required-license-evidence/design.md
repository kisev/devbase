# Design

## Context

The minimum lock list currently tests aggregate evidence. An installed environment can also
contain tools absent from a uv lock.

## Goals / Non-Goals

Keep the JSON schema and all discovered owners. Do not fetch evidence or filter markers.

## Decisions

Check each required lock after reconciliation. Exclude unrelated installed packages when
deciding whether a uv owner has external dependencies. Reuse empty inventory errors for sorted paths.
Use the reviewed full text, classifier and verified distribution identity together for colorama.
Separate malformed lists from absent records and missing local files before suggesting recovery.

## Risks / Trade-offs

A required local-only lock fails by design. Consumers can leave that path to automatic discovery.
A generic BSD classifier cannot distinguish license variants.
