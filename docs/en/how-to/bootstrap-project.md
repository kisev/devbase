# Bootstrap a project

**Language:** English | [Русский](../../ru/how-to/bootstrap-project.md)

Start at the root of a clean, reviewed DevBase checkout. Choose a commit available from the
public repository. The Python 3.12+ standard-library renderer works offline and records this commit
and the SHA-256 of `remote/taskfile.yml` in the generated Taskfile. If the loader differs from HEAD,
rendering stops. The new project needs no permanent DevBase checkout.

```bash
python3 scripts/bootstrap.py list
```

Choose `python`, `typescript`, `rust`, `go`, `tauri-rust-gui` or [docs-site](bootstrap-docs-site.md).
Use a new directory. Existing files are protected unless `--force` is explicitly requested.
It replaces planned destinations only.

## Python starter

```bash
python3 scripts/bootstrap.py render python \
  --project example-python \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-python
```

Review `taskfile.yml`, `mise.toml`, the selected hooks, the project caller `.github/workflows/ci.yml`
and the composed `AGENTS.md`. Generated projects inherit Conventional Commits 1.0.0 and bilingual changelogs.
After reviewing and trusting the project configuration, activate mise and prepare the environment.

```bash
cd ../example-python
git init
mise install
uv sync --locked
task dev:setup
task --offline dev:check
task --offline fast
task --offline test
```

The lock prepares pytest and pytest-xdist for type checking and offline tests. To debug serially,
run `uv run --locked --offline pytest -n 0`. Each longer tier runs the tests once.
`task --offline full` remains required before merge. The advisory license report runs in
`pre-push` and `full` only. Review any later [template refresh](update-base.md) with Git.

## Tauri 2 Rust GUI project

Run the following command from the reviewed DevBase checkout. The default Rust GUI starter selects
`DEVBASE_PROFILES: [core, ci, rust, typescript]` and composes core and Rust agent rules through
`.bootstrap.toml`. It includes a TypeScript and Vite frontend. Electron is absent. Rune is a future option.

```bash
python3 scripts/bootstrap.py render tauri-rust-gui \
  --project example-tauri \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-tauri
```

```bash
cd ../example-tauri
git init
mise install
task dev:setup
npm ci
task --offline dev:check
task --offline fast
```

The project pins Node LTS `26.15.1` and uses npm with `package-lock.json`. Review
`DEVBASE_LICENSE` holder and year. Prepare platform dependencies, generate icons with
`npm run tauri -- icon path/to/app-icon.png` from a project-owned square PNG and review `Cargo.lock`
before Rust tests or builds. The template supplies no binary placeholder icons.

```bash
npm run tauri -- dev
npm run tauri -- build
```

The desktop configuration uses `http://127.0.0.1:1420` and `../dist`. Grant only the needed
capabilities to the main window. Keep signing keys in environment variables or the CI secret store.
Never print or commit signing material. Run the required tiers, including `full` with both CI linters,
Rust and TypeScript checks, and `cargo deny --offline check bans sources`.
See [stack details](../reference/stacks.md) and [bootstrap options](../reference/bootstrap.md).
