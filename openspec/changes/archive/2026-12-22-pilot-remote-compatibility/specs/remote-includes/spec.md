# Spec Delta

## ADDED Requirements

### Requirement: Remote task source access is independent of hook repository bindings

After include resolution, remote tasks MUST isolate DevBase Git operations from inherited consumer
repository, worktree, common directory, index and object store bindings. Shared staged hooks MUST
retain their original index and remain offline.

#### Scenario: Hook environment targets the consumer

- **WHEN** a loaded remote task runs setup with Git bindings pointing to a different repository
- **THEN** `base_source.commit` records the selected DevBase revision and the consumer HEAD and index stay intact

#### Scenario: Project launches Task from a hook

- **WHEN** a project needs to resolve a native Git include from its own hook
- **THEN** both adoption guides MUST show how to isolate the Task invocation before include resolution
  without clearing bindings globally or adding any shared network hook

### Requirement: Integration guidance preserves trust decisions

English and Russian guides MUST identify tool limitations without weakening required gates.

#### Scenario: Task loads a floating include

- **WHEN** callers share a Git cache or pin a checksum on `main`
- **THEN** guidance covers serial invocation and explicit review of changed include bytes independently of sync

#### Scenario: Full SHA-256 reference triggers a finding

- **WHEN** zizmor flags the full 64-character commit in an external `uses:` reference
- **THEN** guidance keeps the complete revision and the finding visible without suppression
