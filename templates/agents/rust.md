# Rust project agent rules

- Keep the standard Cargo layout: project-owned `Cargo.toml`, binary in `src/main.rs`, minimal reusable surface in
  `src/lib.rs`, integration tests in `tests/`, and project configuration in `.config/nextest.toml`. Commit `Cargo.lock`
  for applications and keep `Cargo.toml` as the dependency source of truth.
- Use `clap` with `derive` for CLI parsing (already pinned at `4.6.10`; MIT OR Apache-2.0); do not add a second CLI
  parser. Prefer `anyhow` for binary error context, `thiserror` for library error enums and `serde` with `derive` only
  when structured data needs it, after license review. Avoid duplicate lint, format, error or serialization frameworks.
- Keep `cargo fmt --all -- --check` and `cargo clippy --all-targets --all-features -- -D warnings` clean. Do not
  hand-edit managed `rustfmt.toml`, `clippy.toml` or `deny.toml`; change DevBase or project configuration and run
  `task dev:sync`. The initial `deny.toml` matches the managed rust stack template byte-for-byte.
- Run tests with `cargo nextest run` (`task dev:check-rust-nextest` / `task test`); tests and fixtures must work offline
  and never contain secrets or tokens. Keep `.config/nextest.toml` project-owned.
- `cargo-deny` is scoped to `cargo deny --offline check bans sources` with `deny.toml` `[bans]`/`[sources]` only. Do not
  add license rules or an advisory database lookup there: dependency license policy is owned by `core.license-policy`
  (`task dev:check-core-license-policy`), remains authoritative and fail-closed on denied/unknown licenses, and must not
  be weakened, duplicated or bypassed. Record intentional license overrides or exceptions in the project's OpenSpec
  change.
- Run `cargo fetch --locked` when needed for offline metadata and license policy reads, keep checks and hooks offline
  and deterministic, and preserve the `fast`, `pre-push` and `full` tiers with every selected check mapped under
  `[profile_checks]` and present in `full` (`full` is mandatory before merge).
- Follow the inherited Conventional Commits 1.0.0 rule from the core rules for every commit (for example
  `feat(cli): ...`); the rule is a documented convention only and commits require an explicit operator command. Never
  write secrets into files, fixtures, examples, logs or commits; secrets belong only in environment variables.
