# core profile

`core` is a profile preset over seven components. Every project has the core preset; the mandatory runtime
components `core.sync` and `core.taskfile` cannot be excluded. `core.prek`, `core.editorconfig`,
`core.license` and `core.license-policy` plus `core.gates` are part of the preset but non-mandatory and can be
removed with `DEVBASE_EXCLUDE_COMPONENTS`.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `core.sync` (mandatory) | none | `sync-check` | none |
| `core.taskfile` (mandatory) | none | none | none |
| `core.gates` | none | native Task tiers | none |
| `core.prek` | none | `prek-validate` | secret scan and whitespace |
| `core.editorconfig` | `.editorconfig` | none | none |
| `core.license` | `LICENSE` (rendered from `packs/licenses/LICENSE.tmpl`) | none (artifact-only) | none |
| `core.license-policy` | none | `license-policy` | none |

Use `DEVBASE_COMPONENTS: [docs.ryl]` to add checks and `DEVBASE_EXCLUDE_COMPONENTS: [core.license]` to
preserve a project license. With `core.license` selected, supply the MIT holder and year via `DEVBASE_LICENSE`
in the Taskfile. A different LICENSE blocks refresh.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `sync-check` | `core.sync` | `devbase-script` | `python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" check --project . --devbase "$DEVBASE_RUNTIME"` | `fast`, `pre-push`, `full` |
| `prek-validate` | `core.prek` | `prek` | `prek validate-config .pre-commit-config.yaml` | `fast`, `full` |
| `license-policy` | `core.license-policy` | `devbase-script` | `python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .` | `pre-push`, `full` |

The runtime resolves only selected checks as `dev:check-<profile>-<id>`. Unknown names fail. Selected checks
are callable directly. With `core.gates`, call each selected check in the native `full` task in the root
Taskfile and retain the mandatory merge gate.

## Hook snippets

Sync creates the initial `.pre-commit-config.yaml` if absent. Selecting `core.prek` adds `secret-scan` and
`whitespace`. Independent jobs use the selected snippets from `templates/hooks/<component-id>.yml`. The base
`secret-scan` job runs `gitleaks protect --staged --redact --no-banner` and stays deterministic,
staged-file-scoped, offline and redacted. `core.license-policy` has no staged `pre-commit` hook; its check
runs only in the `pre-push` and `full` task tiers.

## License pack

The optional pack in `packs/licenses/` provides `license_policy.py` and the independent MIT template
`LICENSE.tmpl`. The adapter stays in the verified runtime.

```bash
task --offline dev:check-core-license-policy
```

Specify expected lock paths in `DEVBASE_LICENSE.map.inventory.required_locks`. Findings and incomplete
evidence are advisory. Required tool and product checks still block.

## Delivery

The reviewed include pins a complete external runtime. Only selected components provide settings, checks and
initial hooks. Use `task dev:setup` to fill missing files. For updates, preview with
`task dev:sync -- --dry-run`, apply with `task dev:sync` and reconcile the Git diff before testing. The
project owns the Taskfile and existing hook configuration.

## Review stage boundary

Generative LLM or OCR review is intentionally **not** a commit or push hook. It belongs to a separate review
stage (agent review, CI review job or manual review) so commits stay deterministic and work offline. Do not
add generative or network-fetching jobs to this fragment.
