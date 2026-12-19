# DevBase foundation, license pack and base-source baseline

**Language:** English | [Русский](../../ru/reference/baseline.md)

Recorded on 2026-12-19 for `devbase-foundation` with the reworked `license-policy` pack and `base-source` changes
applied, including the component model, `python.ty`, the `docs.ryl` migration, the standalone `packs/licenses/` pack,
the fixed MIT `LICENSE` artifact, pinned `base_source` provenance and advisory OpenSpec verify guidance. The changes
are archived in order under `openspec/changes/archive/2026-12-19-devbase-foundation`,
`openspec/changes/archive/2026-12-19-license-policy` and `openspec/changes/archive/2026-12-19-base-source`;
`openspec/changes/` has no active changes and `openspec/specs/` contains six specs (`gates`, `governance`, `licenses`,
`planning-rules`, `profiles`, `sync`).

## Environment and component selection

- Repository git revision (diagnostic only): `7432acb4f2f3c49608a6f89a155008b19268dd170078958ea95f05e0cb15a838`.
  The manifest uses `schema_version = 3` with
  `base_source` with `url = "https://github.com/kisev/devbase.git"` and full
  `commit = "7432acb4f2f3c49608a6f89a155008b19268dd170078958ea95f05e0cb15a838"`,
  content-based `base_fingerprint` `93d97c3694a3d638b9c27ad1e5ce896505b50a160cf34c2792a5cbb0e60d9e1e`, diagnostic
  `base_revision` and the selected `components`. The engine accepts full 40- or 64-character lowercase hexadecimal
  commit SHAs (SHA-1 or SHA-256); tags resolve to a full commit at sync time and moving refs are rejected.
- DevBase dogfoods `profiles = ["core"]` with explicit components `docs.ryl`, `docs.tombi`, `docs.markdownlint`,
  `docs.mdformat`, `python.ruff` and `python.ty`, and local `source = "."`. Effective selected components are
  `core.sync`, `core.taskfile`, `core.lefthook`, `core.editorconfig`, `core.license`, `core.license-policy` plus those
  docs/python components. DevBase has no shell scripts, so it selects no shell components.
- All license domain logic lives in the standalone `packs/licenses/` pack (`license_policy.py` standard-library CLI,
  `license-policy.toml`, `LICENSE.tmpl`, `README.md` and independent `tests/test_pack_license.py`). Core
  `scripts/devbase.py` has no license logic, SPDX/Trivy/`.venv`/cargo/Bun branches or license schema validation and
  renders generic `@@CONFIG:license.copyright_holder@@`/`@@CONFIG:license.copyright_year@@` placeholders.
- `core.license` is artifact-only: it renders the fixed MIT `LICENSE` from `packs/licenses/LICENSE.tmpl` using
  `[license] copyright_holder` and `copyright_year` (no `spdx` field is required or validated) and is recorded in
  `.devbase/manifest.json`. `core.license-policy` is a thin descriptor that materializes
  `.devbase/packs/licenses/license_policy.py` and `.devbase/packs/licenses/license-policy.toml` and provides check
  `core.license-policy` rendered as `dev:check-core-license-policy`
  (`python3 .devbase/packs/licenses/license_policy.py licenses --project .`) only in `pre-push` and `full`. It is not
  in `fast`, and no `pre-commit` hook snippet exists. Both components are non-mandatory and can be excluded;
  `core.sync` and `core.taskfile` remain mandatory runtime components.
- Source templates and checks stay under `stacks/`; active root linter configs are materialized managed files
  recorded in `.devbase/manifest.json`.
- Node profile is limited to `node.oxlint` and `node.oxfmt` (required formatter); Prettier is not shipped. Node is not
  selected by DevBase.
- No new tool pins were added by the license or base-source rework. Trivy remains `trivy = "0.77.0"`, license
  `Apache-2.0`, upstream mise registry backend `aqua:aquasecurity/trivy`; it is the only license inventory scanner.
  Grant/Syft and ecosystem-specific scanners remain rejected to avoid toolchain sprawl.
