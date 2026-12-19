# Design

## Context

DevBase composes projects from declarative profiles and components, materializes managed files through a generic
standard-library `scripts/devbase.py`, generates component checks into `.devbase/taskfile.yml`, expands per-component
hook snippets, validates gate mappings into `fast`/`pre-push`/`full`, and records content-based provenance in
`.devbase/manifest.json`. The license-policy draft mixed domain logic into that engine, placed a heavy scan in `fast`,
shipped a manifest hook, and claimed Bun support before verifying offline inventory. The approved rework isolates the
license domain in a pack, keeps core generic, narrows the evaluator, firms up tiers and prerequisites, and removes
unsupported Bun claims.

## Decisions

### D1. License domain lives in a standalone pack

All license domain logic MUST live in `packs/licenses/`:

- `packs/licenses/license_policy.py` — standalone standard-library CLI supporting
  `license_policy.py licenses --project DIR` and `--format text|json`. It evaluates the policy, reads project
  `[license.policy]` overrides from `.devbase/config.toml`, invokes Trivy offline, reads local Python/Rust metadata and
  writes no project files.
- `packs/licenses/license-policy.toml` — canonical tier table and configured SPDX IDs/expressions, schema
  `schema_version = 1`.
- `packs/licenses/LICENSE.tmpl` — fixed MIT license template using generic
  `@@CONFIG:license.copyright_holder@@` and `@@CONFIG:license.copyright_year@@` placeholders.
- `packs/licenses/README.md` — pack usage, adapters, prerequisites, overrides and limitations.
- `tests/test_pack_license.py` — independent offline policy, adapter and CLI tests.

The pack has no imports from `scripts/devbase.py` or the rest of DevBase, no new repository is created, and its
canonical files are copied into consuming projects under `.devbase/packs/licenses/` as managed destinations.

Core `scripts/devbase.py` stays generic: sync/check/manifest/components/gates/render. It MUST NOT contain license
imports or branches, SPDX parsing, Trivy invocation, `.venv`/cargo/Bun discovery, license evaluators or `[license]`
schema validation. It supports generic `@@CONFIG:<dotted.path>@@` placeholders so any template can reference a config
value by dotted path without knowing its schema. `core.license` and `core.license-policy` are thin catalog
descriptors: artifacts point at pack files, and the generated `core.license-policy` task runs
`python3 .devbase/packs/licenses/license_policy.py licenses --project .`.

Rejected alternatives:

- **Keep license logic in `scripts/devbase.py`**: couples core release cadence to domain evaluation, bloats the
  generic engine and makes independent pack testing impossible. Rejected.
- **Separate license repository or second binary**: adds distribution, version skew and another install surface. A
  single in-repo pack with a standard-library CLI preserves offline use and one source of truth. Rejected.
- **Core `${...}`/Jinja-like generic template language**: too broad and harder to audit. A single dotted-path
  placeholder token is enough for `LICENSE.tmpl` and future packs.

### D2. Narrowed standard-library evaluator plus Trivy 0.77.0 inventory

Retain the already-pinned `trivy = "0.77.0"` (`Apache-2.0`, upstream mise backend `aqua:aquasecurity/trivy`) as the
only inventory scanner for generic offline lockfile inventory, including Node lockfiles, Go manifests (`go.mod`/`go.sum`)
and other Trivy-supported lockfiles. Trivy runs offline with `--scanners license`, `--offline-scan`,
`--skip-db-update`, `--skip-check-update`, `--skip-version-check`, `--format json` and a temporary `--cache-dir`;
DevBase evaluates the JSON report itself because Trivy's exit code treats permissive notices as failures and
`--ignored-licenses` cannot express fail-closed unknown, tier, expression or per-package exception semantics.

The evaluator contract is deliberately narrow:

- parse SPDX expressions containing `AND`, `OR`, `WITH` and parentheses over configured IDs/expressions;
- normalize whitespace and parentheses; `AND` requires every branch allowed, `OR` requires at least one allowed
  branch, `WITH` matches the exact configured token;
- classify leaves into `allow`, `deny-strong`, `deny-weak` or fail-closed `unknown`; missing, malformed or unlisted
  values are `UNKNOWN`;
