# DevBase foundation reference

See [Optional packs reference](optional-packs.md) for stack, CI, security and bootstrap contracts.

## Reviewed inputs

Review the root `taskfile.yml` as code. In its `vars`, pin `DEVBASE_REPO` to
`https://github.com/kisev/devbase.git` and `DEVBASE_COMMIT` to an exact 40- or 64-character commit.
Use the same revision in `https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml`.
Verify those bytes independently, set `DEVBASE_TASKFILE_SHA256` to the lowercase digest and use its YAML
anchor for `checksum` on the flattened `devbase` include. Keep the local `DEVBASE_TASKFILE` override for CI.
A remote consumer needs no local checkout or private project directory.

The centralized catalog in `scripts/devbase.py` expands either `DEVBASE_PROFILES` (implicit core,
also when neither selector is set) or `DEVBASE_PRESETS` (explicit presets only). Apply
`DEVBASE_COMPONENTS` and then `DEVBASE_EXCLUDE_COMPONENTS`. Keep `core.sync` and `core.taskfile`
as technical prerequisites. Exclude `core.gates` from core for direct checks without tier tasks.
Use `DEVBASE_OVERRIDES.map` for path patterns, `project_owned_configs: [tombi.toml]` for a pre-existing
Tombi file and `tombi_uv` for exact pyproject paths. Preserve local lint and format rules.

## Explicit presets

First migrate any 0.3.0 project-local manifest, settings and hooks in a separate reviewed step.
Pin a supporting include before using the new selector. Older revisions may ignore it.
For Ruff alone, prepare Git, Python 3.12+, Task 3.55.0, prek 0.6.2 and Ruff 0.17.8.
Use the reviewed values above in the root Taskfile.

```yaml
version: '3'
vars:
  DEVBASE_REPO: https://github.com/kisev/devbase.git
  DEVBASE_COMMIT: "<SHA>"
  DEVBASE_TASKFILE_SHA256: &digest "<SHA256>"
  DEVBASE_PRESETS: []
  DEVBASE_COMPONENTS: [python.ruff]
includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE | default "https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml"}}'
    flatten: true
    checksum: *digest
```

With permission, run `task dev:setup`. Inspect `ruff.toml` and `.pre-commit-config.yaml`.
The initial local jobs `ruff-check` and `ruff-format` run on staged Python files via prek.
Verify both on valid and invalid files. Run `task --offline dev:check`,
`task --offline dev:check-python-ruff-check` and `task --offline dev:check-python-ruff-format`.
This needs no tiers, core hook bundle, license, EditorConfig, CI or test runner.

To adopt tiers independently, set `DEVBASE_COMPONENTS: [python.ruff, core.gates]`.
Call `dev:check` and both Ruff tasks in `fast`, then call `fast` in `pre-push` and `pre-push` in
`full`. Preserve existing project checks and any full gate. No push hook is implied.

For the Python preset plus shell formatting with a separate test runner, replace the selection
in the existing `vars` with these entries and keep running project tests.

```yaml
vars:
  DEVBASE_PRESETS: [python]
  DEVBASE_COMPONENTS: [shell.shfmt]
  DEVBASE_EXCLUDE_COMPONENTS: [python.pytest]
```

Only explicit source updates advance preset membership. Preview the selected components, tools
and paths. Review new checks, map missing duties and reconcile old hooks and settings in Git.
Removing a component stops new delivery. Never silently drop existing checks.

## Installation and updates

Setup fills unoccupied defaults and installs selected native prek hooks. An existing hook configuration
belongs to the project. Checks verify the external cache against the reviewed include before offline
execution. On corruption, inspect the cache and repeat explicit setup. Never remove unknown entries.
CI verifies the Taskfile pin, include digest, checkout and local pair before running checks.
Pinned CI sync reports `No changes` or fails without applying templates.

On revisions supporting private worktree hooks, rehearse in an independent clone. With owner
approval, review existing registrations and shared Git settings before enabling
`extensions.worktreeConfig`. Only in the linked checkout, set worktree-specific `core.hooksPath`
to the absolute hooks directory under its private Git directory. Repeat `task dev:setup` and
verify actual events once each, including failures and unchanged main hooks. Setup uses native
`--git-dir` and preserves the POSIX check. On failure, restore the previous worktree setting and
review the conflict. Never force a shared install.

