# Proposal

## Why

With DevBase 0.3.0, Skills stopped before product checks on the same 31 policy denials in three commands.
Those records identify license expressions, including platform variants and repeated locks. They do not
establish 31 incompatibilities with the project's MIT license.

## What Changes

- **BREAKING** Replace built-in license tiers, package exceptions and the custom MIT evaluator with
  advisory reporting backed by existing open-source tools. Retire policy verdicts and their report schemas.
- Keep the selected task name, tier placement and offline execution. Findings, missing evidence, unsupported
  inputs and scanner failures must be visible and must never fail development, push, CI, merge or release.
- Identify the actual project license independently of template generation. Distinguish tools used during
  development from distributed components. Report compatibility, obligations and uncertainty with evidence.
- Preserve actual failures in tests, security checks, trusted runtime verification and other gates.
- Provide migration instructions for pinned projects and explicit legacy settings. Keep the optional
  MIT template, current tool pins and unrelated project policies. No editing Skills, Vibe or live CI,
  no new licensing engine, legal certification, automatic relicensing or dependency replacement.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `licenses`: retire the enforcement engine and define the advisory report and failure behavior.
- `gates`: separate the scheduled report from blocking results.
- `profiles`: keep the existing selected task as an advisory interface.
- `sync`: fingerprint the actual adapter inputs after removing the policy table.
- `governance`: document the transition and retire reliance on the removed allowlist.
- `skill`: communicate report interpretation, coverage gaps and migration.
- `stacks`: align unsupported input and Rust guidance with advisory evaluation.
- `bootstrap`: align generated projects and their documentation.
- `docs-site`: retain the supported toolchain while reporting unsupported manifests.
- `tauri`: remove automatic licensing vetoes from the template.
- `security`: keep independent security gates blocking and separate from license findings.

## Impact

Second in the proposed queue, after `deduplicate-devbase-verification` and before `simplify-devbase-runtime`.
The historical 0.3.0 pin keeps its behavior. Migration requires a reviewed base update. Existing project-owned
prerequisite scripts, CI conditions and local rules may still block until their owners update them.
No consumer deployment, commit, archive or release is authorized here.
