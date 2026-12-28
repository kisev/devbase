# License policy

**Language:** English | [Русский](../../ru/reference/license-policy.md)

DevBase defaults new projects using the `core` preset to an MIT project license through `core.license`, and checks
third-party dependency licenses offline through `core.license-policy`. The license domain lives in the separate pack
`packs/licenses/`, not in core: the pack owns the standalone standard-library CLI `license_policy.py`, the canonical
tier table `license-policy.toml` and the `LICENSE.tmpl` template. Core contains no license-specific logic and renders
only generic `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml`; Trivy `0.77.0` is the only inventory scanner
and the license pack adds no new tool pin.

## Opt-in MIT compatibility

Without `[license.compatibility]` all tier decisions, exceptions and JSON v1 below stay unchanged.
For a reviewed MIT project use the verified pack from the synced revision. Preparation is read-only,
works before `dist/` exists and **always exits 1**. It reports the recognized grant, grouped gaps,
per-use guidance and candidate review pins. JSON v2 includes the input snapshot. Preparation never
approves a delivery. An incomplete inventory blocks the check even if the license is recognized.

Mixed projects can run preparation directly with their existing layout. JSON `owners` reports counts,
metadata sources and observed roles by lock. `groups` and `gaps` identify the evidence to collect.
Python and Cargo inventories do not establish inclusion in a release. Compare installed wheels and
native libraries with deployment records, or target-specific link records with binaries. An unsupported
delivery remains `REVIEW_REQUIRED`, without asking the project to adopt the example layout.

```bash
python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project . --prepare
```

The automatic path covers one source-copy delivery and a private npm check. Prepare the existing
flat npm v3 development tree with original SHA-512 archives in the npm cache (`NPM_CONFIG_CACHE`
or `~/.npm`). Keep the original license files. Use `scripts.check` with direct bin commands joined
by `&&`. Capture a successful private run before preparation:

```bash
mkdir -p compliance
npm --offline run check > compliance/tool.log
```

Run only reviewed scripts. Keep logs free of sensitive data. The pack reads the command transcript,
walks tool dependencies, checks installed bytes against original archives and derives the inventory map.
It never runs project scripts. Verify the execution boundary, first-party ownership of `src/`, absence
of services or other outputs, and complete target list independently. A transcript or digest alone
cannot establish these facts. Optional npm OS/CPU exclusions must cover every reviewed target.
All locks, including excluded variants, remain in scope. `devDependency` alone proves nothing.
For a nested private npm owner, run the check from that owner's directory with its own `node_modules`
and `compliance/tool.log`. Automatic shipment rules cover root components only. A conflicting source
SPDX declaration or nested license requires review. Executables require separately approved source
and binary digests in `compliance/binaries.json` bound to `review_sha256`, in addition to build records.
Required unknown grants block either order of an AND expression.

In the consumer's OpenSpec change review the generated `[license.compatibility]` table before adding
it to `.devbase/config.toml`. Use `mode = "mit-v1"`, `project_license = "MIT"`, the actual
`license_sha256`, `review_sha256` and `targets` from preparation. Set the intended npm OS-CPU pairs
before preparing if the host differs. Sync explicitly. Re-review changed inputs, including target
expansion. To revert, review removal of the table and sync. No exception, allow entry or SPDX choice
can bypass project deny, unknown required grants or missing evidence.

Build once into a fresh `dist/`: copy the contents of `src/` unchanged and include root `LICENSE`.
Run the normal gate against that exact output and deliver only the checked bytes:

```bash
task --offline dev:check-core-license-policy
```

`NO_CONVEYANCE` records proven private use. `CONDITIONAL` before build does not prove delivery.
`SATISFIED` covers only verified duties. `REVIEW_REQUIRED` separates `missing_evidence` from
`unsupported_rule`. `ACTION_REQUIRED` identifies an established omission. `CONFLICT` requires
incompatible actual terms. `UNKNOWN` and `POLICY_BLOCKED` also block. Private LGPL-2.1-or-later
and LGPL-3.0-or-later checks preserve the exact grant. Shipment can require source, notices and
relinking. Review modified AGPL services for remote source offers even without transfer.
See the pack README for the narrow shipped component format. Transformed sites, native applications,
unmapped assets and unsupported graphs require review. Neither pilot is certified by this example.

## Default MIT project license