- OpenSpec: 2.4.1. Task: 3.55.0. Lefthook: 2.3.3. `python3` on PATH: Python 3.15.3; `mise.toml` pins Python `3.12`
  (clean isolated install resolves `Python 3.12.16`); `scripts/devbase.py` and `packs/licenses/license_policy.py`
  require Python 3.12+ standard library only.

### YAML migration pilot

The `docs.ryl` component replaces the previous `.yamllint.yml`-based YAML linting: the project migrates from
`.yamllint.yml` to `.ryl.toml` as the single source of truth for YAML lint and formatting. `docs.ryl` runs `ryl check .`
and `ryl format --check .`; the pinned tool is `"aqua:owenlamont/ryl" = "0.30.1"`. The migration carried the existing
rules into `.ryl.toml`: `ryl check .` exited `0` with the existing line-length warning on
`.devbase/taskfile.yml` (`78:121`, `170 > 120 characters`), and `ryl format --check .` reported
`18 files already formatted` (exit `0`).

## Clean toolchain install and binary starts

The tool pins were not changed by the license or base-source rework; the full pinned set was reinstalled cleanly into a
temporary directory with a copy of this repository's `mise.toml` and isolated `MISE_DATA_DIR`, `MISE_CACHE_DIR` and
`MISE_CONFIG_DIR`:

```bash
env MISE_DATA_DIR="$PWD/data" MISE_CACHE_DIR="$PWD/cache" \
  MISE_CONFIG_DIR="$PWD/config" MISE_TRUSTED_CONFIG_PATHS="$PWD" mise install
```

- Result: exit `0`, `17/17` tools installed in 50.5 s (no new pins added by this rework).
- `mise install --dry-run` in that environment: exit `0` (`mise all tools are installed`).
- Each pinned binary started with exit `0` via `mise exec -- <binary> --version`:

| Tool / mise identifier | Observed version |
| --- | --- |
| `task` | `3.55.0` |
| `lefthook` | `2.3.3` |
| `python` | `Python 3.12.16` |
| `node` | `v22.24.0` |
| `gitleaks` | `8.30.1` |
| `trivy` | `0.77.0` |
| `aqua:owenlamont/ryl` | `0.30.1` |
| `tombi` | `1.12.0` |
| `npm:markdownlint-cli2` | `0.24.2` (markdownlint `0.42.2`) |
| `pipx:mdformat` | `1.0.0` |
| `shellcheck` | `0.12.0` |
| `shfmt` | `3.15.0` |
| `ruff` | `0.17.8` |
| `ty` | `1.5.0` |
| `rust` | `1.88.0` |
| `npm:oxlint` | `1.95.0` |
| `npm:oxfmt` | `0.80.0` |

Pins and backend identifiers live in `mise.toml` and `core/tools.toml`; `tests/test_toolchain.py` keeps them aligned and
verifies that the selected binaries start.

## Gate mapping (`.devbase/gates.toml`)

- `required`: `test`, `openspec-validate`, `devbase-check`, `lefthook-validate`, `dev:check-core-license-policy`, and
  every other selected component check (`dev:check-docs-ryl-check`, `dev:check-docs-ryl-format`,
  `dev:check-docs-tombi-lint`, `dev:check-docs-tombi-format`, `dev:check-docs-markdownlint`,
  `dev:check-docs-mdformat`, `dev:check-python-ruff-check`, `dev:check-python-ruff-format`,
  `dev:check-python-ty`).
- `fast`: `devbase-check`, `lefthook-validate` and the selected docs/python checks only (11 tasks); it explicitly does
  not include `dev:check-core-license-policy`.
- `pre-push` and `full`: `test`, `openspec-validate` and the `fast` checks plus `dev:check-core-license-policy`
  (14 tasks each); `full` is mandatory before merge.
