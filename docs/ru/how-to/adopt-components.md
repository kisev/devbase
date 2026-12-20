# Подключение компонентов

**Язык:** [English](../../en/how-to/adopt-components.md) | Русский

Компоненты — первичные подключаемые единицы. Профили (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`,
`go`, `ci`, `security`) — аддитивные пресеты, объединяющие компоненты своего профиля; `core` применяется всегда.
Профили и компоненты
определяются централизованным foundation-каталогом. Проекты выбирают пресеты через `profiles`, подключают отдельные
компоненты через `components` и удаляют необязательные через `exclude_components` в `.devbase/config.toml`.

## Подключение одного компонента

Добавьте компонент без выбора всего его пресета. Этот пример выбирает пресет `core` и только `docs.ryl`:

```toml
[devbase]
profiles = ["core"]
components = ["docs.ryl"]
exclude_components = []
source = "../devbase"
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

После `task dev:sync` материализуются только core-артефакты (включая `LICENSE` из `core.license` и сгенерированную
задачу `dev:check-core-license-policy` из `core.license-policy`, поставляемую pack `packs/licenses/`) плюс `.ryl.toml`,
сгенерированные задачи `dev:check-docs-ryl-check` и `dev:check-docs-ryl-format` и задания хуков `docs.ryl`. Никакие
другие артефакты, задачи или задания хуков docs не появляются.

## Исключение компонента из пресета

Удалите необязательный компонент из выбранного пресета:

```toml
[devbase]
profiles = ["core", "docs"]
components = []
exclude_components = ["docs.tombi"]
source = "../devbase"
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

Артефакты, проверки и задания хуков Tombi опускаются, пока остальные компоненты docs остаются. Исключение обязательного
runtime-компонента (`core.sync`, `core.taskfile`) или неизвестного компонента валит проверку до записи любого файла.

## Компоненты расширенных стеков и коллизии

Пресет `python` разворачивается в `python.ruff`, `python.ty`, `python.uv` (`uv lock --check` плюс хук на индексируемых
файлах) и `python.pytest` (`uv run pytest` в `pre-push`/`full`, без хука). Пресет `rust` разворачивается в
`rust.rustfmt`, `rust.clippy`, `rust.nextest` (`cargo nextest run`) и `rust.deny`
(`cargo deny --offline check bans sources` с `deny.toml`, ограниченным `[bans]`/`[sources]`; `core.license-policy`
остаётся авторитетным). Необязательный профиль `typescript` предоставляет `typescript.oxlint`, `typescript.oxfmt`,
`typescript.tsc` и `typescript.vitest` на Node LTS `22.24.0` с npm в качестве закреплённого default; предпочитайте один
стек Oxc плюс `tsc --noEmit` и Vitest. Bun необязателен, устанавливается пользователем и не закреплён
(оговорка `NOASSERTION`/LGPL); `bun.lock`/`bun.lockb` падают fail-closed в политике лицензий. Необязательный профиль
`go` предоставляет `go.fmt`, `go.vet`, `go.staticcheck` и запускаемый только в `full` `go.govulncheck`, предпочитая
стандартную библиотеку Go и пакет `flag` и документируя оговорку `govulncheck` о базе уязвимостей/сети. Каждый
компонент отдельно выбирается через `components` и исключается через `exclude_components`.

Legacy-профиль `node` остаётся без изменений. Поскольку `node.oxlint`/`node.oxfmt` и `typescript.oxlint`/
`typescript.oxfmt` оба материализуют `.oxlintrc.json`/`.oxfmtrc.json`, выбор конфликтующих компонентов (включая `node`
вместе с `typescript`) падает fail-closed до записи с ошибкой, называющей назначение и компоненты; разрешите это
выбором одного профиля или исключением конфликтующего компонента. Проверки, уровни, хуки, пины, backend и лицензии
см. в [Стековых профилях и предпочтительных зависимостях](../reference/stacks.md).

Необязательный профиль `ci` содержит `ci.actionlint`, `ci.zizmor` и `ci.github`. Обе проверки `actionlint` и `zizmor`
обязательны в `fast`/`full`, сопоставляются в `[profile_checks]` как `ci.actionlint`/`ci.zizmor`, закрепляют
`"aqua:rhysd/actionlint" = "1.7.12"` и `"aqua:zizmorcore/zizmor" = "1.33.1"` (MIT, backend aqua) и запускают
детерминированные офлайн-хуки с ограничением по файлам. `ci.github` материализует управляемые workflow `devbase-*.yml` и
action `devbase-setup`; принадлежащие проекту `.github/workflows/ci.yml` и его триггеры остаются вашими, а управляемые
файлы никогда не редактируются вручную. `ghalint` — только необязательная рекомендация. См. [Справочник CI](../reference/ci.md).

## Необязательный профиль security

Необязательный профиль `security` добавляет компоненты только с проверками `security.secrets` и
`security.vulnerabilities`. Он подключается явно, и один `core` его никогда не выбирает; выберите пресет или отдельные
компоненты явно:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = []
```

После `task dev:sync` создаются только `dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`)
и `dev:check-security-vulnerabilities`
(`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`);
обе работают только в `full` (не в `fast`/`pre-push`), сопоставляются в `[profile_checks]` как `security.secrets` и
`security.vulnerabilities` и должны присутствовать в `full`. Они не добавляют артефактов, хуков или дублирующего хука
секретов (существующий staged-хук `secret-scan` в `core.lefthook` остаётся единственным хуком секретов).
`security.vulnerabilities` требует заранее заполненный офлайн-кэш Trivy (`TRIVY_CACHE_DIR`; запустите
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` на отдельном онлайн-шаге настройки) и падает
fail-closed при отсутствии базы/кэша.
Исключите один компонент, чтобы удалить только его собственную задачу и требование гейта:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = ["security.secrets"]
```

Выбранные `core.license-policy` и `packs/licenses/` остаются авторитетными и неизменными; security-проверки никогда не
запускают сканирование лицензий (`--scanners license` запрещён), не вызывают license pack и не добавляют новых пинов
инструментов. См. [Справочник security](../reference/security.md).

## Существующие компоненты лицензии и политики лицензий

Пресет `core` включает два необязательных лицензионных компонента из отдельного pack `packs/licenses/`: `core.license`
(лёгкий MIT `LICENSE` только с артефактом, использующий `[license] copyright_holder` и `copyright_year` через
универсальные плейсхолдеры `@@CONFIG:<path>@@`; поле `spdx` не требуется и не валидируется) и `core.license-policy`
(офлайн-проверка лицензий зависимостей и сгенерированная задача `dev:check-core-license-policy` только в
`pre-push`/`full`, без хука `pre-commit`). Проект, уже имеющий собственный `LICENSE`, может сохранить его, исключив
`core.license`; тогда holder/year в `[license]` можно опустить, и sync не сообщает конфликт `LICENSE`:

```toml
[devbase]
profiles = ["core"]
components = []
exclude_components = ["core.license"]
source = "../devbase"
extensions = []
```

Если `LICENSE` неуправляем, а `core.license` остаётся выбранным, sync сообщает `CONFLICT LICENSE` и никогда его не
перезаписывает, пока вы либо сохраняете файл через исключение выше, либо явно выполняете
`task dev:sync -- --resolve overwrite`, чтобы принять MIT. Исключение `core.license-policy` удаляет его сгенерированную
задачу, требование pack и требование гейта; в отличие от `trivy`, сам компонент можно исключить (Trivy — обязательный
инструмент, пока компонент выбран). Pack читает `[license.policy] allow/deny` и `[[license.policy.exceptions]]` из
`.devbase/config.toml`; эти переопределения описаны в [Выборе политики лицензий](choose-license-policy.md) и
[Справочнике по политике лицензий](../reference/license-policy.md).

## Base source и воспроизводимость

`source = "../devbase"` указывает на переданную локальную копию DevBase; `--devbase DIR` переопределяет её другой
локальной копией (например точной commit-копией из CI). Движок и хуки никогда не загружают base source или конфигурацию
по сети. После `task dev:sync` `.devbase/manifest.json` использует `schema_version = 3` и записывает
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-char lowercase commit SHA>" }` наряду
с `base_fingerprint` и диагностическим `base_revision`. Тег может разрешаться в полный commit при sync, но записывается
только разрешённый commit; движущиеся ссылки никогда не хранятся. Локальный self-hosted DevBase хранит `source = "."` и
разрешает `base_source` из своей локальной копии.

Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` сообщаются как устаревшие и требуют
явного локального `task dev:sync` для обновления; неизвестные или неподдерживаемые версии падают fail-closed с
указанием пути к манифесту и версии. `dev:check` пересчитывает `base_fingerprint` из переданной копии и сообщает
`STALE_BASE`/устаревшее происхождение fail-closed без записи. Локальный явный `dev:sync` — проверенный процесс
обновления, записывающий обновлённые управляемые файлы/происхождение; закреплённый CI sync (`--devbase`) падает
fail-closed до записи при несовпадении или дрейфе и требует чистого no-op. Офлайн-проверка только по манифесту
отклоняется, потому что не может обнаружить дрейф базы или пересчитать отпечаток.

Компонент `ci.github` необязательного профиля `ci` материализует `.github/actions/devbase-setup/action.yml`, который
разрешает канонический публичный HTTPS `base_source.url` без токена, делает checkout точного полного
`base_source.commit` в каталог `cache/temp` с ключом из URL и commit, проверяет commit и передаёт `--devbase <checkout>`
в `dev:check` и `dev:sync`. Закреплённый CI `sync` печатает ровно `No changes` или падает fail-closed до записи при
несовпадении commit/отпечатка или дрейфе; несовпадение требует явного проверенного процесса обновления, но не auto-sync,
а sync никогда не пишет принадлежащий проекту `.github/workflows/ci.yml`.

## Руководство по процессу OpenSpec verify

Подключившиеся проекты копируют рекомендованный процесс OpenSpec verify в собственные `AGENTS.md` и закрытие
OpenSpec: запускайте `openspec-verify-change` (`opsx verify`) перед архивированием, исправляйте находки CRITICAL и
записывайте результат. Он рекомендательный, а не обязательный гейт или CI-шаг; `task full` и
`openspec validate --all` остаются обязательными. Если навык отсутствует, включите его через `openspec config profile`
и `openspec update`. Sync не управляет `AGENTS.md`, документацией или `openspec/config.yaml`, поэтому копируйте
копируемые фрагменты из `templates/planning-rules/` и см. [Управление](../explanation/governance.md).

## Пресеты и валидация

Выбор пресета профиля эквивалентен выбору всех его компонентов: `core` даёт `core.sync`, `core.taskfile`,
`core.lefthook`, `core.editorconfig`, `core.license` и `core.license-policy`; `docs` даёт `docs.ryl`, `docs.tombi`,
`docs.markdownlint` и `docs.mdformat`; `shell` даёт `shell.shellcheck` и `shell.shfmt`; `python` даёт `python.ruff`,
`python.ty`, `python.uv` и `python.pytest`; `rust` даёт `rust.rustfmt`, `rust.clippy`, `rust.nextest` и `rust.deny`;
`node` даёт только `node.oxlint` и `node.oxfmt`, причём `oxfmt` — обязательный форматтер; `typescript` даёт
`typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` и `typescript.vitest`; `go` даёт `go.fmt`, `go.vet`,
`go.staticcheck` и `go.govulncheck`; необязательный `security` даёт компоненты только с проверками `security.secrets`
и `security.vulnerabilities` (явное подключение, проверки только в `full`). Каждая обязательная проверка выбранного
компонента должна быть сопоставлена в
`[profile_checks]` в `.devbase/gates.toml`, включая `"core.license-policy" = "dev:check-core-license-policy"` в
`pre-push`/`full` и каждую выбранную проверку стека в `full`; см. [Справочник по гейтам](../reference/gates.md),
[Справочник по компонентам](../reference/components.md),
[Стековые профили и предпочтительные зависимости](../reference/stacks.md), [Справочник security](../reference/security.md)
и [Справочник CI](../reference/ci.md).