- apply policy precedence: project `deny` wins over allow and exceptions; a required-reason per-package exception may
  override canonical `deny-strong`, `deny-weak` or `unknown` for its matching package/license pair; canonical and
  project allow extend allowed IDs/expressions but project `allow` MUST NEVER override canonical deny tiers; exceptions
  never override a project `deny`;
- match exception `license` against an exact SPDX ID, an applicable leaf ID, a full compound SPDX expression after
  whitespace normalization, or `UNKNOWN`;
- treat multiple Trivy license tokens for one package as an `OR` expression.

No generic SPDX parser beyond this configured subset is promised. Any malformed or unsupported expression becomes
`UNKNOWN` and fails closed.

Rejected alternatives:

- **Anchore Grant and/or Syft**: both are Apache-2.0, but Grant is not in the aqua/mise registry and Grant/Syft adds
  another large binary (or two) while still lacking Python/Rust license metadata from lockfiles alone. Rejected.
- **`cargo-deny`, `pip-licenses`, `license-checker-rseidelsohn`, `go-licenses`**: per-ecosystem tool sprawl,
  inconsistent lockfile versus installed-environment metadata and a second policy engine; they cannot provide one
  fail-closed cross-ecosystem result. Rejected.
- **Trivy exit code or `--ignored-licenses` as policy**: cannot express tier precedence, fail-closed unknown,
  per-package exceptions or deterministic reporting. Rejected.
- **Network license lookup or a home-grown lockfile parser**: network breaks offline hooks/tests; parsing lockfiles
  still cannot recover license IDs absent for Python/Rust. Rejected.

### D3. Offline adapters, unsupported manifests and fail-closed behavior

Specialized metadata adapters are limited to Python `.venv` dist-info and Rust cargo metadata/registry cache in this
change. All other recognized lockfile ecosystems use Trivy `0.77.0` generic offline lockfile inventory:

- **Trivy generic lockfile inventory**: Trivy `0.77.0` performs offline JSON inventory for Node lockfiles (`package-lock.json`,
  `npm-shrinkwrap.json`, `pnpm-lock.yaml`, `yarn.lock`), Go manifests (`go.mod`/`go.sum`) and other Trivy-supported
  lockfiles. Packages with missing/unlisted license metadata fail closed as `UNKNOWN`; local/root project package
  identities are filtered. `package.json` is allowed only alongside a supported JavaScript lockfile and is not itself a
  dependency inventory source. Go has no specialized metadata adapter; Go packages depend on Trivy inventory and fail
  closed as `UNKNOWN` when metadata is absent.
- **Python `.venv` dist-info**: when a Python manifest exists (`uv.lock`, `poetry.lock`, `Pipfile.lock`,
  `requirements*.txt`, `pyproject.toml`), read `*.dist-info/METADATA` from `.venv/lib/python*/site-packages` or
  `.venv/Lib/site-packages`, normalize PEP 503 names, resolve license precedence from PEP 639 `License-Expression` to
  `License` header/known aliases to mapped `License::` classifiers. Environment metadata is authoritative for Python
  identities and reconciles with Trivy inventory by `ecosystem:name@version`.
- **Rust cargo metadata/registry cache**: when `Cargo.toml`/`Cargo.lock` exists, read `cargo metadata --offline`
  and/or `$CARGO_HOME/registry/src/*/<name>-<version>/Cargo.toml` license/license-file metadata; skip local
  workspace/path crates and local Cargo.lock entries without `source`; environment metadata is authoritative for Rust
  identities.

Prerequisites are explicit and actionable only when the check actually runs (`pre-push`/`full`): a missing Python
environment or uninstalled locked dependency names `uv sync`, and missing Rust metadata/crate cache names
`cargo fetch --locked`; they are not turned into per-package exceptions. Go and other Trivy inventory ecosystems have
no specialized metadata prerequisite and fail closed as `UNKNOWN` when Trivy supplies no license metadata. Absent
dependency manifests are clean; a recognized manifest that declares dependencies but yields an empty inventory fails
closed and is never a false green; Trivy missing/failing/invalid JSON fails closed. Unsupported manifests fail closed
before scanning. In this change `bun.lock`, `bun.lockb`, and `package.json` without `package-lock.json`/
`npm-shrinkwrap.json`/`pnpm-lock.yaml`/`yarn.lock` are unsupported, together with the existing unsupported manifest
list. Bun support is deferred to a later verified change.

