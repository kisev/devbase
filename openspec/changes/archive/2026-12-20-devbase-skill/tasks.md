# Tasks

## Planning record

- Owned paths: `1.1` owns `skills/devbase/SKILL.md`, `skills/devbase/references/foundation.md`,
  `skills/devbase/references/optional-packs.md`, `tests/test_devbase_skill.py`, `stacks/docs/checks.toml`,
  `stacks/docs/README.md`, `templates/hooks/docs.mdformat.yml`, `tests/test_devbase_core.py`,
  `tests/test_templates_hooks.py`, `.devbase/taskfile.yml`, `.devbase/lefthook.yml`, `.devbase/manifest.json` (and
  `.devbase/devbase.py` only if a resync changes it); `1.2` owns `docs/en/reference/skill.md`,
  `docs/ru/reference/skill.md`, `docs/en/README.md`, `docs/ru/README.md`, `docs/README.md`,
  `docs/en/explanation/governance.md`, `docs/ru/explanation/governance.md`, `README.md`, `AGENTS.md`,
  `tests/test_docs_examples.py`; `1.3` owns `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`.
- Dependencies: `1.1` has none inside this change; `1.2` depends on `1.1` and coordinates with concurrent
  documentation changes from optional packs (`stack-expansion`, `ci-pack`, `security-pack`, and planned
  bootstrap/docs-site/Tauri packs) so shared docs/indexes/AGENTS and docs tests do not overwrite each other; `1.3`
  depends on `1.1`, `1.2` and the final docs/contracts state (skill implementation may run last or in parallel after
  contracts). The graph is acyclic.
- Contract/interface changes: `1.1` adds the English `skills/devbase/` skill package with `npx skills` frontmatter and
  optional references (including the Conventional Commits 1.0.0 shared commit rule), plus the `docs.mdformat`
  full-check and hook exclusion `--exclude 'skills/**'` so skill frontmatter is preserved; `1.2` adds localized skill
  docs, README/AGENTS/index/governance references (including Conventional Commits) and docs test coverage without
  changing code interfaces; `1.3` records evidence only. No profile, component, catalog, manifest schema, license pack,
  gate mapping, CI, security, bootstrap, docs-site or Tauri code contract is changed; no new tool pin or commit hook is
  added.
- Acceptance tests: `1.1` -> `tests/test_devbase_skill.py`, updated `tests/test_devbase_core.py` and
  `tests/test_templates_hooks.py`; `1.2` -> `tests/test_docs_examples.py` plus docs lint/link checks; `1.3` ->
  recorded commands in both baselines plus full verification `task fast`, `task pre-push`, `task full`,
  `task dev:measure`, `python3 -m unittest discover -s tests -p 'test_*.py' -v`, `openspec validate --all`.
- Serialization points: `skills/devbase/**` and `tests/test_devbase_skill.py` are owned only by `1.1`;
  `stacks/docs/checks.toml`, `stacks/docs/README.md`, `templates/hooks/docs.mdformat.yml`,
  `tests/test_devbase_core.py`, `tests/test_templates_hooks.py` and generated `.devbase/taskfile.yml`,
  `.devbase/lefthook.yml`, `.devbase/manifest.json` (and `.devbase/devbase.py` if changed) are owned only by `1.1`;
  all non-baseline docs, README, AGENTS and `tests/test_docs_examples.py` are owned only by `1.2`; both baseline pages
  are owned only by `1.3`. No task writes another task's paths. Shared docs/tooling/tests/generated outputs must be
  serialized against concurrent optional changes with one writer at a time, rebased, resynced and revalidated.
- Parallelism: tasks are ordered `1.1` -> `1.2` -> `1.3`; no write sets overlap within this change. `1.1` can start
  independently of optional-pack implementation because it uses current foundation specs and settled decisions, but
  `1.2` and `1.3` should run after or coordinated with optional-pack documentation changes so content, links and
  baselines reflect the final contracts.
- Ceremony: full record (shared discoverable skill contract, docs tooling change, bilingual documentation, offline
  tests and baseline evidence).
