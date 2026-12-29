# Spec Delta

## ADDED Requirements

### Requirement: Agents reuse current verification evidence

The skill MUST distinguish targeted iteration, mandatory final gates and diagnostic measurement.

#### Scenario: Review of unchanged inputs

- **WHEN** authoritative final results exist for the same synced revision, tree and environment
- **THEN** agents cite them during review and rerun affected checks when evidence becomes stale