- `[profile_checks]`: maps `"core.license-policy" = "dev:check-core-license-policy"` as well as the other selected
  component checks. Sync renders generated tasks from selected components' `stacks/<profile>/checks.toml` into
  `.devbase/taskfile.yml`; `.devbase/lefthook.yml` contains no `license-policy` hook job.

## Executed commands, exit codes and durations

Run sequentially from the repository root after `dev:sync`; durations are wall-clock milliseconds on this host and are
intended for before/after comparison. All commands below exited `0`; the unit suite, `task pre-push`, `task full` and
`task dev:measure` pass on the updated `tests/test_templates_hooks.py` fixtures.

| Check | Command | Exit | Duration |
| --- | --- | --- | --- |
| sync dry-run | `task dev:sync -- --dry-run` | 0 | 140 ms |
| DevBase check (direct) | `python3 .devbase/devbase.py check --project .` | 0 | 98 ms |
| DevBase check | `task dev:check` | 0 | 139 ms |
| Gates validation | `python3 .devbase/devbase.py gates --project .` | 0 | 93 ms |
| License policy | `task dev:check-core-license-policy` | 0 | 134 ms |
| lefthook | `lefthook validate` | 0 | 11 ms |
| YAML lint | `ryl check .` | 0 | 39 ms |
| YAML format | `ryl format --check .` | 0 | 41 ms |
| TOML lint | `tombi lint --offline .` | 0 | 193 ms |
| TOML format | `tombi format --check --offline .` | 0 | 208 ms |
| Markdown lint | `markdownlint-cli2 "**/*.md" "#.agents/**" "#.git/**" "#.devbase/**"` | 0 | 1268 ms |
| Markdown format | `find . -type d \( -name .git -o -name .agents -o -name .devbase -o -name node_modules \) -prune -o -type f -name '*.md' -print0 \| xargs -0 -r mdformat --check` | 0 | 1336 ms |
| Python lint | `ruff check .` | 0 | 16 ms |
| Python format | `ruff format --check .` | 0 | 21 ms |
| Python types | `ty check .` | 0 | 89 ms |
| Unit tests | `python3 -m unittest discover -s tests -p 'test_*.py' -q` | 0 | 54552 ms |
| OpenSpec | `openspec validate --all` | 0 | 848 ms |
| Staged whitespace | `git diff --cached --check` | 0 | 4 ms |
| Fast tier | `task fast` | 0 | 3873 ms |
| Pre-push tier | `task pre-push` | 0 | 61848 ms |
| Full tier | `task full` | 0 | 59857 ms |
| Measure | `task dev:measure` | 0 | 128735 ms |

Key outputs: `task dev:sync -- --dry-run` printed `No changes`; `task dev:check` and direct `devbase.py check` printed
`OK`; `python3 .devbase/devbase.py gates --project .` printed `ok`; `task dev:check-core-license-policy` printed
`OK no dependency manifests found` and the license task is absent from `task fast` and `.devbase/lefthook.yml`;
`lefthook validate` printed `all good`; `markdownlint-cli2` reported 0 issues in 91 files; `mdformat --check` exited
`0` with no findings; `ryl format` reported 18 files already formatted; `tombi` reported 17 files linted and 17 files
did not need formatting; `ruff format --check` reported 115 files already formatted; the unit suite ran
`Ran 145 tests in 54.404s` and reported `OK`; `openspec validate --all` reported
`Totals: 6 passed, 0 failed (6 items)` for `spec/gates`, `spec/governance`, `spec/licenses`, `spec/planning-rules`,
`spec/profiles` and `spec/sync`, with only long-requirement WARNINGs (10 total: gates 1, governance 4, profiles 2,
sync 3) and empty active changes.

Fixture detail: `python3 -m unittest tests.test_templates_hooks -q` passes (18 tests OK). The updated fixtures now
perform an explicit local sync before pinned CI check/sync, so `task fast`, `task pre-push`, `task full` and
`task dev:measure` all pass; the license policy task remains absent from `fast` and runs in `pre-push`/`full`.

