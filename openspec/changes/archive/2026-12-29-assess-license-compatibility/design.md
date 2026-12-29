# Design

## Context

`cmd_licenses` reconciles inventory before `evaluate_license_package` chooses a tier. Today a matching
exception can admit even raw `UNKNOWN`. The current SPDX, override and adapter scenarios describe that
default classifier. Keep it intact as an independently visible result. A second verdict is necessary:
neither an exception nor a tier establishes what the recipient receives.

Read-only pilot observations (2026-12-22): both root `LICENSE` files match the complete MIT grant and
disclaimer in the template after whitespace normalization. Their copyright lines differ. Vibe's
`desktop/src-tauri/Cargo.toml` also declares MIT. Both DevBase license tables contain inventory settings
only. This evidence does not establish ownership of every file or the license of bundled content.

- Skills `adopt-devbase/verification.md` reports 31 denials (five Python, 26 site). Check whether pathspec,
  lightningcss and libvips contribute code, assets or binaries to each output. A site build can embed code.
- Vibe `adopt-devbase/verify-report.md` retains prior evidence for 11 locks. Its canonical run stopped on
  missing version evidence before a verdict. Preserve that failure. Desktop binaries, models, embedded
  runtimes and network services require separate analysis. Neither pilot has demonstrated a passing scope.

## Goals / Non-Goals

Treat the independent estimates (31/31 Skills and 47/50 Vibe findings potentially internal) as hypotheses.
Vibe `license-risks.md` illustrates why: separate both Android branches from desktop targets, retain
`option-ext` on each target and check actual inclusion. Track Inter WOFF2 subsets under OFL separately
from their package and bundled libsndfile separately from the BSD soundfile wrapper. Installed bytes
alone establish neither shipment nor absence. Unresolved asset and library terms block the assessment.

Prove internal tool use and narrow MIT and MPL-2.0 deliveries, including a binary accompanied by complete
unchanged MPL source. Detect one clear GPL conflict. No general legal opinion, automatic relicensing,
general binary or hosted-service approval, network lookup, new scanner, core changes or pilot rollout.

## Decisions

### Explicit migration

Keep the existing verified runtime, command, `pre-push` and `full`. Implement entirely in the existing
`license_policy.py` and, if needed, `license-policy.toml`. The runtime inventory does not include
`LICENSE.tmpl` as a guaranteed policy input. Keep a reviewed canonical MIT body in the pack and test parity.
Tool admission and generated MIT artifacts remain separate.

Absent `[license.compatibility]` preserves default policy, existing JSON v1, no-manifest success and
exception semantics. A reviewed consumer change selects `mode = "mit-v1"`, `project_license = "MIT"`,
`license_sha256` for root `LICENSE` and `review_sha256` for the pack's reproducible input snapshot.
Reject misspellings inside the table, unknown modes, invalid fields or missing evidence. Require explicit
review of previous allow/exception entries and any stricter project rules before migration. Keep all denies.
Sync the reviewed base and configuration together. Reverting mode requires a reviewed config change and
sync. No CLI switch to suppress checks. No extra files under `.devbase/`.

Verify a regular unlinked UTF-8 `LICENSE` against its raw digest and complete MIT heading, copyright with
year and holder, grant, condition and disclaimer. Allow whitespace differences only within the fixed body.
Reject extra terms. Compare first-party npm, Python and Cargo declarations for all owners and local members
in scope. Absent declarations alone do not contradict an established grant. Unresolved inheritance,
competing licenses, additional first-party terms or unsupported projects block even with no manifests.
Inspect copied files for explicit SPDX declarations. Route ambiguous or conflicting terms and nested
licenses to review without alleging infringement.

### Bounded evidence instead of per-package waivers