`core.license` is a non-mandatory component in the `core` preset and is intentionally light and artifact-only. It
materializes `LICENSE` from the license pack template `packs/licenses/LICENSE.tmpl`, the canonical MIT license text with
one deterministic `Copyright (c) <year> <holder>` line. The template uses generic core config placeholders
(`@@CONFIG:license.copyright_holder@@` and `@@CONFIG:license.copyright_year@@`) resolved from the project-owned
`[license]` table in `.devbase/config.toml`.

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

- No `spdx` field is required or validated. Core has no license-specific schema validation (no non-empty/single-line
  holder check and no four-digit year check); the pack's `LICENSE.tmpl` artifact is the MIT license.
- `copyright_holder` is a scalar value substituted through the generic `@@CONFIG:license.copyright_holder@@` placeholder
  when `core.license` is effectively selected; keep the explicit value deterministic by convention.
- `copyright_year` is a scalar value substituted through `@@CONFIG:license.copyright_year@@`. Core does not validate a
  four-digit year, and the year is never inferred from the wall clock, git metadata or host identity.
- When `core.license` is selected, a missing config path or non-scalar value (for example missing
  `license.copyright_holder`/`license.copyright_year` or an array/table) fails generic placeholder rendering before any
  file is written and names the config path and placeholder; this fail-closed behavior applies to `sync` and `check`.
  When `core.license` is excluded, `LICENSE.tmpl` is not rendered and the fields may be omitted.

The rendered `LICENSE` is a managed destination recorded in `.devbase/manifest.json` and follows the normal drift and
conflict rules. An existing unmanaged `LICENSE` is never silently overwritten: sync reports `CONFLICT LICENSE` and
leaves it unchanged. Keep an existing project license by excluding `core.license` with
`exclude_components = ["core.license"]`, or review the file and run `task dev:sync -- --resolve overwrite` to adopt the
MIT artifact. A managed `LICENSE` edited locally conflicts like any other managed file; changing the holder or year in
`[license]` updates `LICENSE` on sync when the current file still matches the recorded manifest hash.

See [Manage drift](../how-to/manage-drift.md) for conflict resolution and [Configuration](config.md) for the
`[license]` schema and generic config placeholders.

## License pack and integration

The verified runtime keeps the following inputs outside the project:

- `packs/licenses/license_policy.py` — standalone standard-library Python CLI; the dependency license evaluator,
  inventory reconciliation and policy validation live here, not in `scripts/devbase.py`.
- `packs/licenses/license-policy.toml` — canonical policy tier table (schema version 1), part of the content
  fingerprint when selected.
- `packs/licenses/LICENSE.tmpl` — canonical MIT license artifact template rendered by the light `core.license`
  component using generic `@@CONFIG:<path>@@` placeholders.

`core.license-policy` is a non-mandatory component in the `core` preset. It materializes no project config artifact
beyond the selected pack files and provides:

- check `core.license-policy` in `stacks/core/checks.toml`, rendered as runtime task
  `dev:check-core-license-policy` with command
  `python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`
  in the `pre-push` and `full` tiers only.
  It is **not** part of `fast`;
- no `pre-commit` hook. Commits and `fast` remain independent of dependency license metadata and do not require Python
  `.venv` or Rust cargo cache state;
- required gate mapping under `[profile_checks]` as `"core.license-policy" = "dev:check-core-license-policy"` with
  `strict_tiers = true` in the check declaration: the mapped task and any separately scheduled
  `dev:check-core-license-policy` task must appear in `pre-push` and `full` and outside `fast`. A project wrapper may
  stand in for the generated task and must be verified by executing it (DevBase dogfooding places the generated task in
  required, `pre-push` and `full`, not `fast`).

Excluding `core.license-policy` removes its runtime task, pack requirement and gate requirement. It uses Trivy
`0.77.0` as a required tool when selected: `trivy` cannot be opted out with `overrides.excluded_tools` while
`core.license-policy` is selected, though the component itself can be excluded. Policy overrides live in the project's
`.devbase/config.toml` `[license.policy]` table and are read by the pack CLI; core validation does not interpret them.

## Canonical policy tiers

The canonical base table is `packs/licenses/license-policy.toml` (schema version 1), included in `base_fingerprint` as a
base input. Every dependency license is classified into one of these tiers; missing, unparseable or unlisted licenses
fail closed as `unknown`:

