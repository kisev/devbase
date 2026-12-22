# Spec Delta

## ADDED Requirements

### Requirement: Optional offline uv schema validation

`overrides.tombi_uv` MUST accept only unique exact project-relative `pyproject.toml`
paths with `docs.tombi` selected. Ordinary lint and format MUST retain their coverage.
After successful lint the tree check and staged lint job MUST run at most one extra offline
Tombi batch over selected working copies, respecting native file and lint exclusions.
Absent or empty opt-in and empty staged intersections MUST add no invocation.

#### Scenario: Explicit scope and filters

- **WHEN** a root file and a nested path with spaces are opted in and format alone is disabled
- **THEN** a string `tool.uv.package` fails and a Boolean passes regardless of cache state
- **AND** files excluded from lint remain outside the extra validation

#### Scenario: Partial stage

- **WHEN** only the nested file is staged and its working copy differs from the index
- **THEN** the staged job validates that working copy and ignores the unstaged root file

### Requirement: Verified uv schema input

The synced runtime MUST bind the original uv 0.14.0 schema, MIT notice and provenance to
the DevBase revision and tool pin. Missing or corrupt evidence, unsafe paths and conflicting
directives MUST fail closed without fetching replacements.

#### Scenario: Broken evidence

- **WHEN** the verified schema is removed or altered after sync
- **THEN** offline validation fails even with a populated user cache

#### Scenario: Conflicting schema

- **WHEN** a selected file redirects validation to a permissive schema
- **THEN** the check fails without accepting that schema as evidence
