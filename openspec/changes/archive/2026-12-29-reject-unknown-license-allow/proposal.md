# Proposal

## Why

The legacy license evaluator treats its reserved `UNKNOWN` marker as an ordinary allow entry. A project or
policy table with `UNKNOWN` in `allow` can therefore report `ALLOWED` for missing, malformed or unlisted
license metadata without a package-specific exception and reason, bypassing the fail-closed contract.

## What Changes

- Reject the reserved `UNKNOWN` marker in `[license.policy] allow` and in a `--policy` table's `allow` array
  before any inventory scan, naming the invalid field.
- Preserve all other allow identifiers, SPDX expression evaluation, exception matching and reason reporting,
  project deny precedence, policy schema version 1 and legacy JSON v1 output.
- Add focused offline regressions for missing metadata, malformed expressions, whitespace variants, exceptions
  and both legacy and `mit-v1`/preview modes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `licenses`: forbid the reserved `UNKNOWN` marker in allow configuration while keeping explicit per-package
  exceptions and precedence unchanged.

## Impact

`packs/licenses/license_policy.py` and `tests/test_pack_license.py` change. Existing projects that list
`UNKNOWN` in `allow` will fail configuration validation until an owner reviews the evidence and replaces it
with an explicit per-package exception with a reason; no automatic migration or exclusion is added. Canonical
tiers, the scanner boundary, manifest, changelog, documentation and consumer repositories are out of scope for
this implementation slice.
