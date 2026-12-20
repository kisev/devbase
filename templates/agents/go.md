# Go agent rules

- Keep `@@PROJECT_NAME@@` standard-library first: use the standard-library `flag` package for CLI parsing and the
  standard-library `testing` package for tests. Keep the `go.mod` module minimal and add a third-party module only when
  the standard library cannot meet the requirement, with an exact version and license-policy review.
- Use the Go project layout: `go.mod` at the root, the binary in `cmd/app/main.go`, reusable behavior in
  `internal/app/`, and unit tests in `*_test.go` beside the package. Do not add a third-party CLI framework (`cobra`,
  `pflag`, `urfave/cli`, `kong`) unless the project records why `flag` is insufficient.
- Format with `gofmt -l .` / `gofmt -w .`, run `go vet ./...` and lint with `staticcheck ./...`. Keep the starter on the
  tools' default checks without a DevBase-managed Go configuration file; record any project-owned `staticcheck.conf` or
  vet customization in the project's OpenSpec change.
- Run tests offline with `go test ./...`; tests and fixtures must not fetch modules or require network access. Keep
  `gofmt`, `go vet` and `staticcheck` in `fast`, `pre-push` and `full`; do not silence findings without an explicit
  reviewed override.
- Run `govulncheck ./...` only in `full`, not in `fast`, `pre-push` or a commit hook. By default it consults the Go
  vulnerability database, so offline environments must provide a pre-populated module cache and local vulnerability
  database (for example with `-db` or an internal mirror); never treat an unreachable database as a passing scan.
- Preserve `fast`, `pre-push` and `full` gate semantics. `full` is the mandatory merge gate and every selected check
  must stay mapped under `[profile_checks]` in `.devbase/gates.toml` to a task in `full`; keep `go.govulncheck` out of
  `fast` and `pre-push`, and keep the ci checks (`ci.actionlint`, `ci.zizmor`) in `fast` and `full`.
- Respect `core.license-policy`: it is the authoritative dependency license gate and stays fail-closed on denied or
  unknown licenses. Keep `go.mod` / `go.sum` metadata available for the offline scan, pin tools in `mise.toml` with
  permissive licenses, and record any license override or exception explicitly in the project's OpenSpec change.
- Never write secrets into source, tests, fixtures, docs, logs or commits; secrets belong only in environment variables.
- Follow the inherited Conventional Commits 1.0.0 rule for every commit; the Go rules above never weaken or contradict
  it.
