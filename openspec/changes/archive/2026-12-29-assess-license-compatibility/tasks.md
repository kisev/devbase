# Tasks

## 1. Opt-in assessment

One owner serializes tasks in numeric order. Each task in sections 1–2 owns
`packs/licenses/{license_policy.py,license-policy.toml,README.md}`, `tests/test_pack_license.py`,
`docs/{en,ru}/reference/license-policy.md` and `changelog/{en,ru}.md`. Update both locales and
Unreleased with each exposed behavior. Run the offline pack suite and Markdown checks per task.

- [x] 1.1 After independent rule review and explicit apply approval, implement mode selection, complete
  MIT verification, pre-build preview and the first-party-only copy check. Also own `AGENTS.md`,
  `skills/devbase/SKILL.md` and `tests/test_docs_examples.py`.
  Document migration, evidence schema and rollback. Verify unchanged default schema 1 and exceptions,
  owner-managed MIT success, conflicting declarations, stale hashes, unsafe paths, unknown modes and
  unsupported grants with empty inventory. In schema 2 block all unproven dependencies.
- [x] 1.2 After 1.1, attach the evidence decision to every existing inventory record. Verify deterministic
  text and JSON reasons, deny before OR, independent exception reporting, AND accumulation, exact WITH,
  malformed and unknown terms. Test missing nested locks, per-owner collisions, optional variants, wheel
  and archive failures. Verify no partial success or inventory pruning in either mode.

## 2. Positive and negative delivery cases

- [x] 2.1 After 1.2, generate evidence in the pack and verify a real disposable npm check and source copy.
  Separate use and delivery, group gaps and retain both LGPL or-later variants.
  Verify 41 permissive and 14 LGPL tools, excluded platforms and expanded targets without pruning.
  Prepare without dist, build once and detect changed or unexpected delivery files.
  Verify a private GPL tool in a MIT project and bulk classification without per-package declarations.
  Reject dev-only assertions, unexplained contributions, stale or incomplete maps and missing targets.
  Cover two Android branches, option-ext, Inter WOFF2 and libsndfile as distinct synthetic cases.
- [x] 2.2 After 2.1, verify MIT notices and separate MPL source and binary deliveries. Test complete,
  missing and mismatched sources, missing notices, modified files, proven OR, joint AND and dual roles.
  Distinguish confirmed GPL combination under MIT alone from unresolved linkage. Verify blocking
  `REVIEW_REQUIRED` for LGPL relinking and modified AGPL network use even without conveyance.

## 3. Integrated verification

- [x] 3.1 After 2.2 and operator checkpoint, own `docs/{en,ru}/reference/baseline.md` and this task record.
  Keep the same owner for the pack, fixtures and references. Verify mixed-owner guidance without
  a source-copy recipe using real nested offline npm, uv and Cargo locks. Await review before heavy gates.
  Recheck conflicting source SPDX, independent reviewed artifact pairs, owner-local npm tools and
  order-independent unknown decisions. Pause for a single independent retest before final gates.
  Verify a disposable synced consumer in both modes, runtime provenance, unchanged check mapping and
  no new hooks or tools. Run the pack, core and docs suites, `task fast`, `task pre-push`, `task full`
  and `openspec validate --all --strict`. Record commands, durations, exits and limitations in both locales.
  Run advisory OpenSpec verification after baseline and resolve critical findings before readiness.

## Pre-gate checkpoint

The standalone pack inspected a disposable MIT project with a real npm v3 lock, JSON5 2.2.3 and
nanoid 3.3.20 installed offline. Trivy inventoried both tools. A successful `npm --offline run check`
provided the transcript. Preparation before `dist/` returned 1 and grouped both findings. After review
the strict check still returned 1 without a delivery. A single copy of the JSON5 source and MIT notice
returned 0. Extra and changed files each returned 1 with `REVIEW_REQUIRED`. Removing the notice returned
1 with `ACTION_REQUIRED`. Restoring the same bytes returned 0. No per-package map was supplied.

The 55-record site graph and copyleft delivery cases are synthetic fixtures. This checkpoint does not
establish pilot compliance, validate an actual compiled release or replace integrated runtime verification.

## Independent retest checkpoint

The synced disposable runtime passed both modes and rejected tampering. The mixed offline preview
reported six action groups across eight inventory records without requiring the example layout.
The nested npm owner passed the private-use check while the Python owner remained open.
`CompatibilityTests` covers conflicting source grants and nested licenses, binary substitution with a
rewritten build record, owner-scoped reports and unknown precedence under nested AND and OR.
All 69 pack tests passed. The independent retest confirmed all four fixes and positive controls.

## Final verification

Fast, full, strict validation and the pre-push retry under `mise exec` passed. Both full and the
retry ran all 482 tests. The localized baseline records the original shim failure and recovery.
Advisory OpenSpec Verify after baseline: no critical findings. Checked mode selection and inventory,
`_inputs` and `_tool_uses` for scope, `_component_delivery` for approved pairs, `_obligations` and
`_assess` for decisions against the delta and `CompatibilityTests`. The manifest diff preserved
check mappings, tools and hooks. Mixed-owner inventories still require manual deployment evidence
outside the supported copy boundary. The executable tests use synthetic artifacts.
