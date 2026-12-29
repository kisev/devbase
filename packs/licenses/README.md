# Advisory license audit

The selected `core.license-policy` task runs the standalone adapter with
`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`.
The historical component name keeps project mappings stable. The optional MIT template
belongs to `core.license` and does not determine the grant used for assessment.

Trivy supplies observed package and license data. jq reads the project's outbound row in
the bundled OSADL snapshot. Only exact pairs of single identifiers are assessed for a
combined work. Compound expressions and missing evidence remain unknown. Scanner failures
and findings are advisory. Runtime integrity checks remain mandatory.

## Data attribution and updates

`matrixseqexpl.json.gz` contains the [official OSADL compatibility data with explanations](https://www.osadl.org/fileadmin/checklists/matrixseqexpl.json)
from 2026-10-22T15:26:00+0000. © 2017–2024 Open Source Automation Development Lab (OSADL) eG
and contributors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
[Source and terms](https://www.osadl.org/Access-to-raw-data.oss-compliance-raw-data-access.0.html).
The original JSON is compressed with `gzip -n -9` without changes to its contents.
The SHA-256 of the uncompressed file is
`db82f8ce4e62e20c5872d8be152f011d5dc7c5063a13aa81a8c1a82d24f20019`.

For a deliberate refresh, review the upstream timestamp, changed answers, attribution and digest
before replacing the data and `MATRIX_SHA256` in the same change. Recheck both directions and
unknowns, then follow the usual reviewed sync and verification process.

See the [reference](../../docs/en/reference/license-policy.md) for provisioning,
release evidence, offline probes, coverage limits and migration from 0.3.0.