`task dev:measure` reported machine-readable tier totals for the passing run: `fast` 5037 ms (11 tasks, all
exit `0`), `pre-push` 61230 ms (14 tasks, all exit `0`), `full` 62317 ms (14 tasks, all exit `0`).

## License policy pack fixture evidence

Temporary fixture directories were created under `/tmp/opencode/devbase-license-baseline/` with minimal project-owned
`.devbase/config.toml` files containing `[license.policy] allow = []` / `deny = []` and exception tables where noted.
No fixture files are committed and no network access was used. Fixture commands were run from the repository root with
the standalone pack CLI (options `--project`, `--policy`, `--format`; the pack CLI uses `--policy`, not `--devbase`).
Fixture commands used `--project "$FIXTURES/<case>"` with `FIXTURES=/tmp/opencode/devbase-license-baseline` and the real
offline Trivy `0.77.0` binary. Rust fixtures also used real
`cargo metadata --offline` and a local `CARGO_HOME` registry cache or vendored source. Non-zero exits are expected policy
denials/prerequisite/unsupported/empty-inventory failures, not baseline failures; every unknown, denied, unsupported
and missing-inventory case returns non-zero (no false green).

| Fixture case / exact fixture path or environment | Exit | Duration | Concise output |
| --- | --- | --- | --- |
| Node allowed MIT (`node-mit`) | 0 | 178 ms | `ALLOWED npm:mit-lib@1.0.0 MIT tier=allow`; `OK 1 packages checked` |
| Node denied GPL (`node-gpl`) | 1 | 172 ms | `DENIED npm:gpl-lib@2.0.0 GPL-3.0-only tier=deny-strong` |
| Node denied weak copyleft (`node-mpl`) | 1 | 182 ms | `DENIED npm:mpl-lib@3.0.0 MPL-2.0 tier=deny-weak` |
| Node unknown/missing license (`node-unknown`) | 1 | 181 ms | `UNKNOWN npm:unknown-lib@4.0.0 UNKNOWN tier=unknown` |
| Node project allow cannot override canonical deny (`node-project-allow-deny`) | 1 | 182 ms | `DENIED npm:gpl-lib@2.0.0 GPL-3.0-only tier=deny-strong` |
| Node explicit exception (`node-exception`) | 0 | 174 ms | `EXCEPTION npm:gpl-lib@2.0.0 GPL-3.0-only tier=exception reason=Approved legal exception for internal compatibility`; `OK 1 packages checked` |
| Node normalized compound SPDX exception (`node-compound-exception`) | 0 | 179 ms | `EXCEPTION npm:compound-lib@1.0.0 MIT AND GPL-3.0-only tier=exception reason=Approved normalized compound expression exception`; `OK 1 packages checked` |
| Python allowed `.venv` dist-info (`python-pass`) | 0 | 181 ms | `ALLOWED pypi:apache-demo@2.0.0 Apache-2.0 tier=allow`; `ALLOWED pypi:demo@1.0.0 MIT tier=allow`; `OK 2 packages checked` |
| Python GPL deny (`python-gpl`) | 1 | 186 ms | `DENIED pypi:gpl-demo@1.0.0 GPL-3.0-only tier=deny-strong` |
| Python unknown metadata (`python-unknown`) | 1 | 180 ms | `UNKNOWN pypi:unknown-demo@1.0.0 UNKNOWN tier=unknown` |
| Python missing `.venv` (`python-missing-uv-sync`) | 1 | 193 ms | `` error: Python dependency metadata missing in project .venv for pypi:demo@1.0.0; run `uv sync` to install Python dependencies before the license check `` |
| Python `.venv` union validates extra packages (`python-env-union`) | 1 | 179 ms | `ALLOWED pypi:demo@1.0.0 MIT tier=allow`; `DENIED pypi:extra-gpl@1.0.0 GPL-3.0-only tier=deny-strong`; `UNKNOWN pypi:extra-unknown@1.0.0 UNKNOWN tier=unknown` |
| Python installed environment missing locked package (`python-env-missing`) | 1 | 190 ms | `` error: Python dependency metadata missing in project .venv for pypi:missing-demo@2.0.0; run `uv sync` to install Python dependencies before the license check `` |
| Rust cargo metadata allowed (`CARGO_HOME=/tmp/opencode/empty-cargo-home ... --project "$FIXTURES/rust-cargo-metadata-pass"`) | 0 | 410 ms | `ALLOWED cargo:demo@1.0.0 MIT OR Apache-2.0 tier=allow selected=MIT`; `OK 1 packages checked` |
| Rust registry-cache allowed (`CARGO_HOME="$FIXTURES/rust-registry-cache-pass-cargo-home" ... --project "$FIXTURES/rust-registry-cache-pass"`) | 0 | 220 ms | `ALLOWED cargo:demo@1.0.0 MIT tier=allow`; `OK 1 packages checked` |
| Rust GPL deny (`CARGO_HOME=/tmp/opencode/empty-cargo-home ... --project "$FIXTURES/rust-gpl"`) | 1 | 218 ms | `DENIED cargo:demo@1.0.0 GPL-3.0-only tier=deny-strong` |
| Rust missing metadata (`CARGO_HOME=/tmp/opencode/empty-cargo-home ... --project "$FIXTURES/rust-missing-cargo-fetch"`) | 1 | 215 ms | `` error: Rust dependency metadata not found in local cargo registry cache for cargo:demo@1.0.0; run `cargo fetch --locked` to populate the local crate cache `` |
| Unsupported `bun.lock` (`unsupported-bun-lock`) | 1 | 92 ms | `unsupported dependency manifest: bun.lock; license policy cannot verify this ecosystem yet` |
| Unsupported `bun.lockb` (`unsupported-bun-lockb`) | 1 | 92 ms | `unsupported dependency manifest: bun.lockb; license policy cannot verify this ecosystem yet` |
| Unsupported `package.json` without JS lockfile (`unsupported-package-json`) | 1 | 91 ms | `unsupported dependency manifest: package.json; license policy cannot verify this ecosystem yet` |
| Absent manifests (`absent-manifests`) | 0 | 94 ms | `OK no dependency manifests found` |
| Go declared dependency missing Trivy license metadata (`go-unknown`) | 1 | 170 ms | `UNKNOWN golang:example.invalid/demo@v1.0.0 UNKNOWN tier=unknown` |
| Empty inventory for declaring manifest (`empty-inventory-shrinkwrap`, text) | 1 | 173 ms | `dependency inventory is empty for manifest: npm-shrinkwrap.json; license policy cannot verify dependencies` |
| Empty inventory for declaring manifest (`empty-inventory-shrinkwrap`, `--format json`) | 1 | 177 ms | `{"error": "dependency inventory is empty", "findings": [], "inventory_manifests": ["npm-shrinkwrap.json"], "no_manifest": false, "ok": false, "schema_version": 1}` |
| Custom policy table via `--policy` (`--project "$FIXTURES/node-mit" --policy "$FIXTURES/deny-mit-policy.toml"`) | 1 | 178 ms | `DENIED npm:mit-lib@1.0.0 MIT tier=deny-strong` |

