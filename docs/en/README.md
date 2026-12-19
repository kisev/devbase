# DevBase documentation (English)

**Language:** English | [Русский](../ru/README.md)

Documentation is organized by Diátaxis. Start with the tutorial for a first adoption, use how-to guides for specific
tasks, consult reference for exact contracts, and read explanation for the design and governance model.

## Tutorials

- [Getting started](tutorials/getting-started.md) — adopt DevBase from a local checkout with a runnable component
  example.

## How-to guides

- [Adopt components](how-to/adopt-components.md) — attach a single component, use presets and exclude components.
- [Choose a license policy](how-to/choose-license-policy.md) — configure MIT copyright holder/year, the license pack,
  policy overrides and per-package exceptions.
- [Update the base content](how-to/update-base.md) — review and apply changes using the content fingerprint.
- [Manage drift](how-to/manage-drift.md) — handle modified or missing managed files, local-edit and `LICENSE` conflicts.
- [Measure gates](how-to/measure-gates.md) — measure tier and task durations with `task dev:measure`.
- [Dogfood DevBase](how-to/dogfood-devbase.md) — DevBase's own component selection and source-vs-materialized files.
- [Install the toolchain](how-to/install-toolchain.md) — install pinned tools and verify binary starts.

## Reference

- [Components](reference/components.md) — full component catalog and profile presets, including the license pack
  components.
- [Configuration](reference/config.md) — `.devbase/config.toml` keys, `[license]`/`[license.policy]`, overrides and
  validation errors.
- [CLI](reference/cli.md) — `sync`, `check`, `measure`, `gates` and the standalone license pack `licenses` command,
  flags and exit codes.
- [Gates](reference/gates.md) — tier contract, `[profile_checks]`, license policy gate and review rules.
- [License policy](reference/license-policy.md) — MIT license component, the `packs/licenses/` pack, dependency tiers,
  SPDX rules, offline metadata, overrides and CLI behavior.
- [Manifest](reference/manifest.md) — `schema_version = 3`, pinned `base_source`, components, `base_fingerprint` and
  `base_revision`.
- [Toolchain](reference/toolchain.md) — canonical pins, Trivy Apache-2.0, permissive-tool rule and clean-install
  requirements.
- [Baseline](reference/baseline.md) — evidence-based baseline commands, exit codes and durations.

## Explanation

- [Architecture](explanation/architecture.md) — components, presets, materialization, provenance, license pack boundary
  and offline design.
- [Governance](explanation/governance.md) — meta-spec relationship, adoption, deviations, change order and the `vibe`
  readiness gate.
- [Planning rules](explanation/planning-rules.md) — owned paths, dependencies, contracts, acceptance tests and vertical
  slices.
