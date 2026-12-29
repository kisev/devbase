# licenses Specification

## Purpose

Defines the optional standalone license pack, the default MIT project license artifact, the narrowed offline
dependency license policy and its `pre-push`/`full` integration. It replaces the earlier draft that mixed license
domain logic into the core engine, ran the check in `fast`, shipped a manifest hook and claimed Bun support.

## Requirements

### Requirement: License domain logic is isolated in a standalone pack

All license domain logic MUST live under `packs/licenses/`: the standalone standard-library CLI
`packs/licenses/license_policy.py`, canonical `packs/licenses/license-policy.toml`, `packs/licenses/LICENSE.tmpl`,
`packs/licenses/README.md` and tests in `tests/test_pack_license.py`. Core `scripts/devbase.py` MUST remain a generic
sync/check/manifest/components/gates/render engine without license imports, SPDX evaluator, Trivy invocation,
`.venv`/cargo/Bun discovery or `[license]` schema validation.

#### Scenario: Pack changes stay in the pack

- **WHEN** license policy behavior, an adapter or a policy tier changes
- **THEN** the implementation and tests live under `packs/licenses/` and `tests/test_pack_license.py`, and
  `scripts/devbase.py` has no license-specific diff or import

### Requirement: License placeholders and components stay thin

Core MUST support generic `@@CONFIG:<dotted.path>@@` placeholders without license schema logic.
`core.license` and `core.license-policy` MUST point to pack inputs in the existing repository. The
standalone CLI MUST run from verified runtime inputs with `licenses --project .`.

#### Scenario: Generic config placeholders render LICENSE

- **WHEN** the template references the configured copyright holder and year
- **THEN** generic rendering resolves those fields without `license.spdx` validation

#### Scenario: Thin component descriptors point to pack files

- **WHEN** both license components are selected
- **THEN** sync renders `LICENSE` and includes the pack CLI and policy in runtime verification
- **AND** core neither imports the pack nor copies it into the project

### Requirement: Projects default to a fixed MIT license artifact

`core.license` MUST be a non-mandatory, artifact-only component in the `core` preset with no executable check. It MUST
render a fixed canonical MIT `LICENSE` from `packs/licenses/LICENSE.tmpl` using `[license] copyright_holder` and
`copyright_year` values rendered through generic placeholders. Core and the template MUST NOT require or validate a
`spdx` field; the license text is fixed MIT. The managed `LICENSE` MUST follow normal drift and conflict protection.

#### Scenario: Default core selection creates an MIT LICENSE

- **WHEN** a project selects the `core` preset with `[license] copyright_holder` and `copyright_year` configured and
  runs `dev:sync`
- **THEN** sync creates `LICENSE` containing the MIT license text with `Copyright (c) <year> <holder>` and records the
  destination in `.devbase/manifest.json`

#### Scenario: Existing project license is not overwritten

- **WHEN** a project has an unmanaged `LICENSE` file and `core.license` is selected
- **THEN** sync refuses to overwrite it and reports a conflict for `LICENSE`; the project can keep its license by
  excluding `core.license` or explicitly resolve the conflict with overwrite

#### Scenario: License component can be excluded

- **WHEN** a project sets `exclude_components` so that `core.license` is excluded
- **THEN** no `LICENSE` destination, check or gate requirement for `core.license` is materialized or required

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

### Requirement: SPDX expression evaluation follows a narrowed grammar

The evaluator contract MUST be limited to SPDX `AND`/`OR`/`WITH` and parentheses over configured IDs/expressions; no
generic parser beyond that subset is required.

#### Scenario: Narrowed SPDX expression semantics

- **WHEN** a dependency reports `MIT OR GPL-3.0-only`, `MIT AND GPL-3.0-only`,
  `Apache-2.0 WITH LLVM-exception` or a malformed expression
- **THEN** the `OR` expression is allowed by selecting the allowed branch, the `AND` expression is denied because one
  branch is denied, the exact configured `WITH` token is allowed, and malformed input fails closed as `UNKNOWN`

