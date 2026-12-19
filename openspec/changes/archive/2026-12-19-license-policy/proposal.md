# Change: License policy pack and default MIT project license

## Why

Projects created with DevBase should start with a clear permissive license, and dependency licenses should be checked
against a predictable policy instead of being discovered late during release review. The earlier license-policy draft
put SPDX evaluation, lockfile metadata handling, Trivy invocation and license configuration validation directly into
the core sync/check script, added a heavy license task to `fast`, wired a pre-commit hook, and treated Bun lockfiles as
supported before the inventory path was verified.

The approved architectural rework keeps the core engine generic and moves all license domain logic into a standalone
pack under `packs/licenses/`. The same rework narrows the evaluator contract, moves the policy check to `pre-push` and
`full` only, removes the hook, keeps Bun fail-closed in this change, and makes the pack independently testable without
adding repositories or tool pins.

## What Changes

- **Self-contained license pack**: move SPDX evaluation/classification, Python `.venv` dist-info metadata, Rust cargo
  metadata/registry-cache metadata, Trivy generic offline lockfile inventory reconciliation (including Node lockfiles,
  Go manifests and other Trivy-supported lockfiles), policy configuration and overrides into `packs/licenses/`: a
  standalone standard-library CLI `packs/licenses/license_policy.py`, canonical `packs/licenses/license-policy.toml`,
  `packs/licenses/LICENSE.tmpl`, `packs/licenses/README.md`, and independent `tests/test_pack_license.py`. No new
  repositories are created.
- **Generic core engine**: `scripts/devbase.py` remains a generic sync/check/manifest/components/gates/render tool with
  no license imports, SPDX parsing, Trivy, `.venv`, cargo, Bun or license schema validation. Generic
  `@@CONFIG:<dotted.path>@@` placeholders render project configuration values into templates.
- **Thin license components**: `core.license` is a light artifact-only component that materializes the fixed MIT
  `LICENSE` from the pack template. `core.license-policy` is a thin catalog descriptor whose synced artifacts come from
  `packs/licenses/` and whose generated check invokes
  `python3 .devbase/packs/licenses/license_policy.py licenses --project .`. The check is declared in
  `stacks/core/checks.toml` for `pre-push` and `full` only, never `fast`; no pre-commit hook snippet is shipped.
- **Narrowed offline evaluator**: retain a standard-library evaluator plus Trivy `0.77.0` generic offline lockfile
  inventory (Node lockfiles, Go manifests `go.mod`/`go.sum` and other Trivy-supported lockfiles); specialize metadata
  adapters only for Python `.venv` dist-info and Rust cargo metadata/registry cache. Go and other Trivy ecosystems
  without license metadata fail closed as `UNKNOWN`. The contract covers SPDX `AND`/`OR`/`WITH`/parentheses over
  configured IDs, canonical allow/deny-strong/deny-weak/unknown tiers, and fail-closed unknown handling. Project `deny`
  wins over allow and exceptions; project `allow` never overrides canonical deny tiers; a required-reason per-package
  exception matching an exact SPDX ID, leaf ID, normalized full compound SPDX expression or `UNKNOWN` may override
  canonical deny/unknown unless project `deny` applies. Bun manifests (`bun.lock`, `bun.lockb`, and `package.json`
  without a supported JavaScript lockfile) remain unsupported and fail closed in this change.
- **Configuration scope**: `[license]` in `.devbase/config.toml` provides `copyright_holder` and `copyright_year` for
  generic template placeholders. Core does not validate `license.spdx`; the MIT template is fixed.
  `[license.policy]` allow/deny/exceptions are read and validated by the pack from `.devbase/config.toml`; project
  deny wins, project allow cannot override canonical deny tiers, and only per-package exceptions override canonical
  deny/unknown while remaining subject to project deny.
- **Tiers and readiness**: missing `.venv` or cargo metadata produces explicit `uv sync`/`cargo fetch --locked`
  prerequisite errors only when the check runs in `pre-push` or `full`. Absent manifests are clean; recognized
  manifests that declare dependencies but yield an empty inventory fail closed instead of producing a false green.
- **Foundation deltas and archive order**: prepare MODIFIED delta specs for the foundation capabilities `profiles`,
  `sync`, `gates` and `governance` against the foundation requirements. Foundation archives first, then this change
  validates and archives; follow-up optional packs remain separate changes.

## Out of Scope

- No new repositories, no separate license repository and no new tool pins; Trivy `0.77.0` remains the existing
  Apache-2.0 inventory scanner.
- No Bun lockfile support in this change: `bun.lock`, `bun.lockb` and `package.json` without a supported JavaScript
  lockfile fail closed as unsupported. Bun inventory can be proposed as a later verified change.
- No online license lookups, network fetches in hooks/checks, generic SPDX lawyer-style parser beyond the configured
  expression subset, SBOM publication, vulnerability scanning or notice-file bundle generation.
- No license check in `pre-commit` or `fast`, and no automatic relicensing or overwriting of unmanaged existing
  `LICENSE` files.
- No Go/TypeScript/Python/Rust test-tool packs, CI pack, security pack, VitePress docs-site, bootstrap/Tauri or
  `npx skills` work; those follow license-policy and base-source as separate optional packs/changes, not core.
- No code, docs, tests, configuration or generated files are changed in this OpenSpec authoring step; implementation
  is planned in `tasks.md`.

## Capabilities

### New Capabilities

- `licenses`: self-contained license pack, fixed MIT project license artifact, narrowed offline dependency policy,
  explicit overrides, component/check integration on `pre-push`/`full`, and documented evidence.

### Modified Capabilities

- `profiles`: the `core` preset gains non-mandatory `core.license` and `core.license-policy` components and their
  executable check contract.
- `sync`: `LICENSE` and selected pack files under `.devbase/packs/licenses/` are managed destinations, and pack files
  are included in the content fingerprint.
- `gates`: the license policy check is a required selected-component check in `pre-push` and `full`, never `fast`, and
  has no `pre-commit` hook snippet.
- `governance`: records pack boundary/readiness/order rules and the permissive toolchain admission rule.

## Impact

- New pack: `packs/licenses/license_policy.py`, `packs/licenses/license-policy.toml`,
  `packs/licenses/LICENSE.tmpl`, `packs/licenses/README.md`, `tests/test_pack_license.py`.
- Core integration files: `scripts/devbase.py`, `stacks/core/components/core.license.toml`,
  `stacks/core/components/core.license-policy.toml`, `stacks/core/checks.toml`, removal of
  `templates/hooks/core.license-policy.yml` and the old in-core license files, resynced `.devbase/` dogfooding files,
  and updated shared tests.
- Bilingual documentation and baseline pages are updated to describe the pack boundary, `pre-push`/`full` tiers,
  no hook, prerequisites, unsupported Bun behavior and no new pins. No consuming repository is modified here.
