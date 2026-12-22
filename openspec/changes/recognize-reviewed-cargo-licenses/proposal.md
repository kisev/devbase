# Proposal

## Why

The generated Rust workspace has 23 unknown decisions from a reviewed Unicode grant and four historical
Cargo declarations. Five separate MPL-2.0 denials must remain visible.

## What Changes

- Allow the exact `Unicode-3.0` identifier and document its notice and advertising conditions.
- Recognize reviewed whole Cargo slash pairs with optional horizontal whitespace.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `licenses`: distinguish reviewed grants from ambiguous metadata while preserving SPDX precedence.

## Impact

Consumers receive the policy and adapter changes after syncing. No project exceptions, Tauri changes,
dependency updates, new tools, network access or changes to gates and hooks are in scope.