### Requirement: Project license policy overrides are explicit and reviewable

The pack MUST read `[license.policy] allow`, `deny` and `[[license.policy.exceptions]]` from `.devbase/config.toml` and
validate them before evaluation. Exceptions MUST require non-empty `package`, `license` and `reason`; invalid entries
MUST fail closed and name the invalid field. Overrides and exceptions are project deviations and MUST be recorded in
the project's OpenSpec change.

#### Scenario: Invalid override names the field

- **WHEN** an exception omits or blanks `package`, `license` or `reason`, or a policy entry is invalid
- **THEN** the pack CLI exits non-zero before reporting a clean policy result and names the invalid field

### Requirement: Project policy precedence and exception matching are explicit

Project `deny` MUST win over project allow and exceptions. Project `allow` MUST NEVER override canonical `deny-strong`
or `deny-weak` tiers. Only a per-package exception may override canonical deny/unknown tiers, and it MUST match an exact
SPDX ID, applicable leaf ID, full compound SPDX expression with normalized whitespace, or `UNKNOWN`; it never overrides
project `deny`.

#### Scenario: Project adds allowed or denied licenses

- **WHEN** a project adds a reviewed identifier to `[license.policy] allow` or `deny`
- **THEN** project `allow` permits non-canonically-denied IDs/expressions while canonical deny/unknown rules stay
  intact (project `allow` never overrides canonical deny tiers), and project `deny` rejects the identifier even if it is
  otherwise allowed or excepted

#### Scenario: Per-package exception allows a denied or unknown dependency

- **WHEN** a project config defines an exception with package identity, exact SPDX ID, leaf ID, normalized full
  compound SPDX expression or `UNKNOWN`, and a non-empty reason
- **THEN** the check reports `EXCEPTION` with the reason and exits zero for that matching package/license pair while
  other packages remain subject to policy, unless project `deny` overrides it

### Requirement: Offline inventory adapters are limited to Node, Python and Rust

Specialized metadata adapters are limited to Python `.venv` dist-info `METADATA`, verified cached uv wheel
metadata and Rust `cargo metadata --offline` or local cargo registry cache `Cargo.toml`. Node lockfiles, Go
manifests (`go.mod`/`go.sum`) and other Trivy-supported lockfiles MUST use Trivy `0.77.0` generic offline lockfile
JSON inventory. Go has no specialized metadata adapter and missing Go license metadata MUST fail closed as `UNKNOWN`.

#### Scenario: Node package-lock uses Trivy inventory

- **WHEN** a Node project has `package-lock.json` and Trivy reports MIT, GPL or missing license metadata
- **THEN** MIT is allowed, GPL is denied as `deny-strong` and missing metadata is `UNKNOWN` fail-closed

#### Scenario: Go and other Trivy lockfiles use generic inventory

- **WHEN** a Go project has `go.mod`/`go.sum` or another Trivy-supported lockfile and Trivy reports license metadata or
  none
- **THEN** reported metadata is evaluated by policy tiers and missing metadata fails closed as `UNKNOWN`; Go has no
  specialized metadata adapter

### Requirement: Trivy inventory and unsupported manifests fail closed

Reconcile Trivy by `ecosystem:name@version` using authoritative Python/Rust environment metadata.
Unsupported root manifests MUST fail closed with deterministic text and JSON errors. Absent manifests are clean
only without required locks. Recognized manifests declaring dependencies with empty inventory fail closed.
Missing or failing Trivy and invalid JSON MUST fail closed.

#### Scenario: Bun and other unsupported manifests fail closed

- **WHEN** a project root contains `bun.lock`, `bun.lockb` or `package.json` without a supported JavaScript lockfile
- **THEN** the check exits non-zero and names each unsupported manifest instead of reporting a clean project; a
  `package.json` alongside a supported lockfile remains valid as a local identity source

#### Scenario: Absent manifests are clean but empty inventory is not false green

