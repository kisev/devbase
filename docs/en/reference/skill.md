# DevBase skill

**Language:** English | [Русский](../../ru/reference/skill.md)

DevBase ships an English, discoverable skill package at `skills/devbase/SKILL.md`. It guides agents that adopt, sync,
check or review DevBase projects and the settled optional packs. The package is guidance only: it is not a profile,
component, sync destination, tool pin or required gate, and `task dev:sync` never copies skill files into consuming
projects.

## Package layout and discovery

```text
skills/devbase/SKILL.md
skills/devbase/references/foundation.md
skills/devbase/references/optional-packs.md
```

- `skills/devbase/SKILL.md` starts with valid YAML frontmatter containing `name: devbase` and one non-empty
  `description` matching the package directory. Its English body covers when to use the skill, the workflow, the
  current foundation, settled optional packs, Conventional Commits 1.0.0, the multilingual changelog rule and safety
  boundaries.
- Optional English references `skills/devbase/references/foundation.md` and
  `skills/devbase/references/optional-packs.md` expand the current foundation contract and settled optional packs.
  Both are linked from `SKILL.md` and follow the same secret and placeholder rules.
- `npx skills` discovers or installs the package from the DevBase repository only as an explicit operator action with
  explicit operator permission. No test, hook or agent step runs `npx skills`, no consuming repository (`vibe`,
  `gitlaw`, `skills` or others) is modified directly, and sync never copies skill files into projects. Offline tests
  validate the path, frontmatter, references and content without invoking `npx` or the network.

## Foundation coverage

The skill documents the current foundation contract:

- For `docs.tombi`, review [exact `overrides.tombi_uv` paths](stacks.md) before sync.
  The offline `tool.uv` batch reads staged bytes in hooks and working files in tree checks. Keep ordinary lint
  and format for the project's rules and other schemas.
- Additive profiles and first-class components: `profiles`, `components` and non-mandatory `exclude_components`,
  `core` always applies, `core.sync` and `core.taskfile` are mandatory, unselected components materialize nothing,
  and the catalog is centralized in `scripts/devbase.py` with no declarative manifests.
- Remote adoption: the root `taskfile.yml` includes
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`, the root `lefthook.yml`
  uses `remotes` on `https://github.com/kisev/devbase.git` with `ref: main` and `configs: [remote/lefthook.yml]`, and
  `task dev:setup` fetches the selected ref temporarily and syncs the project. No local DevBase checkout, symlink or
  `source` path is required; the default ref is `main`, release tags become normal after a release, and a full commit
  SHA is optional. `DEVBASE_SOURCE` is only an optional test/offline/DevBase-development override.
- The standard-library engine `scripts/devbase.py` provides explicit reviewed `task dev:setup`/`task dev:sync` and
  read-only `task dev:check`. Manifest `schema_version = 3` records selected components, public HTTPS `base_source`
  (`url = "https://github.com/kisev/devbase.git"` and exact full commit), content-based `base_fingerprint` and
  diagnostic `base_revision`. Legacy v1/v2 manifests are outdated, unknown versions fail closed, drift reports
  `STALE_BASE`; under remote semantics a newer upstream `main` commit does not fail the check by itself, pinned CI sync
  is a clean no-op, and the engine operates on a supplied checkout without fetching `base_source` itself.
- The `packs/licenses/` pack supplies the optional MIT template `LICENSE.tmpl` for `core.license` and the
  `license_policy.py` adapter for `core.license-policy`. Core uses generic config placeholders.
  Check the project’s actual terms independently. Keep `dev:check-core-license-policy` in `pre-push`
  and `full` only, outside `fast` and with no commit hook. On supporting revisions after 0.3.0, confirmed conflicts
  and scanner errors remain advisory through release. A successful task may report incomplete coverage.
  Review the offline Trivy `0.77.0` inventory, jq lookups in OSADL data and actual release evidence. Report unknown
  terms, tools outside lockfiles and unsupported inputs (`bun.lock`, `bun.lockb`, lockfile-less `package.json`).
  See the [audit reference](license-policy.md) and [migration guide](../how-to/choose-license-policy.md)
  for retired settings and remaining project-owned checks.
