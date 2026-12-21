# Tasks

## 1. Align the shared baseline

- [x] 1.1 One owner, no dependencies: align the seven `mise.toml` pins in `core/tools.toml`, `templates/`, `stacks/`,
  tests, `AGENTS.md`, `skills/devbase/`, current EN/RU docs and changelogs. Regenerate affected npm locks before
  syncing `.devbase/` and `.github/`. Check licenses, focused toolchain, bootstrap, skill and CI tests, then verify
  repeated sync and a clean check. Preserve project-owned pins, gates and the Python compatibility floor.
  Own the local `.devbase/config.toml` markdownlint paths and generated `.markdownlint-cli2.jsonc` in the same
  sync. Verify eight OpenSpec aliases, unchanged skill content and lint coverage of adjacent Markdown.

## 2. Verify reproducibility

- [x] 2.1 After 1.1 the same owner records clean install, binary startup and check results in both
  `docs/{en,ru}/reference/baseline.md` files. Run the unit suite, `task fast`, `task pre-push`, `task full` and
  `openspec validate --all`. Record advisory verification in this change after the baseline.
