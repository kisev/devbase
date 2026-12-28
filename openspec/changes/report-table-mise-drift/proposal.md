# Proposal

## Why

`dev:check` currently compares only string-valued `mise.toml` pins with `core/tools.toml`. A valid table-form pin with
one exact applicable version is silently accepted even when it differs from the canonical version, so projects miss
the intended non-fatal `TOOL_DRIFT` warning. Ambiguous pin forms also disappear into the same silent result, making a
match indistinguishable from an unchecked value.

## What Changes

- Treat a project tool pin as a string or a table with one exact applicable `version` string as comparable pins.
- Report the existing non-fatal `TOOL_DRIFT` warning, with the project and canonical versions, when either exact form
  differs from the canonical pin; report no drift when it matches.
- Report a separate non-fatal `TOOL_AMBIGUOUS` warning for a canonical tool whose project pin has an ambiguous or
  non-comparable form, naming only the tool and never echoing the pin value.
- Preserve existing comparison of backend-qualified keys, warnings for unselected tools, exit-code behavior and the
  guarantee that `dev:check` does not rewrite `mise.toml`.
- Out of scope: executing or installing mise tools, changing canonical pins, changing other checks or gates, and
  editing shared documentation, changelog, manifest, skills or consumer repositories. The integrator owns those shared
  updates.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `profiles`: Toolchain pin comparison explicitly covers exact string and table pins and distinguishes ambiguous pin
  forms from a matching version.

## Impact

- Engine: `scripts/devbase.py`.
- Tests: `tests/test_devbase_core.py`.
- Consuming projects: `dev:check` may print the new non-fatal `TOOL_AMBIGUOUS` warning for previously silent pin
  shapes and the existing `TOOL_DRIFT` warning for table-form exact version mismatches; exit status and files remain
  unchanged.
- Shared documentation and release notes are deferred to the integrator.
