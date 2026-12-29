# Spec Delta

## ADDED Requirements

### Requirement: Shared Lefthook remote cache uses native ref encoding

DevBase MUST place and verify its shared Lefthook remote launcher at the cache key computed by native Lefthook 2.3.3:
`<repository-base>-<ref with every '-' replaced by '-->`. The DevBase repository base is `devbase`. The check MUST use
the native key for setup, hook, hook-check, staged execution and shared-worktree compatibility, and MUST NOT rely on a
legacy single-hyphen path such as `devbase-test-ref` for a ref that natively encodes to `devbase-test--ref`.

#### Scenario: Hyphenated ref uses the native doubled-hyphen key

- **WHEN** a project installs or checks DevBase hooks for ref `test-ref`
- **THEN** the launcher is written and verified at `info/lefthook-remotes/devbase-test--ref/remote/lefthook.yml` and the
  legacy `devbase-test-ref` path is neither read nor written

#### Scenario: Existing ref forms keep their native path

- **WHEN** a project uses `main`, `0.2.0`, or a full 40- or 64-character commit SHA
- **THEN** its DevBase launcher path remains `devbase-main`, `devbase-0.2.0`, or `devbase-<sha>` respectively

#### Scenario: Dots, underscores and repeated hyphens are encoded natively

- **WHEN** a supported ref contains dots, underscores or repeated hyphens, for example `a-b_c.d` or `123--x`
- **THEN** each hyphen is doubled while other supported characters stay unchanged, producing `devbase-a--b_c.d` or
  `devbase-123----x`

### Requirement: Unsupported ref forms refuse before shared writes

DevBase MUST reject a non-empty ref outside its verified acceptable grammar (`[a-zA-Z0-9_][a-zA-Z0-9._-]*`) before
acquiring the setup lock or writing shared hook wrappers, backup directories, remote cache files or launcher bytes.
Existing hooks and foreign files at unrelated or legacy paths MUST remain untouched.

#### Scenario: Path-like and malformed refs fail closed

- **WHEN** hook setup, hook-check or staged execution receives an unsupported ref such as `../main`, `a/b`, `-main`,
  `.main` or a ref containing whitespace
- **THEN** the command fails with an invalid-ref diagnostic and leaves the hooks directory, shared Lefthook cache,
  launcher and lock state unchanged

#### Scenario: A wrong legacy cache path is ignored

- **WHEN** a decoy launcher exists at `devbase-test-ref` while the project uses `test-ref`
- **THEN** setup writes and verifies the native `devbase-test--ref` launcher, leaves the decoy unchanged, and native
  `lefthook dump` loads jobs only from the native path

### Requirement: Native-ref setup works through real Git hooks and staged execution

For a hyphenated ref such as `test-ref`, a disposable project using the real installed Git hooks MUST complete setup,
resolve the DevBase remote jobs in native `lefthook dump`, pass `dev:hook-check`, and run the staged hook path
successfully on a staged file.

#### Scenario: Real setup, dump, hook-check and staged succeed for test-ref

- **WHEN** a disposable project configured for `test-ref` runs `dev:setup`, native `lefthook dump --format json`,
  `task --offline dev:hook-check`, and `task --offline dev:staged` with a staged file
- **THEN** setup publishes the native launcher, dump shows the DevBase remote jobs, hook-check exits zero and staged
  exits zero after running the project hook
