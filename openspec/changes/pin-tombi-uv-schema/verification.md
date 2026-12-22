# Verification: pin-tombi-uv-schema

Advisory review on 2026-12-22 of `5a4f7b3` and its synced manifest.

| Dimension | Evidence |
| --- | --- |
| Completeness | 2/2 tasks, 2/2 added requirements |
| Correctness | All four scenarios covered by offline checks |
| Coherence | Revision-bound data, native selection and unchanged ordinary checks |

## Evidence

- Explicit scope and filters: `scripts/devbase.py:397-411,533-534,599-600,1921-1959`
  and `scripts/tombi_uv.py:30-98` implement exact opt-in and one additional batch.
  `tests/test_tombi_uv.py:44-73,90-117,160-220` checks selection, invocation counts
  and cache independence. The original task and hook templates are unchanged.
- Partial stage: `tests/test_tombi_uv.py:171-208` exercises an installed Git hook,
  alternate index, working copies and a nested path with spaces. Format stays active
  when lint is disabled and the converse holds.
- Broken evidence: `scripts/devbase.py:987-999` checks the uv version and both digests.
  `tests/test_tombi_uv.py:74-89,201-207` checks drift and damaged runtime inputs.
  All 168 references resolved locally. Both originals matched the reviewed revision.
- Conflicting schema: `scripts/tombi_uv.py:12-27,74-84` and `tests/test_tombi_uv.py:38-42,103-112`
  cover directive handling. An additional network-isolated consumer with a permissive
  cache and local schema rejected redirection, accepted a Boolean without directives
  and blocked damaged and missing runtime data in both tree and installed hook.

The [baseline](../../../docs/en/reference/baseline.md) records the paired measurements,
serial gates and validation. After sync `task --offline dev:check` returned `OK`.
The existing archive ordering notice concerns a separate `stacks` delta.
No critical findings, warnings or suggestions. No consumer checkout was used for testing.