- **WHEN** a project without required locks has no recognized or unsupported manifests, or has a recognized manifest
  declaring no dependencies
- **THEN** the check exits zero with an explicit clean result; when a manifest declares dependencies but inventory is
  empty the check exits non-zero naming the manifest

### Requirement: Python environments fail with actionable prerequisites

Installed `.venv` dist-info MUST take precedence using PEP 639 `License-Expression`, `License` header/aliases
and mapped `License::` classifiers. Verified wheels MAY supplement absent uv versions only. Missing primary
`.venv` or unresolved locked dependency metadata MUST exit non-zero naming `uv sync`, not per-package exceptions.
Missing, unlisted or malformed license expressions remain `UNKNOWN` fail-closed.

#### Scenario: Installed Python dependencies pass or fail by metadata

- **WHEN** a Python project `.venv` contains dist-info metadata declaring MIT/Apache or GPL
- **THEN** MIT/Apache dependencies pass offline without exceptions and GPL is denied as `deny-strong`; missing metadata
  remains `UNKNOWN` even with cached MIT wheels

#### Scenario: Missing Python environment names the prerequisite

- **WHEN** a Python lockfile/manifest requires dependencies without a primary `.venv` site-packages directory
- **THEN** the check exits non-zero with an actionable `uv sync` message even if all wheels are cached

### Requirement: Rust environments fail with actionable prerequisites

When Rust manifests are present, metadata MUST come from cargo metadata/registry cache; missing metadata or crate cache
MUST exit non-zero naming `cargo fetch --locked`. Installed packages with missing, unlisted or malformed metadata remain
`UNKNOWN` fail-closed. Python and Rust metadata prerequisites are only exercised when the check runs in
`pre-push`/`full`, not in `fast` or commit hooks.

#### Scenario: Rust metadata and missing cache name the prerequisite

- **WHEN** a Rust manifest has cargo metadata/cache with MIT/Apache, GPL or missing metadata, or lacks cargo
  metadata/cache
- **THEN** MIT/Apache passes, GPL is denied as `deny-strong`, missing metadata remains `UNKNOWN`, and missing cache
  exits non-zero with an actionable `cargo fetch --locked` message

### Requirement: License check runs only in pre-push and full without a hook

`stacks/core/checks.toml` MUST declare `core.license-policy` as `dev:check-core-license-policy`
only in pre-push and full. There MUST be no staged license snippet or `core.license` check.

#### Scenario: Selected component generates a pre-push/full check

- **WHEN** a project syncs with license policy selected
- **THEN** its mapped check runs the verified pack with `licenses --project .` in pre-push and full only

### Requirement: License check stays required in full without a hook job

Gate validation MUST reject missing mappings or missing full membership for selected policy.
Exclusion removes its task and requirement. CI MAY invoke the same check. No license scan SHALL run in hooks.

#### Scenario: No license hook job exists

- **WHEN** policy is selected
- **THEN** neither the resolved jobs nor their templates scan licenses or staged manifests for licenses

#### Scenario: Gate validation preserves the license check in full

- **WHEN** a selected policy mapping or its full entry is absent
- **THEN** validation fails naming `core.license-policy` until corrected or explicitly excluded

### Requirement: License policy uses the existing permissive toolchain only

Trivy `0.77.0` (`trivy = "0.77.0"`, license `Apache-2.0`, backend `aqua:aquasecurity/trivy`) MUST remain the only
inventory scanner pin; no new tool pins, repositories or second scanner are added. Future DevBase tools MUST be
allow-tier/permissive, clean-install and binary-start tested, and recorded in both baselines before pinning;
non-permissive tools MUST be rejected. Policy checks and fixtures MUST run offline.

#### Scenario: Trivy pin stays unchanged

- **WHEN** toolchain metadata is inspected after this change
- **THEN** `trivy = "0.77.0"` (`Apache-2.0`, `aqua:aquasecurity/trivy`) is the only scanner pin and no new tool pin
  exists

