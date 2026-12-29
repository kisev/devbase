# Spec Delta

## MODIFIED Requirements

### Requirement: Toolchain pins are installable and comparable

DevBase MUST publish a canonical tool version table for the profiles it supports. Every selected tool declaration MUST
resolve in the project's toolchain manager and install and invoke successfully in a clean environment. A consuming
repository's toolchain configuration MUST remain project-owned, and `dev:check` MUST report version drift without
silently rewriting it.

#### Scenario: Clean installation validates the baseline

- **WHEN** a clean environment installs the DevBase-selected tools
- **THEN** every declared registry identifier resolves, every binary starts, and no shim reports a missing version

#### Scenario: Drifted tool version is reported

- **WHEN** a project pins a tool version different from the canonical DevBase version
- **THEN** `dev:check` reports the tool name, project version and canonical version, and writes no files

#### Scenario: Exact string and table pins are compared identically

- **WHEN** one project pins a tool as a string and another pins the same tool in a table with one exact `version` string
  consisting of three dot-separated ASCII numeric components, including calendar-like versions and backend-qualified
  keys
- **THEN** both comparisons report the same `TOOL_DRIFT` warning when the versions differ, report no drift warning when
  they match, exit with the normal check status and do not rewrite `mise.toml`

#### Scenario: Ambiguous pin form is distinguished from a match

- **WHEN** a project has an ambiguous or non-comparable string or table pin for a canonical tool, such as a version
  range, `latest`, an incomplete version, an empty or multiline string, non-ASCII digits, a list of versions or a table
  without one exact string version
- **THEN** `dev:check` reports a separate `TOOL_AMBIGUOUS` warning naming the tool without echoing the pin value, does
  not report `TOOL_DRIFT` for that tool, exits with the normal check status and does not rewrite `mise.toml`
