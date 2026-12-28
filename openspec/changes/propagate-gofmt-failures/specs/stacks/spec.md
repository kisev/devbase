# Spec Delta

## ADDED Requirements

### Requirement: Go formatting check propagates gofmt failures

The generated `go.fmt` check MUST execute `files=$(gofmt -l .) && test -z "$files"` without redirecting stderr into
stdout. It MUST succeed only when `gofmt -l .` exits zero and prints no unformatted file names. A non-zero `gofmt`
status MUST fail the check with its diagnostic on stderr, and a non-empty formatted-file list at exit zero MUST fail the
check.

#### Scenario: Formatted sources pass

- **WHEN** `gofmt -l .` exits zero with empty stdout and the generated `dev:check-go-gofmt` task runs through native
  Task
- **THEN** the task exits zero and reports no formatting failure

#### Scenario: Unformatted sources fail

- **WHEN** `gofmt -l .` exits zero and lists an unformatted Go file on stdout
- **THEN** the task exits non-zero

#### Scenario: Syntax error preserves failure and stderr

- **WHEN** `gofmt -l .` exits with status 2, writes a syntax diagnostic to stderr and leaves stdout empty
- **THEN** the task exits non-zero with the `gofmt` status and the diagnostic remains visible on stderr

#### Scenario: Missing gofmt preserves failure and stderr

- **WHEN** `gofmt` is absent from the task environment so the shell reports command not found on stderr with empty
  stdout
- **THEN** the task exits non-zero and the command-not-found diagnostic remains visible on stderr

#### Scenario: Tiers preserve gofmt failures in a synthetic consumer

- **WHEN** a synthetic project maps `go.gofmt` to `dev:check-go-gofmt` in `fast` and `full` and runs those tiers for
  each of the four cases
- **THEN** only the formatted case passes and every failing case exits non-zero with its stderr diagnostic preserved

#### Scenario: Standard Go hook remains unchanged

- **WHEN** the change is inspected for hook behavior
- **THEN** `templates/hooks/go.fmt.yml` still runs on staged `*.go` files with its existing status-preserving command
  and is not modified