`licenses --prepare` prints the candidate snapshot and pins, even before delivery. This read-only
preview always exits nonzero and cannot replace a gate. The pack reconstructs the snapshot at check
time. When automatic verification does not fit, report inventory by lock owner and next action without
issuing candidate pins. Use ecosystem evidence only to prioritize review, never to certify exclusion.
Start with one reviewed private npm check job and one exact `src/` to `dist/` copy plus `LICENSE`.
Use npm v3 flat resolution, actual `npm run check` transcript, installed trees and license files,
the reviewed package script and complete delivery comparison. Reviewers verify internal-only execution,
unchanged installations, original first-party inputs, no service and completeness of this single target.
Verify installed files against npm cache originals by lock integrity. Derive excluded optional variants
from locked OS and CPU constraints across the complete pinned target set. Preserve every grant check.
Prepare before building, then verify the same inputs against a single fresh build. Never read old
outputs as proof in preparation. Pin the snapshot once, without maintaining a package map. Shipped components
require explicit reviewed build records. Other graphs or targets remain visible and blocked.

The versioned review covers one source-copy delivery and a reviewed target set. Pin the source tree,
declarations, transcript, usage, inventory and locks by SHA-256. The pack reconstructs file maps in memory.
An exceptional shipped npm root uses `compliance/components.json` and the pack README's fixed layout.
For an executable require `compliance/binaries.json` with independently reviewed source and binary
digests bound into the review pin. Compare the original archive tree, build record, actual build binary
and recipient files. Rewriting the build record cannot refresh the reviewed pair. Reject path escapes, links,
duplicates, ambiguous origins, unsafe file types and excessive sizes. Never execute evidence.

1. Reuse complete offline discovery, required minima, Trivy reconciliation, environment, wheel and archive
   checks before any use classification. Retain owner, ecosystem, name, version, source, variant, path,
   expression and existing evidence. Never pool lock owners, prune markers or drop dev/optional records.
2. Derive the graph from the lock, package manifests and actual tool commands. Reconcile against actual files,
   lock identities and the reviewed target list. Flag embedded assets and libraries for separate review.
   Check non-selected platform variants against
   target resolution without removing their metadata checks. Missing targets, maps or records block.
3. Derive tool closures in bulk. Require reviewed private execution boundaries, actual tool invocation
   records and complete output accounting. The simplest proof is a lint-only job with isolated inputs and
   a delivery byte-identical to reviewed sources. For transformed outputs require complete origin records
   covering embedded material and generated contributions. A partial link map cannot prove exclusion.
   A runtime edge, shared tool, copied template, shipped build image or network exposure requires separate
   evaluation. `devDependency`, an absent filename or `build_only=true` never establishes non-conveyance.
4. For shipped content compare original notices and sources with actual recipient files. Require a trace
   from pinned upstream inputs through the build record to the exact artifact. Review coverage of preferred
   source, modifications and recipient restrictions. Unsupported transformations require manual review.

Generate candidate digests and grouped gaps in report output to support review. Reuse existing package
manager data and packaging records. Manual review covers source ownership, packaging boundaries, recipient
terms and exceptional files, without an inventory-sized permission list. A digest detects drift. It cannot
authenticate authorship, prove that all channels were disclosed or discover copied snippets. Trust the same
reviewed project inputs as the gates. If these facts cannot be established, leave the assessment blocked.

### Rules and evidence

Use `NO_CONVEYANCE` only as a proven use fact, independent of obligation status. For private unchanged
MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, BlueOak-1.0.0, CC0-1.0, 0BSD, MPL-2.0,
GPL-3.0-only, LGPL-2.1-only, LGPL-2.1-or-later and LGPL-3.0-or-later tools verify the
original licensed environment, retained
notices, no external transfer and no covered output or network service. Other known grants require rule
review even if the legacy tier passes. Keep distinct versions and exceptions. Primary texts for review:

