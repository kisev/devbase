# Gates

**Language:** English | [Русский](../../ru/reference/gates.md)

`.devbase/gates.toml` maps project tasks into `fast`, `pre-push` and `full` tiers, with `[profile_checks]` mapping every
required check from the selected components to a task that must appear in `full`.

## Tiers

- `fast` — inner-loop format, lint and type checks on changed surfaces; no heavy build, E2E, cross-platform or network
  work.
- `pre-push` — scoped unit verification and fast static checks; heavy checks excluded by default. The offline license
  policy check runs here.
- `full` — the complete gate required before merge in CI or the merge queue; it includes every previously required check,
  including the license policy check.

Moving a check to a heavier tier is allowed; dropping a required check is not. `full` remains mandatory before merge.

## `[profile_checks]`

Keys keep the form `<profile>.<check_id>` and map to a task that runs in `full`. Validation checks only selected
components' checks and fails naming the missing check when a required check or required selected component check is
unmapped or absent from `full`. For the tutorial selection (`core` plus docs and python components, no shell; `core`
includes `core.license` and `core.license-policy`):

- `"core.sync-check" = "devbase-check"`
- `"core.lefthook-validate" = "lefthook-validate"`
- `"core.license-policy" = "dev:check-core-license-policy"`
- `"docs.ryl-check" = "dev:check-docs-ryl-check"`
- `"docs.ryl-format" = "dev:check-docs-ryl-format"`
- `"docs.tombi-lint" = "dev:check-docs-tombi-lint"`
- `"docs.tombi-format" = "dev:check-docs-tombi-format"`
- `"docs.markdownlint" = "dev:check-docs-markdownlint"`
- `"docs.mdformat" = "dev:check-docs-mdformat"`
- `"python.ruff-check" = "dev:check-python-ruff-check"`
- `"python.ruff-format" = "dev:check-python-ruff-format"`
- `"python.ty" = "dev:check-python-ty"`

## License policy gate

Because `core` always applies, `core.license-policy` is selected by default unless excluded. The license domain lives in
the separate `packs/licenses/` pack, and its check key `core.license-policy` maps to generated task
`dev:check-core-license-policy` (command
`python3 .devbase/packs/licenses/license_policy.py licenses --project .`). The check runs **only in `pre-push` and
`full`** (not `fast`) and contributes no `pre-commit` hook. It must appear in `full` through `[profile_checks]` and
must not be placed in `fast`; validation fails naming `core.license-policy` when it is unmapped or its task is missing
from `full`. DevBase dogfooding places `dev:check-core-license-policy` in `required`, `pre-push` and `full`.

`core.license-policy` and `core.license` are non-mandatory components: excluding `core.license-policy` with
`exclude_components` removes the generated task, the pack requirement and the gate requirement; excluding `core.license`
removes the `LICENSE` artifact (and `[license]` holder/year requirement) without affecting the policy check. Missing
Python `.venv` or Rust cargo cache metadata does not affect commit or `fast`; it fails `pre-push`/`full` with an
explicit `uv sync`/`cargo fetch --locked` prerequisite and never reports a false green. Policy overrides in
`[license.policy]` read by the pack can only tighten rules or explicitly exception individual packages with a reason and
never remove the check from `full`. See [License policy](license-policy.md) and
[Choose license policy](../how-to/choose-license-policy.md).

## Commit hooks and review

Commit hooks are deterministic and file-scoped. There is no license policy hook in `pre-commit`; the policy check stays
in `pre-push`/`full`. Generative LLM/OCR review is a separate review stage and MUST NOT run in `pre-commit` or
`pre-push` as a blocking hook. `task fast` is the inner-loop gate, `task pre-push` adds unit tests, OpenSpec validation
and the license policy check, and `task full` is the complete merge gate. Use `task dev:measure` for tier timings; see
[Measure gates](../how-to/measure-gates.md) and [CLI](cli.md).