#### Scenario: Future tools require permissive evidence

- **WHEN** a new DevBase tool is proposed for any pack or core
- **THEN** its license must be in the allow/permissive tier and clean-install/binary-start evidence recorded before
  pinning

### Requirement: License behavior is documented in both locales

License docs under `docs/en/` and `docs/ru/` with language-switch links MUST cover the pack boundary, standalone CLI,
MIT `LICENSE` scope, `[license.policy]` overrides/precedence, policy tiers, narrowed SPDX, Trivy generic inventory
(Node/Go/other lockfiles), Python/Rust adapters and prerequisites, Go `UNKNOWN` fail-closed, Bun fail-closed,
`pre-push`/`full` tiers and no hooks. Docs MUST remove stale claims that the check runs in `fast`, ships a hook or
supports Bun.

#### Scenario: Both locales describe the reworked pack and tiers

- **WHEN** a reader opens the license reference and how-to pages in either locale
- **THEN** they find equivalent descriptions of `packs/licenses/`, `pre-push`/`full` tiers, no hook, prerequisites,
  unsupported Bun manifests and the lack of new tool pins, linked to the counterpart locale

### Requirement: License evidence is recorded in both baselines

Both baselines MUST record exact commands, exit codes and durations for the pack tests, offline fixtures,
sync/check, gates, `task fast` (no license check), `task pre-push`/`full` (license check runs) and
`openspec validate --all`.

#### Scenario: Baseline records executed license evidence

- **WHEN** the change is verified before archive
- **THEN** both baseline pages record exact commands, exit codes and durations for allow, deny, unknown, exception
  and prerequisite fixtures plus the task gates, with no failed command hidden by a unit-test summary

### Requirement: Python inventory retains uv lock ownership

The license pack from the synced base revision MUST discover root and nested uv locks, reconcile Trivy targets
with their corresponding locks and evaluate every external locked name and version offline. Workspace members
sharing a lock MUST use the workspace environment. Each independent lock MUST use its own installed metadata.
Local identities and deduplication MUST be scoped to that lock. Text and JSON findings MUST identify the relative
lock path without changing policy exception identities.

#### Scenario: Independent scripts use a different version

- **WHEN** `uv.lock` pins `httpx@0.29.0` and two nested script locks pin `httpx@0.28.1`
- **THEN** each lock yields a separate finding and a denied license in either script fails the check

#### Scenario: A workspace is the only project

- **WHEN** a nested workspace has one lock and multiple local members and the repository has no root manifest
- **THEN** the pack checks external dependencies against the workspace environment once without requiring member
  environments

### Requirement: All platform versions require unambiguous Python evidence

The pack MUST match normalized Python names and exact versions for all uv variants, including entries absent from
Trivy or the host platform. It MUST retain installed extras in policy evaluation. Missing or ambiguous ownership
or metadata MUST fail closed with affected paths and remediation. The pack MUST NOT fetch metadata or accept a
sibling environment as evidence.

#### Scenario: A host environment covers one of two versions

- **WHEN** a lock contains two platform versions and only the host version is installed
- **THEN** the check names the lock, missing version and preparation steps until matching target metadata is present

#### Scenario: Conflicting installed evidence

- **WHEN** two environments of one owner disagree about the license for the same name and version
- **THEN** the check exits non-zero and names the owner and conflicting evidence

### Requirement: Cargo and pnpm inventories retain lock provenance

The synced pack MUST discover nested Cargo and pnpm locks, preserve relative lock paths in findings and keep
identical package identities from different locks separate. Cargo MUST use the owning workspace's offline metadata
or matching local registry evidence. pnpm MUST use Trivy and fail closed for absent inventory on a nonempty lock.

#### Scenario: Independent Rust workspaces

- **WHEN** the root and `server/Cargo.lock` reference different crate versions
- **THEN** each uses its own manifest and missing metadata names the affected workspace and cache prerequisite

#### Scenario: Independent pnpm projects

