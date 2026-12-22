# License inventory evidence

## ADDED Requirements

### Requirement: Complete pnpm document coverage

The synced base revision MUST reconcile Trivy with each pnpm project by lock path, name and version including
development, transitive and platform packages. It MUST account for every package-manager document identity under
an explicit separate scope. Missing license tokens MUST remain UNKNOWN. Unsupported or incomplete inventories
MUST fail with the lock path.

#### Scenario: Mixed projects and tool dependencies

- **WHEN** a development-only project and a mixed project each lock platform packages and pnpm itself
- **THEN** the default check covers both projects and both package-manager scopes independently

#### Scenario: Partial inventory

- **WHEN** Trivy omits one required project identity while reporting other packages
- **THEN** the check fails naming the lock and identity even if a sibling supplies that package

#### Scenario: Empty project

- **WHEN** a valid pnpm lock declares no dependencies in any document
- **THEN** empty inventory is accepted

### Requirement: Missing uv evidence identifies incoming edges

For unresolved external versions the pack MUST report lock, identity, available incoming marker evidence and
whether wheels are locked or missing locally. It MUST retain all external versions and complete wheel checks.

#### Scenario: Contradictory edge

- **WHEN** an absent version has no locked wheels and an incoming edge requires Linux and Darwin simultaneously
- **THEN** the diagnostic shows the conflicting conditions and missing wheels and the check fails

#### Scenario: Other target

- **WHEN** a version has a reachable target edge and an uncached locked wheel
- **THEN** the check fails describing missing local evidence and the target marker

### Requirement: Grants retain provenance

The pack MUST distinguish Python license expressions, classifiers and bundled text. Incidental references MUST
NOT establish grants. Ambiguous bundles MUST block by default.

#### Scenario: Historical and compatibility notices

- **WHEN** BSD-classified packages mention GPL in Python history or AGPL in compatibility text
- **THEN** the mentions establish neither GPL nor AGPL and unresolved bundled obligations remain visible

#### Scenario: Declared grants

- **WHEN** a package declares GPL or `MPL-2.0 AND MIT`
- **THEN** the default check denies it even with a permissive classifier

### Requirement: Cargo legacy alternatives are contextual

The pack MUST interpret documented `MIT/Apache-2.0` Cargo declarations as alternatives only for Cargo metadata
and preserve SPDX AND, OR and WITH semantics.

#### Scenario: Different ecosystems

- **WHEN** Cargo and npm report `MIT/Apache-2.0`
- **THEN** Cargo evaluates `MIT OR Apache-2.0` and npm remains UNKNOWN

### Requirement: Bundled setuptools test artifacts require proof

The pack MUST distinguish a Trivy test egg from an installed dependency only for a matching test path with
verified local setuptools ownership, RECORD SHA-256 and size. It MUST report path, owner and evidence.

#### Scenario: A real installation shares the fixture identity

- **WHEN** an environment contains a verified bundled test egg and a separately installed distribution of that name
- **THEN** the pack reports the fixture separately and evaluates the installed distribution

#### Scenario: Unproven artifact

- **WHEN** the path, owner or RECORD evidence is ambiguous, linked, absent or invalid
- **THEN** the artifact remains subject to evaluation or the inventory fails closed