| Tier | Default action | Licenses |
| --- | --- | --- |
| `allow` | pass | `MIT`, `MIT-0`, `Apache-2.0`, `Apache-2.0 WITH LLVM-exception`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `0BSD`, `Zlib`, `Unlicense`, `CC0-1.0`, `BSL-1.0`, `BlueOak-1.0.0`, `Unicode-3.0`, `PSF-2.0`, `Python-2.0` |
| `deny-strong` | fail | `AGPL-1.0-only`, `AGPL-1.0-or-later`, `AGPL-3.0-only`, `AGPL-3.0-or-later`, `GPL-1.0-only`, `GPL-1.0-or-later`, `GPL-2.0-only`, `GPL-2.0-or-later`, `GPL-3.0-only`, `GPL-3.0-or-later`, `SSPL-1.0`, `OSL-3.0` |
| `deny-weak` | fail by default (explicit exception required) | `LGPL-2.0-only`, `LGPL-2.0-or-later`, `LGPL-2.1-only`, `LGPL-2.1-or-later`, `LGPL-3.0-only`, `LGPL-3.0-or-later`, `MPL-1.0`, `MPL-1.1`, `MPL-2.0`, `EPL-1.0`, `EPL-2.0`, `EUPL-1.1`, `EUPL-1.2`, `CDDL-1.0`, `CDDL-1.1`, `CPL-1.0` |
| `unknown` | fail closed | missing license metadata, non-SPDX/unparseable expression, or any ID/expression not listed above |

`CC0-1.0` is intentionally in the permissive/public-domain allow tier for data and assets; add it to project
`[license.policy] deny` for a stricter code-only policy.