- Closeout: `task fast`, `task pre-push`, `task full` and `openspec validate --all` are required; advisory
  `openspec-verify-change` (`opsx verify`) runs before archive with CRITICAL findings fixed and its result recorded;
  verify is not a required gate or CI step and does not authorize commit or archive without explicit operator
  approval. Enable the verify skill with `openspec config profile` and `openspec update` if missing. No commit, push,
  tag or archive is performed by this planning step.

## Tasks

- [x] 1.1 Ship the English DevBase skill package, docs mdformat exclusion and offline skill contract tests

  - Owned paths: `skills/devbase/SKILL.md`, `skills/devbase/references/foundation.md`,
    `skills/devbase/references/optional-packs.md`, `tests/test_devbase_skill.py`, `stacks/docs/checks.toml`,
    `stacks/docs/README.md`, `templates/hooks/docs.mdformat.yml`, `tests/test_devbase_core.py`,
    `tests/test_templates_hooks.py`, `.devbase/taskfile.yml`, `.devbase/lefthook.yml`, `.devbase/manifest.json`
    (and `.devbase/devbase.py` only if a resync changes it)
  - Dependencies: none
  - Contract: adds `skills/devbase/SKILL.md` with valid YAML frontmatter (`name: devbase`, one non-empty `description`),
    English discovery/when-to-use/workflow/safety guidance and links to optional English references
    `skills/devbase/references/foundation.md` and `optional-packs.md`; content covers additive profiles/components,
    `core`/`components`/`exclude_components`, `core.sync`/`core.taskfile`, offline `dev:sync`/`dev:check`, manifest
    `schema_version = 3` with public HTTPS exact-commit `base_source`, content `base_fingerprint` and diagnostic
    `base_revision`, legacy v1/v2 outdated and unknown fail-closed behavior, pinned CI clean no-op/fail-closed sync,
    standalone `packs/licenses/` pack and generic core placeholders, `core.license` MIT holder/year without `spdx`,
    `core.license-policy` pre-push/full only/no hook and tiers/SPDX/overrides/offline prerequisites/Bun fail-closed,
    permissive-only tool admission, `fast`/`pre-push`/`full` mandatory merge gate and `[profile_checks]` mapping,
    deterministic file-scoped offline hooks, OpenSpec planning fields and advisory verify closeout, no secrets/gate
    weakening/network/generative hooks; additive profile enumeration includes `ci` and `security`; optional packs
    cover stack expansion with TypeScript on Node LTS `22.24.0`+npm and non-pinned Bun (`NOASSERTION`/LGPL caveat), CI
    mandatory actionlint+zizmor and managed workflows/setup/ghalint boundary, release policy (immutable full
    `major.minor.patch` tags only after green `full`, moving `major.minor`, `main` latest, no `v` prefix, manual
    checklist/no automatic tag or release), optional `security` profile full-only redacted gitleaks and offline Trivy
    checks, `scripts/bootstrap.py` offline stdlib renderer/templates/common skeleton/composed `AGENTS.md`/no overwrite
    without `--force`, VitePress `1.6.4` docs-site with bilingual EN/RU Diátaxis/language switches/static Pages/optional
    `llms.txt`, Tauri 2 default Rust GUI minimal TypeScript+Vite no Electron with Rune future, Node LTS `22.24.0`+npm
    as pinned/default only for Node-based templates (`typescript`, `docs-site`, `tauri-rust-gui`), not
    `python`/`rust`/`go`, `_common` selecting `core`+`ci` plus stack overlays, final Tauri selecting
    `core`+`ci`+`rust`+`typescript`, and exact `@@CONFIG:<path>@@` placeholder syntax with commit-rule references;
    instructions
    guide agents, require explicit operator permission for mutating commands and forbid direct consuming-repository
    modification (`vibe`, `gitlaw`, `skills`); every future commit in DevBase and projects generated/launched via
    DevBase MUST follow Conventional Commits 1.0.0 with a type, optional scope, English imperative summary,
    `!`/`BREAKING CHANGE:` breaking-change markers, no secrets, and no history rewrite without explicit operator
    permission; no executable mutating command without operator permission, no stale
    declarative-manifest/`spdx`/core-security/Bun-default/Electron/license-in-fast-or-hook claims; changes
    `docs.mdformat` full check and staged hook to add `--exclude 'skills/**'` and documents it in `stacks/docs/README.md`
    so mdformat 1.0.0/Python 3.12 does not reformat frontmatter without weakening markdownlint or required gates; adds
    no profile/component/catalog/sync destination/tool pin/gate or commit hook. Consumers: `1.2` (docs/tests reference
    skill and tooling contract).
  - Acceptance tests: new `tests/test_devbase_skill.py` (stdlib only, no network/`npx`/git mutations) verifies
    `skills/devbase/SKILL.md` path/frontmatter/`name: devbase`/single non-empty description/English body, optional
    references English and linked, content needles for current foundation and planned optional packs/settled decisions,
    operator-permission/safety phrases, profile enumeration (`ci`, `security`), release policy wording, exact
    `@@CONFIG:<path>@@` placeholder syntax with no other placeholder tokens, commit-rule references and cross-links,
    Conventional Commits 1.0.0 needles (`types`, optional scope, English imperative summary, `!`/`BREAKING CHANGE:`
    markers, DevBase and generated/launched projects scope, no secrets/no history rewrite), absence of secrets and
    unresolved placeholder tokens, negation-aware stale/conflicting claims (declarative manifests, `spdx`, core
    security components, Bun default/pin, Electron, license in `fast`/hook, gate weakening/network/generative hooks),
    docs tooling `--exclude 'skills/**'` in check/hook/README; updated
    `tests/test_devbase_core.py` and `tests/test_templates_hooks.py` cover the new docs mdformat command/hook without
    regressing existing profile/component/gate/hook expectations; no network or secret fixtures.
  - Serialization points: `skills/devbase/**`, `tests/test_devbase_skill.py`, `stacks/docs/checks.toml`,
    `stacks/docs/README.md`, `templates/hooks/docs.mdformat.yml`, `tests/test_devbase_core.py`,
    `tests/test_templates_hooks.py` and generated `.devbase/taskfile.yml`, `.devbase/lefthook.yml`,
    `.devbase/manifest.json` (and `.devbase/devbase.py` only if changed) are owned only by task `1.1`; serialize
    shared docs tooling/tests/generated outputs against concurrent optional changes and re-run sync.
  - Verification: `python3 -m unittest tests.test_devbase_skill -v`;
    `python3 -m unittest tests.test_devbase_core tests.test_templates_hooks -v`; `ruff format --check`/`ruff check` on
    changed Python/test files; `task dev:sync` then `task dev:sync -- --dry-run` reports `No changes`; `task dev:check`;
    markdownlint on changed Markdown (mdformat excludes `skills/**`); `openspec validate --all`; no network and no
    secrets.

