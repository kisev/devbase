# Design

## Context

`_publish_runtime` computes a content-addressed runtime directory under the user's private DevBase
cache. `_cache_matches` validates the path, file set, and content fingerprint. Publication currently
stages a checked copy, but restore first renames an invalid target away and then renames the stage
into place; it also places the displaced record in a temporary directory that is automatically
removed. See the proposal and `specs/sync/spec.md` for the required behavior.

## Goals / Non-Goals

**Goals:**

- Keep same-key cooperating writers serialized and make reader validation/launch observe only
  verified content.
- Preserve unknown/untrusted records in place and avoid any automatic quarantine or cleanup.
- Keep valid cached records immutable and reusable.
- Retain current cache layout and CLI behavior.

**Non-Goals:**

- Recover records containing unknown content, links, or unsafe paths.
- Coordinate with non-cooperating writers or guarantee behavior on unsupported/network filesystems.
- Add cache cleanup, a quarantine feature, or a cache format migration.

## Decisions

- **Use an exclusive bounded per-key lock for publishers.** The lock is scoped to one
  content-addressed runtime key so unrelated revisions remain independent. Writers wait at most ten
  seconds; locks are released by the OS on process exit and are never removed based on age or PID.
  Readers do not acquire this lock because the real remote Task entrypoint validates the complete
  content-derived digest immediately before launching the engine. After publication, the key parent
  contains only the runtime directory and its expected private, single-link regular lock file.
- **Build one strict inventory for every cache decision.** Walk with `os.scandir` and
  `DirEntry.stat(follow_symlinks=False)`, explicitly surfacing failures from root `lstat`, directory
  enumeration, and entry stat as path-bearing errors. Never treat a partial/empty observation as a
  safe subset. Only a genuinely absent key is an absent record. Existing files and directories must
  be subsets of the expected paths; missing expected files are repairable. Files must be regular
  non-symlinks with link count one, and every present directory must be an expected ancestor.
  Unknown entries, special files, links, or unsafe cache/key roots are never moved, copied, or
  deleted.
- **Build and verify a complete sibling staging tree, then atomically exchange it with an existing
  damaged record.** The stage remains on the same filesystem. Linux `renameat2(RENAME_EXCHANGE)`
  gives readers either the pre-exchange record or the complete verified replacement without an
  absent-key interval. If atomic exchange is unavailable, refuse before mutation. For a missing key,
  publish the complete stage with one same-filesystem rename. Reuse an already-valid target without
  touching it. Once the exchange has happened, never exchange the old damaged generation back to the
  published key, including when post-exchange verification fails; report failure and leave the
  published path in place for independent inspection/retry.
- **Treat process interruption as a recovery state, not permission to clean up.** A crash before
  exchange leaves the prior key intact; a crash after exchange leaves the verified new generation at
  the key. The OS releases the writer lock, and retry either repairs the prior known-only record or
  reuses the already-valid generation. Abandoned sibling staging data is not automatically cleaned.
- **Exercise integration recovery at the owner boundary.** A symlink replacing an expected runtime
  file makes `dev:setup` fail closed while preserving the symlink, its target bytes, the manifest,
  and the absence of a marker execution. Only the test fixture, acting as owner, removes the link
  before retrying setup and checking the restored regular file. A separate unknown symlink remains a
  refusal case.
- **Prove reader safety at the actual entrypoint.** The remote Task wrapper recomputes the runtime
  digest and refuses to launch on mismatch. Atomic directory exchange means that a scan spanning the
  rename cannot produce a successful digest from the damaged pre-exchange generation; a successful
  digest identifies the expected content, and the engine path resolves through the now-published
  target. A post-exchange verification failure does not roll the address back to damaged bytes.
- **Keep the implementation standard-library-only.** Considered alternatives were adding a locking
  dependency (rejected because runtime must stay offline and stdlib-only), deleting and recopying in
  place (rejected because readers could see partial bytes), and moving damaged content to an
  automatic quarantine (rejected because unknown data must remain at its original path).

## Risks / Trade-offs

- [Atomic exchange and lock semantics vary across filesystems] → Use only the supported local Linux
  exchange primitive for damaged records and fail closed before mutation when it is unavailable;
  bound lock waits and rely on OS descriptor cleanup after process death.
- [A reader may validate while a writer exchanges directories] → Test the real remote Task guarded
  launch against a damaged generation and while the writer still holds its lock after exchange;
  assert that damaged marker code never executes and the second writer has not acquired the lock
  before the reader completes.
- [A directory may be only partially observable] → Any failed enumeration/stat aborts before staging
  or exchange with the offending path in the error. A regression injects EACCES into a nested
  directory containing unknown bytes, restores permissions, and proves the original inode/data
  remain and no copy was made.
- [Post-exchange verification can fail] → Never reverse the exchange. Surface a non-success result
  while leaving the published address on the exchanged generation; a forced-negative verification
  test proves one exchange only and verifies a subsequent real guarded launch cannot reach the old
  marker engine.
- [Validating before every launch has a cost] → Preserve the current full-content validation and
  avoid changing valid cache records; do not weaken validation for speed.
- [A lock file or abandoned transaction may remain after a crash] → Never infer staleness from age
  or PID alone; fail closed or allow a later owner to resolve it only when its contents are fully
  understood.

## Migration Plan

No cache migration is required. Existing valid records remain reusable. Damaged records containing
extra or unsafe entries require explicit owner action before a later retry can recover them. On
platforms without the atomic exchange primitive, valid reuse and new-key publication remain
available, while replacement of an existing damaged record fails closed. Do not delete old cache
data automatically.
