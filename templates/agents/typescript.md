# TypeScript agent rules

- Keep @@PROJECT_NAME@@ on **Node LTS `22.24.0` with `npm` as the default runtime and package manager**. Use `npm`
  scripts and a committed `package-lock.json`; do not introduce a `bun` mise key, Bun script, `bun.lock` or `bun.lockb`.
  Bun is optional and user-installed only: the license audit reports `NOASSERTION` for Bun and statically linked LGPL
  components, so DevBase's permissive-only policy does not pin or require it. No DevBase template, hook or check may
  depend on Bun.
- Use strict TypeScript with `tsconfig.json` (`strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`,
  `noImplicitOverride`, `noFallthroughCasesInSwitch`, `noUnusedLocals` and `noUnusedParameters`). Keep application
  source in `src/` and Vitest tests in `tests/` as `*.test.ts`; keep the starter free of runtime dependencies unless
  justified.
- Use the single Oxc and Vitest toolchain: `oxlint .` for linting, `oxfmt .`/`oxfmt --check .` for formatting,
  `tsc --noEmit` for type checking and `vitest run` for tests. Do not add duplicate linters, formatters, type checkers
  or test runners such as ESLint, Prettier or Jest without an explicit reviewable OpenSpec deviation.
- Prefer Node built-in APIs and the standard library first. For a simple CLI, use `node:util` `parseArgs`; choose
  Commander only when subcommands, help generation or a larger CLI surface justify it. Every new dependency must be
  permissively licensed and pass the project's offline `core.license-policy` check; never bypass its allow/deny/unknown
  rules.
- `core.license-policy` is the authoritative offline dependency license gate and remains fail-closed: Bun manifests
  (`bun.lock`, `bun.lockb`) and lockfile-less `package.json` fail closed. Generate and commit `package-lock.json` with
  `npm install` before running the license policy check; run it in `pre-push`/`full` only, never in `fast`, and do not
  duplicate or weaken it with another license mechanism.
- Keep package layout predictable: `package.json` scripts for `lint`, `format`, `format:check`, `typecheck`, `test`,
  `build` and `check`; `src/index.ts` as the minimal module/CLI entry; `tests/index.test.ts` for Vitest tests; and
  project-owned `tsconfig.json` for strict compiler settings. Managed `.oxlintrc.json` and `.oxfmtrc.json` are
  materialized by `task dev:sync` and must not be hand-edited.
- Preserve `fast`, `pre-push` and `full` gate semantics. `full` remains the mandatory merge gate; every selected core,
  ci and TypeScript component check must stay mapped under `[profile_checks]` in `.devbase/gates.toml` to a task in
  `full`. Hooks stay deterministic, file-scoped and offline; do not add generative review or network fetches to hooks.
- Follow the inherited Conventional Commits 1.0.0 rule from the core agent rules for every commit; do not weaken or
  contradict it, do not add commitlint or a commit gate, hook, tool or automation, and create commits only on an
  explicit operator command.
- Never write secrets into source, tests, fixtures, docs, logs or commits; secrets belong only in environment variables.
  Keep unit tests and bootstrap smoke checks offline and deterministic without requiring `npm install`.