- [x] 1.2 Update bilingual skill documentation, README/AGENTS, governance references and docs tests

  - Owned paths: `docs/en/reference/skill.md`, `docs/ru/reference/skill.md`, `docs/en/README.md`,
    `docs/ru/README.md`, `docs/README.md`, `docs/en/explanation/governance.md`,
    `docs/ru/explanation/governance.md`, `README.md`, `AGENTS.md`, `tests/test_docs_examples.py`
  - Dependencies: `1.1`; coordinate with or rebase after documentation changes from active/planned optional packs
    (`stack-expansion`, `ci-pack`, `security-pack`, bootstrap/docs-site/Tauri) so shared docs pages/indexes/AGENTS and
    docs tests reflect final contracts without overwriting parallel edits
  - Contract: adds localized `docs/en/reference/skill.md` and `docs/ru/reference/skill.md` with language-switch links
    and identical fenced examples documenting `skills/devbase/SKILL.md`, optional references, `npx skills` discovery/
    installation as an operator action, foundation and planned optional-pack coverage, Conventional Commits 1.0.0
    shared commit rule (types/optional scope/English imperative/breaking-change markers, no secrets/no history rewrite),
    release policy wording (immutable full `major.minor.patch` tags only after green `full`, moving `major.minor`,
    `main` latest, no `v` prefix, manual checklist/no automatic tag or release), Node-based template defaults only
    (`typescript`, `docs-site`, `tauri-rust-gui`), operator-permission/safety boundaries, offline verification and no
    consuming-repository modification; updates docs
    indexes/chooser and root `README.md` (short entrypoint, `skills/devbase/SKILL.md`/`npx skills`) and `AGENTS.md`
    with skill location/English/references/Conventional Commits/no secrets/placeholders/gate preservation/docs formatter
    exclusion guidance; updates EN/RU governance references including the docs.mdformat command exclusion; updates
    `tests/test_docs_examples.py` for the new localized page, links, needles, language switches/fenced parity, docs
    command and no-secret checks while preserving existing pages/gates; no new tool pins or broken links.
  - Acceptance tests: `tests/test_docs_examples.py` includes `reference/skill.md` in localized pages and verifies EN/RU
    language switches, identical fenced blocks, local links/index coverage, skill/`npx skills`/operator-permission/
    foundation/optional-pack/Conventional Commits 1.0.0 needles (types, optional scope, English imperative,
    `!`/`BREAKING CHANGE:`, no secrets/no history rewrite), `skills/**` mdformat exclusion in docs tooling references,
    root README short entrypoint and AGENTS needles, absence of stale/conflicting claims and no secret material;
    markdownlint/mdformat on changed docs pass with configured exclusion.
  - Serialization points: all listed non-baseline docs, README, AGENTS and `tests/test_docs_examples.py` are owned only
    by task `1.2`; no other task writes them; serialize against concurrent optional-pack documentation changes and
    preserve all required gates.
  - Verification: `markdownlint-cli2` on changed Markdown files; `mdformat --check` on changed non-skill Markdown files;
    `python3 -m unittest tests.test_docs_examples -v`; `task dev:check`; `task fast`; `openspec validate --all`; local
    links/language switches and no secrets; no network.

