# Conventional Commits 1.0.0

This is the copyable commit convention for DevBase and for consuming or generated projects. Copy it into the project's
`AGENTS.md` or OpenSpec workflow and apply it to all subsequent commits. Sync does not manage `AGENTS.md`, docs or
`openspec/config.yaml`, so the project owns this rule once copied. Existing history is not rewritten; the rule starts
with commits made after adoption.

## Rule

Every commit message MUST follow Conventional Commits 1.0.0:

```text
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

- **Types** — use one of `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or
  `revert`.
- **Scope** — optional and enclosed in parentheses, for example `feat(sync): ...`.
- **Description** — concise, imperative English (for example `add`, not `added`), no trailing period.
- **Body and footer** — optional free-form explanation and metadata separated from the description by a blank line.
- **Breaking changes** — mark with `!` after the type/scope before the colon and/or with a `BREAKING CHANGE:` footer
  describing the break, for example `feat(api)!: remove legacy flag` or `BREAKING CHANGE: config key renamed`.
- **Secrets** — commit messages MUST NOT contain secrets, tokens, credentials or private keys.
- **Operator command** — commits are created only on an explicit operator command.
- **No new required gate** — this is a documented convention, not a new required hook, task, CI check or tool; existing
  gates remain unchanged.

## Examples

```text
feat(planning): add Conventional Commits rule
fix: reject empty project name before sync writes
docs(governance): describe commit conventions
refactor(engine): extract fingerprint helper
test(planning): cover inherited commit rules
chore: update pinned tool metadata

feat(api)!: require explicit base source commit

BREAKING CHANGE: moving refs are rejected by sync
```

## Applying the rule in a consuming project

1. Copy this rule into the project's `AGENTS.md` and reference it from the project's OpenSpec workflow.
2. Record adoption in the project's own OpenSpec change; intentional deviations use the existing deviation process.
3. Do not rewrite existing history; apply the convention to commits created after adoption.
4. Keep project-specific types or scopes minimal; the type list above stays unchanged unless the project records a
   deviation.