The pack tests (`tests.test_pack_license`: `Ran 25 tests in 4.442s`, 25 tests OK) cover allow/deny/unknown tiers,
weak copyleft, SPDX
`AND`/`OR`/`WITH` and parentheses, malformed expressions, project deny precedence and project allow versus canonical
deny, normalized compound SPDX exception matching, Python `.venv` metadata union and missing-package validation,
missing/invalid Trivy fail-closed behavior, Go missing-metadata `UNKNOWN`, empty-inventory fail-closed behavior,
scanner errors, policy path override/errors and invalid project policy validation; `packs/licenses/license_policy.py`
has no imports from core and no network use.

## Base-source verification evidence

Base-source behavior was verified with local git fixtures in `tests/test_base_source.py`; commands below were run from
the repository root and use no network. `manifest-v3`, `v2-outdated-upgrade`, `moving-ref-rejection`/manifest rejection,
`fingerprint-mismatch-check`, `tag-to-commit`, pinned CI check/sync mismatch and commit mismatch, clean no-op and
drift fail-closed, local explicit update, self-hosted `source = "."`, offline manifest-only rejection, CI setup checkout
and hooks no-fetch are separate commands with the exact durations observed below. All exited `0` (`OK` from the
targeted unittest). Pinned CI sync requires an existing manifest with matching `base_source.commit` and
`base_fingerprint` and a clean no-op working tree/manifest; a pinned `--devbase` without a manifest fails closed with
`manifest not found; CI sync requires an existing manifest with a matching base fingerprint;` and
`run an explicit local sync first`.