- **WHEN** Trivy reports MIT for one lock and no license for the same package in another
- **THEN** both findings identify their lock and the unknown license fails the check

### Requirement: Verified wheel evidence belongs to one uv lock

For an absent external version the synced base revision MUST accept only a complete nonempty set of wheels
under the owner's `.venv/devbase-wheels/<sha256>.whl`, verified against every `uv.lock` wheel SHA-256.
Each archive MUST provide one bounded top-level dist-info `METADATA` with matching normalized name, exact
version and consistent license evidence. Checks MUST run offline without extraction or execution and retain
Trivy reconciliation, lock attribution and policy decisions.

#### Scenario: Host lacks a platform variant

- **WHEN** the installed host version passes and both locked target wheels agree on MIT
- **THEN** the missing version passes under its own lock even if absent from Trivy

#### Scenario: Evidence is incomplete or ambiguous

- **WHEN** any required wheel is missing, linked outside its owner, corrupt, unpinned, mismatched, ambiguous,
  oversized in metadata or inconsistent with another wheel
- **THEN** the check fails with lock and package context even if a sibling has valid evidence

#### Scenario: Cached licenses still require approval

- **WHEN** the verified target license is GPL or unknown
- **THEN** the default policy denies it and reports the affected lock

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

### Requirement: Blue Oak permission is version-specific

The synced policy MUST allow exactly `BlueOak-1.0.0` in this family and document the obligation to include
the license text or a link when distributing copies or portions. All denial rules MUST remain in force.

#### Scenario: An unknown version or a denied conjunct

- **WHEN** a dependency declares `BlueOak-1.0.1` or `BlueOak-1.0.0 AND MPL-2.0`
- **THEN** the former remains unknown and the latter is denied

### Requirement: npm inventory belongs to each package-lock

The synced pack MUST reconcile root and nested `package-lock.json` external names and exact versions with
their own offline Trivy targets, including development and optional records. It MUST retain lock paths
in text and JSON, keep exception identities stable and fail closed on incomplete or ambiguous evidence.

#### Scenario: Identical graphs

- **WHEN** two locks contain the same dependency version
- **THEN** each yields its own finding and omission of either target fails with its path

#### Scenario: Linked workspace

- **WHEN** an unlicensed local workspace link coexists with external development and platform packages
- **THEN** the proven local member is excluded, external missing licenses stay unknown and denials still block

#### Scenario: Ambiguous ownership

- **WHEN** a link cannot be resolved safely or a local identity could hide an external package
- **THEN** the check fails with lock context

### Requirement: Python fallback grants require complete evidence

The synced pack MUST preserve explicit expressions and denials. It MAY resolve ambiguous legacy headers
using compatible metadata and complete grant text verified in the same distribution. Installed METADATA
and license files MUST match unique RECORD paths, SHA-256 and sizes. Cached evidence MUST stay within the
verified wheel and its unique metadata directory. Findings MUST identify the evidence source.

#### Scenario: Precise grants

- **WHEN** installed or locked wheel evidence proves PSF version 2 or a three-condition BSD grant
- **THEN** the result is PSF-2.0 or BSD-3-Clause, including BSD covering all code alongside partial Apache terms

#### Scenario: Unproven alternatives

- **WHEN** only unspecified BSD, a dual label, multiple classifiers, altered evidence or conflicting notices exist
- **THEN** no permissive grant or alternative is inferred and the default check fails

#### Scenario: Denial takes precedence

- **WHEN** a denied explicit expression accompanies a recognized permissive text
- **THEN** the default policy still denies the dependency

### Requirement: Required lock paths preserve complete discovery

The pack at the synced base revision MUST accept an optional `required_locks` under `[license.inventory]`.
When present it MUST be a nonempty array of unique canonical relative POSIX paths to discovered regular
`uv.lock`, `Cargo.lock`, `package-lock.json` or `pnpm-lock.yaml` files. Invalid paths, missing locks and an
empty aggregate inventory MUST fail. The pack MUST still evaluate every discovered lock under its own path.

