# DevBase

**Language:** English | [Русский](docs/ru/README.md)

DevBase is a thin, spec-driven shared development layer for repositories. It ships first-class attachable components
grouped into profile presets (`core`, `docs`, `shell`, `python`, `rust`, `node`), executable component checks,
deterministic materialized configuration, `fast`/`pre-push`/`full` verification tiers, content-based provenance,
offline license policy support through the optional `packs/licenses/` pack, and OpenSpec planning rules. Hooks never
fetch configuration over the network.

DevBase dogfoods the component model: source templates and checks live only under `stacks/` (plus the license pack
under `packs/licenses/`), while active root config files are materialized managed files recorded in
`.devbase/manifest.json`. DevBase itself selects `profiles = ["core"]` plus explicit docs and python components (no
shell components). The project-owned root `taskfile.yml` includes the synced local fragment with `flatten: true`.

Documentation is organized by Diátaxis in English and Russian:

- [Documentation language chooser](docs/README.md)
- [English documentation index](docs/en/README.md)
- [Русская документация](docs/ru/README.md)

Start with the [English getting-started tutorial](docs/en/tutorials/getting-started.md) or its
[Russian counterpart](docs/ru/tutorials/getting-started.md). Reference pages cover
[components](docs/en/reference/components.md), [configuration](docs/en/reference/config.md),
[CLI](docs/en/reference/cli.md), [gates](docs/en/reference/gates.md), [toolchain](docs/en/reference/toolchain.md),
[license policy](docs/en/reference/license-policy.md) and [manifest](docs/en/reference/manifest.md). Agent rules live in
[AGENTS.md](AGENTS.md). Meta-spec governance and the advisory `openspec-verify-change` (`opsx verify`) pre-archive
workflow are described in [governance](docs/en/explanation/governance.md) and its
[Russian counterpart](docs/ru/explanation/governance.md).
