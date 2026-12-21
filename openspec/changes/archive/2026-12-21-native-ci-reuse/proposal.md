# Proposal

## Why

Remote workflow callers check out the consumer repository. The current relative setup action then requires a
consumer copy and can execute a different revision from the called workflow.

## What Changes

- Publish five GitHub.com workflows with setup bound to their own running commit. Preserve local `ci.github` copies.
- Reuse the verified manifest checkout in remote tasks. Check security selection and provision Trivy for full.
- Execute both configured workflow checks in the DevBase fast tier.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ci`: native GitHub.com reuse, setup identity and offline security prerequisites.

## Impact

Projects can exclude `ci.github` and own only their callers. CI templates, project lint configuration, engine
rendering, tests and bilingual guidance change. Release automation, changing consumer repositories, adding tools
and extending GitHub Enterprise Server syntax are out of scope.
