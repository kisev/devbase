# Legacy manifest

**Language:** English | [Русский](../../ru/reference/manifest.md)

This page describes older pins such as DevBase 0.3.0. Those releases keep their original loader,
runtime and rules. Read the matching version's documentation when maintaining them.

| Earlier input | Current source |
| --- | --- |
| `.devbase/config.toml` | Taskfile lists, license inputs and native tool settings |
| `.devbase/gates.toml` | Project tasks and [tier validation](gates.md) |
| `.devbase/manifest.json` schema 3 | Reviewed repository, commit and include checksum in the [Taskfile](config.md) |

Previously `base_source` identified the checkout, `runtime_sha256` identified the cache and
the manifest tracked delivered files. Today Git history records project settings. The verified
include binds the runtime checksum independently of the cache.

Inventory the old choices, hook jobs, project requirements and CI callers in a separate clone.
Transfer them before retiring legacy files in a reviewed change. Current setup refuses an existing
`.devbase` directory. It never imports or removes it. To roll back, restore the matching pin,
loader and project files together. See [Update the base](../how-to/update-base.md).
