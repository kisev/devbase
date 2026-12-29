# Design

## Context

`scripts/devbase_hooks.py` prints `--force` from `dev:hook-check` only when `_unfiltered_push` accepts the merged
`pre-push` dump. The installed wrapper then performs one `lefthook run pre-push --force` invocation. Lefthook 2.3.3
skips unconditional entries when `@{push}` has no changed files, but `--force` also overrides file filters for every
entry in the group. The pinned dump emits `commands` as a name-keyed object, `jobs` as a list, `glob`/`tags` as
arrays, and merges `lefthook-local.yml` before output.

## Goals / Non-Goals

Goals: equivalent simple unconditional `commands` and `jobs`, verified against the pinned Lefthook dump; preserve
wrapper bytes, one invocation, arguments, stdin, failure propagation, ordering, filters, multiplicity and LFS behavior;
strict fail-closed boundaries for personal and mixed groups.

Non-goals: forcing mixed or filtered groups, changing wrapper protocol or hooks, repeat dispatch, default jobs,
consumer repositories, archive, release or verification gates.

## Decisions

- Classify only the effective merged dump after existing launcher validation. Allow group keys
  `{commands, jobs, parallel, piped}` with at least one non-empty entry and validate `parallel`/`piped` types.
  Reject group `skip`, `only`, `files`, `glob`, `exclude_tags`, `exclude` and every unknown key.
- Validate `commands` as a mapping of non-empty names to entry objects and `jobs` as a list of objects. Allow only
  `run` (non-empty string), `use_stdin` (bool), `env` (string-to-string mapping), `fail_text` (string) and `tags`
  (list of non-empty strings); job `name` is optional but must be non-empty when present. Reject `skip`/`only`, file
  filters and any of the four Lefthook 2.3.3 file-template substrings from `internal/config/files.go` (`{files}`,
  `{all_files}`, `{staged_files}`, `{push_files}`) in `run`. The pinned replacer replaces those exact substrings
  including inside quotes and shell text such as `${push_files}`, while unrelated shell parameters such as
  `${profiles:-prod}` are not templates. Commands have their name in the mapping key; do not invent extra fields.
- Apply boundaries only to the effective merged dump. Fields Lefthook itself omits from the dump, such as `priority`
  on a `jobs` entry, are not visible boundaries; visible unsupported keys such as `interactive`, `timeout`, `root`,
  `stage_fixed`, `files`, `script`, `glob`, `skip`/`only` or `priority` on a command disable forcing. Tests assert the
  preflight decision (`--force` or empty) separately from observable body dispatch.
- Keep `tags` supported because real probes show tags do not skip an entry under the wrapper's invocation; they only
  participate in explicit selection/exclusion such as `LEFTHOOK_EXCLUDE`, which Lefthook still honors with `--force`.
  Group-level `exclude_tags` is rejected because the wrapper never passes tag selection and forcing would override
  intentional exclusions.
- Do not force a mixed or filtered group, and do not invoke Lefthook twice or per job. A second run risks repeating
  jobs, LFS and consuming stdin. Mixed groups remain an explicit contract gap for a later project-policy change.
- Leave `_wrapper`, `_stock`, install/migration and `remote/taskfile.yml` untouched, so existing installations stay
  byte-compatible and only the synced runtime changes. The only behavior change is that previously skipped simple
  unconditional `commands` (and newly accepted simple supported `jobs` shapes) begin running on every push; notify
  owners through docs and changelog.

## Risks / Trade-offs

- Mixed/filtered groups still rely on native Lefthook selection and may skip unconditional entries on empty diffs;
  docs must not promise a universal guarantee.
- A future Lefthook pin can change dump shape. Strict allowlists fail closed to native selection; review pinned dump
  fixtures and update the classifier only with probes.
- Personal configuration that is itself simple unconditional is forced with the group; any personal filter or unknown
  option disables forcing for the whole group. Setup compatibility remains a separate ownership check.
- `LEFTHOOK_EXCLUDE` can exclude by name or tag even under `--force`; preserving that is intentional and tested.

## Migration Plan

Sync the reviewed change into a disposable clone, run the real local Git push probe and targeted hook tests, then
refresh the self-hosted manifest with standard local sync. No hook bytes move and no wrapper migration is needed.
Rollback restores the previous runtime revision.
