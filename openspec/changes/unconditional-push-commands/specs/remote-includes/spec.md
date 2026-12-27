# remote-includes

## ADDED Requirements

### Requirement: Simple unconditional pre-push entries run on every push

DevBase MUST force a pre-push group only when the effective merged Lefthook dump shows that the whole group consists
of simple unconditional `commands` and/or `jobs` using only allowlisted non-filtering options and no file templates.
Any filter, condition, unknown option or personal addition outside that shape MUST keep native selection.

#### Scenario: Equivalent commands and jobs on empty and real pushes

- **WHEN** a project configures an equivalent simple unconditional `commands` or `jobs` pre-push group and pushes
  with empty stdin, matching upstream, a new branch, an empty commit ahead, multiple refs or a deletion
- **THEN** the configured entry runs exactly once per push, receives the original arguments and stdin with its final
  line feed, preserves order and multiplicity, and a body exit code 42 rejects the push while 0 allows it

#### Scenario: Native filters and exclusions are preserved

- **WHEN** the effective pre-push group contains a filtered or personal filtered entry, or `LEFTHOOK_EXCLUDE` matches
  an entry name or tag
- **THEN** the group is not forced when filtered, the unmatched `glob` runs zero times, the matching `glob` runs
  once, exclusions remain honored, and no group or LFS invocation is repeated

#### Scenario: Boundaries stay fail-closed on the effective dump

- **WHEN** the effective merged dump contains a conditional option, one of the four Lefthook file-template substrings
  `{files}`, `{all_files}`, `{staged_files}` or `{push_files}`, group-level tag selection or another visible key
  outside the allowlist
- **THEN** DevBase keeps native Lefthook selection instead of widening `--force`, and wrapper bytes and installation
  checks remain unchanged
- **WHEN** a field is absent from the effective merged dump because Lefthook itself drops it
- **THEN** that field is not a classification boundary; the decision and actual dispatch are verified independently
