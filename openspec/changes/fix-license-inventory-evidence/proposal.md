# Proposal

## Why

An eleven-lock consumer audit found incomplete pnpm coverage, unexplained uv failures and incorrect license
attribution. These errors hide missing dependencies and make genuine denials harder to review.

## What Changes

- Reconcile Trivy against each pnpm lock and document, including development and platform packages.
- Explain missing uv evidence with incoming markers and wheel availability.
- Separate Python declarations, classifiers and bundled notices. Interpret legacy Cargo alternatives locally.
- Identify setuptools test eggs only with verified ownership and report their provenance.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `licenses`: require complete inventory and attributable evidence for policy decisions.

## Impact

Consumers selecting `core.license-policy` receive the offline CLI through explicit sync. Incomplete inventories
and ambiguous grants may now block previously green checks. Update pack tests, bilingual guidance, skill and
baselines. Consumer changes, dependency resolution, scanner additions, policy exceptions, tier changes and
release operations are out of scope.