On POSIX, review active hooks and repeat approved `task dev:setup` after updating from 0.4.2
or earlier. The temporary protection for j178/prek#3226 covers every installed event.
Direct `prek run` and plain `prek install` bypass it. A refusal may
name an unrelated tracked edit whose permissions would change. Finish that edit separately
or use an isolated checkout. Resolve inspection errors and Git warnings before proceeding.
Filters and line-ending conversion can change restored bytes even when file modes are safe.
Recheck safe and risky partial staging and pushes to an existing branch in a disposable clone.
A post-event refusal cannot undo the Git operation. The guard can block a push without new
commits before prek reads stdin. Leave push selection to prek. Use a clean candidate so a
hidden Taskfile edit cannot invalidate the evidence. Never count a skip as a pass or use one
push to certify multiple refs. Require a green full check on the exact release revision.

On a reviewed local update, preview `task dev:sync -- --dry-run`, then run `task dev:sync` with approval.
Check `git status --short` for new files and `git diff` for replacements. For a Ruff update, keep the
new Python target but restore a custom 120-column line length. Verify the reconciled result with real
Ruff checks. A later explicit sync may offer the same template again. No automatic pruning or merging.
Stop on staged, unstaged, untracked, ignored, linked or deleted destinations that would lose work.

## License pack and core boundary

Review the actual project license. When it is missing or ambiguous, report the gap without assuming MIT.

Core has no license-specific logic. It renders generic config placeholders using the exact `@@CONFIG:<path>@@` syntax
from the project Taskfile. When a required path is missing or non-scalar, rendering fails closed before writes.

`core.license` is a light artifact-only component in the `core` preset. It materializes `LICENSE` from
`packs/licenses/LICENSE.tmpl` using `DEVBASE_LICENSE.map.copyright_holder` and `copyright_year` only.

No separate SPDX identifier field is required or validated. Core does not validate holder shape or year format and
never infers the year from the clock or git.

Existing unmanaged `LICENSE` files conflict instead of being overwritten. To retain one, exclude
`core.license` while keeping the independent audit selected.

`core.license-policy` is a non-mandatory component in the `core` preset:

- Run `dev:check-core-license-policy` through the selected gate mapping.
  It runs in `pre-push` and `full` (not `fast`) with no commit hook.
  The verified runtime supplies the command:
  `python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`
- Provision Trivy `0.77.0` for offline inventory and jq `1.8.2` (`aqua:jqlang/jq`) to query the
  bundled OSADL snapshot. Only exact pairs of single identifiers are supported. Keep AND, OR,
  WITH and ambiguous evidence unknown. The audit never installs tools or fetches data. A successful
  exit means the report ran. Even confirmed conflicts and scanner errors are advisory through release.
- Check the observed project terms, package versions, lock paths and tool coverage. Include the data
  version and any missing evidence. Missing required locks, unsupported expressions, absent tools,
  `bun.lock`, `bun.lockb` and lockfile-less `package.json` mean incomplete coverage. A lockfile alone
  cannot establish distribution. Tools in `mise.toml` can be outside the package inventory.
- Review the release artifact and any supplied `release.spdx.json`. Distinguish a statically linked
  component from a build tool. The matrix assumes a combined work, with the project's outbound license
  first and the dependency's inbound license second. Report unknown usage as conditional or unknown.
  Check potential notice and source obligations against the actual delivery. A warning alone never
  warrants changing dependencies, granting an exception or relicensing the project.

### Migration from 0.3.0

A project pinned to 0.3.0 retains its blocking policy. Rehearse a reviewed upgrade in a disposable checkout.
The advisory revision ignores legacy `[license.policy]` lists, package exceptions and `mit-v1` settings
without rewriting them. Preserve `DEVBASE_LICENSE.map.inventory.required_locks` for coverage reporting. Review
project-owned wrappers, metadata preparation, CI and publication conditions with their owner. Migrate
callers of retired flags and JSON verdicts explicitly. Confirm warnings reach the logs and tests run
afterward. A failing product test, security check or runtime integrity check still stops its normal path.
Restore the previous revision, pins, manifest and settings together to roll back.

Excluding `core.license-policy` removes its report and mapping requirement. It never removes or weakens
other selected checks. Tool admission remains a separate permissive-only requirement.

## Gates and hooks

With `core.gates`, put explicit Task calls in `fast`, `pre-push` and `full`. Validate via
`task --offline dev:gates`. Start with `dev:check` so missing bindings fail before tools run.
Keep every selected check and any project tasks in `DEVBASE_REQUIRED_TASKS` in full. Without tiers,
retain direct checks and the project's merge requirements. Workflows invoking a tier need a real task.
An independent Git pre-push hook does not select tiers. Keep pre-commit and pre-push deterministic,
file-scoped where applicable, offline, free of generative LLM/OCR review and tested through Git.
Use `task --offline dev:measure` only for diagnostics. Equal task sequences can reuse a measured result.

## Tool admission

Mirror selected tool pins from `core/tools.toml` in `mise.toml` with explicit backend identifiers and a verified
permissive/allow-tier license. Examples include mise registry, aqua, npm, pipx and go backends.
DevBase and the Python starter keep pytest and pytest-xdist together in the project's `uv.lock`.

