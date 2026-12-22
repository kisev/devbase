# uv 0.14.0 schema

The original [schema](https://github.com/astral-sh/uv/blob/5fa93ac02c84eea0a6dd6eb672562b94d79a75a6/uv.schema.json)
and [MIT license](https://github.com/astral-sh/uv/blob/5fa93ac02c84eea0a6dd6eb672562b94d79a75a6/LICENSE-MIT)
are unmodified. Keep [both copyright notices](LICENSE-MIT) with copies.
The [generator](https://github.com/astral-sh/uv/blob/5fa93ac02c84eea0a6dd6eb672562b94d79a75a6/crates/uv-dev/src/generate_json_schema.rs)
combines settings and workspace `ToolUv`. All 168 references resolve within the schema.

Review the schema, internal references, upstream grant, notices and compatibility when
changing `core/tools.toml`'s uv pin. Update the version and hashes in `scripts/devbase.py`
and rerun `tests.test_tombi_uv`. Never refresh these files from a user's Tombi cache.

- `uv.schema.json` SHA-256: `a37fe9fb7987cc0ade5abbaa77e1cf619b66fbb93a6c8754280c869e117e58c5`
- `LICENSE-MIT` SHA-256: `1cc45f0d9906624c92d834f7890c75f1f6fc6e5216743a8a26cb089dd0ca72b3`
