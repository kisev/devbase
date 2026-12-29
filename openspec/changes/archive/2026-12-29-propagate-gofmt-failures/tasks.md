# Tasks

## 1. Propagate gofmt failures in owned Go stack files

- [x] 1.1 Replace the `go.fmt` check command with `files=$(gofmt -l .) && test -z "$files"` in `stacks/go/checks.toml`,
  correct the command and hook descriptions in `stacks/go/README.md`, and update exact command expectations in
  `tests/test_stack_go.py` and `tests/test_templates_hooks.py`. No dependencies. Contract: check id `gofmt`, component
  `go.fmt`, tool `go`, tiers `fast`/`full` and generated task `dev:check-go-gofmt` stay unchanged; stderr is not
  redirected. Serialization points: owned stack and test files only; `templates/hooks/go.fmt.yml` must not change.
  Acceptance: targeted Go stack and template-hook tests pass with the updated contract.
- [x] 1.2 Add offline native-Task regression coverage in `tests/test_stack_go.py`: the formatted, unformatted,
  syntax-error and missing-binary cases run separately through `render_profile_check_tasks` and native `task --offline`,
  and through synthetic consumer `fast`/`full` tiers with private `HOME`/`XDG`/cache directories and fake `gofmt`;
  assert outcomes, stderr preservation and the syntax-error status. Depends on 1.1. Owned path:
  `tests/test_stack_go.py`. Acceptance: the isolated four-case matrix passes without real Go tools, network or DevBase
  gates, and the command is exercised by native Task rather than the test shell.

## 2. Integration work

- [x] 2.1 Integrator updated shared expectations and documentation after merging: `tests/test_devbase_core.py` exact
  `gofmt` command fixtures (completed by change #8), `docs/{en,ru}/reference/components.md`,
  `docs/{en,ru}/reference/stacks.md`, `skills/devbase/references/optional-packs.md` and
  `templates/bootstrap/go/README.md.tmpl`.
- [x] 2.2 Integrator added `changelog/en.md` and `changelog/ru.md` entries, including Task's own `201` status and
  `gofmt` status in diagnostics, and refreshed managed provenance through standard local sync with a repeated
  `No changes` check.
- [x] 2.3 Integrator ran the combined `task fast`, `task pre-push`, `task full`, `openspec validate --all`, related
  documentation tests and diff checks, recorded measured results in both baseline pages, and completed advisory
  `openspec-verify-change` with `verification.md`.

## Workflow follow-up

- Archive, push, tags or history changes require a separate explicit operator command after the reviewed local commit.
