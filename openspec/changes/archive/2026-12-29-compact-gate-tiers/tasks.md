# Tasks

## 1. Compact gates

- [x] 1.1 Expand compact gates and verify exact prefixes, mapping coverage and independent execution with offline tests.

  - Owner: one editor for `scripts/devbase.py`, `tests/test_compact_gates.py`,
    `docs/{en,ru}/reference/{gates,cli}.md` and `changelog/{en,ru}.md`. No dependencies.
    Serialize transfer of shared files with other changes. Regenerate provenance only during integration.
  - Contract: add opt-in `[tier_end]` and standard selected mappings. Keep array mode unchanged.
  - Acceptance: run `python3 -B -m unittest discover -s tests -p test_compact_gates.py` and
    `openspec validate compact-gate-tiers --strict`. Compare 48 explicit entries to 16 ordered
    tasks (6/10/16), reject malformed inputs before execution, preserve custom mappings,
    arbitrary arrays, fail-fast and per-task measurement. Exercise both localized examples.