`dev:check` compares exact string or table `version` pins of three ASCII numeric components with `core/tools.toml`.
Mismatches print non-fatal `TOOL_DRIFT`; non-comparable forms such as ranges, `latest`, incomplete versions and other
ambiguous shapes print `TOOL_AMBIGUOUS <tool>` without the pin value. Neither warning changes the check exit status or
rewrites `mise.toml`.

Each selected pin must install cleanly in a clean environment and start its binary. Record exact commands, exit codes
and durations in bilingual baseline pages before treating it as evidence. Unit tests alone do not prove toolchain
behavior.

Non-permissive tools are not admitted. No tool pin is added for the skill itself.

## Planning rules and advisory verification

Copyable planning fragments live in `templates/planning-rules/`. Every task in
`openspec/changes/<change>/tasks.md` declares owned paths, dependencies, contracts/interface changes, acceptance tests,
serialization points and verification.

Tasks are vertical, independently mergeable slices. Parallel tasks have disjoint write sets. Shared or generated files
have one owner or explicit sequencing. Shared behavior changes need delta specs and design review with rejected
alternatives recorded. A small local fix may use the minimal record.

### Commits

Commit messages follow Conventional Commits 1.0.0: `<type>[optional scope]: <description>`.

- Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`.
- Scope is optional. Body and footer are optional.
- Use a concise imperative English description.
- Mark breaking changes with `!` and/or a `BREAKING CHANGE:` footer.
- Use no secrets.
- Do not rewrite history without explicit operator permission.

The rule applies to DevBase and consuming/generated projects through the copyable
[commits.md](../../../templates/planning-rules/commits.md) fragment. It adds no commit-msg hook, validator, CI gate or
tool. See [Optional packs reference](optional-packs.md) for pack boundaries.

### Multilingual changelog

Every project also maintains a multilingual changelog:

- `changelog/en.md` and `changelog/ru.md` with language-switch links;
- root `CHANGELOG.md` as a language chooser linking both, like `docs/README.md`;
- `changelog/<locale>.md` with language-switch links and a chooser entry for new locales.

Use Keep a Changelog-style sections: `Unreleased`, version/date when released, `Added`, `Changed`, `Fixed`, `Removed`
and `Security`.

Changes use concise human-written user-visible entries. Commit messages follow Conventional Commits 1.0.0, but entries
are never auto-generated.

Consuming projects copy the canonical
[changelog.md](../../../templates/planning-rules/changelog.md) fragment. Generated projects receive initial files
from the bootstrap `_common` skeleton and inherit the rule through composed `AGENTS.md`.

The convention adds no automatic changelog generator, hook, task, CI check, tool pin or new required gate. It does not
rewrite history. Sync does not manage `CHANGELOG.md` or `changelog/`.

### Closeout

In DevBase and tier adopters closeout requires `task fast`, `task pre-push`, `task full` and `openspec validate --all`.

Only in DevBase itself, a successful final `task full` can cover a local tier with an identical ordered prefix.
Compare actual commands, arguments, working directory, environment, overrides and failure behavior. Run changed
wrappers and uncertain paths separately. A wrapper failure blocks acceptance. Match the synced base, working tree
including uncommitted files, relevant index and tool versions. Repeat full after changed inputs, interruption,
failure or a skipped required check. Record skips and reasons. List executed commands with exits, durations and
test counts. Label a covered tier with the covering run, without a separate exit code or time. Keep consumer
requirements, Git hooks and hosted CI jobs intact. Use `dev:measure` only for diagnostics or a separate requirement.

Before archive, run the advisory `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts check. Fix
CRITICAL findings and record the result.

Verify is advisory only and not a required gate or CI step. It never replaces tests or the required tiers and never
authorizes commit or archive. Commit and archive require explicit operator approval. If the verify skill is missing,
enable it with `openspec config profile` and `openspec update`.

## Offline, safety and secret rules

No secrets belong in files, fixtures, examples, docs, logs or commits. Keep credentials only in environment variables
and never print them. Tests and fixtures must run offline without network dependencies or secret material.

If Task cannot load the project, inspect the root `taskfile.yml`, its YAML, include URL and checksum,
and check tool availability before running project code. Restore missing or malformed inputs from a reviewed
revision. Only in a trusted, prepared checkout run `task --offline dev:check` and inspect native hook errors.

Hooks stay offline against local config with no hook-time base fetch or generative review.

Do not weaken gates, bypass checks or manipulate provenance. Do not modify consuming repositories (`vibe`, `gitlaw`,
`skills` or others) from DevBase. Ask the operator before any mutating command, commit, push, tag, resolution/overwrite
flow or OpenSpec archive.
