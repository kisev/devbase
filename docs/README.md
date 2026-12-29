# DevBase documentation

**Language:** English | [Русский](ru/README.md)

Choose a language:

- [English documentation](en/README.md)
- [Русская документация](ru/README.md)

Documentation follows the Diátaxis structure: tutorials teach by doing, how-to guides solve concrete tasks,
reference describes exact contracts, and explanation covers design and governance. English and Russian pages are
mirrored under `docs/en/` and `docs/ru/`; every page links to its language counterpart.

The English and Russian trees cover remote GitHub Taskfile/lefthook adoption with `task dev:setup`, the foundation
component model, expanded Python/Rust stacks and optional TypeScript/Go profiles, the optional `ci` profile with managed
GitHub Actions workflows and release policy, sync/check, gates, provenance, toolchain, reviewed standalone pre-Task
diagnostics (static evidence only, not an OS sandbox or full compatibility proof), the advisory license audit
in `packs/licenses/`, the discoverable
`skills/devbase/SKILL.md` skill package with `npx skills` as an operator action, the multilingual changelog convention
in [CHANGELOG.md](../CHANGELOG.md) and its localized files, and governance. Runnable
examples are kept identical between the English and Russian pages.

New locales use the same tree shape under `docs/<locale>/` with a `README.md` index and the `tutorials/`, `how-to/`,
`reference/` and `explanation/` sections.
