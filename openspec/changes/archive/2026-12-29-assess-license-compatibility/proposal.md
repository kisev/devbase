# Proposal

## Why

The current dependency tiers cannot distinguish a tool used privately from a library shipped in a product.
Even an allowed MIT dependency can require a notice that the product omits.

## What Changes

- Provide a read-only pre-build assessment and automatic preparation for a single source-copy release
  with isolated npm tools. Separate use compatibility from proof of delivery obligations.
- Add an explicitly selected offline assessment to the existing license pack. Keep the current policy and
  report contract for unmigrated projects.
- Verify the project's MIT grant and evaluate every inventory occurrence against a concrete delivery.
  Start with proven internal tool use and narrow MIT and MPL-2.0 delivery rules, including MPL binaries
  accompanied by corresponding source. Route unsupported cases to blocking `REVIEW_REQUIRED`.
- Report policy blocks, conflicts, unknown terms, missing facts, outstanding actions and verified conditions
  separately. Require positive evidence for every selected obligation before passing.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `licenses`: distinguish default tier decisions from evidence-based compatibility for a reviewed scope.

## Impact

The synced pack, offline fixtures, migration guidance and opt-in JSON report change. Consumers supply reviewed
inputs before switching modes. No automatic migration, pilot edits, new tools, core license logic, gate changes,
binary clearance, service clearance, legal certification or change to DevBase tool admission.
