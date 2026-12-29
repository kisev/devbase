# Resolve an update conflict

**Language:** English | [Русский](../../ru/how-to/manage-drift.md)

Run `task dev:sync -- --dry-run` and inspect each reported destination. For a tracked Ruff configuration,
check all three versions before choosing what to keep.

```bash
git status --short --ignored
git diff -- ruff.toml
git diff --cached -- ruff.toml
git show HEAD:ruff.toml
```

A refresh can replace a regular file recoverable from HEAD. It refuses staged or unstaged edits,
partial staging, untracked or ignored work, tracked deletions, links, changed modes and uncertain
recovery. Filters can hide changes from Git status. A conflict at one affected path blocks all writes.
`--resolve overwrite` cannot bypass these checks. Preserve edits privately or commit reviewed changes
with approval, then repeat the preview. Unrelated changes may remain.

Keep a different existing `LICENSE` by excluding `core.license`. For an independently maintained
`tombi.toml`, see [component selection](adopt-components.md). If a file is malformed, repair it and run
the relevant tool. `task --offline dev:check` verifies settings and required mappings. It does not
replace the actual lint or test commands.

## Recover a missing runtime

Keep `XDG_CACHE_HOME` outside the project. The default is `~/.cache`. Each runtime under
`devbase/<commit>/<fingerprint>` must match the reviewed include before launch. Run `task dev:setup`
after checking active hooks. Setup reuses valid records and can restore missing or corrupted known files.
Inspect links, unexpected entries or unsafe permissions with the cache owner first.
Recovery leaves unknown content untouched. Wait for competing writers before retrying.
Replacing a damaged directory requires atomic exchange on Linux. On unsupported filesystems,
use a new private cache and repeat setup. See [the update procedure](update-base.md).
