# License compatibility

## MODIFIED Requirements

### Requirement: Dependency licenses follow narrowed policy tiers

`core.license-policy` MUST remain a non-mandatory, check-only component in the `core` preset evaluating
dependencies offline against `packs/licenses/license-policy.toml`. By default it MUST allow configured
permissive/public-domain IDs, reject strong and weak copyleft and fail closed for missing, malformed or
unlisted expressions. Only explicit `license.compatibility.mode = "mit-v1"` MUST switch the gate
to the evidence rules below, retaining tier results as context.

#### Scenario: Permissive dependency is allowed

- **WHEN** a supported inventory under default policy reports an allow-tier license such as `MIT`, `Apache-2.0`,
  `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `0BSD`, `Zlib`, `Unlicense` or `CC0-1.0`
- **THEN** the policy check exits zero and reports the dependency as allowed

#### Scenario: Strong copyleft is rejected

- **WHEN** default policy sees a `deny-strong` license such as `GPL-3.0-only`, `AGPL-3.0-only` or `SSPL-1.0`
- **THEN** the policy check exits non-zero and reports the package, license expression and `deny-strong`
  classification

#### Scenario: Weak copyleft is rejected by default

- **WHEN** default policy sees a `deny-weak` license such as `LGPL-3.0-only`, `MPL-2.0`, `EPL-2.0` or `EUPL-1.2`
- **THEN** the policy check exits non-zero unless an explicit package/license exception exists and reports the
  weak-copyleft classification

#### Scenario: Unknown or unlisted license fails closed

- **WHEN** a dependency has no license metadata, an unparseable expression or a license not in the configured tables
- **THEN** absent a matching default policy exception the check exits non-zero and reports `UNKNOWN`

#### Scenario: Migration is explicit

- **WHEN** a project syncs without the compatibility table
- **THEN** default decisions, exception matching, exit codes and schema 1 remain unchanged
- **AND** an incomplete or unsupported table fails instead of falling back

## ADDED Requirements

### Requirement: Useful pre-build results

The pack MUST recognize the complete project grant and separate use compatibility from delivery evidence
before build. It MUST group missing evidence with next steps, retain exact license variants and automate
preparation from ordinary inputs for the private npm check and single source-copy scenario.

#### Scenario: An incomplete release

- **WHEN** a MIT project prepares evidence before assembling the delivery
- **THEN** the report shows the grant and conditional use guidance without declaring infringement or passing
- **AND** after review and exact copy the gate verifies the snapshot without a hand-authored package map

#### Scenario: Mixed projects before build

- **WHEN** nested npm, uv and Cargo owners have no source-copy recipe or npm check script
- **THEN** preparation reports the project grant, all inventory findings and owner-specific actions
  without requesting a new layout, inventing non-conveyance or reporting a legal conflict
- **AND** unsupported automatic verification remains non-passing and produces no approval pins

### Requirement: Verified project license and scope

The synced pack in compatibility mode MUST verify a reviewed, digest-bound complete MIT project license,
consistent first-party declarations and a bounded delivery. It MUST reject missing, ambiguous,
unsafe, changed or unsupported inputs even without dependencies. It MUST NOT infer MIT from defaults.

#### Scenario: Project owns its license

- **WHEN** `core.license` is excluded and the existing MIT file matches its review
- **THEN** the pack accepts it as project evidence without writing it
- **AND** a conflicting first-party grant, truncated text or stale review blocks the gate

#### Scenario: An explicit source grant differs

- **WHEN** a copied source file declares GPL via SPDX or a subtree contains separate license terms
- **THEN** the pack requires review of that path even after repinning and MUST NOT infer a violation

### Requirement: Complete evidence for each use

Compatibility MUST preserve all inventory prerequisites, locks, owners, variants and external records.
Every occurrence MUST be reconciled with independently checked delivery contents and reviewed provenance.
Dependency categories, absence from a partial report, flags and exception reasons MUST NOT prove private use.

#### Scenario: A tool is also shipped

- **WHEN** a development package occurs in two locks and contributes code to one output
- **THEN** private use evidence for the other lock cannot clear the shipped code
- **AND** a missing optional version, unexplained output or stale lock binding blocks success

#### Scenario: Independent tool owner

- **WHEN** a Python project contains a nested flat npm check
- **THEN** use its own lock, transcript and installed files, retain all Python records and give
  unsupported owners specific evidence requests in both preparation and the gate

#### Scenario: Private tool with a verified copy boundary

- **WHEN** a reviewed unchanged GPL-3.0-only tool stays internal and the entire delivery matches only reviewed
  first-party source and its MIT notice with no generated contributions
- **THEN** the tool remains inventoried with `NO_CONVEYANCE` and can satisfy the scoped check
- **AND** a dev dependency label alone yields blocking `REVIEW_REQUIRED`

#### Scenario: Platform and embedded components

- **WHEN** a target graph includes Android-only branches, a desktop library, a bundled font or a native
  library inside a Python package
- **THEN** each is traced by target and origin without inheriting the wrapper grant or skipping any lock

#### Scenario: An excluded platform remains in scope

- **WHEN** a locked optional tool variant excludes every reviewed npm OS or CPU target
- **THEN** retain its grant and inventory, verify the exclusion without execution and invalidate it on
  target expansion, missing constraints or contradictory installed evidence

#### Scenario: Private site tooling

- **WHEN** 41 unchanged Apache, BSD, ISC, BlueOak, CC0 and 0BSD tools and 14 LGPL-3.0-or-later tools
  retain their terms and have proven private use without conveyance
- **THEN** evaluate them collectively without granting permission for shipment or unknown terms

### Requirement: Delivery obligations

The pack MUST verify applicable terms against the actual delivery. It MUST distinguish missing facts
from known outstanding actions and incompatible terms. Unsupported combinations MUST remain blocking with
specific review guidance for modification, source, linking, relinking and network use where relevant.

#### Scenario: Separate source under its original grant

- **WHEN** a MIT project ships a complete, unchanged and separately identified MPL-2.0 source tree with
  preserved notices, accessible terms and no added restrictions alongside its own MIT source
- **THEN** the checked delivery can pass while MPL files retain their license
- **AND** imposing MIT alone on those MPL-only files is a conflict

#### Scenario: Missing notices

- **WHEN** the verified MIT dependency copyright and permission notice is missing from a delivered copy
- **THEN** the check requires action and fails until the correct notice is included

#### Scenario: MPL executable with matching sources

- **WHEN** an MPL-2.0 executable has verified corresponding unchanged sources alongside it, preserved
  notices, license terms, source instructions and compatible recipient terms
- **THEN** the covered obligations are `SATISFIED`
- **AND** proven missing source access or notices require `ACTION_REQUIRED`, while uncertain correspondence
  requires `REVIEW_REQUIRED`

#### Scenario: Replaced executable

- **WHEN** binary bytes and a newly consistent build record differ from the independently reviewed
  source and artifact pair, or that pair is absent
- **THEN** report `REVIEW_REQUIRED` even if the build and recipient binaries match

#### Scenario: Confirmed incompatible distribution

- **WHEN** a confirmed single GPL-3.0-only covered combination is distributed under MIT alone without
  an alternative grant or applicable exception
- **THEN** the result is `CONFLICT`, while a dependency edge alone cannot establish that conflict

#### Scenario: Beyond automated coverage

- **WHEN** a linked LGPL library needs relinking analysis or users interact remotely with a modified
  AGPL-3.0-only service even without receiving a copy
- **THEN** blocking `REVIEW_REQUIRED` names the relinking or network source offer question

### Requirement: Evidence-aware SPDX and reporting

In compatibility mode the pack MUST enforce project deny across the expression and every leaf before choice.
It MUST preserve the narrowed grammar, combine all AND duties, record one fully satisfied OR alternative
and evaluate WITH exactly. The pack MUST NOT accept allow or exceptions as proof. Text and schema 2 JSON MUST
identify scope, provenance, decisions and remediation. Only complete verified coverage MUST exit zero.

#### Scenario: Restrictions precede choice

- **WHEN** `MIT OR GPL-3.0-only` has a proven MIT path but the project denies the GPL leaf
- **THEN** the project restriction blocks both choice and exception
- **AND** without that restriction the proven MIT path suffices

#### Scenario: No implicit discharge

- **WHEN** one AND duty is open, a required WITH pair is unknown or malformed metadata has an exception
- **THEN** each case exits non-zero and reports the unresolved duty or `UNKNOWN`

#### Scenario: Required unknowns are order independent

- **WHEN** required AND branches include an unknown grant in any position, including nested alternatives
- **THEN** the decision remains `UNKNOWN` ahead of incomplete use evidence unless an enclosing OR can
  select a fully supported branch without that unknown
