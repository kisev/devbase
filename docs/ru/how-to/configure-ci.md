# Настройка CI

**Язык:** [English](../../en/how-to/configure-ci.md) | Русский

На GitHub.com вызывайте workflow DevBase напрямую из проектного `.github/workflows/ci.yml`.
Проект определяет триггеры и права. Для GitHub Enterprise Server можно сохранить локальные копии.

## 1. Выберите профиль или компоненты

Для прямого вызова задайте `profiles = ["core", "ci"]` и `exclude_components = ["ci.github"]` в секции `[devbase]`
файла `.devbase/config.toml`. Сохранятся `ci.actionlint`, `ci.zizmor` и их хуки. При миграции сначала обновите
все вызовы: синхронизация удалит управляемые workflow и setup action.

Для **локальных копий** используйте такую конфигурацию:

```toml
[devbase]
profiles = ["core", "ci"]
components = []
exclude_components = []
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[overrides]
exclude = []
```

`[license]` задаёт детерминированные держателя и год для `core.license`; поле `spdx` не требуется и не валидируется.
Пресет `ci` разворачивается ровно в `ci.actionlint`, `ci.zizmor` и `ci.github`, а только выбранные компоненты
материализуют проверки, задания хуков или управляемые файлы.

## 2. Сопоставьте обязательные CI-проверки и закрепите инструменты

Обе CI-проверки объявляют уровни `fast` и `full` и обязательны для выбранных компонентов и не обходятся. Сопоставьте
их в `[profile_checks]` со сгенерированными задачами и держите сопоставленные задачи в `full`; сгенерированные шаблоны
гейтов bootstrap и dogfooding DevBase также помещают обе задачи в `fast`. Общая валидация гейтов проверяет
сопоставление и членство в `full`, а не отдельно членство в не-full уровнях; держите `core.license-policy` только в
`pre-push`/`full`:

```toml
required = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-ci-actionlint",
  "dev:check-ci-zizmor",
]

fast = [
  "devbase-check",
  "lefthook-validate",
  "dev:check-ci-actionlint",
  "dev:check-ci-zizmor",
]

pre-push = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-ci-actionlint",
  "dev:check-ci-zizmor",
]

full = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-ci-actionlint",
  "dev:check-ci-zizmor",
]

[profile_checks]
"core.sync-check" = "devbase-check"
"core.lefthook-validate" = "lefthook-validate"
"core.license-policy" = "dev:check-core-license-policy"
"ci.actionlint" = "dev:check-ci-actionlint"
"ci.zizmor" = "dev:check-ci-zizmor"
```

Повторите два точных permissive-пина с явными backend aqua в проектном `mise.toml`; пин Bun не нужен:

```toml
[tools]
task = "3.55.0"
lefthook = "2.3.3"
python = "3.15.3"
"aqua:rhysd/actionlint" = "1.7.12"
"aqua:zizmorcore/zizmor" = "1.33.1"
```

`ghalint` — только необязательная рекомендация: у него нет канонического пина, задачи, хука, задания workflow или
обязательного гейта, и он никогда не заменяет `actionlint` или `zizmor`. Установите и запустите оба реальных
инструмента в чистом окружении перед записью доказательств базовой линии:

```bash
mise install
mise exec -- actionlint --version
mise exec -- zizmor --version
```

## 3. Добавьте вызов и синхронизируйте проект

Добавьте удалённый include Taskfile
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`) и удалённую конфигурацию
`remotes` lefthook в проект, затем выполните начальную настройку. `task dev:setup` временно загружает выбранный ref и
синхронизирует проект без локальной копии DevBase, символической ссылки или пути `source`; ref по умолчанию — `main`,
после релиза можно использовать теги. Полный commit SHA для Taskfile необязателен. В новом проекте сначала
выполните `task dev:setup`.

### GitHub.com

GitHub принимает `kisev/devbase/.github/workflows/devbase-full.yml@main`, теги релизов и полные SHA.
При включённом `ci.zizmor` правило `unpinned-uses` требует полный SHA для внешних workflow. Замените `DEVBASE_SHA`
ниже на проверенный SHA коммита DevBase, в котором уже есть поддержка прямых вызовов. Если синхронизированная
версия её поддерживает, можно взять `base_source.commit` из `.devbase/manifest.json`. Впишите SHA прямо в `uses:`.

Сначала проверьте длину SHA. Для 64-символьного SHA-256 zizmor 1.33.1 выдаёт `unpinned-uses`
как для внешних действий, так и для переиспользуемых workflow. Выбранная проверка не пройдёт.
Сохраните полный идентификатор и диагностику. Не обрезайте SHA и не подавляйте правило.
Если проверка должна пройти уже сейчас, описанный ниже вариант с `ci.github` использует локальные ссылки.

```yaml
name: CI
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  full:
    uses: kisev/devbase/.github/workflows/devbase-full.yml@DEVBASE_SHA
