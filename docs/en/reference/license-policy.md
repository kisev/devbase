# License policy

**Language:** English | [Русский](../../ru/reference/license-policy.md)

Invoke this report directly or include it in adopted tiers as shown below. [Taskfile settings](config.md)
supply the audit inputs.

On releases with the advisory audit, `core.license-policy` retains its task name and runs
in `pre-push` and `full`, outside fast and commit hooks. Findings and scanner failures appear
in the log and return success. Missing required tasks, corrupt runtime inputs, failing tests
and independent security checks still block. Review the report before distributing software.
A successful task gives no legal clearance.

```bash
task --offline dev:check-core-license-policy
```

## Inputs and coverage

Project templates pin Trivy 0.77.0 and jq 1.8.2. In an existing project, review the
`[tools]` entries in `mise.toml` for `trivy = "0.77.0"` and `"aqua:jqlang/jq" = "1.8.2"`.
Provision selected tools before going offline. The audit never downloads tools or license data.

```bash
trivy --version
jq --version
```

The verified adapter runs `licenses --project .` under `packs/licenses/`. It uses
[Trivy](https://trivy.dev/latest/docs/scanner/license/) in local filesystem mode. It includes
development dependencies and full license scanning, disables telemetry, external config and updates,
and limits scanner output to 32 MiB and execution to 90 seconds. Missing tools or data, unknown
expressions, ambiguous grants and scanner errors mean incomplete coverage. The adapter does not
install software, parse SPDX expressions or classify licenses by preference.

Root LICENSE, LICENSE.md, LICENSE.txt and COPYING are sources for project terms. A project may
exclude `core.license` to keep its own file. Selecting it renders the MIT template using
`DEVBASE_LICENSE.map` copyright_holder and copyright_year. It never sets the assessment's answer.
No spdx field is required. Existing license files retain normal overwrite protection.

### Required lock files

The adapter reports gaps for missing `DEVBASE_LICENSE.map.inventory` required_locks and uncovered discovered locks.
A lock with some observed packages can still be incomplete. In synthetic offline probes npm reported
package terms. pnpm, Python uv, Cargo and Go reported package names without usable terms. Bun inputs
and lockfile-less package.json remain unsupported. Tools declared in root mise.toml or .mise.toml
appear as separate gaps when their use or licenses cannot be established. Other tool sources may be absent.

## Release evidence

The optional root release.spdx.json provides direct
[SPDX 2.3 relationships](https://spdx.github.io/spdx-spec/v2.3/relationships-between-SPDX-elements/).
Use a reviewed document for the actual artifact with one described package, name, versionInfo and
licenseConcluded. STATIC_LINK from the application supports a combined-work assessment.
BUILD_TOOL_OF, DEV_TOOL_OF and TEST_TOOL_OF point toward the application. Only matching name, version,
terms and unambiguous scope support attribution. Other cases remain unknown or conditional.
Verify the artifact independently. The report does not prove that notices or source duties have been met.

## Opt-in MIT compatibility

On 0.3.0 the old blocking behavior still applies. On upgrade, the tier table, mit-v1 evaluator,
allow/deny rules, exceptions and old text/JSON verdicts are retired. Remove callers of --prepare,
--policy and --format. Legacy policy and compatibility settings are reported and ignored without
rewriting them. Preserve lock expectations. Review project-owned wrappers, metadata preparation,
CI and publication conditions separately. Restore the earlier reviewed pin and matching settings
together in Git for rollback. See the [migration guide](../how-to/choose-license-policy.md).

## Offline provider evidence

In a disposable copy of `tests/fixtures/licenses/audit`, remove the final `.in` from each file and render
the MIT template as LICENSE. Trivy 0.77.0 with license scanning, full file scanning, development dependencies
and offline flags found that file and the four npm entries. Removing LICENSE left the root grant unknown
despite package metadata. It missed Ruff in mise.toml. The adapter reports that coverage gap by name.

jq reads one row for the outbound project license and looks up the inbound dependency
license in that row. The official snapshot gives `Same` for MIT with MIT, `No` for MIT with
GPL-3.0-only and `Yes` in the reverse direction. Only exact, single identifiers qualify.
`Yes` and `Same` indicate compatibility under the stated assumptions. `No` flags a potential
conflict. Missing keys, `Unknown`, `Check dependency`, ambiguous inputs and expressions with
`AND`, `OR` or `WITH` stay unknown. A missing jq or failed lookup leaves inventory available
and coverage incomplete. Verification of trusted runtime files remains mandatory.

The [OSADL model](https://www.osadl.org/Editiorial-notes-expanded.oss-checklist-notes-expanded.0.html)
assumes a combined work. The sample describes input-b as statically linked and private-test-tool as a
build tool. Both have the same license. Only the linked use supports that assessment for the sample.
A build relationship does not establish a release's contents. Review notices and source obligations
against the actual artifact. Matrix results are advisory, limited to supported inputs and the data date.

In the DevBase checkout, run this acceptance probe explicitly with both providers provisioned.
Normal test discovery uses controlled fixtures so a scanner outage cannot veto the build.

```bash
uv run --locked --offline pytest -n 0 tests/probe_license.py
```

## Updating the OSADL snapshot

The pack distributes the [official matrix with explanations](https://www.osadl.org/fileadmin/checklists/matrixseqexpl.json)
dated `2026-10-22T15:26:00+0000`. The JSON content is unchanged and compressed with `gzip -n -9`.
Data © 2017–2024 Open Source Automation Development Lab (OSADL) eG and contributors.
[Source and terms](https://www.osadl.org/Access-to-raw-data.oss-compliance-raw-data-access.0.html)
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Only DevBase maintainers update this snapshot. Verify the bundled file from the DevBase root.
Compare the SHA-256 of the uncompressed JSON with the adapter’s `MATRIX_SHA256`. For this revision it is
`db82f8ce4e62e20c5872d8be152f011d5dc7c5063a13aa81a8c1a82d24f20019`.

```bash
gzip -dc packs/licenses/matrixseqexpl.json.gz | sha256sum
gzip -dc packs/licenses/matrixseqexpl.json.gz | jq -r .timestamp
```

For a reviewed update, download the official file separately. Compare the timestamp, changed
answers, attribution and digest with the previous release. After review, compress the new JSON
with `gzip -n -9` and update the snapshot, checksum and both references together. Follow the normal
sync process and rerun the acceptance probe above before releasing. Consumers receive the data
through the selected DevBase revision.
