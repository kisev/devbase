# Настройка CI

**Язык:** [English](../../en/how-to/configure-ci.md) | Русский

Используйте необязательный профиль `ci`, чтобы офлайн проверять workflow GitHub Actions, аудировать их через zizmor и
материализовать управляемые переиспользуемые workflow с закреплённым setup action для base source. Sync записывает
только управляемые назначения; принадлежащий проекту вызыватель `.github/workflows/ci.yml` и его триггеры остаются
вашими.

## 1. Выберите профиль или компоненты

Добавьте профиль `ci` в `.devbase/config.toml` или подключайте `ci.actionlint`, `ci.zizmor` и `ci.github` по отдельности
через `components` и удаляйте ненужные через `exclude_components`. Исключение `ci.github` сохраняет локальные проверки и
хуки lint/аудита и удаляет только управляемые workflow и action:

```toml
[devbase]
profiles = ["core", "ci"]
components = []
exclude_components = []
source = "../devbase"
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = []
deny = []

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
python = "3.12"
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

## 3. Синхронизируйте и добавьте вызывателя

Выполните начальный sync из переданной локальной копии, затем просмотрите и примените управляемые файлы через
Taskfile:

```bash
python3 ../devbase/scripts/devbase.py sync --project .
task dev:sync -- --dry-run
task dev:sync
task dev:check
task fast
```

`task dev:sync` материализует пять управляемых workflow `.github/workflows/devbase-fast.yml`,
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
несовпадении commit/отпечатка или дрейфе; движок и хуки никогда не загружают base source.

## 4. Подключите необязательные security и docs-site workflow

`devbase-security.yml` требует необязательный профиль security и его сгенерированные задачи
`dev:check-security-secrets` (gitleaks `8.30.1`) и `dev:check-security-vulnerabilities` (Trivy `0.77.0`) из отдельного
security pack. Выберите профиль, выполните sync и убедитесь, что проектный вызыватель вызывает security workflow; при
отсутствии задач workflow падает fail-closed с сообщением о предусловии. Его отдельный онлайн-шаг подготавливает базу
данных Trivy в `.cache/trivy` через `TRIVY_CACHE_DIR` командой
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`, затем запускает сканирование секретов и
офлайн-сканирование уязвимостей по этому кэшу; холодный или неудачный кэш падает fail-closed, вывод секретов остаётся
редактированным, а политика лицензий остаётся `core.license-policy` в `pre-push`/`full` без дублирования.

`devbase-docs-site.yml` использует контракт сборки docs-site: Node LTS `22.24.0` и npm с корневыми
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
