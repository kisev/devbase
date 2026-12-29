# Tasks

Queue position 2. Run after deduplicate-devbase-verification and before simplify-devbase-runtime.
This order serializes changes to verification guidance, selected task dispatch and runtime fingerprints.
There is no dependency on an unreleased consumer. Each task below follows the preceding one.
One author owns shared paths and this checklist. Serialize Task calls sharing a cache. Keep operational
evidence in reports. Update only verified task boxes. Do not edit consumer projects or archived plans.

## 1. Prove the replacement before changing the gate

- [x] 1.1 No code dependency. Own tests/fixtures/licenses/, tests/test_pack_license.py and
  docs/{en,ru}/reference/license-policy.md. Prove a ready-made inventory and compatibility combination
  using disposable projects, a real offline invocation and redistributable examples. Include a known
  compatible pair, a contrasting pair, an unsupported expression, a development tool outside lockfiles,
  the same dependency bundled versus internal and a missing project grant. Verify provider versions,
  input coverage, direction, expected evidence, uncertainty and offline behavior. Record the comparison
  and selected provider in both locales. If none meets the contract, return findings before integration.

## 2. Replace policy enforcement

- [x] 2.1 After 1.1, own packs/licenses/, scripts/devbase.py, scripts/diagnose.py, stacks/core/checks.toml,
  tests/test_pack_license.py, relevant tests/fixtures/, `tests/test_{devbase_core,base_source,runtime,diagnose}.py`,
  docs/{en,ru}/reference/license-policy.md and changelog/{en,ru}.md. Keep the public invocation and
  template, replace custom decisions with the proven adapter, retire obsolete policy inputs and cover
  legacy configuration. Refresh self-hosted .devbase/manifest.json only via reviewed local sync.
  Run the named unittest modules. Prove a usable report for multiple locks with duplicate platforms,
  an actual conflict, missing required inventory, ignored legacy overrides, bad output, timeout and
  absent tools. Verify tool failures remain visible, corrupt runtime still fails, a second sync
  reports No changes and neither the index nor a project-owned LICENSE is rewritten by the audit.

## 3. Carry the result through every supported entrypoint

- [x] 3.1 After 2.1, own the self-hosted gate and task declarations, templates/bootstrap/, stacks/ci/,
  `tests/test_{dogfood_gates,compact_gates,offline_project,ci_workflows,security,bootstrap_*}.py`,
  docs/{en,ru}/how-to/, docs/{en,ru}/reference/{gates,ci,stacks,security}.md and associated generated
  self-hosted outputs via reviewed sync. Retain the selected report in pre-push and full and preserve
  unrelated gates. Exercise rendered templates and real offline Task calls in a disposable consumer.
  Verify check, pre-push and full reach product tests after a 31-occurrence sample, a confirmed conflict
  and an unavailable scanner. Inject a failing product test and a failing security check separately.
  Verify their original failures still stop the relevant path. Use offline CI and publication fixtures
  to check continuation without pushing or publishing anything.
- [x] 3.2 After 3.1, own AGENTS.md, README.md, docs/ru/README.md, skills/devbase/, docs/{en,ru}/,
  `stacks/*/README.md`, templates/planning-rules/, changelog/{en,ru}.md and
  `tests/test_{devbase_skill,docs_examples,planning_rules,toolchain}.py`. Document coverage, migration,
  old pins, removed report semantics, project wrappers, CI preparation and rollback. Replace obsolete
  policy assertions with behavior tests. Verify both locales, the named test modules and an offline
  0.3.0 upgrade and reversal on a disposable consumer, preserving legacy config and unrelated checks.

## 4. Integrated acceptance

- [x] 4.1 After 3.2, own only this checklist and the execution report. Run strict OpenSpec validation
  for this change and all active specs, verify every scenario against the actual candidate, obtain
  independent review and complete mandatory local verification including a real task full. Report
  executed checks, coverage gaps, failures, skips and remaining findings. A missing compatibility
  implementation fails acceptance of this feature even though an individual audit cannot veto a release.

## Workflow follow-up

- Keep specification sync, archive, commit, consumer adoption and release subject to explicit approval.