#### Scenario: Required workspace disappears

- **WHEN** `app/uv.lock` is required and absent even if another lock supplies the same dependencies
- **THEN** the check fails naming `app/uv.lock`, including when no manifests remain

#### Scenario: Invalid path or empty inventory

- **WHEN** a path is `./uv.lock`, traverses a symlink or escapes the project, or the entire inventory is empty
- **THEN** the check exits non-zero

#### Scenario: Additional locks remain authoritative

- **WHEN** the root and a nested npm lock share a version and only the root lock is required
- **THEN** both findings identify their owners and a denied or unknown nested decision fails the check

### Requirement: Contradictory uv ownership fails closed

The synced pack MUST reject uv entries mixing registry and local source kinds before filtering local packages.

#### Scenario: Editable flag cannot hide registry evidence

- **WHEN** a uv package source contains both `registry` and `editable`
- **THEN** the check fails naming its lock even without required paths

### Requirement: Unicode approval is specific to the reviewed grant

The synced pack MUST allow exactly `Unicode-3.0` among Unicode identifiers by default, preserve project
denials and conjunctions, and document the notice and prior written authorization conditions in both locales.

#### Scenario: An allowed alternative still requires the Unicode grant

- **WHEN** a package declares `(MIT OR Apache-2.0) AND Unicode-3.0`
- **THEN** it passes by default and fails when the project denies `Unicode-3.0`

#### Scenario: No family-wide grant

- **WHEN** the default policy sees `Unicode-3.1` or `Unicode-3.0 AND MPL-2.0`
- **THEN** the former remains unknown and the latter is denied

### Requirement: Reviewed historical Cargo license spellings

Only the Cargo adapter at the synced revision MUST normalize whole `MIT/Apache-2.0`, `Apache-2.0/MIT`,
`Unlicense/MIT` and `BSD-3-Clause/MIT` pairs to SPDX alternatives, allowing spaces or tabs around `/`.
Other slash forms and other ecosystems MUST retain their previous semantics.

#### Scenario: Context and boundaries matter

- **WHEN** Cargo reports `Apache-2.0 / MIT`, `MIT/Unlicense` or `BSD-3-Clause/MIT AND MIT`
- **THEN** only the first becomes an alternative and the remaining two stay unknown

#### Scenario: Other ecosystems

- **WHEN** npm or Python reports `Unlicense/MIT`
- **THEN** the metadata stays unknown

### Requirement: Offline pnpm package terms

After exact project reconciliation the synced pack MAY fill missing terms only from verified
owner-local archives bound to the lock document, name, version and SHA-512 integrity. It MUST
preserve scope and source and evaluate the unchanged policy. Missing terms MUST remain UNKNOWN.

#### Scenario: Platform and manager

- **WHEN** an optional platform package declares MPL-2.0 and the manager declares MIT in verified archives
- **THEN** the project record is denied and the manager record is allowed separately

#### Scenario: Missing target

- **WHEN** an archive exists but Trivy omitted the project identity
- **THEN** inventory fails before supplementation

### Requirement: Bounded archive verification

The synced pack MUST verify compressed bytes before parsing without extraction or network access.
It MUST reject ambiguous pins, linked evidence, excessive sizes, unsafe entries, duplicate manifests,
conflicting terms and identity mismatches. Every entry MUST share one safe top-level directory.
The pack MUST use exactly one direct regular `package.json` in that directory and reject duplicate paths.

#### Scenario: npm directory conventions

- **WHEN** a verified archive uses `unist v2.0/package.json` with the exact locked name and version
- **THEN** the pack reports its terms and actual path without relying on the directory name for identity

#### Scenario: Nested manifests

- **WHEN** the archive contains only a nested dependency manifest or a second top-level directory
- **THEN** inventory fails without inferring the enclosing package's license

#### Scenario: Substitution

- **WHEN** an owner stages a different version or corrupt archive under the expected digest
- **THEN** the check fails with lock context

