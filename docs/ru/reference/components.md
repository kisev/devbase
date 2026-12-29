# Компоненты и профили

**Язык:** [English](../../en/reference/components.md) | Русский

Корневой [Taskfile](config.md) объединяет пресеты и отдельные компоненты. С `DEVBASE_PROFILES`
или без обоих списков действует `core`. С `DEVBASE_PRESETS: []` обязательны только `core.sync`
и `core.taskfile`. Для выбранных хуков нужен prek даже без `core.prek`.
Gitleaks для проверки индекса нужен только базовому набору хуков.
Указанные ниже уровни действуют при выборе [задач уровней](gates.md).
Проект сам ведёт установленные файлы. Исключение компонента сохраняет существующие файлы и хуки.

## Каталог компонентов

| Компонент | Пресет профиля | Артефакты | Проверки / генерируемые задачи | Задания хуков |
| --- | --- | --- | --- | --- |
| `core.sync` | `core` (обязательный runtime) | — | `core.sync-check` -> `dev:check-core-sync-check` | нет |
| `core.taskfile` | `core` (обязательный runtime) | — | нет (фасад `dev:sync`, `dev:check`, `dev:measure`) | нет |
| `core.gates` | `core` | — | Проверка и измерение уровней Task | нет |
| `core.prek` | `core` | — | `core.prek-validate` -> `dev:check-core-prek-validate` | базовые задания |
| `core.editorconfig` | `core` | `.editorconfig` | нет | нет |
| `core.license` | `core` | `LICENSE` (MIT) | нет (лёгкий компонент только с артефактом; без валидации `spdx`) | нет |
| `core.license-policy` | `core` | нет (адаптер в `$DEVBASE_RUNTIME/packs/licenses/`) | `core.license-policy` -> `dev:check-core-license-policy` (`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`, `pre-push`/`full`) | нет |
| `docs.ryl` | `docs` | `.ryl.toml` | `docs.ryl-check`, `docs.ryl-format` -> `dev:check-docs-ryl-check`, `dev:check-docs-ryl-format` | `ryl-check`, `ryl-format` |
| `docs.tombi` | `docs` | `tombi.toml` | `docs.tombi-lint`, `docs.tombi-format` -> `dev:check-docs-tombi-lint`, `dev:check-docs-tombi-format` | `tombi-lint`, `tombi-format` |
| `docs.markdownlint` | `docs` | `.markdownlint-cli2.jsonc` | `docs.markdownlint` -> `dev:check-docs-markdownlint` | `markdownlint` |
| `docs.mdformat` | `docs` | `.mdformat.toml` | `docs.mdformat` -> `dev:check-docs-mdformat` | `mdformat` |
| `shell.shellcheck` | `shell` | `.shellcheckrc` | `shell.shellcheck` -> `dev:check-shell-shellcheck` | `shellcheck` |
| `shell.shfmt` | `shell` | нет (читает `.editorconfig`) | `shell.shfmt` -> `dev:check-shell-shfmt` | `shfmt` |
| `python.ruff` | `python` | `ruff.toml` | `python.ruff-check`, `python.ruff-format` -> `dev:check-python-ruff-check`, `dev:check-python-ruff-format` | `ruff-check`, `ruff-format` |
| `python.ty` | `python` | `ty.toml` | `python.ty` -> `dev:check-python-ty` (`ty check .`) | нет (типы работают в уровнях) |
| `python.uv` | `python` | нет (проект владеет `pyproject.toml`/`uv.lock`) | `python.uv-lock` -> `dev:check-python-uv-lock` (`uv lock --check`, `fast`/`full`) | `uv-lock` на `pyproject.toml`/`uv.lock` |
| `python.pytest` | `python` | нет | `python.pytest` -> `dev:check-python-pytest` (`uv run pytest`, `pre-push`/`full`) | нет (тесты не в хуках) |
| `rust.rustfmt` | `rust` | `rustfmt.toml` | `rust.rustfmt` -> `dev:check-rust-rustfmt` | `rustfmt` |
| `rust.clippy` | `rust` | `clippy.toml` | `rust.clippy` -> `dev:check-rust-clippy` | нет (clippy работает в уровнях) |
| `rust.nextest` | `rust` | нет | `rust.nextest` -> `dev:check-rust-nextest` (`cargo nextest run`, `pre-push`/`full`) | нет (тесты не в хуках) |
| `rust.deny` | `rust` | `deny.toml` (только `[bans]`/`[sources]`) | `rust.deny` -> `dev:check-rust-deny` (`cargo deny --offline check bans sources`, `pre-push`/`full`) | нет (политика в уровнях) |
| `node.oxlint` | `node` | `.oxlintrc.json` | `node.oxlint` -> `dev:check-node-oxlint` | `oxlint` |
| `node.oxfmt` | `node` | `.oxfmtrc.json` (обязательный форматтер) | `node.oxfmt` -> `dev:check-node-oxfmt` | нет (проверка работает в уровнях `fast`/`full`) |
| `typescript.oxlint` | `typescript` | `.oxlintrc.json` | `typescript.oxlint` -> `dev:check-typescript-oxlint` (`oxlint .`, `fast`/`full`) | `oxlint` на индексируемых JS/TS |
| `typescript.oxfmt` | `typescript` | `.oxfmtrc.json` | `typescript.oxfmt-format` -> `dev:check-typescript-oxfmt-format` (`oxfmt --check .`, `fast`/`full`) | нет |
| `typescript.tsc` | `typescript` | нет | `typescript.tsc` -> `dev:check-typescript-tsc` (`tsc --noEmit`, `fast`/`full`) | нет |
| `typescript.vitest` | `typescript` | нет | `typescript.vitest` -> `dev:check-typescript-vitest` (`vitest run`, `pre-push`/`full`) | нет (тесты не в хуках) |
| `go.fmt` | `go` | нет | `go.gofmt` -> `dev:check-go-gofmt` (`files=$(gofmt -l .) && test -z "$files"`, `fast`/`full`) | `gofmt` на индексируемых `*.go` |
| `go.vet` | `go` | нет | `go.vet` -> `dev:check-go-vet` (`go vet ./...`, `fast`/`full`) | нет (vet в уровнях) |
| `go.staticcheck` | `go` | нет | `go.staticcheck` -> `dev:check-go-staticcheck` (`staticcheck ./...`, `fast`/`full`) | нет (lint в уровнях) |
| `go.govulncheck` | `go` | нет | `go.govulncheck` -> `dev:check-go-govulncheck` (`govulncheck ./...`, только `full`) | нет (только `full`, без хука) |
| `ci.actionlint` | `ci` | нет | `ci.actionlint` -> `dev:check-ci-actionlint` (`actionlint -no-color -shellcheck= -pyflakes=`, `fast`/`full`) | `actionlint` на индексируемых `.github/workflows/*.{yml,yaml}` |
| `ci.zizmor` | `ci` | нет | `ci.zizmor` -> `dev:check-ci-zizmor` (`zizmor --offline --format plain --no-progress --color never .github/workflows`, `fast`/`full`) | `zizmor-workflows`/`zizmor-actions` на индексируемых workflow/action YAML |
| `ci.github` | `ci` | управляемые `.github/workflows/devbase-{fast,pre-push,full,security,docs-site}.yml` и `.github/actions/devbase-setup/action.yml` | нет (категория артефакта `github-actions`) | нет |
| `security.secrets` | `security` (необязательный, явное подключение) | нет (только проверка) | `security.secrets` -> `dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`, только `full`) | нет (существующий хук `secret-scan` остаётся единственным хуком секретов) |
| `security.vulnerabilities` | `security` (необязательный, явное подключение) | нет (только проверка) | `security.vulnerabilities` -> `dev:check-security-vulnerabilities` (`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`, только `full`) | нет (только `full`, без хука) |

Каталог `scripts/devbase.py` связывает шаблоны с путями. Проверки описаны в
`stacks/<profile>/checks.toml`, локальные хуки в `templates/hooks/`, версии инструментов в
`core/tools.toml`. См. [стековые профили](stacks.md) перед совмещением компонентов Node и TypeScript
с одинаковыми целевыми файлами. Изучите [параметры лицензии](license-policy.md) до подключения
`core.license`. Правообладатель и год нужны только шаблону MIT. Аудит работает независимо.
