# Proposal

## Why

At `d3c67ea` the read-only launcher passes staged names to tools that open working
files. Partial staging can reverse the decision, and Lefthook can silently discard
missing paths before any check sees them.

## What Changes

Validate staged destinations before filtering. Run read-only project and shared
pre-commit jobs on active-index bytes, preserving native paths, modes and filters.
Keep ordinary tree checks, other hook groups and tool selection unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: guard the installed launcher and standalone staged entrypoint.
- `stacks`: supersede working-copy semantics for staged path readers, including Tombi.

## Impact

Consumers sync one revision. No consumer edits, installed wrapper changes, extra tools,
network fallback or changes to shell discovery are part of this fix.
