# Design

## Context

DevBase ships a centralized component catalog in `scripts/devbase.py` (`PROFILES`, `COMPONENTS`,
`COMPONENT_TOOLS`, `CATALOG`), executable checks in `stacks/<profile>/checks.toml`, deterministic hook snippets in
`templates/hooks/<component>.yml`, and a standard-library offline engine. Consuming projects configure
`.devbase/config.toml`, materialize only selected components with `task dev:sync`, verify drift with `task dev:check`,
and record `schema_version = 3` provenance with pinned public HTTPS `base_source` (`url` plus exact full commit) and
content-based `base_fingerprint`. The license policy is isolated in the standalone `packs/licenses/` pack on
`pre-push`/`full` with no hook; `core` has no license logic and renders generic config placeholders. Planning rules
live in `templates/planning-rules/` with the advisory `openspec-verify-change` (`opsx verify`) closeout.

Optional work is split across focused changes: `stack-expansion` (Python `uv`/pytest, TypeScript, Rust
`nextest`/`cargo-deny`, Go), `ci-pack` (`actionlint` + mandatory `zizmor`, managed workflows and base-source setup),
`security-pack` (optional `security` profile with full-only redacted gitleaks and offline Trivy vulnerability checks),
and planned bootstrap/docs-site/Tauri packs. Settled decisions include additive profiles including `ci` and `security`,
Node LTS `22.24.0` + npm as the pinned default only for Node-based templates (`typescript`, `docs-site`,
`tauri-rust-gui`), not for `python`, `rust` or `go`; the `_common` skeleton selects `core` and `ci` plus the selected
stack profile, and the final Tauri template selects `core`, `ci`, `rust` and `typescript`; Bun not pinned (optional
user-installed only, `NOASSERTION`/statically linked LGPL caveat, Bun manifests fail-closed), VitePress `1.6.4`, Tauri 2
with no Electron and Rune later, permissive-only tools, offline standard-library scripts/tests, and EN/RU docs with
language-switch links.

The old WIP `skills/devbase/SKILL.md` was written before this foundation and contains stale declarative profile and
component manifests, `[license] spdx`, core security components, license checks in `fast`/hooks, and Bun-default
guidance. This change deliberately rewrites the skill around the current foundation and settled optional decisions.

## Decisions

### D1. Ship a tracked skill package under `skills/devbase/` with valid frontmatter

Create `skills/devbase/SKILL.md` and optional English references under `skills/devbase/references/`. The skill is
tracked in the DevBase repository (`.agents/skills/` remains OpenSpec-managed and gitignored). `SKILL.md` starts with
YAML frontmatter bounded by `---` and declares `name: devbase` and exactly one non-empty `description`, matching the
package directory and the `npx skills` discovery convention. The body and references are English; references are
linked from `SKILL.md` and follow the same secret/placeholder rules. No consuming repository is modified; operators or
agents in consuming repositories install/discover the package with `npx skills` from DevBase. Tests inspect the package
structurally and offline without invoking `npx` or the network.

**Rejected alternative: copy the old WIP skill verbatim.** Its frontmatter is reusable, but its body conflicts with
the current foundation and settled decisions (declarative manifests, `spdx`, core security, license in `fast`/hook,
Bun defaults). Shipping it would actively mislead agents and conflict with required gates.

### D2. Keep `SKILL.md` concise with detailed English references

`SKILL.md` carries the discovery metadata, when-to-use guidance, workflow, safety/operator boundaries and a summary
of foundation plus optional packs, with pointers to `references/foundation.md` (profiles/components, sync/check,
manifest/base_source, license pack and permissive-only rule, gates, planning rules and offline/safety rules) and
`references/optional-packs.md` (stack expansion, CI, security, bootstrap, docs-site, Tauri, Node/npm and Bun caveat).
Content MUST distinguish current foundation contracts from planned optional packs and tell agents to inspect the
repository instead of assuming unimplemented artifacts exist. Tests assert content needles across `SKILL.md` and the
references, and reject stale or conflicting claims.

**Rejected alternative: one huge SKILL.md or duplicating full docs pages.** A huge file hurts discovery/context
efficiency, while copying full docs guarantees drift. A concise entrypoint with focused references keeps the
deliverable reviewable and testable.

### D3. Guidance only: operator permission and safety boundaries are part of the contract

The skill guides agents; it MUST NOT present mutating actions as autonomous instructions. `SKILL.md` MUST state that
agents ask for explicit operator permission before running mutating commands such as `task dev:sync`,
`dev:sync -- --resolve overwrite`, `scripts/bootstrap.py render`/`--force`, `npx skills` installation, git
commit/push/tag or OpenSpec archive, and MUST NOT modify consuming repositories directly (`vibe`, `gitlaw`, `skills` or
others). It MUST
forbid secrets in files/fixtures/examples/logs (secrets only in environment variables), gate weakening, network fetch
or generative LLM/OCR review in hooks/tests, non-permissive tools and default Bun/Electron. Any example command in the
skill is labeled as an operator-approved workflow rather than an automatic agent action. Tests assert the permission
phrases and absence of conflicting gate or mutation instructions.

**Rejected alternative: let the skill tell agents to sync/bootstrap/install automatically.** That would violate the
operator-owned update/archive boundary and risk modifying consuming repositories or bypassing explicit review. Guidance
plus permission checks preserves the established workflow.

### D4. Integrate with docs tooling, bilingual docs, README and AGENTS

