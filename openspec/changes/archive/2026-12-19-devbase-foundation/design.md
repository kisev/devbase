# Design

## Context

The audit of `vibe`, `gitlaw` and `skills` found the same core stack (`mise` + `task` + `lefthook`, file-scoped
`pre-commit`, gitleaks/trivy, YAML lint/format, tombi, markdownlint/mdformat, shellcheck/shfmt, editorconfig,
commitlint) with drifted versions and materially different configs. The heaviest gates sit in the wrong tier: `vibe`
runs OCR review in `pre-commit` and its full `verify` (including E2E, website build and both Rust workspaces) in
`pre-push`; `skills` runs a large `check:core` before every push. That slows every agent loop and makes multi-project
work inconsistent.

DevBase is the shared baseline, not an orchestrator. It must be usable offline by agents, reviewable in every consuming
repository, and it must itself be specified through OpenSpec.

## Decisions

### D1. Materialized managed files, not network includes at hook time

Task 3.54 supports remote Taskfiles and lefthook 2.2 supports `remotes`, but fetching a private repository during
`git commit` causes auth, network and non-reproducibility failures, and a floating `main` would change hooks without a
reviewed diff in the consuming project. DevBase therefore **materializes** managed files into the project with
`task dev:sync`. The project commits the resulting diff like any other change. A local Taskfile include of
`.devbase/taskfile.yml` is allowed because it is offline and checked in. `lefthook.yml` may include/extend a managed
fragment locally after the prototype verifies merge semantics.

### D2. Managed boundary and provenance

A managed file is declared by a manifest entry: source (profile/template), destination, rendered hash and the DevBase
base revision. DevBase never edits project-owned files. Sync writes only declared destinations and records them in
`.devbase/manifest.json`. If a managed destination differs from both the previous manifest hash and the rendered target,
sync refuses to overwrite it unless the operator explicitly resolves the conflict (no silent clobbering).
`dev:sync --dry-run` prints the planned diff without writing.

### D3. Profiles and overrides

Profiles are additive: `core` plus any of `docs`, `shell`, `python`, `rust`, `node`. A project declares its profiles and
local exclusions/extensions in `.devbase/config.toml`. Overrides affect project-owned behavior and file filters; they
MUST NOT remove required checks or change shared gate semantics silently. Any intentional deviation is recorded in the
project's OpenSpec change. Tool versions remain pinned in `mise.toml`; DevBase provides a canonical version table and a
drift report, and only generates `mise.toml` when a project opts in (project-specific runtimes stay project-owned).

### D4. Verification tiers

Three named tiers exist:

- `fast`: inner-loop format/lint/type checks on changed surfaces; no heavy build, E2E, cross-platform or network steps.
- `pre-push`: scoped unit verification and fast static checks; heavy checks excluded by default.
- `full`: the complete gate required before merge, run in CI/merge queue; includes all previously required checks.

Moving a check into a heavier tier is allowed; dropping a required check is not. `pre-commit` hooks are deterministic
and file-scoped; generative LLM/OCR review is a separate review stage and MUST NOT block commits. Projects map their
existing
task names to the tier contract and preserve the full gate (for `vibe`, current `task verify` is the basis of `full`).

### D5. Planning rules for parallel work

The OpenSpec authoring rules shipped by DevBase require every change to declare owned paths, dependencies, contracts,
acceptance tests and serialization points before implementation. Tasks are vertical, independently mergeable slices;
shared files/generated artifacts have a single owner or are sequenced. Parallel implementation is allowed only for
disjoint write sets. This is a convention/spec contract, not an executor; an orchestrator may consume it later.

### D6. Bootstrapping and dogfooding

DevBase is initialized with OpenSpec and validates itself with `openspec validate --all`. Its own sync/check logic has
tests: idempotent sync, dry-run writes nothing, drift detection, local-edit refusal, profile isolation and manifest
round-trip. The first change is this foundation; the first consumer adoption (`vibe`) is a separate change in `vibe`
referencing the DevBase base revision.

### D7. Sync script portability

The sync/check tool is a standalone Python 3 standard-library script invoked on hosts that already have `mise`/`uv` or
Python 3.12+. It has no third-party runtime dependency, so it works in the Rust/TS/Python projects without adding a
runtime to each stack. Taskfile exposes it as `dev:sync` and `dev:check`.

### D8. Provenance is content-based, not a self-referential git HEAD

A git revision alone cannot represent a self-hosted DevBase checkout: committing the manifest changes `HEAD` and would
make the next check stale, while syncing the new revision would change the manifest again. The manifest therefore
records
a deterministic fingerprint of the actual base inputs (templates, scripts, profile and tool metadata), with the git
revision kept only as optional diagnostic metadata. A self-source checkout with unchanged content keeps the same
fingerprint across commits; changed content produces a new fingerprint and an explicit sync.

### D9. Profiles define executable check contracts