- [MIT](https://opensource.org/license/mit): compare the complete original notice for each copied work,
  including the project's own, with recipient-visible bytes. A generic MIT template loses attribution.
- [MPL 2.0 §§1, 3.1–3.4](https://www.mozilla.org/MPL/2.0/): verify unchanged separate source files,
  preserved notices, clear coverage, accessible MPL terms and intact recipient rights. A larger work may
  retain MIT for its own files. A binding MIT-only requirement on MPL-only files conflicts. Modified
  covered files need file-level scope and source review. For an executable accept only a verified build
  mapping to unchanged covered sources shipped alongside it, preserved notices, MPL terms, recipient
  instructions locating the source at no extra charge and no restrictions on source rights. A proven
  omission requires action. A URL alone or unverified correspondence requires review.
- [GPLv3 §§0, 2, 5–6](https://www.gnu.org/licenses/gpl-3.0.html): distinguish running a tool, covered output,
  aggregation and a combined work. Review whole-work terms, change notices, corresponding source and any
  installation information. A confirmed single covered work distributed solely under MIT without another
  grant or exception conflicts with §5. A graph, linkage type or MIT root alone cannot establish that fact.
- [LGPLv2.1 §§2, 5–6](https://www.gnu.org/licenses/lgpl-2.1.html) and
  [LGPLv3 §§2–4](https://www.gnu.org/licenses/lgpl-3.0.html): identify version, changes, headers, linkage,
  notices, library source, permitted modification and reverse engineering, replacement or relinking
  materials and applicable installation information. Dynamic linkage alone is insufficient.
- [AGPLv3 §13](https://www.gnu.org/licenses/agpl-3.0.html#section13): review modification and remote
  interaction and, where triggered, the corresponding source offer to network users even without shipment.
  Keep other service licenses separate. For [Apache 2.0 §4](https://www.apache.org/licenses/LICENSE-2.0),
  review license copy, changed files, retained notices and applicable NOTICE content before adding support.

Other combinations produce blocking guidance only. Missing context is not a legal conflict. Do not extrapolate
from one license version to another. Validate rule interpretations independently before implementation.

### Decision and report

Run the existing tier classifier for context, then evaluate the original parsed tree independently.
Project deny wins on the normalized expression or any leaf including unchosen alternatives. Required
unknown terms take precedence over missing evidence regardless of AND order. Preserve exact
WITH pairs and check explicit restrictions on their base too. Malformed input or an unknown required grant
stays `UNKNOWN`. AND combines all obligations and requires compatible joint terms. OR selects the first
fully proven coherent option in expression order, retaining the others as explanations. Never mix evidence
across alternatives. Unsupported combinations stay open. Allow and exception reasons supply no evidence.

Emit deterministic text and opt-in JSON schema 2 with synced base revision, mode, delivery digest, inventory
coverage, unchanged tier findings, selected branches, use, rule and clause, obligation, evidence references,
status and next action per occurrence. Preserve all blockers:

- `POLICY_BLOCKED`: explicit project restriction.
- `CONFLICT`: verified mutually incompatible requirements for this delivery.
- `UNKNOWN`: missing, malformed or unrecognized terms.
- `REVIEW_REQUIRED`: distinguish `missing_evidence` from `unsupported_rule` or unresolved legal scope.
- `ACTION_REQUIRED`: established duty with a demonstrated gap, such as a removed copyright notice.
- `SATISFIED`: verified applicable conditions for this scope only.

Inventory or input errors remain nonzero with actionable paths. Never emit a clean partial result.
Exit zero only for complete coverage with all required decisions satisfied, including project-level checks.
Do not treat unselected OR alternatives as additional required uses.

## Risks / Trade-offs

This slice deliberately blocks broad dependency graphs until more rules and output adapters are reviewed.
It cannot clear either pilot by assumption. Graph-only inference misses vendoring and generated output.
Consume one common evidence format first. Native importers for bundlers, compilers and deployment systems
can follow once real records demonstrate completeness. A second scanner, live legal database, blanket
copyleft exemption or hand-maintained package waiver list would not prove fulfillment. Requiring prepared
outputs adds cost in both gates. Measure it before migration and regenerate evidence when inputs change.
