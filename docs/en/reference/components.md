# Components and profiles

**Language:** English | [Русский](../../ru/reference/components.md)

Components are the first-class attachable units. Profiles (`core`, `docs`, `shell`, `python`, `rust`, `node`) are
additive presets over their profile's components; `core` always applies. A profile preset remains equivalent to
selecting all of its components. Only selected components materialize files, generate `dev:check-<profile>-<id>` tasks
and expand per-component lefthook jobs. The foundation catalog is centralized: profiles and components are defined by
the engine and the profile check/template files under `stacks/<profile>/`.

## Component catalog

| Component | Profile preset | Artifacts | Checks / generated tasks | Hook job(s) |
| --- | --- | --- | --- | --- |
| `core.sync` | `core` (mandatory runtime) | `.devbase/devbase.py` and sync contract | `core.sync-check` -> `dev:check-core-sync-check` | none |
| `core.taskfile` | `core` (mandatory runtime) | `.devbase/taskfile.yml` | none (`dev:sync`, `dev:check`, `dev:measure` facade) | none |
| `core.lefthook` | `core` | `.devbase/lefthook.yml` | `core.lefthook-validate` -> `dev:check-core-lefthook-validate` | shared job wiring |
| `core.editorconfig` | `core` | `.editorconfig` | none | none |
| `core.license` | `core` | `LICENSE` (MIT) | none (light artifact-only component; no `spdx` validation) | none |
| `core.license-policy` | `core` | none (license pack CLI/policy under `.devbase/packs/licenses/`) | `core.license-policy` -> `dev:check-core-license-policy` (`python3 .devbase/packs/licenses/license_policy.py licenses --project .`, `pre-push`/`full`) | none |
| `docs.ryl` | `docs` | `.ryl.toml` | `docs.ryl-check`, `docs.ryl-format` -> `dev:check-docs-ryl-check`, `dev:check-docs-ryl-format` | `ryl-check`, `ryl-format` |
| `docs.tombi` | `docs` | `tombi.toml` | `docs.tombi-lint`, `docs.tombi-format` -> `dev:check-docs-tombi-lint`, `dev:check-docs-tombi-format` | `tombi-lint`, `tombi-format` |
| `docs.markdownlint` | `docs` | `.markdownlint-cli2.jsonc` | `docs.markdownlint` -> `dev:check-docs-markdownlint` | `markdownlint` |
| `docs.mdformat` | `docs` | `.mdformat.toml` | `docs.mdformat` -> `dev:check-docs-mdformat` | `mdformat` |
| `shell.shellcheck` | `shell` | `.shellcheckrc` | `shell.shellcheck` -> `dev:check-shell-shellcheck` | `shellcheck` |
| `shell.shfmt` | `shell` | none (uses `.shellcheckrc` if selected) | `shell.shfmt` -> `dev:check-shell-shfmt` | `shfmt` |
| `python.ruff` | `python` | `ruff.toml` | `python.ruff-check`, `python.ruff-format` -> `dev:check-python-ruff-check`, `dev:check-python-ruff-format` | `ruff-check`, `ruff-format` |
| `python.ty` | `python` | `ty.toml` | `python.ty` -> `dev:check-python-ty` (`ty check .`) | none (types run in tiers) |
| `rust.rustfmt` | `rust` | `rustfmt.toml` | `rust.rustfmt` -> `dev:check-rust-rustfmt` | `rustfmt` |
| `rust.clippy` | `rust` | `clippy.toml` | `rust.clippy` -> `dev:check-rust-clippy` | none (clippy runs in tiers) |
| `node.oxlint` | `node` | `.oxlintrc.json` | `node.oxlint` -> `dev:check-node-oxlint` | `oxlint` |
| `node.oxfmt` | `node` | `.oxfmtrc.json` (required formatter) | `node.oxfmt` -> `dev:check-node-oxfmt` | none (check runs in `fast`/`full` tiers) |

The `core` preset includes the two license components by default: `core.license` is a light artifact-only component
rendering the MIT `LICENSE` from the `packs/licenses/LICENSE.tmpl` template with generic `@@CONFIG:<path>@@` values for
`[license] copyright_holder` and `copyright_year` (no `spdx` field is required or validated), and `core.license-policy`
runs the offline dependency license check through the separate `packs/licenses/` pack. The license domain is not part of
core logic: core has no license validation or bundled evaluator, and the pack owns `license_policy.py`,
`license-policy.toml` and `LICENSE.tmpl`. `core.license-policy` runs only in `pre-push` and `full` (not `fast`) and has
no `pre-commit` hook. Existing projects can exclude `core.license` to keep their own license and can exclude
`core.license-policy` to remove its task, pack and gate requirement. See the
[License policy reference](license-policy.md) for tiers, overrides, offline metadata, CLI behavior and pack boundary.

The Node profile has exactly two components: `node.oxlint` and `node.oxfmt`. `oxfmt` is the required formatter; no
additional formatter component, template, check, hook or canonical pin is shipped. The Python profile's type check is
`python.ty` using `ty.toml` with Python 3.12 and `.devbase` exclusion.

## Mandatory runtime components

`core.sync` and `core.taskfile` cannot be excluded. Unknown components and mandatory exclusions fail `sync` and `check`
before writing any file. `exclude_components` removes non-mandatory components from the effective selection; for
example `exclude_components = ["core.license"]` keeps an existing unmanaged `LICENSE` without configuring `[license]`.

## Check contracts

Each `stacks/<profile>/checks.toml` declares executable contracts with fields `id`, `component`, `tool`, `description`,
`command` and `tiers`. `sync` renders only selected components' checks as managed `dev:check-<profile>-<id>` tasks in
`.devbase/taskfile.yml`. Every required selected component check must be mapped under `[profile_checks]` in
`.devbase/gates.toml` to a task that appears in `full`; check keys keep the form `<profile>.<check_id>`. The
`core.license-policy` check is a `pre-push`/`full` check and must not be placed in `fast` or a commit hook. See
[Configuration](config.md), [Gates](gates.md) and [CLI](cli.md).
