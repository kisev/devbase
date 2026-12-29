# Профиль CI и workflow

**Язык:** [English](../../en/reference/ci.md) | Русский

Необязательный профиль `ci` добавляет в централизованный каталог компонентов lint GitHub Actions, офлайн-аудит
workflow, управляемые переиспользуемые workflow и контракт настройки с закреплённым base source. Выбор `ci`
эквивалентен выбору `ci.actionlint`, `ci.zizmor` и `ci.github`; каждый компонент отдельно подключается и исключается, а
невыбранные компоненты не материализуют артефакты, сгенерированные задачи или задания хуков. Декларативного
`stacks/ci/profile.toml` или фрагментов компонентов не существует: профиль, компоненты и назначения артефактов живут в
`scripts/devbase.py`, `stacks/ci/checks.toml`, `stacks/ci/files/` и `templates/hooks/ci.*.yml`.

## Тестовые зависимости проектов Python

DevBase и новые проекты на Python объявляют группу зависимостей `devbase-tests` в `pyproject.toml` и включают её
в `dev`. При подготовке к офлайн-проверкам CI запускает `uv sync --locked`. Даже отдельному заданию `fast` нужны
импорты из тестов для `ty`. Только `pre-push` и `full` запускают pytest. Устаревший `uv.lock` прервёт подготовку.
У проектов без этой группы порядок подготовки остаётся прежним.

## Компоненты и обязательные проверки

| Компонент | Артефакты и проверки | Задания хуков |
| --- | --- | --- |
| `ci.actionlint` | `dev:check-ci-actionlint` (`actionlint -no-color -shellcheck= -pyflakes=`, `fast`/`full`) | `actionlint` на индексируемых `.github/workflows/*.{yml,yaml}` |
| `ci.zizmor` | `dev:check-ci-zizmor` (`zizmor --offline --format plain --no-progress --color never .github/workflows`, `fast`/`full`) | `zizmor-workflows` на индексируемых workflow YAML и `zizmor-actions` на индексируемых `.github/actions/*/action.yml` |
| `ci.github` | управляемые workflow `.github/workflows/devbase-fast.yml`, `devbase-pre-push.yml`, `devbase-full.yml`, `devbase-security.yml`, `devbase-docs-site.yml` и composite action `.github/actions/devbase-setup/action.yml` | нет |

`dev:check-ci-actionlint` и `dev:check-ci-zizmor` доступны напрямую даже без уровней.
При выборе `core.gates` добавьте выбранные линтеры в `full`. В DevBase и шаблонах они входят
также в `fast`. Хуки используют локальные фильтры prek. `ghalint` приводится только для справки.

## Пины, backend и лицензии

`core/tools.toml` и `mise.toml` закрепляют оба CI-инструмента с явными aqua backend в mise; оба лицензированы MIT и
входят в permissive allow-tier. Ключа `bun`, VitePress или `ghalint` в core-пинах нет.

| Канонический пин | Версия | Backend | Лицензия | Бинарник |
| --- | --- | --- | --- | --- |
| `"aqua:rhysd/actionlint"` | `1.7.12` | aqua (mise) | MIT | `actionlint` |
| `"aqua:zizmorcore/zizmor"` | `1.33.1` | aqua (mise) | MIT | `zizmor` |

`[profile_tools]` сопоставляет `ci = ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"]`. Потребляющие проекты
повторяют точные ключи и версии в собственном `mise.toml`; чистая установка и запуск бинарников записываются в
доказательства базовой линии вместе с офлайн-CI-fixtures.

## Прямой вызов на GitHub.com

Пять workflow поддерживают `main`, `major.minor.patch`, `major.minor` или полный SHA. Для линтеров
без локальных копий укажите `DEVBASE_EXCLUDE_COMPONENTS: [ci.github]`. Пример ссылки для вызова
`kisev/devbase/.github/workflows/devbase-full.yml@main`. Для внешних `uses:` zizmor 1.33.1 требует
полный SHA, но помечает SHA из 64 символов как `unpinned-uses`. Сохраните полный SHA и замечание.

Только сам DevBase публикует с `DEVBASE_PUBLISH_CI: 'true'`. Опубликованные workflow получают
код вызывающего проекта и выбирают `$/.github/actions/devbase-setup` из коммита workflow.
Конфигурация actionlint в DevBase исключает только сообщение об отсутствующем ref для этого пути.

## Копии workflow в проекте

