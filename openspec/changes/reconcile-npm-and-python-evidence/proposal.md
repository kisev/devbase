# Proposal

## Why

Two npm projects sharing a dependency currently produce one finding with no owner. Python metadata can
hide a precise grant behind a vague header, while classifier combinations can suggest an unsupported choice.

## What Changes

- **BREAKING**: reconcile each package-lock with its own Trivy target, retain external development and
  optional entries, and omit only proven local identities.
- Require verified complete license evidence to resolve specific ambiguous Python headers. Reject inferred
  alternatives and unspecified BSD variants.
- Allow the reviewed `BlueOak-1.0.0` identifier and document its distribution notice.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `licenses`: lock attribution and evidence for package-wide Python grants.

## Impact

Consumers adopting the synced pack receive lock paths and stricter incomplete inventory checks. Changes
cover the standalone CLI, tests, bilingual documentation and runtime manifest. No other tier changes,
package exceptions, new tools, network access, consumer edits or gate changes are included.
