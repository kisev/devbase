# Existing consumers

## ADDED Requirements

### Requirement: Existing consumer update workflow

The official skill MUST describe a permission-bound update from the recorded revision to a reviewed
sync target and distinguish focused checks from final acceptance.

#### Scenario: Coordinated update

- **WHEN** updating an existing consumer
- **THEN** verify both sources, shared worktrees, sync and setup, reproduce regressions, run required
  gates once on final inputs and report centralized fixes and agent costs without line counts