| Evidence case | Command | Exit | Duration | Concise output |
| --- | --- | --- | --- | --- |
| Manifest v3 shape/loader | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_sync_writes_schema_v3_manifest_with_base_source -q` | 0 | 321 ms | `OK`; schema 3, `base_source` URL + full commit, fingerprint 64 hex, check `OK` |
| Legacy v2 outdated and explicit upgrade | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_loader_reads_legacy_v2_as_outdated_and_sync_upgrades -q` | 0 | 481 ms | `OK`; check reports `OUTDATED .devbase/manifest.json` base_source/3 without writes; sync upgrades |
| Legacy v2 fails pinned CI sync | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_legacy_v2_manifest_fails_closed_for_pinned_ci_sync -q` | 0 | 421 ms | `OK`; check/sync fail closed naming `base_source`, snapshot unchanged |
| Unknown manifest schema fails closed | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_unknown_manifest_schema_versions_fail_closed_naming_path_and_version -q` | 0 | 1121 ms | `OK`; path and `unsupported schema_version` named, no writes |
| 40/64 commit validation + moving refs/URL rejection | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_base_source_validation_rejects_moving_refs_and_non_public_urls -q` | 0 | 112 ms | `OK`; 40-char accepted; moving refs/short/uppercase/non-public/token URLs rejected |
| Direct 40- or 64-char SHA validation | `python3 -c 'import sys;sys.path.insert(0,"scripts");import devbase as d;print([d.validate_base_source({"url":d.BASE_SOURCE_URL,"commit":c})["commit"] for c in ("a"*40,"b"*64)])'` | 0 | 61 ms | both 40-char and 64-char lowercase commits accepted |
| Manifest moving ref or token URL fails before writes | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_manifest_with_moving_ref_or_token_url_fails_closed_before_writes -q` | 0 | 1122 ms | `OK`; branch/tag/short/uppercase/token-url manifests fail closed; `invalid manifest`, no writes |
| Tag resolves to full commit | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_tag_resolves_to_full_commit_and_manifest_stores_commit_only -q` | 0 | 963 ms | `OK`; tag moves resolve to full commit, manifest stores commit only, no tag/`main` |
| Fingerprint mismatch check no writes | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_check_reports_fingerprint_mismatch_without_writes -q` | 0 | 344 ms | `OK`; `STALE_BASE recorded <fingerprint> current <fingerprint>`, snapshot unchanged |
| CI check/sync fingerprint gating + explicit update | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_pinned_ci_check_sync_fail_closed_on_fingerprint_mismatch_before_writes -q` | 0 | 1040 ms | `OK`; pinned check reports `STALE_BASE`, pinned sync reports `base fingerprint mismatch`, no writes; local explicit sync updates; matching CI check/sync `No changes` |
| Pinned checkout commit mismatch fails closed | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_pinned_checkout_commit_mismatch_fails_closed_even_with_matching_fingerprint -q` | 0 | 639 ms | `OK`; `BASE_SOURCE_COMMIT`, `base_source.commit mismatch` before writes |
| Pinned CI sync clean no-op succeeds | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_pinned_ci_sync_clean_state_is_noop_success -q` | 0 | 345 ms | `OK`; matching checkout reports `No changes`, snapshot unchanged |
| Pinned CI sync drift fails closed | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_pinned_ci_sync_fails_closed_on_drift_without_writes -q` | 0 | 708 ms | `OK`; modified/missing managed file or manifest diff fails closed requiring clean no-op state, no writes |
| Local explicit sync updates fingerprint/commit | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_local_explicit_sync_updates_fingerprint_and_source_commit -q` | 0 | 517 ms | `OK`; `STALE_BASE`, explicit sync updates manifest and managed file; check `OK` |
| Local self-hosted `source = "."` no-stale semantics | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_local_self_hosted_source_dot_content_fingerprint_semantics -q` | 0 | 428 ms | `OK`; committed generated files change HEAD without stale, sync `No changes`, manifest unchanged |
| Offline manifest-only check rejected | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_offline_manifest_only_check_is_rejected -q` | 0 | 314 ms | `OK`; fails naming local base checkout, base drift, fingerprint verification and manifest-only check; no writes |
| Local git CI setup checkout + `--devbase` | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_ci_setup_contract_local_git_checkout_and_devbase_override -q` | 0 | 819 ms | `OK`; exact commit detached checkout into local cache, public HTTPS URL without token, `--devbase` check/sync `No changes`; newer checkout needs explicit update |
| Hooks and engine never fetch | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_hooks_and_engine_do_not_fetch_base_source -q` | 0 | 433 ms | `OK`; lefthook has no base_source/fetch/curl/wget/remotes, check `OK`, sync `No changes`, remote untouched |

## Shell profile contract verification

DevBase itself selects no shell components, but the shipped shell contract was executed against a temporary valid
`hello.sh` fixture:

| Check | Command | Exit | Duration |
| --- | --- | --- | --- |
| shellcheck | `find . -type d \( -name .git -o -name .agents -o -name .devbase \) -prune -o -type f -name '*.sh' -print0 \| xargs -0 -r shellcheck` | 0 | 12 ms |
| shfmt | `find . -type d \( -name .git -o -name .agents -o -name .devbase \) -prune -o -type f -name '*.sh' -print0 \| xargs -0 -r shfmt -d` | 0 | 12 ms |

## Other verified evidence

- `task dev:sync -- --dry-run`: `No changes` and writes nothing; `task dev:check`: `OK`;
  `python3 .devbase/devbase.py gates --project .`: `ok`; `task dev:check-core-license-policy`:
  `OK no dependency manifests found` and confirmed absent from `task fast` and lefthook hooks.
- Unit suite: `Ran 145 tests in 54.404s` with 0 skipped and all tests passing; the pack, base-source, core license,
  templates/hooks and docs suites are green (`tests.test_pack_license`: `Ran 25 tests in 4.442s`, 25 tests OK;
  `tests.test_base_source`: `Ran 17 tests in 8.113s`, 17 tests OK; `tests.test_devbase_core`: 46 tests OK;
  `tests.test_templates_hooks`: 18 tests OK; `tests.test_docs_examples`: `Ran 25 tests in 10.748s`, 25 tests OK
  including advisory OpenSpec verify workflow guidance). Tests read `openspec/specs/governance/spec.md` and the
  archived foundation path under `openspec/changes/archive/2026-12-19-devbase-foundation`. `scripts/devbase.py` and
  `packs/licenses/license_policy.py` remain standard-library only; no secret material is present in fixtures/docs; no
  consuming repository was modified.
- `openspec validate --all`: `Totals: 6 passed, 0 failed (6 items)` for all six specs (`gates`, `governance`,
  `licenses`, `planning-rules`, `profiles`, `sync`) with only long-requirement WARNINGs (10 total across gates,
  governance, profiles and sync); after archiving foundation, license-policy and base-source in order,
  `openspec/changes/` has no active changes.
- No network access was used by the offline license fixtures or local git base-source fixtures.

## Next step

The `vibe` adoption pilot remains a separate OpenSpec change in `vibe`, gated by the readiness gate in
[Governance](../explanation/governance.md) and referencing the DevBase `base_source` commit and `base_fingerprint` from
the synced manifest.