### Requirement: Required external evidence by owner

The synced base revision MUST require external inventory for each explicitly required lock.
Automatic discovery and unconfigured empty-lock semantics MUST remain unchanged.

#### Scenario: Populated sibling

- **WHEN** a listed lock is empty or local-only and another has external packages
- **THEN** the check fails naming each empty path in text and JSON

### Requirement: Verified colorama grant

The synced pack MUST recognize BSD-3-Clause for colorama 0.4.6 without License or License-Expression
only with the exact BSD classifier, declared LICENSE.txt and reviewed licenses/LICENSE.txt verified
by installed RECORD or a locked wheel hash.

#### Scenario: Four Windows dependencies

- **WHEN** four owners supply the reviewed evidence
- **THEN** each receives a separate BSD-3-Clause decision with proof

#### Scenario: Changed notice

- **WHEN** one grant is truncated or evidence conflicts
- **THEN** the recognition rule grants no license for that record

### Requirement: Distinct wheel failures

The synced pack MUST distinguish malformed wheel records, absent lock records and uncached files
for every unresolved version while retaining marker diagnostics.

#### Scenario: Unavailable targets

- **WHEN** one target lacks wheel records and another lacks cached files
- **THEN** both identities fail inventory with distinct reasons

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

### Requirement: Selected license task stays in pre-push and full in explicit gates

When `core.license-policy` is selected, gate validation MUST require its effective mapping target and any separately
scheduled `dev:check-core-license-policy` task to run in `pre-push` and `full` and not in `fast` for compact and explicit
declarations. A project wrapper MAY stand in for the generated task and is checked separately at execution.

#### Scenario: License mapping outside pre-push and full is rejected

- **WHEN** the selected license mapping is missing from `pre-push` or `full`, or appears in `fast`
- **THEN** validation fails naming `core.license-policy`, the mapped task and tiers before any task starts

#### Scenario: Separately scheduled license task is rejected in fast

- **WHEN** `dev:check-core-license-policy` is scheduled separately in `fast` or misses `pre-push`/`full`
- **THEN** validation fails naming `core.license-policy`, the generated task and tiers

#### Scenario: License wrapper in pre-push and full is accepted

- **WHEN** `core.license-policy` maps to a project wrapper present in `pre-push` and `full` and absent from `fast`
- **THEN** validation accepts the declaration and the wrapper may invoke the generated check at execution

### Requirement: Reserved UNKNOWN marker is rejected in allow configuration

The pack MUST reject the reserved `UNKNOWN` license marker, exactly after trimming whitespace, in
`[license.policy] allow` and in the `allow` array of a supplied policy table. Rejection MUST fail closed with the
invalid field named before any inventory scan in legacy and `mit-v1`/preview modes.

#### Scenario: Project allow contains the reserved marker

- **WHEN** `.devbase/config.toml` has `allow = ["UNKNOWN"]` or a whitespace-padded variant such as `" UNKNOWN "`
- **THEN** the CLI exits non-zero naming `license.policy.allow` before scanning inventory, in text and JSON output
  and in both legacy and `mit-v1`/preview modes, without reporting a clean policy result

#### Scenario: Custom policy table allow contains the reserved marker

- **WHEN** a `--policy` table with `schema_version = 1` has `UNKNOWN` or a whitespace-padded variant in `allow`
- **THEN** the CLI exits non-zero naming the `allow` field before scanning inventory while valid additional
  identifiers in the same table remain accepted without changing the schema

#### Scenario: Explicit exceptions and precedence remain intact

- **WHEN** missing, malformed or unlisted metadata is evaluated with no allow marker and a matching per-package
  exception containing `UNKNOWN` and a non-empty reason, or with project deny containing the same token
- **THEN** the result remains `UNKNOWN` without an exception, `EXCEPTION` with the reason for a matching
  exception, and `DENIED` when project deny applies; reviewed additional IDs and AND/OR/WITH decisions and
  legacy JSON v1 output remain unchanged
