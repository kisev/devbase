# Proposal

## Why

DevBase publishes its shared Lefthook remote launcher under `info/lefthook-remotes/devbase-<ref>`, but Lefthook 2.3.3
escapes hyphens in the ref for its cache key. For example, `test-ref` resolves to `devbase-test--ref`, while DevBase
currently writes `devbase-test-ref`, so native Lefthook silently ignores the launcher and loses the remote hook jobs
for hyphenated branches, tags and other named refs. `main`, `0.2.0` and full commit SHAs are unaffected by the
escaping difference.

## What Changes

- Centralize the Lefthook 2.3.3 ref cache-key computation in the DevBase hook launcher and encode every `-` in a ref
  as `--`, so `test-ref` maps to `devbase-test--ref` and the wrong single-hyphen path is never read, checked or
  written.
- Keep the existing supported ref grammar; reject any ref outside the verified form before acquiring the setup lock or
  writing shared hooks, remote cache files or the launcher.
- Keep shared-worktree compatibility, foreign-file protection, symlink refusal, checkout refusal and stale-lock
  behavior unchanged. Existing native paths and bytes for `main`, `0.2.0`, and full 40/64-character SHAs remain
  unchanged.
- Add isolated runtime-hook tests proving cache-key encoding, refusal before writes for unsupported refs, and real
  setup, `lefthook dump`, `dev:hook-check` and `dev:staged` behavior with `test-ref` and a decoy at the wrong path.
- Defer shared documentation, skill guidance, changelog, manifest/sync, aggregate gates, verify and commit to the
  integration owner; no remote Taskfile or loader changes are required for the currently accepted ref grammar.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: require DevBase's shared Lefthook remote launcher cache to use Lefthook 2.3.3's native ref
  encoding and to refuse unsupported ref forms before any shared write.

## Impact

Affected owned paths: `scripts/devbase_hooks.py` and `tests/test_runtime_hooks.py`. Consuming projects using a
hyphenated DevBase ref gain the correct native launcher path after upgrading and running setup; projects on `main`,
`0.2.0` or full SHAs keep their existing cache path. The sibling owner's `remote/taskfile.yml`, `scripts/devbase.py`,
remote-includes/CI tests remain untouched. Out of scope: general ref grammar changes in the remote loader, network
access, consumer repositories, publication and archive.
