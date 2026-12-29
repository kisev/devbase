# Spec Delta

## MODIFIED Requirements

### Requirement: Offline Tauri bootstrap tests cover rendering markers fixtures and agent inheritance

DevBase MUST run `tests/test_bootstrap_tauri.py` offline with pytest and standard-library
YAML structural checks and no environment-dependent skips. It MUST verify template files and metadata, placeholders and
secrets, deterministic rendering, Tauri 2 markers, package/lock pins and Node/npm defaults, no Rune/Electron/icon
placeholders, Rust/TypeScript/CI markers, README quick-start sync order, offline fixtures and core+Rust agent inheritance.

#### Scenario: Suite stays standard-library and offline-only

- **WHEN** `tests/test_bootstrap_tauri.py` and its test environment are inspected
- **THEN** pytest exercises standard-library rendering and YAML structural checks without optional `yq` skips,
  requires no network installs, uses unreachable proxies, creates no secrets, and covers package/lock pins, Node/npm
  defaults, no binary icon placeholders and schema v3 provenance

#### Scenario: Test suite renders and checks the template offline

- **WHEN** `uv run --locked --offline pytest tests/test_bootstrap_tauri.py` runs with no network
- **THEN** all tests pass, covering template files and `.bootstrap.toml` metadata, allowed/rendered placeholders,
  secret patterns, deterministic render snapshots, quick-start command order and offline initial source sync,
  Tauri/package/config JSON/TOML/YAML structural markers, CI checks/pins/managed workflows, no
  Rune/Electron/Bun defaults, isolated sync/check/gates/dry-run fixture and agent inheritance without npm/cargo network
  operations

#### Scenario: Placeholder secret or stale-contract regression fails the tests

- **WHEN** a template file contains an unknown/unresolved placeholder, secret pattern, Rune implementation marker,
  Electron dependency, Bun default, `spdx` requirement, legacy schema v2 expectation, license-policy in `fast`/hook, a
  missing CI/gate mapping, missing quick-start initial source sync or stale `greeting command`/placeholder-icon/
  JavaScriptCore wording
- **THEN** `tests/test_bootstrap_tauri.py` fails non-zero naming the offending file/assertion
