# Design

## Context

`mise up` edits the project file. Sync fingerprints `core/tools.toml` and reports drift without rewriting project
pins. Bootstrap templates and the reusable docs workflow also carry literal versions.

## Goals / Non-Goals

Keep all seven exact pins reproducible. Preserve the Python 3.12 compatibility floor, project ownership of tool
selection and offline operation. Leave global CLI versions and existing consumer checkouts alone.

## Decisions

Use the local pins as inputs to a reviewed catalog update. Node reports the Lithium LTS line. Regenerate affected
npm locks with npm in isolated staging directories and review license metadata. Keep network access confined to
preparation. Generate managed files through sync after all input changes. Do not mask drift or relax checks.

Markdownlint follows the eight generated Claude aliases into the already excluded `.agents/skills` tree.
List only those eight paths in DevBase's local markdownlint overrides. Keep consumer templates, authored skills
and mdformat unchanged. Check link targets, skill file hashes and a failing Markdown probe next to the aliases.

## Risks / Trade-offs

Major runtimes can change output or installation behavior. Test binary startup and representative rendered projects.
Keep historical measurements intact. If a dependency fails the policy, block promotion and report the package.