```

Сохраните пример в `.github/workflows/ci.yml`. Для других заданий DevBase используйте тот же репозиторий и ref.
Проверьте план изменений, синхронизируйте файлы и запустите проверки:

```bash
task dev:sync -- --dry-run
task dev:sync
task dev:check
task fast
```

### Локальные копии

Если выбран `ci.github`, `task dev:sync` создаёт пять управляемых workflow `.github/workflows/devbase-fast.yml`,
`devbase-pre-push.yml`, `devbase-full.yml`, `devbase-security.yml`, `devbase-docs-site.yml` и
`.github/actions/devbase-setup/action.yml`. Это управляемые файлы; никогда не редактируйте их вручную.
`.github/workflows/ci.yml` принадлежит проекту, никогда не создаётся и не изменяется sync и владеет триггерами.
Минимальный вызыватель, подключающий локальные переиспользуемые fast/pre-push/full workflow, выглядит так:

```yaml
name: CI
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  fast:
    uses: ./.github/workflows/devbase-fast.yml  # zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support
  pre-push:
    uses: ./.github/workflows/devbase-pre-push.yml  # zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support
  full:
    uses: ./.github/workflows/devbase-full.yml  # zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support
```

`devbase-full.yml` запускает полный гейт merge `task full` плюс `task dev:check` и измерение уровней; он никогда не
слабее локального `full`. `devbase-fast.yml` запускает `task fast`, а `devbase-pre-push.yml` — `task pre-push`.
Управляемые workflow — только `workflow_call`, используют минимальные права, concurrency, явные таймауты и
`persist-credentials: false` и закрепляют все сторонние actions неизменяемыми полными commit SHA с комментариями версий.
`devbase-setup` читает `base_source` манифеста `schema_version = 3`, проверяет канонический публичный HTTPS URL
`https://github.com/kisev/devbase.git` и полный 40/64-символьный commit в нижнем регистре, делает checkout точно этого
commit в каталог `cache/temp` с ключом из URL и commit, проверяет `HEAD` и передаёт `--devbase <checkout>`
в `dev:check` и `dev:sync`. Закреплённый CI sync — чистый no-op (`No changes`) либо падает fail-closed до записи при
несовпадении коммита, отпечатка или файлов. Требуются `runtime_sha256` и чистая копия.
До запуска Task задайте `DEVBASE_SOURCE` с путём к проверенной копии и `DEVBASE_TASKFILE` с абсолютным путём
к её `remote/taskfile.yml`. Запускайте движок из этой копии. Для задач DevBase и прямых вызовов движка `CI=true`
без полной совпадающей локальной пары падает до доступа к источнику или runtime и до любой записи; прямые операции
должны передавать совпадающий `--devbase`, отклонять `--remote` и отказывать `setup`. Загрузка include самой Task и
проектные задачи без вызова DevBase остаются отдельными. Команды приведены в [справочнике CI](../reference/ci.md).

## 4. Подключите необязательные security и docs-site workflow

`devbase-security.yml` требует необязательный профиль security и его сгенерированные задачи
`dev:check-security-secrets` (gitleaks `8.30.1`) и `dev:check-security-vulnerabilities` (Trivy `0.77.0`) из отдельного
security pack. Выберите профиль, выполните sync и убедитесь, что проектный вызыватель вызывает security workflow; при
отсутствии задач workflow падает fail-closed с сообщением о предусловии. Его отдельный онлайн-шаг подготавливает базу
данных Trivy в `.cache/trivy` через `TRIVY_CACHE_DIR` командой
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`, затем запускает сканирование секретов и
офлайн-сканирование уязвимостей по этому кэшу; холодный или неудачный кэш падает fail-closed, вывод секретов остаётся
скрытым. Отчёт `core.license-policy` в `pre-push` и `full` независим от этих проверок.
Показывайте предупреждения в журнале CI и сохраняйте ошибки тестов и проверок безопасности.

`devbase-docs-site.yml` использует контракт сборки docs-site: Node LTS `26.15.1` и npm с корневыми
`package.json`/`package-lock.json`, `npm ci --no-audit --no-fund`, `npm run docs:build` с `VITEPRESS_BASE`, статический
вывод в `docs/.vitepress/dist` и деплой GitHub Pages с разделёнными правами build/deploy и выходом `page_url`.
Отсутствие файлов, скрипта или вывода падает fail-closed. Workflow не содержит серверного runtime, зависимости/пина Bun
или core-пина VitePress; шаблон и пин VitePress принадлежат отдельному изменению docs-site, а его вызыватель триггеров
остаётся проектным.

## 5. Следуйте ручному чек-листу релиза

Для релиза DevBase подтвердите зелёный гейт `full` на точном commit, затем вручную выполните чек-лист:

1. Подтвердите, что `task full`, `task dev:check` и `openspec validate --all` проходят на точном commit для релиза.
2. Создайте или подтвердите неизменяемый полный тег `major.minor.patch` на этом commit (без префикса `v`).
3. Переместите тег `major.minor` на тот же patch-commit; `main` остаётся последним состоянием.
4. Автоматизация релизов остаётся ручной: автоматический workflow тегов, релизов или публикации не включается, если
   явное более позднее изменение не одобрит его.
5. Потребители могут закреплять workflow DevBase и composite action полным commit SHA без ослабления обязательных
   гейтов.

См. [Справочник CI](../reference/ci.md), [Компоненты](../reference/components.md), [Гейты](../reference/gates.md),
[Инструменты](../reference/toolchain.md) и [Манифест](../reference/manifest.md).
