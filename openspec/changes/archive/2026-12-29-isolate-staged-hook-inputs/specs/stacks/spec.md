# Spec Delta

## ADDED Requirements

### Requirement: Staged path readers see indexed content

After sync from `d3c67ea` to this revision, native staged path readers MUST see
the active index's regular file bytes and executable modes at their original relative
paths. This supersedes the earlier working-copy rule for staged Tombi including
`overrides.tombi_uv`. Tree jobs MUST retain working-copy semantics and native filters.

#### Scenario: Split edits

- **WHEN** a nested opted-in pyproject, TOML formatting, YAML or a project reader sees
  invalid staged input and a valid working copy
- **THEN** the commit fails
- **AND** reversing the inputs passes the staged check while tree checks still see the edits