- Permissive-only tool admission requires explicit backends and baseline evidence. `full` is the mandatory merge gate;
  `fast`, `pre-push` and `full` map every selected component check under `[profile_checks]` into `full`, and gates
  must not be weakened. Remote lefthook jobs are deterministic, file-scoped, check selected components and skip
  unselected tools; they run offline against local config with lefthook's tool-managed remote config cache and contain
  no generative LLM/OCR review.
- OpenSpec planning rules in `templates/planning-rules/` declare owned paths, dependencies, contracts, acceptance
  tests, serialization points and vertical slices. The advisory `openspec-verify-change` (`opsx verify`) runs before
  archive, fixes CRITICAL findings and is not a required gate or CI step; `task full` and `openspec validate --all`
  remain required, and commit or archive requires explicit operator permission.
- Multilingual changelogs: every project keeps `changelog/en.md` and `changelog/ru.md` with language-switch links plus
  root `CHANGELOG.md` as a language chooser linking both; new locales add `changelog/<locale>.md` with language-switch
  links. Use Keep a Changelog-style sections (`Unreleased`, version/date when released, `Added`, `Changed`, `Fixed`,
  `Removed`, `Security`) and human-written entries for user-visible changes; commit messages follow Conventional
  Commits 1.0.0, but entries are never auto-generated and no generator, tool, hook, task, CI check or new required gate
  is added. Consumers copy `templates/planning-rules/changelog.md`; generated projects receive initial files from the
  bootstrap `_common` skeleton and core `AGENTS.md` rules.

Settled optional packs are documented as planned or shipped according to the current tree and the owning change:

- Stack expansion covers Python (`python.uv`, `python.pytest`), TypeScript (`typescript.oxlint`, `typescript.oxfmt`,
  `typescript.tsc`, `typescript.vitest`) on Node LTS `26.15.1` with npm and `package-lock.json`, Rust
  (`rust.nextest`, bans/sources-only `rust.deny`) and Go (`go.fmt`, `go.vet`, `go.staticcheck`, full-only
  `go.govulncheck`). Bun is optional, user-installed and not pinned (`NOASSERTION`/LGPL caveat); Bun manifests
  produce coverage warnings.
- The CI pack requires both `ci.actionlint` and `ci.zizmor` in `fast`/`full`, materializes managed workflows and the
  `devbase-setup` action only for selected components, keeps the caller project-owned, pins third-party actions to
  commit SHAs, treats `ghalint` as optional guidance only and follows the release policy: immutable full
  `major.minor.patch` tags only after a green `full` gate, moving `major.minor` on each patch release, `main` as latest,
  no `v` prefix, consumer SHA pinning allowed without weakening gates, and a manual checklist with no automatic tag,
  release or publishing workflow.
- The optional `security` profile provides full-only redacted gitleaks and offline cached-DB Trivy checks; a missing
  database fails closed, no duplicate secret hook is added, and `core.license-policy` is never replaced or duplicated.
- The bootstrap pack provides the offline standard-library `scripts/bootstrap.py` `list`/`render` renderer,
  deterministic placeholders, `templates/bootstrap/`, the common skeleton, composed `AGENTS.md` and no overwrite
  without `--force`. The `_common` skeleton selects `core` and `ci`, each overlay adds its selected stack profile, and
  Node LTS `26.15.1` with npm is the pinned default only for Node-based templates (`typescript`, `docs-site`,
  `tauri-rust-gui`), not for `python`, `rust` or `go`; the final Tauri template selects `core`, `ci`, `rust` and
  `typescript`.
- The docs-site pack uses VitePress `1.6.4`, bilingual `docs/en/` and `docs/ru/` Diátaxis trees, language-switch
  links, a static GitHub Pages build and optional `llms.txt`.
- The Tauri 2 pack provides the `tauri-rust-gui` default Rust GUI template with a minimal TypeScript + Vite frontend,
  no Electron dependency and Rune only as a future stack not shipped now.

Inspect the repository before acting: do not assume planned optional-pack files exist and do not create artifacts that
belong to another reviewed change.

## Updating existing consumers

The skill's **Update an existing consumer** section connects source and revision review,
[shared hook migration](../how-to/update-base.md), sync, setup and focused regression checks.
Use private WIP copies and check link counts in every tree. Review [staged inputs](stacks.md)
and reconcile all independent results before advancing the project manifest or CI pins.
Run each required final gate once on frozen inputs. Report centralized fixes by revision and
remaining project work separately. Record agent time, calls, retries and manual intervention.
Separate cold acquisition from warm checks. Avoid estimating effort from line counts.

