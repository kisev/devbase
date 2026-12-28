# Компоненты и профили

**Язык:** [English](../../en/reference/components.md) | Русский

Компоненты — первичные подключаемые единицы. Профили (`core`, `docs`, `shell`, `python`, `rust`, `node`,
`typescript`, `go`, `ci`, `security`) — аддитивные пресеты над компонентами профиля; `core` применяется всегда.
Пресет профиля
по-прежнему эквивалентен выбору всех его компонентов. Только выбранные компоненты материализуют файлы, генерируют задачи
`dev:check-<profile>-<id>` и разворачивают задания lefthook по компонентам. Каталог foundation централизован: профили и
компоненты определяются движком и файлами проверок/шаблонов профиля в `stacks/<profile>/`.

## Каталог компонентов

| Компонент | Пресет профиля | Артефакты | Проверки / генерируемые задачи | Задания хуков |
| --- | --- | --- | --- | --- |
| `core.sync` | `core` (обязательный runtime) | — | `core.sync-check` -> `dev:check-core-sync-check` | нет |
| `core.taskfile` | `core` (обязательный runtime) | — | нет (фасад `dev:sync`, `dev:check`, `dev:measure`) | нет |
| `core.lefthook` | `core` | — | `core.lefthook-validate` -> `dev:check-core-lefthook-validate` | общая проводка заданий |
| `core.editorconfig` | `core` | `.editorconfig` | нет | нет |
| `core.license` | `core` | `LICENSE` (MIT) | нет (лёгкий компонент только с артефактом; без валидации `spdx`) | нет |
| `core.license-policy` | `core` | нет (CLI/политика license pack в `$DEVBASE_RUNTIME/packs/licenses/`) | `core.license-policy` -> `dev:check-core-license-policy` (`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`, `pre-push`/`full`) | нет |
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

Пресет `core` включает два лицензионных компонента по умолчанию: `core.license` — лёгкий компонент только с
артефактом, рендерящий MIT `LICENSE` из шаблона `packs/licenses/LICENSE.tmpl` с универсальными значениями
`@@CONFIG:<path>@@` для `[license] copyright_holder` и `copyright_year` (поле `spdx` не требуется и не валидируется),
а `core.license-policy` запускает офлайн-проверку лицензий зависимостей через отдельный pack `packs/licenses/`.
Лицензионный домен не входит в core-логику: у core нет валидации лицензий или встроенного вычислителя, а pack владеет
`license_policy.py`, `license-policy.toml` и `LICENSE.tmpl`. `core.license-policy` работает только в `pre-push` и
`full` (не в `fast`) и не имеет хука `pre-commit`. Существующие проекты могут исключить `core.license`, чтобы сохранить
свою лицензию, и исключить `core.license-policy`, чтобы убрать его задачу, pack и требование гейта. См.
[Справочник по политике лицензий](license-policy.md) для уровней, переопределений, офлайн-метаданных, поведения CLI и
границы pack.

Legacy-профиль Node имеет ровно два компонента: `node.oxlint` и `node.oxfmt`. `oxfmt` — обязательный форматтер;
никаких дополнительных компонентов форматтера, шаблонов, проверок, хуков или канонических пинов для `node` не
поставляется. Пресет Python — это набор `python.ruff`, `python.ty`, `python.uv` и `python.pytest`; проверка типов —
`python.ty` с `ty.toml` для Python 3.12 и исключением `.devbase`, `python.uv` запускает `uv lock --check` с хуком на
индексируемых файлах, а `python.pytest` запускает `uv run pytest` в `pre-push`/`full` без хука. Пресет Rust — это
набор `rust.rustfmt`, `rust.clippy`, `rust.nextest` и `rust.deny`; `deny.toml` ограничен `[bans]` и `[sources]`, а
`core.license-policy` остаётся авторитетным гейтом лицензий зависимостей.

