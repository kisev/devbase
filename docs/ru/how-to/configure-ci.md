# Настройка GitHub Actions

**Язык:** [English](../../en/how-to/configure-ci.md) | Русский

Начните с [подключения проверенной версии](../tutorials/getting-started.md). Добавьте `ci.actionlint`
и `ci.zizmor` в `DEVBASE_COMPONENTS` для прямых проверок без копирования сценариев CI.
Закрепите `"aqua:rhysd/actionlint" = "1.7.12"` и `"aqua:zizmorcore/zizmor" = "1.33.1"` в `mise.toml`.
Запустите `task --offline dev:check-ci-actionlint` и `task --offline dev:check-ci-zizmor`.
При выборе `core.gates` сохраните эти проверки в `full`.

## Удалённые сценарии

Определите все задачи, которые вызывает выбранный сценарий. В этом примере проект имеет задачу
`full`. Поместите следующий файл в `.github/workflows/ci.yml`. Вместо `DEVBASE_SHA` укажите
проверенную версию сценария. GitHub.com допускает `main`, теги релизов и полные SHA. Zizmor требует
полный SHA для внешних ссылок. Версия 1.33.1 может сообщать `unpinned-uses` для 64-символьных
идентификаторов. Сохраните полный идентификатор и сообщение проверки. При необходимости используйте
локальные сценарии.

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

## Локальные сценарии

Выберите профиль `ci` для подключения обоих линтеров и `ci.github`. Определите обязательные задачи
`fast`, `pre-push` и `full`, затем запустите `task dev:setup` в подготовленном проекте.
Проверьте пять сценариев `devbase-*.yml` и `.github/actions/devbase-setup/action.yml`.
Файл вызова всегда принадлежит проекту. Для трёх уровней подходит следующий пример.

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

Опубликованные сценарии используют действие подготовки из своей версии. Оно проверяет переменные
`DEVBASE_REPO`, `DEVBASE_COMMIT` и `DEVBASE_TASKFILE_SHA256` вызывающего проекта, получает
точный коммит без учётных данных и проверяет загрузчик до экспорта `DEVBASE_SOURCE` и
`DEVBASE_TASKFILE`. CI выполняет проверку без обновления шаблонов. Закреплённый sync сообщает
`No changes` или завершается ошибкой. Параметр `prepare-tests` позволяет подготовить закреплённые
зависимости Python до проверок офлайн.

Задание full измеряет уровни только при выборе `core.gates`. Сценарий безопасности требует обоих
компонентов безопасности и готовит Trivy онлайн до сканирования офлайн. Сценарий документации
собирает статические файлы через npm и публикует их через Pages. См. [подробнее о CI](../reference/ci.md).

## Проверка перед релизом

Релизы DevBase выполняются вручную. На выпускаемом коммите проверьте `task full`, `task dev:check`
и `openspec validate --all`. После согласования создайте неизменяемый тег `major.minor.patch`
без префикса `v` и перенесите `major.minor` на тот же коммит. `main` остаётся основной веткой разработки.
