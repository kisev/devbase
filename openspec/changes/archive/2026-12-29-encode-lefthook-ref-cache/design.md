# Design

## Context

See `proposal.md`. `scripts/devbase_hooks.py` computes the shared remote launcher target in `_remote_target` and uses
it from `_verify_remote` and `_remote`, which cover setup, hook, hook-check, staged and shared-worktree compatibility.
The current key is `f"devbase-{ref}"`. Native Lefthook 2.3.3 uses
`info/lefthook-remotes/<repository-base>-<escaped ref>` and doubles each hyphen in the ref. A probe against the pinned
Lefthook 2.3.3 in disposable local repositories produced `upstream-main`, `upstream-0.2.0`, `upstream-test--ref`,
`upstream-a.b`, `upstream-a_b`, `upstream-a--b_c.d`, `upstream-_leading`, `upstream-ref--`, `upstream-123----x`,
`upstream-A_Z` and unchanged 40-character SHA keys. DevBase's git URL basename is `devbase`.

## Goals / Non-Goals

**Goals:** one native key computation used by every DevBase hook path; preserve native paths for `main`, `0.2.0` and
full SHAs; never use the wrong single-hyphen path for hyphenated refs; reject forms outside the verified grammar
before shared writes; preserve existing sibling, foreign-file, symlink and lock protections; prove real setup, dump,
hook-check and staged behavior with isolated tests.

**Non-Goals:** changing the loader's accepted ref grammar in `remote/taskfile.yml`, changing `scripts/devbase.py`,
touching sibling-owned tests or docs, adding network access, changing Lefthook pins, editing consumers or running
DevBase aggregate gates.

## Decisions

- Add a small `_lefthook_ref_key` helper in `scripts/devbase_hooks.py` that validates the existing grammar
  `[a-zA-Z0-9_][a-zA-Z0-9._-]*` and returns `ref.replace("-", "--")`. `_remote_target` uses it once to build
  `common / "info/lefthook-remotes" / f"devbase-{key}"`, so all callers share the same native computation and all
  existing safety checks run on the native cache path.
- Keep the existing unsupported-form refusal in `_remote_target` before any path inspection or write. The accepted
  characters are all covered by the native probe: only hyphens are transformed; letters, digits, dots and underscores
  are unchanged. Non-empty forms outside the grammar are rejected by `ValueError("Invalid Lefthook ref")` before
  `_shared_compatibility` acquires a lock or `_remote` writes a launcher. Empty ref remains the existing local-mode
  signal, not an invalid ref.
- Do not inspect, migrate, delete or reject unrelated legacy paths such as `devbase-test-ref`; they are not native
  targets for `test-ref` and must not influence correctness. Shared-worktree compatibility, symlink refusal,
  existing-checkout refusal and foreign file preservation stay on the native target.
- Tests use the existing isolated `RuntimeHooks` harness (private temporary HOME/XDG/TMP and disposable Git
  repositories) and add: a cache-key matrix for `main`, `0.2.0`, hyphenated/dotted/underscored/repeated-hyphen refs and
  40/64-character SHAs; an invalid-form test asserting no hook, lock or cache writes; and a real `test-ref` flow using
  a disposable local upstream branch, real `dev:setup`, native `lefthook dump`, `dev:hook-check` and `dev:staged`,
  with a decoy at the legacy wrong path proving it is ignored.
- Rejected alternatives: patching the remote Taskfile ref grammar (unnecessary and owned by the sibling change;
  existing grammar is within the verified native encoding domain); keeping a fallback that looks at both old and new
  cache paths (could accept the wrong path and mask a broken native cache); migrating or deleting legacy paths (touches
  foreign state without a requirement); probing Lefthook at every hook invocation (slow, network-sensitive and
  unnecessary for a pinned tool version).

## Risks / Trade-offs

- Existing projects with hyphenated refs may have a stale `devbase-<single-hyphen>` launcher from older DevBase; the
  corrected setup writes the native path, leaves the stale path alone for owner review, and native Lefthook ignores it.
  This is intentional preservation of foreign state.
- The escaping rule is version-bound to Lefthook 2.3.3 and the verified grammar. If the pin or accepted ref grammar
  changes, the native probe and helper must be reviewed together.
- The integration test changes refs only in disposable repositories and uses local `file` Git remotes/redirection; it
  must not touch the DevBase checkout's real hooks or the sibling owner's files.

## Migration Plan

Upgrade DevBase to a revision containing this change, then rerun setup for projects using a hyphenated ref so DevBase
publishes the native launcher path. Projects on `main`, `0.2.0` or full SHAs need no path migration. Unsupported refs
fail before writes; owners correct the ref or use a supported form. General documentation, changelog, skill,
manifest/provenance refresh, aggregate gates and commit remain integration-owner work.
