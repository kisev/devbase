# Design

## Context

See `proposal.md` for motivation. `load_project_config` parses and validates `[license.policy] allow`, and
`cmd_licenses` calls it before loading a custom policy table, selecting legacy or `mit-v1`/preview behavior, or
building an inventory. `load_license_policy` separately parses the `allow` array of the canonical or supplied
policy table. The evaluator currently lets any token in either allow list become `ALLOWED`, including the
reserved `UNKNOWN` leaf produced for missing or malformed metadata.

## Goals / Non-Goals

**Goals:**

- Reject the exact reserved `UNKNOWN` marker after whitespace trimming in both allow inputs before scanning.
- Name the invalid field and reuse the existing fail-closed CLI error path in both modes and both output formats.
- Preserve reviewed additional identifiers, SPDX AND/OR/WITH evaluation, per-package exceptions with reasons,
  project deny precedence, schema version 1 and legacy JSON v1.

**Non-Goals:**

- Do not change evaluator precedence or exception matching, reject other unlisted identifiers, add JSON fields
  or CLI flags, or modify scanner/network behavior.
- Do not edit manifest, changelog, docs, skill, consumer repositories, or run shared gates in this slice.

## Decisions

- Validate in `load_project_config` immediately after the existing allow entry checks and in
  `load_license_policy` after the existing array validation. Both run before any inventory scan; the project
  config loader runs before either mode is selected. Compare `entry.strip() == "UNKNOWN"` so padded variants
  cannot bypass validation while correctly preserving other exact identifiers.
- Keep the error in the existing `DevbaseError` path used by `main` (stderr, non-zero exit). The project
  config message names `license.policy.allow`; the policy table message names `allow` and its table path.
- Do not validate only inside `_classify_license_leaf`: that runs after scanning, is bypassed by `mit-v1`
  legacy reporting for invalid configs, and would not provide pre-scan configuration rejection. Do not reject
  arbitrary reviewed allow IDs to fix this marker only.
- Leave `evaluate_license_package`, `_classify_license_leaf`, tree evaluation and raw expression exception
  matching untouched so exceptions with `reason` and `deny` priority keep their established resolution.

## Risks / Trade-offs

- Existing projects with `allow = ["UNKNOWN"]` will now fail validation instead of passing. This is required;
  owners must review the affected evidence and use an address-specific exception with a reason, and no
  automatic exclusion is added.
- Whitespace is normalized only for detecting the reserved marker; existing trim behavior for valid allow
  entries is unchanged, avoiding unrelated policy changes.
