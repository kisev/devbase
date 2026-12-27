# Design

## Context

See `proposal.md`. `validate_gates_data` is shared by `gates`, `measure`, `check` and the tier runner; compact
declarations are validated earlier by the loader. Explicit arrays currently check types and tier membership only.
Each name is passed unchanged to `task --offline <name>`, where a leading `-` is parsed as a flag, `=` as an
assignment and an unmatched invocation falls back to `default`. The tier runner also checked names only as it iterated
the requested tier, so a second invalid entry followed a first executed task.

## Goals / Non-Goals

**Goals:** one early validation for every explicit array and selected mapping name; diagnostics with file, key and
position or mapping key without the rejected value; legal names, repetition, order and independent tiers preserved.

**Non-Goals:** profile-check identity or license placement changes (item 2), compact syntax changes, execution
semantics, automatic migration, consumer repositories, and static analysis of arbitrary shell wrappers.

## Decisions

- Validate names in `validate_gates_data` after key/type checks and before membership and mapping coverage checks.
  Return name errors before the other checks so an invalid string never leaks through another diagnostic and no entry
  point can skip the check. Add an optional gates path parameter; callers pass `project / GATES_REL`.
- Reject non-strings, empty or whitespace-only strings, names containing a NUL byte, names starting with `-`, names
  containing `=` and direct recursive entry points (`fast`, `pre-push`, `full`, their `dev:` forms and `dev:measure`).
  A TOML escape can produce an embedded NUL that Python accepts as a string but `argv` cannot pass to Task. Do not
  reuse the compact regex or duplicate rule for explicit arrays so namespaced project names, repetition, order and
  independent tiers stay valid.
- Validate all four arrays regardless of the requested tier and every selected check mapping value. Unselected mapping
  entries keep their existing treatment. The tier runner drops its late per-item check and relies on shared validation
  before its loop.
- `check` keeps collecting `GATES:` diagnostics alongside other checks and does not change manifest reporting. Its
  diagnostic Git revision lookup when a manifest exists is not a task launch; missing manifests still report gates.
- Diagnostics name the file, key and one-based array position, or the mapping key, and give a reason category without
  the rejected value.
- Rejected alternatives: applying the compact regex to explicit arrays rejects legal project names; validating only
  the requested tier misses an invalid `full` or selected mapping; guarding inside the loop lets earlier tasks run;
  inserting `--` changes Task argument semantics and still does not prevent assignments or recursion.

## Risks / Trade-offs

- Previously accepted invalid declarations now fail validation; this is the intended fail-closed behavior. Operators fix
  the named file, key and position.
- New diagnostic wording may change error text snapshots; existing valid declarations are unaffected.

## Migration Plan

No automatic rewrite. After syncing a supporting revision, fix any failing explicit name using its file, key and
position. Valid explicit and compact declarations need no change.
