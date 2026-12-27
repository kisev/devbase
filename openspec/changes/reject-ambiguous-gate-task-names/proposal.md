# Proposal

## Why

Explicit gate arrays and selected `[profile_checks]` mappings accept strings that Task interprets as flags, variable
assignments or recursive entry points. Validation can report `ok`, and tier execution then runs `default` or an
unintended task instead of the declared check. Compact declarations already reject such names.

## What Changes

- Validate every task name in explicit `required`, `fast`, `pre-push` and `full` arrays and every selected
  `[profile_checks]` mapping before any child Task process starts in `gates`, `check`, `measure` and every tier.
- Reject empty or whitespace-only names, names containing a NUL byte, flags, assignments and direct recursive gate
  entry points while preserving namespaced project names, order, repetition, independent tiers, compact declarations
  and selected mappings.
- Report the gates file path, key and array position (or mapping key) without echoing the rejected value.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gates`: validate explicit gate task names before dispatch and report precise diagnostics while keeping legal
  explicit and compact declarations unchanged.

## Impact

The engine and gates tests change, with localized gate and CLI references and both changelogs. Consumers with an
invalid explicit name now fail before task execution; valid declarations keep their order, repetition and mappings.
Out of scope: profile-check identity and license policy changes, compact syntax changes, automatic migration,
consumer repositories, and publication operations.