`ci.github` поставляет `.github/actions/devbase-setup/action.yml` и следующие переиспользуемые
workflow в `.github/workflows/`. Исключение компонента прекращает поставку и сохраняет имеющиеся
файлы. `.github/workflows/ci.yml` ведёт сам проект.

- `devbase-fast.yml`
- `devbase-pre-push.yml`
- `devbase-full.yml`
- `devbase-security.yml`
- `devbase-docs-site.yml`

Эти workflow используют только `workflow_call`. Сохраните минимальные права, таймауты, группы
параллельного запуска, `persist-credentials: false` и полный SHA сторонних actions.
Локальные копии вызывают `./.github/actions/devbase-setup`. Для уровней нужны соответствующие задачи.
Workflow уровня full запускает `task --offline full`, проверяет настройки проекта и загружает замеры.

## Проверенная копия и CI без изменения настроек

Составной action `devbase-setup` устанавливает mise, читает [корневой Taskfile](config.md)
без загрузки include проекта и требует `DEVBASE_REPO` со значением
`https://github.com/kisev/devbase.git`. Он сверяет полный `DEVBASE_COMMIT`, встроенный checksum
и `DEVBASE_TASKFILE_SHA256`. Получает только указанный коммит без учётных данных во временный
каталог с ключом из репозитория и коммита. Формат SHA-1 или SHA-256 определяется по длине SHA.
Чужой HEAD, изменённый движок, лишний файл или несовпадение include останавливают подготовку.
Для самого DevBase используется чистая копия на `GITHUB_SHA` и локальный include.

До запуска Task в проекте CI задаёт `DEVBASE_SOURCE` и `DEVBASE_TASKFILE`. Они указывают на
проверенную копию и её `remote/taskfile.yml`. Обе переменные обязательны. Action выполняет
`check` и по умолчанию `sync` на закреплённой версии. При успехе sync выводит `No changes`.
CI не обновляет настройки проекта, не устанавливает хуки и не запускает `dev:setup`.
Для инструментов Python из файла блокировки сохраните `prepare-tests`.

## Проверки безопасности в CI

Для `devbase-security.yml` требуются `security.secrets` и `security.vulnerabilities`. Workflow
восстанавливает кеш Trivy, отдельно готовит базу и выполняет обе [проверки безопасности](security.md)
без сети. При выборе проверки уязвимостей workflow уровня full также готовит `TRIVY_CACHE_DIR`.
Ошибка сканирования блокирует задание. Отдельный отчёт `core.license-policy` остаётся информационным.

## Граница docs-site workflow

`devbase-docs-site.yml` собирает и публикует статический сайт через Node LTS `26.15.1` и npm с корневыми
`package.json`/`package-lock.json`: `npm ci --no-audit --no-fund`, `npm run docs:build` с
`VITEPRESS_BASE: ${{ steps.pages.outputs.base_path }}`, загрузку `docs/.vitepress/dist` и деплой GitHub Pages. Build job
использует `contents: read` и `pages: read`; deploy job использует `pages: write` и `id-token: write` в окружении
`github-pages` и выставляет выход `page_url`. Actions Pages закреплены SHA, concurrency не отменяет запуск, а таймауты
build/deploy объявлены.

Отсутствующие package-файлы, скрипт или статический вывод падают fail-closed. Workflow не содержит серверного runtime,
зависимости или пина Bun и core-пина VitePress: шаблон и пин зависимости VitePress принадлежат отдельному изменению
docs-site, а проектные вызыватели триггеров, например `.github/workflows/docs.yml`, никогда не управляются и не
записываются sync.

## Политика релизов и тегов

- Публикуйте неизменяемые полные теги `major.minor.patch` только после зелёного прогона гейта `full` на точном commit.
- Перемещайте тег `major.minor` при каждом patch-релизе. `main` — последнее состояние разработки. Теги релизов
  идут без префикса `v`.
- Для выбранной ссылки зафиксируйте полный SHA коммита и проверенную контрольную сумму Taskfile.
- Потребители могут закреплять переиспользуемые workflow DevBase и composite action полным commit SHA. SHA-пиннинг
  поддерживается и не должен ослаблять обязательные CI-гейты.
- Релизы по умолчанию идут по ручному чек-листу. Автоматический workflow тегов, релизов или публикации не
  поставляется, если явное более позднее изменение не одобрит его. Управляемые workflow не содержат
  release/tag-триггеров или команд создания/публикации тегов.

См. [Настройку CI](../how-to/configure-ci.md), [Компоненты](components.md), [Гейты](gates.md),
[Инструменты](toolchain.md) и [Конфигурация](config.md).