A profile is more than rendered configuration. It declares required checks, the tasks or hook jobs that execute them and
the tiers to which they belong. Gate validation proves that every required profile check is present in at least one tier
and in `full`. For example, a Python profile cannot claim type checking while providing no ty invocation, and a Rust
profile cannot claim lint coverage while providing no clippy invocation. Project-specific tasks extend this mapping but
cannot silently remove profile-required checks.

### D10. Baselines are validated by real tools, not only unit tests

Unit tests prove sync mechanics, not that the generated quality gates execute. Before adoption, a clean environment must
install the selected toolchain and run each required command successfully. DevBase's own `fast`, `pre-push` and `full`
tasks must invoke the relevant ruff, ty, markdownlint, mdformat, YAML/TOML/shell and OpenSpec checks, and the recorded
baseline must name those commands and their outcomes. Existing formatting/lint findings are fixed as part of hardening,
not hidden behind a green unit-test summary.

### D11. Templates and checks are components; profiles are presets

A component is the smallest attachable unit: a named profile-scoped item. The centralized catalog contains:
`core.sync`, `core.taskfile`, `core.lefthook`, `core.editorconfig`, `core.license` and `core.license-policy`;
`docs.ryl`, `docs.tombi`, `docs.markdownlint` and `docs.mdformat`; `shell.shellcheck` and `shell.shfmt`;
`python.ruff` and `python.ty`; `rust.rustfmt` and `rust.clippy`; `node.oxlint` and `node.oxfmt`.
A profile is only a named preset that bundles the components of one stack. A project may select profile presets and/or
add or exclude individual components; mandatory runtime components (`core.sync`, `core.taskfile`) cannot be excluded.
`core.license` and `core.license-policy` are non-mandatory thin descriptors over the separate `packs/licenses/` pack:
the former renders the fixed MIT `LICENSE` from `[license] copyright_holder`/`copyright_year`, while the latter
materializes the standalone license CLI and canonical policy table and runs its check only in `pre-push`/`full`, not
`fast`. Sync materializes only selected components' templates, hook snippet jobs, generated check tasks and gate
requirements, and records the effective component selection, `base_source` URL/full commit, content-based
`base_fingerprint` and diagnostic `base_revision` in the manifest. DevBase itself consumes its own components through
`.devbase/config.toml` and selects only the components it actually uses (for example no shell components when it has no
shell scripts); source templates always stay separate under `stacks/`, while active project config files in the root
are materialized managed files recorded in the manifest.

### D12. Python type checking uses Astral ty

The Python type-check component is `python.ty` instead of `python.mypy`, using the same Astral stack as ruff and uv.
`ty` is pinned at `1.5.0` in the canonical tool table and DevBase `mise.toml`; `ty.toml` configures Python 3.12 and
project exclusions including `.devbase`, and `ty check .` executes in `fast` and `full`. The required type check is not
removed or weakened: `python.ty` is generated as `dev:check-python-ty` and must remain mapped in the full gate.

### D13. Node profile uses only oxlint and oxfmt

The Node profile has exactly two components: `node.oxlint` for linting and `node.oxfmt` for formatting. Prettier is not
shipped as a component, template, check, hook or canonical tool pin. Oxfmt is required rather than optional, so a Node
project cannot silently lose its formatter while retaining the Node profile. This avoids duplicate formatter checks and
uses a single actively maintained Oxc stack.

### D14. Documentation is localized and organized by Diátaxis

Documentation uses language directories rather than a growing set of root-level `README.<lang>.md` files. The root
`README.md` stays a short English entrypoint with links to localized indexes. Under `docs/`, `en/` and `ru/` each contain
a Diátaxis index and the four sections: `tutorials/`, `how-to/`, `reference/`, and `explanation/`. Every page has an
English/Russian language-switch link. Additional locales are added as new `docs/<locale>/` trees with the same structure.
Runnable adoption examples live in the tutorial/reference pages and are exercised by the documentation fixture tests.

### D15. YAML uses one linter and formatter: ryl

YAML is handled by `ryl` 0.30.1 instead of separate `yamllint` and formatter tools. The `docs.ryl` component ships a
migrated `.ryl.toml` configuration, declares `ryl check .` and `ryl format --check .` checks in `fast` and `full`, and
owns the YAML hook snippets. The migration is piloted against the previous `.yamllint.yml` rules and diagnostics before
removing `yamllint`; `.ryl.toml` is the only YAML source of truth so lint and formatting cannot drift apart.

## Risks and mitigations

- **Main drift breaks all projects**: explicit sync and manifest diff make each rollout reviewable; base revision is
  recorded; rollback is a normal git revert in the project.
- **Over-generalization**: profiles start from the audited three-repository matrix; project exceptions stay in project
  config instead of forcing a lowest-common-denominator config.
- **Gates weakened during repartition**: the `full` tier must equal or exceed the pre-change gate; acceptance for the
  `vibe` pilot compares the gate command lists before/after.
- **OpenSpec ceremony for tiny changes**: the governance spec keeps the process spec-driven but allows proportionate
  minimal records for small changes; full proposal/design is required for shared behavior.
