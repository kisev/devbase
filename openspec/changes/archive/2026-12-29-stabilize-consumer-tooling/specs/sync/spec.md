# Spec Delta

## ADDED Requirements

### Requirement: Manifest lists have deterministic wrapping

Sync MUST keep schema 3 provenance and list order intact. It MUST render `profiles`, `components`
and `check_keys` inline when the complete JSON line fits 100 columns, including indentation and
any trailing comma, and otherwise write one item per line.

#### Scenario: Consumer formatting agrees with sync

- **WHEN** a project syncs core with shell.shfmt, python.uv and ci.zizmor at a fixed base revision
- **THEN** Oxfmt 0.84.0 with two spaces and default width accepts the manifest and the next
  preview reports no changes

#### Scenario: Boundary includes punctuation

- **WHEN** a list would produce a 100-column or 101-column line
- **THEN** only the 100-column line stays inline and both round-trip without value changes