- [x] 1.3 Record skill baseline evidence in both locales and run final full verification

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.1`, `1.2` (and final optional-pack documentation/contracts state; skill can be implemented last
    after contracts)
  - Contract: no public interface change; updates both baseline pages with equivalent EN/RU evidence and
    language-switch links for the skill package/frontmatter/discovery/content checks, Conventional Commits 1.0.0
    guidance needles in skill/docs tests, docs tooling mdformat exclusion, docs tests, required gates unchanged, no new
    tool pins and no external consuming-repository modification.
  - Acceptance tests: both baseline pages record exact commands, exit codes and durations for
    `python3 -m unittest tests.test_devbase_skill -v`,
    `python3 -m unittest tests.test_docs_examples tests.test_devbase_core tests.test_templates_hooks -v`, docs
    lint/format/markdownlint checks, `task dev:sync -- --dry-run`, `task dev:check`, gate validation,
    `task fast`, `task pre-push`, `task full`, `task dev:measure`, full unit suite
    `python3 -m unittest discover -s tests -p 'test_*.py' -v`, lint/format/type checks and `openspec validate --all`;
    both locales agree, no failed command is hidden and no secrets appear; advisory verify result is recorded with
    CRITICAL findings fixed.
  - Serialization points: `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` are owned only by task
    `1.3`; no other task writes them.
  - Verification: all recorded commands pass; markdown lint/format on both baselines; `task fast`; `task pre-push`;
    `task full`; `task dev:measure`; `python3 -m unittest discover -s tests -p 'test_*.py' -v`;
    `ruff format --check`/`ruff check`/`ty check .`; `openspec validate --all`; advisory
    `openspec-verify-change` (`opsx verify`) result recorded before archive with CRITICAL findings fixed; no
    commit/archive without explicit operator approval.

## Closeout

- Required verification: `task fast`; `task pre-push`; `task full`; `openspec validate --all`.
- Advisory review: run `openspec-verify-change` (`opsx verify`) before archive, fix CRITICAL findings and record the
  result here; verify is advisory only and does not replace required verification or operator archive approval. If the
  skill is missing, enable it with `openspec config profile` and `openspec update`.

## Final closeout verification

- Final baseline evidence is recorded in `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` on
  2026-12-20 with equivalent EN/RU content and language-switch links; required gates `task fast`, `task pre-push`,
  `task full` and `task dev:measure`, the full unittest suite, lint/format/type checks and `openspec validate --all`
  passed on the final tree.
- Advisory `openspec-verify-change` (`opsx verify`) was run for this change after all tasks were marked complete;
  findings were addressed and no CRITICAL findings remain. Verify is advisory only and does not replace required
  verification or operator archive approval.
- No commit, archive, push, tag or history rewrite was performed; commit or archive requires explicit operator
  approval.
