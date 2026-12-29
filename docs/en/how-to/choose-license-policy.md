# Migrate to advisory license reporting

**Language:** English | [Русский](../../ru/how-to/choose-license-policy.md)

DevBase 0.3.0 still enforces the old policy. Rehearse [migration](update-base.md) in a disposable
clone. Preserve your license by excluding `core.license` if the MIT template does not apply.
The independent `core.license-policy` component produces an advisory report.

Transfer your required lockfiles to `DEVBASE_LICENSE` in the root Taskfile. Use the holder and year
when selecting the MIT template. Adapt this example to the expected inventory.

```yaml
vars:
  DEVBASE_LICENSE:
    map:
      copyright_holder: Example Organization
      copyright_year: '2026'
      inventory:
        required_locks: [package-lock.json]
```

Remove dependencies on obsolete policy lists, exceptions, `mit-v1`, `--prepare`, `--policy`,
`--format` and JSON verdicts from project wrappers and CI after review. Keep independent release
conditions. Run `task --offline dev:check-core-license-policy`. Inspect missing evidence, unsupported
expressions and possible conflicts against the actual distribution. An exit code alone proves no coverage.

With tiers, keep reporting in `pre-push` and `full` only. Verify a warning allows subsequent tests to
run and a failing product or security check still blocks the job. See [coverage](../reference/license-policy.md).