### D4. License components, tiers and hooks

- `core.license` is a light artifact-only component: `LICENSE` is rendered from `packs/licenses/LICENSE.tmpl`, uses
  generic `@@CONFIG:license.copyright_holder@@`/`@@CONFIG:license.copyright_year@@` placeholders, and has no check.
  Core has no `license.spdx` validation; the template is fixed MIT. Existing unmanaged `LICENSE` conflicts are still
  protected by generic sync behavior; projects may exclude `core.license` or resolve overwrite explicitly.
- `core.license-policy` is a thin descriptor component: no artifact beyond synced pack files and no hook snippet. Its
  check is declared in `stacks/core/checks.toml` with tiers `["pre-push", "full"]` only, key `core.license-policy`,
  generated task `dev:check-core-license-policy`, command
  `python3 .devbase/packs/licenses/license_policy.py licenses --project .`.
- The license policy check MUST NOT be in `fast`, and `templates/hooks/core.license-policy.yml` MUST be deleted; no
  commit hook invokes the license scan. A security CI stage may invoke the same `dev:check-core-license-policy` task
  later without defining a second policy path.
- `[license]` config scope is `copyright_holder` and `copyright_year` consumed through generic placeholders.
  `[license.policy]` allow/deny/`[[license.policy.exceptions]]` are read and validated by the pack from
  `.devbase/config.toml`; core does not validate their schema. Project `deny` wins over allow and exceptions; project
  `allow` never overrides canonical deny tiers; only a per-package exception (exact ID, leaf ID, normalized full
  compound SPDX expression, or `UNKNOWN`) overrides canonical deny/unknown, and never a project `deny`.
- Gate mapping remains generic: selecting `core.license-policy` requires the `[profile_checks]` mapping
  `"core.license-policy" = "dev:check-core-license-policy"` with the mapped task in `full`; excluding the component
  removes the task and gate requirement. `full` remains the merge gate.

### D5. Toolchain and baseline evidence

No new tool pins are added; Trivy `0.77.0` remains `trivy = "0.77.0"` (`Apache-2.0`, upstream
`aqua:aquasecurity/trivy`). Future DevBase tool additions must be allow-tier/permissive, clean-install and
binary-start verified, and recorded in both baselines before pinning. Baseline evidence records exact commands, exit
codes and durations for pack tests, Node/Python/Rust allow/deny/unknown/exception/prerequisite fixtures, unsupported
Bun fail-closed, absent manifests clean, empty inventory fail-closed, sync/check, gates, `task fast` (no license
check), `task pre-push`/`full` (license check runs), docs checks and `openspec validate --all`.

### D6. Archive order and following changes

Foundation specs currently live in `openspec/changes/devbase-foundation/specs/`, not in `openspec/specs/`; MODIFIED
delta specs cannot validate against absent archived base requirements. Archive order is: foundation first, then
license-policy validates and archives, then base-source validates and archives. Follow-up optional packs
(Go/TypeScript/Python/Rust test tools, CI, security, VitePress docs-site, bootstrap, Tauri, `npx skills`) happen after
license-policy and base-source as separate optional packs/changes, not in core.

## Risks and mitigations

- **False green on missing environments**: Python/Rust prerequisites fail explicitly with `uv sync` and
  `cargo fetch --locked`; declared-but-empty inventory fails closed; absent manifests are the only clean
  no-inventory path.
- **Core-engine license creep**: pack boundary tests assert `scripts/devbase.py` has no license imports/keywords or
  schema branches and generic placeholders carry all config rendering.
- **Heavy scan slows inner loop**: check is only in `pre-push`/`full`; `fast` and commit hooks stay lightweight.
- **Unsupported Bun treated as clean**: `bun.lock`, `bun.lockb` and lockfile-less `package.json` explicitly fail closed
  with deterministic text/JSON errors; no Bun-supported claim remains in artifacts.
- **Gate weakening during rework**: `full` still requires the mapped selected license check; gate tests reject missing
  mapping or task missing from `full`, while `fast` intentionally omits the heavy scan.