Необязательный профиль `typescript` — это набор `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` и
`typescript.vitest` на Node LTS `26.15.1` с npm и `package-lock.json` как закреплённым runtime по умолчанию.
Предпочтительные зависимости — один стек Oxc плюс `tsc --noEmit` и Vitest. Bun необязателен и устанавливается только
пользователем, не закрепляется и несёт оговорку `NOASSERTION`/статически слинкованные LGPL вне permissive allow-tier;
`bun.lock`, `bun.lockb` и `package.json` без lockfile падают fail-closed в политике лицензий. Поскольку
`node.oxlint`/`node.oxfmt` и `typescript.oxlint`/`typescript.oxfmt` материализуют одни и те же назначения
`.oxlintrc.json`/`.oxfmtrc.json`, выбор конфликтующих компонентов (включая `node` вместе с `typescript`) падает
fail-closed до записи с ошибкой, называющей назначение и компоненты; разрешите это выбором одного профиля или
исключением конфликтующего компонента. Необязательный профиль `go` — это набор `go.fmt`, `go.vet`,
`go.staticcheck` и `go.govulncheck`, предпочитает стандартную библиотеку Go и пакет `flag`, закрепляет
`go = "1.27.5"`, `staticcheck = "2026.2.2"` и `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` и запускает
`govulncheck ./...` только в `full` с документированной оговоркой о базе уязвимостей/сети. Необязательный профиль `ci` —
это набор `ci.actionlint`, `ci.zizmor` и `ci.github`; обе CI-проверки обязательны для выбранных компонентов в
`fast`/`full`, сопоставляются в `[profile_checks]` как `ci.actionlint`/`ci.zizmor`, закрепляют `actionlint` `1.7.12` и
`zizmor` `1.33.1` с явными backend aqua и лицензиями MIT и материализуют управляемые переиспользуемые workflow плюс
setup action с закреплённым base source только при выборе `ci.github`. `ghalint` — только необязательная рекомендация
без пина, компонента, задачи, хука или задания workflow. Полные проверки, пины,
backend, лицензии и хуки по стекам см. в [Стековых профилях и предпочтительных зависимостях](stacks.md) и
[Справочнике CI](ci.md) для сопоставления workflow, границы вызывателя, настройки base source, границ security/docs-site
и политики релизов.

Необязательный профиль `security` — аддитивный пресет с явным подключением над компонентами только с проверками
`security.secrets` и `security.vulnerabilities`; один только `core` никогда его не выбирает. Оба компонента не
материализуют управляемых артефактов или хуков, создают только задачи `dev:check-security-secrets` и
`dev:check-security-vulnerabilities` в `full` (не в `fast`/`pre-push`) и сопоставляются в `[profile_checks]` по ключам
`security.secrets` и `security.vulnerabilities`. Они переиспользуют существующие пины `gitleaks = "8.30.1"` и
`trivy = "0.77.0"` без нового пина, сохраняют существующий staged-хук `secret-scan` в `core.lefthook` единственным
хуком секретов, требуют отдельно подготовленный офлайн-кэш Trivy и оставляют `packs/licenses/` и `core.license-policy`
авторитетными и неизменными. См. [Профиль безопасности и проверки](security.md).

## Обязательные runtime-компоненты

`core.sync` и `core.taskfile` нельзя исключить. Неизвестные компоненты и исключение обязательных валят `sync` и `check`
до записи любого файла. `exclude_components` удаляет необязательные компоненты из итогового выбора; например
`exclude_components = ["core.license"]` сохраняет существующий неуправляемый `LICENSE` без настройки `[license]`.

## Контракты проверок

Каждый `stacks/<profile>/checks.toml` объявляет исполняемые контракты с полями `id`, `component`, `tool`,
`description`, `command`, `tiers` и необязательным булевым `strict_tiers`. При запуске доступны только выбранные
проверки `dev:check-<profile>-<id>`. Проверка с `strict_tiers = true` при явной валидации гейтов требует, чтобы
сопоставленная задача и отдельно запланированная собственная сгенерированная задача входили во все объявленные
уровни и не входили в необъявленные; остальные явные массивы сохраняют независимые уровни, порядок и повторы.
`core.license-policy` включает `strict_tiers` для `pre-push`/`full`.
Каждая обязательная проверка выбранного компонента должна быть
сопоставлена в `[profile_checks]` в `.devbase/gates.toml` с задачей, входящей в `full`; ключи проверок имеют вид
`<profile>.<check_id>`. Проверка `core.license-policy` — проверка `pre-push`/`full`, и её нельзя помещать в `fast` или
commit-хук. Новые проверки стеков следуют тому же правилу выбранных компонентов: `python.pytest`, `typescript.vitest`,
`rust.nextest` и `rust.deny` работают в `pre-push`/`full` без хуков, `go.govulncheck` — только в `full` без хука и без
`pre-push`, а каждая проверка выбранного компонента должна быть сопоставлена в `full`; выбранные проверки
`ci.actionlint`/`ci.zizmor` сопоставляются с `dev:check-ci-actionlint`/`dev:check-ci-zizmor` в `fast`/`full` с
обязательными инструментами, которые нельзя исключить. Выбранные security-проверки сопоставляются как
`"security.secrets" = "dev:check-security-secrets"` и
`"security.vulnerabilities" = "dev:check-security-vulnerabilities"` только в `full` без хуков; исключение
security-компонента удаляет только его собственную задачу и требование гейта, сохраняя выбранный
`core.license-policy`. См.
[Стековые профили и предпочтительные зависимости](stacks.md), [Профиль безопасности и проверки](security.md),
[Справочник CI](ci.md), [Конфигурацию](config.md), [Гейты](gates.md) и [CLI](cli.md).
