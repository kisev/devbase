# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
