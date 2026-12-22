# Consumer rehearsal

## ADDED Requirements

### Requirement: Independent evidence precedes pin promotion

The skill MUST require independent regression results and authorization before
advancing the live manifest or CI pins. It MUST explain physical links, stock
template variants, safe WIP transfer and writable ignored paths.

#### Scenario: Pending regression

- **WHEN** any owner has an unresolved result despite a successful dry run
- **THEN** the update stays in an independent clone and live pins remain frozen
