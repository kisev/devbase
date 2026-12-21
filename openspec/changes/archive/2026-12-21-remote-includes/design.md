# Design

## Context

The operator's original intent was to use `lefthook` remote configs and Taskfile remote includes so
a consumer repository only adds references to the DevBase GitHub repository. The remote include
should make DevBase tasks available; running a setup task should perform the project configuration,
including temporarily fetching or caching DevBase source when needed. No persistent local DevBase
checkout is intended.

The current foundation encoded D1 (`materialized managed files, not network includes at hook time`)
and built `dev:sync`/`dev:check` around a local checkout path (`source`, `../devbase`, or
`--devbase`). That made the Vibe integration depend on a sibling clone and an untracked symlink in a
worktree. This change supersedes D1 for consumer adoption.

## Decisions

### D1. Remote includes are the consumer entrypoint

DevBase MUST publish stable files consumed directly from GitHub:

- a remote Taskfile included by the project root `taskfile.yml`;
- a remote lefthook config referenced by the project root `lefthook.yml` remotes.

The documented primary ref is `main`, so consumers receive DevBase updates while the project is in
development. Release tags MUST work through the same mechanism after a release; users may also use a
full commit SHA when the tools support it. Commit pinning MUST NOT be required for normal adoption.
The exact URL syntax and remote paths are documented in the repository README and skill.

Task 3.55 remote Taskfiles and lefthook 2.3.3 remotes were verified to support repository includes;
Task caches downloaded remote files under the project task cache and lefthook clones remote config
repositories into git metadata for remote execution. Those tool-managed caches are not DevBase
checkouts and MUST NOT appear as project-owned files or be committed.

### D2. Setup task obtains the base explicitly and on demand

The remote Taskfile MUST expose tasks sufficient to start adoption, including `dev:setup`, `dev:sync`,
`dev:check`, `dev:gates`, and `dev:measure`. `dev:setup` MUST work without a pre-existing DevBase
checkout: it resolves the selected ref, fetches the repository or archive into a temporary directory
or private cache, and then runs existing DevBase setup/sync logic against the project. Temporary
source is cleaned up or left only in a tool/private cache; it is never committed into the consumer
repository.

A local `DEVBASE_SOURCE` override MAY be supported for offline tests, CI fixtures, and DevBase
self-development, but it is not required by normal consumers and MUST NOT be part of the default
project configuration. Setup MUST fail clearly on network/auth errors and must not silently claim
success.

### D3. Remote task and hook definitions preserve component selection

Remote includes supply shared task/hook definitions, but optional component tools remain opt-in.
Static remote hook jobs MUST check the project's selected effective components before running and
skip when their component is not selected. Core lefthook jobs behave the same way if
`core.lefthook` is excluded. This avoids forcing unselected tools on a project while keeping the
root lefthook configuration remote.

Task names for selected component checks must remain available from the remote include or from a
generated managed file; gate validation continues to require every selected component check in
`full`. Generated project configuration and managed files remain deterministic and reviewable.

### D4. Floating refs and provenance

For a floating ref (`main`), a newer upstream commit is expected and MUST NOT be treated as an
unconditional failure. `dev:check` MUST still detect modified or missing managed files against the
manifest and report genuine drift. The manifest may record the resolved commit and content
fingerprint as diagnostic provenance for the last sync, but updating from `main` is an explicit
`dev:sync` action, not a hard lock that blocks a check solely because upstream advanced. Pinned
refs (tag/SHA) may continue to compare exact provenance when supplied.

### D5. Self-describing repository and optional skill

Repository README/docs and `skills/devbase` MUST explain the remote include snippets and the
`dev:setup` workflow so a person or agent given only the DevBase GitHub URL can integrate it without
loading the skill. The skill remains a convenience wrapper and MUST stay consistent with the docs.

### D6. Existing templates/components remain the source of truth

Setup reuses the existing component catalog, templates, `scripts/devbase.py`, `scripts/bootstrap.py`,
license pack, gates contract, and planning rules. This change adds the remote delivery and setup
plumbing; it MUST NOT duplicate a second template system.

### D7. Consumer defaults and review corrections

Read the ref from Task's resolved `TASKFILE` URL in one acquisition task. Fail on missing or
unsupported refs. Keep explicit CI checkout checks strict. Use Task aliases for default tiers so
project tasks take precedence. Seed missing project-owned gates from selected check metadata and
validate existing mappings without rewriting them. Record a digest of normalized project config
and selected check keys at sync so a floating check can validate the synced state independently
of upstream templates. A changed project input requires explicit sync.

Task 3.55 uses a shallow branch clone for Git includes, and Lefthook 2.3.3 cannot clone an
arbitrary commit as a branch. For SHA pins use a raw GitHub Taskfile URL containing the full
commit and `extends` for the synced `.devbase/lefthook.yml` from that commit. Branches and
tags use native Git remotes in both tools.

## Compatibility and Migration

- New/updated consumer docs and bootstrap templates use remote includes and omit a required
  `source = "../devbase"` setting.
- Existing local self-hosted DevBase dogfooding and offline tests may keep an explicit local
  `--devbase`/`DEVBASE_HOME` override for fixtures; this is internal test/development support.
- The Vibe integration is redone after this change and must not depend on a symlink or persistent
  DevBase checkout.