`BlueOak-1.0.0` permits modification and distribution. When distributing copies or portions, include the
[license text](https://blueoakcouncil.org/license/1.0.0.md) or a link to it. Other versions remain unlisted.

Only [Unicode-3.0](https://spdx.org/licenses/Unicode-3.0.html) is approved in its family. Include the copyright
and permission notice with all copies of the data files or software, or in the accompanying documentation.
Outside that notice, using a copyright holder's name in advertising or promotion requires their prior written
authorization.

## SPDX expression evaluation

- `A AND B` is allowed only when every branch is allowed.
- `A OR B` is allowed when at least one branch is allowed; the report records the selected allowed branch.
- `A WITH exception` is evaluated as the exact expression token, for example `Apache-2.0 WITH LLVM-exception` is in the
  allow tier; unlisted combinations are `UNKNOWN`.
- Parentheses and whitespace are normalized. Multiple Trivy license tokens for one package are evaluated as an `OR`
  expression of parenthesized tokens.
- Malformed or unsupported expressions become `UNKNOWN` and fail closed.
- Project `[license.policy] deny` applies before allow and exceptions, so a project denial always wins. Per-package
  exceptions override canonical `deny-strong`, `deny-weak` and `unknown` for their exact package/license pair.

## Project overrides and exceptions

Projects tune policy in `.devbase/config.toml`; the license pack reads `[license.policy]` and never edits the canonical
policy table:

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = ["Unicode-DFS-2016"]
deny = ["CC0-1.0"]

[[license.policy.exceptions]]
package = "npm:example-package@1.2.3"
license = "GPL-3.0-only"
reason = "Approved legal exception for internal compatibility; review 2026-12-19"
```

- `[license.policy] allow` adds reviewed SPDX IDs or expressions to the project allow list while canonical deny and
  unknown rules remain intact. The reserved `UNKNOWN` marker, including whitespace-padded forms, is rejected before
  scanning in both project `allow` and a `--policy` table's `allow`; use a package-specific exception with a reason for
  unknown metadata.
- `[license.policy] deny` adds project-specific denials; project deny wins over allow and exceptions.
- `[[license.policy.exceptions]]` entries require non-empty `package`, `license` and `reason`. `package` is the
  inventory identity `ecosystem:name@version` (for example `npm:example-package@1.2.3`, `pypi:requests@2.32.3`,
  `cargo:serde@1.0.0`); a wildcard matches only when explicitly written with `*`, `?` or `[...]`. `license` matches the
  exact SPDX ID/expression or `UNKNOWN` (so an explicit `UNKNOWN` exception can cover missing/unlisted/malformed
  metadata); `reason` is required and reported with the exception finding.
- Invalid overrides (missing/blank fields, non-string entries, reserved `UNKNOWN` in `allow`, invalid config) are
  rejected by the license pack's validation with clear errors when the check runs in `pre-push`/`full`, not during
  sync; core `sync`/`check` do not validate `[license.policy]` shape or tiers. The invalid-policy result is fail-closed.
  Policy overrides and exceptions are project deviations and must be recorded in the project's OpenSpec change as
  described in [Governance](../explanation/governance.md).

A missing, unlisted or malformed license is reported as `UNKNOWN` with the package identity and expression; resolve it
by changing or upgrading the dependency to emit valid metadata, or by adding an explicit reviewed exception with a
`reason` as above. Choose and document overrides with the
[Choose license policy](../how-to/choose-license-policy.md) guide.

## Evaluator and scanner boundary

The license pack uses its own narrowed standard-library evaluator for tier classification, SPDX AND/OR/WITH semantics,
project overrides, exceptions and unknown fail-closed handling, combined with the already-pinned Trivy `0.77.0`
inventory. Trivy is Apache-2.0 licensed and remains the only scanner tool pin; the pack adds no new toolchain tool.
Trivy's `--exit-code` is not used as the policy result because it treats permissive notices as failures, and
`--ignored-licenses` cannot express fail-closed unknown handling or per-package exceptions with reasons.

Alternatives were evaluated and rejected for this boundary:

- **Anchore Grant and Grant+Syft** are permissively licensed but would add a second scanner (or two binaries) to the
  toolchain, duplicate the already-pinned Trivy inventory, and Grant has no aqua registry entry. They provide no
  license-policy feature required here that the narrow evaluator lacks.
- **Ecosystem-specific scanners** such as `cargo-deny` licenses, `pip-licenses`, `licensecheck`,
  `license-checker-rseidelsohn` and `go-licenses` add per-language tool sprawl, depend on inconsistent installed
  environment or lockfile inputs, and cannot be the single policy engine across profiles; Rust offline license checks
  also need a populated crate index/cache.
- **A generic standard-library lockfile scanner** would have to reimplement lockfile parsing and license
  classification for every ecosystem and still cannot recover license IDs absent from Python/Rust lockfiles.

## Offline inventory and prerequisites

The `licenses` command writes no project files and never uses the network. It checks canonical unsupported manifests
first, then evaluates recognized root manifests and nested `uv.lock`, `Cargo.lock`, `package-lock.json`
and `pnpm-lock.yaml` files.
Discovery skips `.git`, `.venv` and `node_modules` and does not follow directory symlinks. Each of these four lock
types has its own inventory even when there is no root manifest. Text findings include `lock=<relative path>` and
JSON findings include `lock`. Policy exceptions still match `ecosystem:name@version` across projects.

- **Independent projects and workspaces**: one uv or Cargo workspace shares its lock and environment or metadata.
  A second lock has a separate owner. The pack matches Trivy targets to lock paths and checks all external uv
  versions in each lock, including optional and platform-specific dependencies missing from a host install.
  Additional installed environments under `.venv/<target>` supplement the owner's primary `.venv`. Matching uses
  normalized names and exact versions. Conflicting metadata fails the check. Installed extras also undergo policy
  evaluation. The pack does not resolve markers.
- **Cached uv wheels**: only versions absent from the owner's installed environments can use
  `.venv/devbase-wheels/<sha256>.whl`. The primary site-packages directory is still required. Each wheel
  listed for that version must match its locked SHA-256. Links are rejected. The pack reads a single
  root `*.dist-info/METADATA` entry (stored or deflated, up to 1 MiB) without extraction or execution.
  Normalized names and exact versions must match the lock. All wheels must agree on the license expression.
  Incomplete evidence fails the check. Installed denials and `UNKNOWN` cannot be replaced by cached licenses.
  Missing versions show incoming dependency markers and resolution markers when available. `no locked wheels`
  requires target metadata or a lock correction. A missing cached file names the expected wheel. A contradictory
  edge alone cannot prove that a version is unreachable, so every unresolved version blocks the check.
- **pnpm**: the pack requests `--include-dev-deps` and compares Trivy with each generated v9 lock's `packages`
  and `snapshots` by name and version. Peer variants share an identity. Development, transitive and platform
  packages count even if unavailable on the host. A partial project inventory, ambiguous document or unsupported
  key fails with the lock path. An empty project needs no packages unless explicitly required.
  Trivy 0.77.0 supplies project licenses (`scope=project`) and omits the `packageManagerDependencies`
  document (`scope=package-manager`, `source=pnpm-lock`). After reconciliation, either scope can use
  [staged tarballs](../how-to/choose-license-policy.md) for missing terms (`source=pnpm-archive`).
  The pack checks the document's inline `resolution: {integrity: sha512-…}` against the compressed bytes
  before reading the matching name and version from a single regular `<root>/package.json`. All entries
  must share one top-level directory, for example `package` or `unist v2.0`. Duplicate paths fail and
  deeper manifests cannot supply the enclosing package's terms. The pack reads
  `license` or one legacy `licenses` entry with `type`. Absent terms remain `UNKNOWN`. Conflicting evidence,
  duplicate keys, links, unsafe paths and unsupported archive records fail inventory. Limits per archive:
  256 MiB compressed, 512 MiB expanded, 50,000 regular files and directories, 1 MiB manifest.
- **Node `package-lock.json` via Trivy**: Trivy `0.77.0` runs offline with `--scanners license`, `--offline-scan`,
  `--skip-db-update`, `--skip-check-update`, `--skip-version-check`, `--format json` and a temporary cache directory,
  reading `Results[].Class == "lang-pkgs"` package inventory and `Licenses` metadata. Node `package-lock.json` v2/v3
  license metadata comes from this inventory. Packages without license metadata become `UNKNOWN`.
  Each lock needs its own matching target for external names and versions, including development and optional
  platform packages (`--include-dev-deps`). Identical graphs still produce separate findings. A missing target
  or dependency fails with the affected path. Local roots and verified links to declared workspace members
  are excluded. Ambiguous links and collisions with external identities fail the check.
- **Python (`.venv` dist-info)**: when a Python manifest exists (`uv.lock`, `poetry.lock`, `Pipfile.lock`,
  `requirements*.txt`, `pyproject.toml`), license metadata is read offline from installed package `*.dist-info/METADATA`
  under `.venv/lib/python*/site-packages` or `.venv/Lib/site-packages`, with PEP 503 normalized package names. License
  resolution precedence is PEP 639 `License-Expression`, then the `License` header (SPDX ID/expression or documented
  aliases such as `MIT License` / `Apache License 2.0` or license text inference), then mapped `License::` trove
  classifiers. Multiple classifiers alone never imply `OR`. Missing evidence for locked/declared
  dependencies fails with an actionable prerequisite naming `uv sync` (run `uv sync` to install dependencies into
  `.venv`), not per-package exceptions. Installed packages with missing, unlisted or malformed metadata remain
  `UNKNOWN` and fail closed.
  Findings distinguish declaration headers, mapped classifiers and explicit bundled `License:` labels.
  A historical GPL reference or an AGPL compatibility clause cannot establish the package grant. Ambiguous
  bundles stay `UNKNOWN` even with a BSD classifier. Review bundled terms separately for installations and wheels.
  For `PSFL`, `Modified BSD License` and `Dual License`, the pack requires matching classifiers and a reviewed
  complete license text (SHA-256 after whitespace normalization). Installed `METADATA` and license bytes must
  match unique `RECORD` paths, sizes and SHA-256 digests. Wheel evidence comes from the same dist-info directory
  in the verified archive. The report identifies the proof. The reviewed PSF version 2 text yields `PSF-2.0`.
  Both reviewed BSD texts include non-endorsement and yield `BSD-3-Clause`. The mixed text explicitly covers
  all code under BSD and only some contributions under Apache. Unspecified BSD alone remains unresolved.
  For `colorama` 0.4.6 without `License` or `License-Expression`, `BSD-3-Clause` requires the BSD classifier,
  `License-File: LICENSE.txt` and the complete reviewed `licenses/LICENSE.txt` verified through RECORD or
  a locked wheel. If wheel records are malformed, restore `uv.lock`. If none exist, review target resolution
  with the owner. For an uncached wheel, stage every wheel locked for that version.
- **Setuptools fixtures**: a `my-test-package@1.0` test egg under `pkg_resources/tests/data` in a uv environment
  appears separately as `BUNDLED_FIXTURE` (`bundled_fixtures` in JSON) only for the exact shipped path, an
  evaluated setuptools owner and a unique matching `RECORD` path, size and SHA-256. The report includes the
  owner and proof. Linked or unverified files and separate installations still require evaluation.
- **Legacy Cargo declarations**: only the complete pairs `MIT/Apache-2.0`, `Apache-2.0/MIT`, `Unlicense/MIT`
  and `BSD-3-Clause/MIT` mean alternatives (`OR`) in Cargo metadata. Spaces or tabs around `/` are optional.
  Other slash expressions stay unsupported. Explicit `AND`, `OR` and `WITH` keep their SPDX semantics.
- **Rust (`cargo metadata --offline` / registry cache)**: when `Cargo.toml` or `Cargo.lock` exists, license metadata
  comes from `cargo metadata --offline --locked --format-version 1 --manifest-path <project>/Cargo.toml`. The
  crates.io fallback reads `$CARGO_HOME/registry/src/index.crates.io-*/<name>-<version>/Cargo.toml` (`license`
  or `license-file` text inference). Git and private registry sources require Cargo metadata.
  Local workspace/path crates and local `Cargo.lock` entries without `source` are skipped. Missing metadata or crate
  cache fails with an actionable prerequisite naming `cargo fetch` (`cargo fetch --locked`); missing/invalid license
  metadata for a fetched crate remains `UNKNOWN` fail closed.
- **Reconciliation**: inventory identities are `ecosystem:name@version`. Python and Rust environment metadata is
  authoritative for matched identities and replaces Trivy license tokens; environment-discovered packages not present
  in Trivy inventory are added; Trivy remains authoritative for Node and other lockfiles. Local project/workspace
  packages are filtered from both sources.

Recognized root manifests are `package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml`, `yarn.lock`, `Cargo.toml`,
`Cargo.lock`, `uv.lock`, `poetry.lock`, `Pipfile.lock`, `pyproject.toml`, `requirements*.txt`, `go.mod` and `go.sum`.
Node `package-lock.json` is the primary Node inventory case; `package.json` alongside any supported JavaScript lockfile
(`package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml`, `yarn.lock`) stays valid and its local identity is
filtered from inventory. `bun.lock` and `bun.lockb` are unsupported and fail closed. Bun itself is optional and
user-installed only: DevBase pins no Bun runtime or tool, and the `NOASSERTION` license reported by GitHub plus
statically linked LGPL components keeps Bun outside the permissive allow-tier toolchain rule; `package.json` without a
supported lockfile also fails closed. Use Node LTS with npm and `package-lock.json` instead. The profile `rust.deny`
component runs `cargo deny --offline check bans sources` with `deny.toml` limited to `[bans]`/`[sources]` and never
replaces, relaxes or duplicates this license policy gate.

Missing Python/Rust environment metadata does not affect commits or `fast`; it fails `pre-push`/`full` with the explicit
`uv sync`/`cargo fetch --locked` prerequisite error. It never produces a false green.

### Required lock files

To detect deleted workspace locks, declare the minimum set in `.devbase/config.toml`:

```toml
[license.inventory]
required_locks = ["uv.lock", "apps/api/uv.lock", "package-lock.json", "apps/site/package-lock.json"]
```

Use a nonempty list of unique project-relative paths to `uv.lock`, `Cargo.lock`, `package-lock.json` or
`pnpm-lock.yaml`. Use `/` separators and literal paths without aliases, globs or symlinks. The check fails if
any required file is missing or contributes no external packages. Listing a local-only workspace fails
because it cannot prove external dependency coverage. Other discovered locks remain in scope.
Text names the affected paths and JSON lists them in `inventory_manifests`.
The pack rejects conflicting uv source kinds such as `registry` and `editable` even without this setting.

### Unsupported manifests and empty inventory

Unsupported root dependency manifests fail closed with exit `1` before inventory. The canonical unsupported list is
`bun.lock`, `bun.lockb`, `deno.lock`, `composer.json`, `composer.lock`, `Gemfile`, `Gemfile.lock`, `Package.resolved`,
`mix.lock` and `go.work`; `package.json` is also unsupported when none of `package-lock.json`, `npm-shrinkwrap.json`,
`pnpm-lock.yaml` or `yarn.lock` exists. Text mode prints one sorted line per unsupported file:

```text
unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet
```

JSON mode prints the object below and exits `1`:

```json
{
  "error": "unsupported dependency manifests",
  "findings": [],
  "no_manifest": false,
  "ok": false,
  "schema_version": 1,
  "unsupported_manifests": ["<file>"]
}
```

Without required locks, when no recognized or unsupported manifests exist, text mode prints
`OK no dependency manifests found`, JSON mode prints the object below (sorted keys), and the exit code is `0`:

```json
{"findings": [], "no_manifest": true, "ok": true, "schema_version": 1}
```

When recognized manifests exist but yield zero packages, dependency-free manifests (an empty lockfile,
`requirements` with no requirements, or `pyproject.toml` with no dependencies) stay clean: text mode prints
`OK no dependency packages found`, JSON mode reports `schema_version = 1`, `ok = true`, `no_manifest = false`,
`findings = []`, and exit code `0`. If a manifest declares dependencies but inventory is empty, the command fails
closed with exit `1`: text mode prints one line per declaring manifest (sorted root filename order):

```text
dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies
```

JSON mode prints the object below and exits `1`:

```json
{
  "error": "dependency inventory is empty",
  "findings": [],
  "inventory_manifests": ["<file>"],
  "no_manifest": false,
  "ok": false,
  "schema_version": 1
}
```

Trivy missing/non-zero/invalid JSON, scanner errors and dependencies with missing/unrecognized license metadata fail
closed with a non-zero exit. No network access is attempted. Unsupported manifests or
declaring manifests with empty inventory never take the clean path, so the command cannot report a false green.

## CLI behavior

```text
python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses [--project DIR] [--policy PATH] [--format text|json]
```

The license CLI is provided by the separate license pack, not by `scripts/devbase.py`; `devbase.py` exposes only
`sync`, `check`, `measure` and `gates`. `--project DIR` defaults to the current directory; `--policy PATH` selects an
alternate policy table and defaults to `license-policy.toml` beside the pack script. The license pack CLI has no
`--devbase` option; `--devbase DIR` belongs only to `scripts/devbase.py` for overriding `[devbase] source` with a
supplied local/CI base checkout. `--format text` is the default deterministic output sorted by package identity. Each text
finding has the form
`DECISION package license-expression tier=<tier> [selected=<branch>] [reason=<reason>]`, using decisions `ALLOWED`,
`DENIED`, `UNKNOWN` and `EXCEPTION`. `--format json` prints an object with `schema_version = 1`, `ok`, `no_manifest` and
`findings` entries containing `package`, `license`, `decision`, `tier`, `selected_license` and `reason`; unsupported
manifests and empty dependency inventory use the JSON error objects shown above (including `unsupported_manifests` or
`inventory_manifests`). Exit code `0` means compliant, clean no-manifest or dependency-free manifests; non-zero means
policy violations or `UNKNOWN` findings, unsupported dependency manifests (including `bun.lock`/`bun.lockb`), empty
dependency inventory for declaring manifests, invalid config/policy, scanner error, missing Python/Rust environment
prerequisite, or another fail-closed error. The command never modifies project files. See [CLI](cli.md) for foundation
subcommands and [Gates](gates.md) for tier mapping.

## Security profile boundary

The optional `security` profile (`security.secrets` and `security.vulnerabilities`) is separate from this license pack
and does not change `packs/licenses/`, `core.license-policy`, its tiers, overrides, `pre-push`/`full` placement or
no-hook rule. Security components do not run license scans: `security.vulnerabilities` uses Trivy `0.77.0` with
`--scanners vuln` only for offline vulnerability scanning, and `--scanners license` plus license pack invocation are
forbidden in security checks. Trivy `0.77.0` remains the single scanner pin for both separated uses: this pack keeps its
own license inventory semantics, including Node `package-lock.json`, while the security check never replaces, relaxes,
duplicates or bypasses `core.license-policy` when it is selected. Security components add no license rules, exceptions,
hooks, CI workflows or new tool pins; their missing offline vulnerability database fails closed. See
[Security profile and checks](security.md).

## Toolchain rule

The canonical tool pin is `trivy = "0.77.0"` (upstream mise registry backend `aqua:aquasecurity/trivy`). Trivy is
Apache-2.0 licensed and remains the only license inventory scanner; the license pack adds no new tool pins. Every future
DevBase toolchain addition must be verified as permissive/allow-tier licensed and recorded in
[Toolchain](toolchain.md) and the baseline evidence before it is pinned. Non-permissive tools must not be added.
