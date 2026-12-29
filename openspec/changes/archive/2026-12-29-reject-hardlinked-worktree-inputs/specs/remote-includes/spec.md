# Shared setup

## ADDED Requirements

### Requirement: Shared setup requires a single link for each input

After sync from `9953931`, setup MUST require regular files with exactly one
link for `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml` and
`.devbase/manifest.json` in both the initiating and adjacent worktrees.

#### Scenario: An alias has matching bytes

- **WHEN** either side contains a hard-linked input
- **THEN** ordinary setup, preview and approval MUST name the path and refuse
  before recommending migration, moving hooks or changing their bytes or modes

#### Scenario: Independent files

- **WHEN** both sides have identical single-link files and reviewed stock wrappers
- **THEN** preview and authorized migration MUST still succeed