## Conventional Commits 1.0.0

Every future commit in DevBase and in projects generated or launched via DevBase MUST follow Conventional Commits
1.0.0. Use a type (`feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`),
an optional scope and a concise English imperative summary; mark breaking changes with `!` and/or a `BREAKING CHANGE:`
footer. Commit messages, files, fixtures, examples and history must contain no secrets, and there is no history rewrite
(amend, rebase or force-push) without explicit operator permission. The rule is documented in
`templates/planning-rules/commits.md` as a convention with no commit-msg hook, validator or CI gate, and commits remain
explicit-operator-command only.

```text
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

```text
feat(skill): document DevBase package discovery
fix: reject unresolved placeholders before render
docs(skill): explain skill package discovery

feat(api)!: remove legacy flag

BREAKING CHANGE: configuration key renamed
```

## Multilingual changelog

Every project generated or run via DevBase maintains `changelog/en.md` and `changelog/ru.md` with language-switch links
and a root `CHANGELOG.md` language chooser linking both; new locales add `changelog/<locale>.md` with language-switch
links and a chooser entry. Changelog entries use Keep a Changelog-style sections (`Unreleased`, version/date when
released, `Added`, `Changed`, `Fixed`, `Removed`, `Security`) and are concise, human-written entries for user-visible
changes. Commit messages follow Conventional Commits 1.0.0, but changelog entries are never auto-generated. The
canonical rule is `templates/planning-rules/changelog.md`; generated projects receive initial `CHANGELOG.md`,
`changelog/en.md` and `changelog/ru.md` files from the bootstrap `_common` skeleton and inherit the rule through
composed `AGENTS.md` core rules. The convention adds no automatic changelog generator, release tool, hook, task, CI
gate, tool pin or new required gate, does not rewrite history, and leaves sync not managing `CHANGELOG.md` or
`changelog/`.

## Operator permissions and safety boundaries

The skill guides agents and contains no instruction to mutate anything autonomously. Ask the operator for explicit
permission before running any mutating command, including `task dev:setup`, `task dev:sync`, conflict resolution or
overwrite flows such as `task dev:sync -- --resolve overwrite`, `scripts/bootstrap.py render` or `--force`, `npx skills`
installation, git commit, push or tag, or OpenSpec archive.

- Do not modify consuming repositories such as `vibe`, `gitlaw`, `skills` or others from DevBase.
- Do not write secrets, credentials or private keys into files, fixtures, examples, logs or commits; keep secrets only
  in environment variables and never print them.
- Do not weaken, drop or bypass gates, required checks or the mandatory `full` merge gate, and do not add hook-time
  base fetches or generative LLM/OCR review to hooks or offline tests; hooks run offline against local config and
  tests stay network-free.
- Keep tests, fixtures and verification offline, deterministic and free of secrets; inspect the current repository
  state instead of assuming planned optional artifacts exist.

## Offline verification

Run targeted tests during iteration. Run required gates once on final inputs and reuse the
baseline in Verify and review while the tree, synced revision and environment match.
Rerun affected checks after changes, failures or gaps in evidence. Use `dev:measure` for
diagnostics only. Keep the actual `full` result as merge evidence.

For DevBase itself, apply the [local coverage rule](gates.md#local-verification-in-devbase).
The list below shows the available commands. Run a shorter tier separately when its wrapper changes
or equivalent execution is uncertain. Consumer and hosted checks keep their own requirements.

`tests/test_devbase_skill.py` validates the skill package offline with the standard library: path, frontmatter,
English content, references, content needles, operator boundaries, Conventional Commits 1.0.0 and multilingual
changelog needles, stale-claim absence and docs tooling exclusion. `tests/test_docs_examples.py` checks the localized
docs, links, language switches and identical fenced blocks. The docs `mdformat` full check and staged hook exclude
`skills/**` so mdformat 1.0.0 on Python 3.12 preserves YAML frontmatter, while markdownlint still validates the Markdown
and all gates stay intact. No test invokes `npx` or the network.

```bash
python3 -m unittest tests.test_devbase_skill -v
python3 -m unittest tests.test_docs_examples -v
task fast
task pre-push
task full
openspec validate --all
```
