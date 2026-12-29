# Design

## Trust boundary

The trust boundary is the project-owned root Taskfile and Task's native include verification before include commands
run: `vars.DEVBASE_TASKFILE_SHA256: &digest "<sha256>"` is aliased by direct
`includes.devbase.checksum: *digest`. Task 3.55.0 does not template `checksum`, so one YAML anchor is the single source
value. The root Taskfile passes that metadata variable and Task's native `ROOT_TASKFILE` path to the entrypoint. The
entrypoint inspects only that actual root with a strict non-YAML parser: anchored digest under top-level `vars`, and
`taskfile`, `flatten: true` and `checksum` directly under the single `includes.devbase` block. It canonically matches
that `taskfile` (literal or `{{.DEVBASE_TASKFILE | default "..."}}` substitution honoring env override) to native
`.TASKFILE`, rejects duplicate/ambiguous matching includes in other entries while preserving distinct project includes.
An untrusted root or code already executing inside include cannot be fixed from inside; unproven association, alternate
root without checksum or mismatched nesting is refused before candidate execution.

The entrypoint computes SHA-256 of the candidate checkout's `remote/taskfile.yml` and compares it with the root value
before launching candidate `scripts/devbase.py`. Equality proves candidate bytes equal bytes Task already checked;
candidate code never reports its own digest. Candidate marker execution and project writes happen only after all checks
pass.

## Target modes

- Local pair `DEVBASE_SOURCE` + `DEVBASE_TASKFILE`: pre-verified exact checkout; target commit is its `HEAD`, digest is
  computed from its regular include file. CI keeps its pinned `--devbase` no-write/no-op behavior.
- Raw SHA URL: target commit is the URL SHA; verified root checksum is required and project Lefthook remote ref must
  match that SHA.
- Moving Git ref (`main`, tag): existing manifest without an explicit target applies its locked manifest commit.
  Updating to another commit, fresh setup and fresh preview require an explicit full target commit
  (`dev:sync -- --target-commit <sha>` or `dev:setup -- --target-commit <sha>`) with the reviewed root include
  checksum. No path resolves a moving ref again; all fetch that exact commit instead of `clone --branch`.
- Self-hosted local relative include keeps local sync semantics. Existing manifest `setup` fetches the exact manifest
  commit, verifies the fetched include bytes equal the declared root checksum before launch, and restores its runtime
  with only old-CLI-compatible flags; it never passes new flags unsupported by 0.2.0 CLI. Explicit old-project
  transition uses a reviewed new sync target, then locked check. Locked read-only checks still use the verified
  runtime cache and do not compare against upstream refs.

## Refusals and old loaders

The remote entrypoint rejects verified-binding mismatches before invoking the fetched engine. The engine also requires
expected target commit/digest for remote writes from fetched checkouts, so old loaders without the new arguments fail
before writes. This is a migration boundary, not protection retroactively granted to old code. Docs describe reviewing
new include bytes, updating the root anchor checksum, warming Task cache and then running setup/check/sync.

## Bootstrap

Bootstrap renders the root include checksum from its own `remote/taskfile.yml` source bytes at render time. Generated
projects remain offline and deterministic; a later upstream main change requires the same reviewed checksum update as
any consumer. Test fixtures that simulate a source checkout supply `remote/taskfile.yml`.

## Rejected alternatives

- Templating `checksum`: not supported by Task 3.55.0 and compares the template text literally.
- Duplicate checksum and environment variable pins: environment values can be overridden by the parent process and two
  values can drift; one YAML anchor is used instead.
- Trusting an included command's self-reported digest, text search of arbitrary Taskfile content or `.TASKFILE`:
  remote `.TASKFILE` is a URL, not the loaded bytes; Task's native `ROOT_TASKFILE` plus strict root nesting is used.
- Resolving a moving ref again at apply time or automatically updating project-owned files/checksums: violates
  reviewed apply and R7–R9.
