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

Core MUST support generic `@@CONFIG:<dotted.path>@@` placeholders without knowing their schema. Components
`core.license` and `core.license-policy` MUST be thin catalog descriptors whose artifacts point at pack files; the
generated check command MUST be `python3 .devbase/packs/licenses/license_policy.py licenses --project .`. No new
repository is created.

#### Scenario: Generic config placeholders render LICENSE

- **WHEN** `LICENSE.tmpl` references `@@CONFIG:license.copyright_holder@@` and `@@CONFIG:license.copyright_year@@`
- **THEN** the generic renderer reads those dotted config paths from `.devbase/config.toml` without validating a
  license schema, and core performs no `license.spdx` validation

#### Scenario: Thin component descriptors point to pack files

- **WHEN** a project selects `core.license` or `core.license-policy`
- **THEN** sync materializes `LICENSE` and the selected pack files under `.devbase/packs/licenses/` from the pack
  artifacts without core importing the pack, and the generated task invokes the synced standalone CLI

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

`core.license-policy` MUST be a non-mandatory, check-only component in the `core` preset whose pack evaluates
third-party dependency licenses locally and offline against `packs/licenses/license-policy.toml`. The policy MUST allow
the configured permissive/public-domain IDs, MUST reject strong and weak copyleft licenses by default, and MUST fail
closed for missing, malformed or unlisted expressions.

#### Scenario: Permissive dependency is allowed

- **WHEN** a supported inventory reports a dependency under an allow-tier license such as `MIT`, `Apache-2.0`,
  `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `0BSD`, `Zlib`, `Unlicense` or `CC0-1.0`
- **THEN** the policy check exits zero and reports the dependency as allowed

#### Scenario: Strong copyleft is rejected

- **WHEN** a dependency reports a `deny-strong` license such as `GPL-3.0-only`, `AGPL-3.0-only` or `SSPL-1.0`
- **THEN** the policy check exits non-zero and reports the package, license expression and `deny-strong`
  classification

#### Scenario: Weak copyleft is rejected by default

- **WHEN** a dependency reports a `deny-weak` license such as `LGPL-3.0-only`, `MPL-2.0`, `EPL-2.0` or `EUPL-1.2`
- **THEN** the policy check exits non-zero unless an explicit package/license exception exists and reports the
  weak-copyleft classification

#### Scenario: Unknown or unlisted license fails closed

- **WHEN** a dependency has no license metadata, an unparseable expression or a license not in the configured tables
- **THEN** the check exits non-zero and reports the package as `UNKNOWN`; no unknown finding is silently ignored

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

Environment metadata MUST reconcile with Trivy inventory by `ecosystem:name@version`, with Python/Rust environment
metadata authoritative. Unsupported root manifests MUST fail closed with deterministic text and JSON errors;
`bun.lock`, `bun.lockb` and `package.json` without a supported JavaScript lockfile are unsupported. Absent manifests
are clean; recognized manifests declaring dependencies with empty inventory fail closed. Trivy missing, failing or
invalid JSON fails closed.

#### Scenario: Bun and other unsupported manifests fail closed

- **WHEN** a project root contains `bun.lock`, `bun.lockb` or `package.json` without a supported JavaScript lockfile
- **THEN** the check exits non-zero and names each unsupported manifest instead of reporting a clean project; a
  `package.json` alongside a supported lockfile remains valid as a local identity source

#### Scenario: Absent manifests are clean but empty inventory is not false green

- **WHEN** a project has no recognized or unsupported manifests, or has a recognized manifest declaring no dependencies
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

`core.license-policy` MUST declare its executable check in `stacks/core/checks.toml` with tiers `["pre-push", "full"]`
only, key `core.license-policy` and generated task `dev:check-core-license-policy`. It MUST NOT appear in `fast`, MUST
NOT ship a `pre-commit` hook snippet, and `templates/hooks/core.license-policy.yml` MUST be absent/deleted.
`core.license` has no check.

#### Scenario: Selected component generates a pre-push/full check

- **WHEN** `core.license-policy` is selected and `dev:sync` runs
- **THEN** `.devbase/taskfile.yml` contains `dev:check-core-license-policy` invoking
  `python3 .devbase/packs/licenses/license_policy.py licenses --project .`, gates map it in `[profile_checks]` and
  `full`, and `fast` does not contain the license policy task

### Requirement: License check stays required in full without a hook job

Gate validation MUST require the mapped task to appear in `full` when the component is selected and MUST reject
mappings that omit it; excluding the component removes the task and gate requirement. A later security CI stage MAY
invoke the same task without changing the policy path. No `license-policy` hook job or manifest-stage license scan may
exist in the lefthook fragment or templates.

#### Scenario: No license hook job exists

- **WHEN** DevBase or a consuming project renders `.devbase/lefthook.yml` with `core.license-policy` selected
- **THEN** no `license-policy` hook job or manifest-stage license scan exists in the lefthook fragment or templates

#### Scenario: Gate validation preserves the license check in full

- **WHEN** `.devbase/gates.toml` omits `core.license-policy` from `[profile_checks]` or maps it to a task absent from
  `full`
- **THEN** gate validation fails non-zero and names `core.license-policy`; excluding the component removes the
  requirement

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
