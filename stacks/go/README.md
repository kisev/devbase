# go profile

`go` is a profile preset over four components: `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`. Selecting
the profile is equivalent to selecting all four components; a project can add a component with
`components = ["go.staticcheck"]` or remove one with `exclude_components = ["go.govulncheck"]`. Unselected
components materialize no generated check tasks or hook jobs. The mandatory runtime components `core.sync` and
`core.taskfile` cannot be excluded.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `go.fmt` | none | `gofmt` | `templates/hooks/go.fmt.yml` |
| `go.vet` | none | `vet` | none (vet stays in task tiers) |
| `go.staticcheck` | none | `staticcheck` | none (lint stays in task tiers) |
| `go.govulncheck` | none | `govulncheck` | none (full tier only) |

The executable check contract lives in `stacks/go/checks.toml` (base input, not materialized). Each entry names its
`component`; the preset declares all four Go components. Go formatting, vet, lint and vulnerability checks use the Go
project's own defaults without a DevBase-managed Go configuration file.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `gofmt` | `go.fmt` | `go` | `files=$(gofmt -l .) && test -z "$files"` | `fast`, `full` |
| `vet` | `go.vet` | `go` | `go vet ./...` | `fast`, `full` |
| `staticcheck` | `go.staticcheck` | `staticcheck` | `staticcheck ./...` | `fast`, `full` |
| `govulncheck` | `go.govulncheck` | `govulncheck` | `govulncheck ./...` | `full` |

Each selected component's checks are available as `dev:check-go-<id>` at runtime, for example
`dev:check-go-gofmt`, `dev:check-go-vet`, `dev:check-go-staticcheck` and `dev:check-go-govulncheck`. Only selected
components generate tasks. Every required check maps to at least one tier and to `full`; projects map
`go.<id>` check keys to runtime tasks under `[profile_checks]` in `.devbase/gates.toml`, for example
`"go.gofmt" = "dev:check-go-gofmt"`, and those mapped tasks must appear in `full`. The `full` tier remains the mandatory
merge gate.

## Toolchain pins and preferred dependencies

The Go toolchain is pinned with the mise registry backend as `go = "1.27.5"`. `gofmt` and `go vet` ship with that Go
toolchain, so they require no separate tool pin. `staticcheck` is pinned as `staticcheck = "2026.2.2"` (mise registry)
and `govulncheck` uses the explicit Go backend pin
`"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`. All three are permissive tooling dependencies, not runtime
dependencies of the application, and must stay mirrored in `core/tools.toml` and project `mise.toml` metadata.

Prefer the Go standard library first and keep third-party dependencies minimal. For a Go CLI, the standard-library
`flag` package is the default choice; add a third-party CLI framework only when a concrete constraint justifies the
extra dependency.

## Hook jobs

Per-component snippets in `templates/hooks/`, expanded only for selected components:

- `go.fmt.yml`: runs `files=$(gofmt -l {staged_files}) && test -z "$files"` on staged `*.go` files only.
- `go.vet`, `go.staticcheck` and `go.govulncheck` have no hook snippet; vet, lint and vulnerability scanning stay out
  of `pre-commit`.

The `gofmt` hook is file-scoped, deterministic and local; no generative LLM/OCR or network command is part of the
snippet.

## govulncheck database and network caveat

`govulncheck ./...` runs only in `full`, never in `pre-push` or a commit hook. By default it consults the Go
vulnerability database, so a clean run may require network access or a locally available database/cache. In offline or
air-gapped environments, provide a pre-populated module cache and a local vulnerability database (for example through
`govulncheck`'s `-db` option or an internal mirror) before running the check. An unreachable vulnerability database is a
failure, not a passing scan: fail the check or document an explicit, reviewed offline exception. Offline unit fixtures
never invoke `govulncheck` and require no network access.
