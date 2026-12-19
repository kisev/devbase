# Proposal

## Why

Consuming projects need a small, self-contained example of a DevBase planning record. Previous examples only listed
implementation steps, so owned paths, dependencies, contracts, acceptance tests and shared-file serialization points
were implicit and could not be used to dispatch parallel work safely.

## What Changes

- Add the `greeting-cli` capability: format a greeting for a name in a supported locale and print it from a CLI.
- Provide the rendering contract and CLI entrypoint as the first vertical slice, with locale support and documentation
  as dependent slices.
- Use the DevBase planning rules to declare owned paths, dependencies, contract/interface changes, acceptance tests,
  serialization points and verification for every task.
- Close out with `task full` and `openspec validate --all`, plus an advisory `openspec-verify-change` (`opsx verify`)
  review before archive with CRITICAL findings fixed and the result recorded; verify is not a mandatory task gate.

Out of scope: network services, translation catalogs beyond English and Spanish, and changes to any consuming project.

## Capabilities

### New Capabilities

- `greeting-cli`: deterministic greeting formatting for a named locale and a command-line entrypoint.

### Modified Capabilities

- none.

## Impact

- New example code paths: `src/greeting/`, `tests/test_greeting.py`, `tests/test_locale.py`.
- Shared manifest path: `pyproject.toml` (console entrypoint), serialized in task `1.1`.
- Documentation paths: `README.md`, `docs/greeting.md`.
- This change is a template only; copying it into an OpenSpec project must keep `openspec validate --all` passing.
