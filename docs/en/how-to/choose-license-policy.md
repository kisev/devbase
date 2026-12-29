# Migrate to the advisory license audit

**Language:** English | [Русский](../../ru/how-to/choose-license-policy.md)

DevBase 0.3.0 still enforces the old policy. Use a disposable checkout to rehearse the
[reviewed update](update-base.md) before changing an existing project.

1. Save the current revision, Task and Lefthook pins, include checksum, manifest and local settings in Git.
   Keep the project's own LICENSE by excluding `core.license` where appropriate. This choice is independent
   of the `core.license-policy` audit. Do not change the license to resolve a warning.
2. Select a revision containing the audit, preview the update and review the diff. Follow the normal sync
   procedure. Verify the runtime and keep the selected task in `pre-push` and `full`, outside fast and hooks.
3. Review project-owned wrappers, AGENTS.md, metadata preparation, CI matrices and publication jobs. Remove
   dependencies on the retired `--prepare`, `--policy`, `--format` and JSON verdicts in the project change.
   Review independent release conditions with their owner. Never silence the entire job to ignore a warning.
4. The audit identifies and ignores legacy `[license.policy]` lists, package exceptions and `mit-v1`
   compatibility settings. Existing files are left intact. Preserve `[license.inventory]` required_locks
   to report gaps in expected coverage. See [inputs and coverage](../reference/license-policy.md).
5. Run the checks offline after setup. Confirm that a license warning reaches the logs and subsequent tests run.
   In the disposable checkout, verify a failing product test still stops the gate.

```bash
task --offline dev:check
task --offline dev:check-core-license-policy
task --offline pre-push
task --offline full
```

A successful audit means the task completed. Inspect project terms, package versions, use during development
and evidence of distribution. Investigate unknowns and potential obligations against the actual artifact.
No exception list or automatic dependency change is required.

To roll back, restore the previous reviewed revision, matching pins, checksum, manifest and settings together.
Restore its runtime through the normal setup procedure. Earlier pins restore their earlier enforcement behavior.