`mdformat` 1.0.0 on Python 3.12 cannot preserve YAML frontmatter safely, so the `docs.mdformat` full check command
and staged hook add `--exclude 'skills/**'`; `markdownlint` coverage stays intact and skill content is additionally
validated by `tests/test_devbase_skill.py`. Update `stacks/docs/README.md`, shared docs tooling tests and the generated
DevBase dogfooding outputs (`.devbase/taskfile.yml`, `.devbase/lefthook.yml`, `.devbase/manifest.json`) via
`task dev:sync`. Add localized `docs/en/reference/skill.md` and `docs/ru/reference/skill.md` with language-switch links
and identical fenced examples, link them from both docs indexes, keep root `README.md` a short entrypoint mentioning
`skills/devbase/SKILL.md` and `npx skills`, and update `AGENTS.md` and governance references. Update
`tests/test_docs_examples.py` for the new localized pages, links, needles and docs command. No new tool pin, profile,
component, sync destination or required gate is added; no gate is weakened.

**Rejected alternative: reformat or rewrite `SKILL.md` with mdformat.** Reformatting risks corrupting frontmatter
needed for `npx skills` discovery; excluding `skills/**` only from mdformat while keeping markdownlint and dedicated
skill tests preserves discovery and content checks.

### D5. Verification, serialization and evidence

Add stdlib-only offline `tests/test_devbase_skill.py` covering discovery path, valid frontmatter (`name: devbase`,
one non-empty `description`), English body/references, foundation and planned optional-pack content needles, profile
enumeration (`ci`, `security`), release policy wording, exact `@@CONFIG:<path>@@` placeholder syntax with only that
allowed placeholder, commit-rule references, operator permission/safety phrases, Conventional Commits 1.0.0 guidance
needles (types, optional scope, English imperative summary, `!`/`BREAKING CHANGE:` markers, no secrets/no history
rewrite), no secrets or unresolved placeholders, negation-aware stale WIP/conflicting-gate claims, docs tooling
exclusion, and no network/`npx`/git-mutation invocation. Update
shared docs/tooling tests and record exact commands, exit codes and durations in both baseline pages with EN/RU
equivalent content. `task fast`, `task pre-push`, `task full`, `task dev:measure` and `openspec validate --all` remain
mandatory; advisory `openspec-verify-change` (`opsx verify`) is recorded before archive with CRITICAL findings fixed and
never replaces required gates or authorizes commit/archive.

Task `1.1` owns `skills/devbase/**`, `tests/test_devbase_skill.py`, docs tooling exclusion/shared tooling tests and the
generated `.devbase/**` resync; task `1.2` owns non-baseline docs, README, AGENTS and docs tests; task `1.3` owns both
baseline pages. Shared docs/tests/generated surfaces are serialized against concurrent optional changes. The skill may
be implemented last or in parallel after contracts; optional-pack documentation changes can change shared docs/indexes,
so task `1.2` depends on or coordinates with those changes and preserves all existing required gates.

**Rejected alternative: network `npx skills` smoke test or modifying a consuming repository to prove installation.**
Rejected because tests must be offline standard-library Python and DevBase must not modify consuming repositories. The
deliverable is the local `skills/devbase/` package; static frontmatter/path/discovery tests prove the contract offline.

### D6. Conventional Commits 1.0.0 is a shared commit rule in skill guidance

The operator added a shared rule: every future commit in DevBase and in projects generated or launched via DevBase MUST
follow Conventional Commits 1.0.0. Skill instructions and references MUST tell agents to use a type with optional scope,
an English imperative summary (`type(optional-scope): summary`, common types `feat`, `fix`, `docs`, `refactor`, `test`,
`chore`, `build`, `ci`, `perf`, `style`, `revert`), and breaking-change markers (`!` in the type/scope header and/or a
`BREAKING CHANGE:` footer) when applicable. They MUST forbid secrets in commit messages, files, fixtures or history and
forbid history rewrite (amend/rebase/force-push rewriting existing commits) without explicit operator permission. The
rule applies to DevBase and to generated/launched projects; localized skill docs MUST describe it and
`tests/test_devbase_skill.py`/docs tests MUST assert the needles offline without creating commits or rewriting history.
This change records guidance and docs only: no commit-msg hook, commit lint/CI validator or history rewrite is
implemented here, and existing commit/archive operator-permission rules stay unchanged.

**Rejected alternative: enforce via a new commit hook/CI gate in this change.** The requested scope is the skill
change plan and its guidance/tests/docs; adding hooks or gates would alter shared gate contracts and toolchain
requirements outside this change. Conventional Commits enforcement can be planned separately if the operator requests
it, without weakening `full`.

## Risks and mitigations

- **Skill content drifts from optional packs**: content needles in `tests/test_devbase_skill.py` cover settled
  contracts; schedule implementation after contracts or rebase, and update via OpenSpec changes rather than silent edits.
- **Frontmatter corrupted by docs formatters**: mdformat full check and hook exclude `skills/**`; markdownlint and
  dedicated skill tests still validate content and frontmatter remains intact.
- **Skill leaks secrets or placeholders**: tests scan skill, references and new docs for secret patterns and unresolved
  placeholder tokens; no secret fixtures are added.
- **Conflicting gate or mutation guidance**: tests assert operator permission phrases, `full` mandatory gate,
  no gate weakening/network/generative hooks and no direct consuming-repository modification; design and spec forbid
  stale WIP claims.
- **Shared docs/tests/generated conflicts with parallel optional changes**: single owning tasks and serialization
  points; sequence docs tooling/tests/generated resync and rebase docs updates; re-run sync and `task full`.
- **Discovery regressions**: frontmatter/path checks follow the `name: devbase` directory convention and tests avoid
  executing `npx` or requiring network.
- **Conventional Commits rule omitted or unsafe**: skill tests assert types, optional scope, English imperative,
  `!`/`BREAKING CHANGE:` markers, applicability to DevBase and generated/launched projects, and no-secrets/no-history-
  rewrite wording; tests never run mutating git operations and docs tests require both locales to mention the rule.
