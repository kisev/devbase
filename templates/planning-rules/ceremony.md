# Proportionate ceremony

The planning rules scale with the blast radius of a change. Spec-driven work is mandatory, but tiny local fixes do not
need a full design document.

## Full record: shared behavior changes

A change that alters shared DevBase behavior, profile composition, sync/check semantics, gate tiers, planning rules or
governance MUST include:

- `proposal.md` with Why, What Changes, out of scope, Capabilities and Impact.
- delta specs in `specs/<capability>/spec.md` with requirements and concrete scenarios.
- `design.md` recording decisions, trade-offs and rejected alternatives (especially network or gate-weakening
  shortcuts).
- `tasks.md` where every task declares owned paths, dependencies, contract/interface changes, acceptance tests,
  serialization points and verification.
- review by the operator before archive; `openspec validate --all` passes.
- advisory pre-archive verify closeout: run `openspec-verify-change` (`opsx verify`), fix CRITICAL findings and record
  the result; enable the skill with `openspec config profile` and `openspec update` if it is missing. Verify is
  advisory only, not a required task gate or CI step; `task full` and `openspec validate --all` remain mandatory. The
  copyable fragments are the inherited-project channel because sync does not manage `AGENTS.md`, docs or
  `openspec/config.yaml`.

## Minimal record: small local fixes

A small bug fix or local hygiene change with no shared behavior change MAY use a minimal record:

- state the changed paths;
- state the verification run;
- name any deviation from shared behavior, or state `none`;
- record `skip_specs: true` with a reason when no observable spec behavior changed;
- record the advisory `openspec-verify-change` (`opsx verify`) result before archive and fix CRITICAL findings; verify
  is never a substitute for `task full`, `openspec validate --all` or explicit operator approval.

It does not require a full design document or new delta specs. If the fix changes shared behavior, the full record is
required instead. Planning fields still apply in miniature: list the changed paths and verification, even when there is
a single task.

```markdown
## Minimal record: <change-name>

- Changed paths: `path/to/file.py`, `tests/test_file.py`
- Verification: `task fast`; `python3 -m unittest tests.test_file -v`
- Deviation from shared behavior: none
- skip_specs: true — local bug fix with no observable spec change
```
