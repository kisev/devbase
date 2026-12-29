# Подключение Ruff в новом Git-проекте

**Язык:** [English](../../en/tutorials/getting-started.md) | Русский

Начните с пустого репозитория Git и файла Python. Подготовьте Git, Python 3.12+, Task 3.55.0,
prek 0.6.2 и Ruff 0.17.8. См. [установку инструментов](../how-to/install-toolchain.md).
До установки проверьте [действующие хуки Git](../how-to/update-base.md).

## Закрепите проверенную версию

Выберите проверенный коммит DevBase с поддержкой `DEVBASE_PRESETS`. Оба значения `<SHA>`
замените полным идентификатором коммита в нижнем регистре. Проверьте `remote/taskfile.yml`
именно из этого коммита и подставьте вместо `<SHA256>` хеш, полученный командой
`sha256sum remote/taskfile.yml` для этого файла. Сохраните пример как `taskfile.yml` в корне проекта.

```yaml
version: '3'
vars:
  DEVBASE_REPO: https://github.com/kisev/devbase.git
  DEVBASE_COMMIT: "<SHA>"
  DEVBASE_TASKFILE_SHA256: &digest "<SHA256>"
  DEVBASE_PRESETS: []
  DEVBASE_COMPONENTS: [python.ruff]
includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE | default "https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml"}}'
    flatten: true
    checksum: *digest
```

Проект сохраняет собственную лицензию и порядок проверок. Задачи `fast`, `pre-push` и
`full` здесь не нужны. Якорь YAML передаёт одинаковую контрольную сумму в Task и DevBase.
Можно отдельно подключить `core.gates` вместе с [задачами уровней](../reference/gates.md).

## Установите и проверьте

```bash
task dev:setup
task --offline dev:check
task --offline dev:check-python-ruff-check
task --offline dev:check-python-ruff-format
git status --short
```

Setup временно загружает закреплённый исходный код, добавляет отсутствующие настройки и устанавливает
проверки Ruff для линта и форматирования через prek. В проекте остаются `ruff.toml` и
`.pre-commit-config.yaml`. Проверенный код хранится во внешнем кеше. Просмотрите новые файлы перед
добавлением в Git.

Замените `line-length` в `ruff.toml` со 100 на 120 и повторите команды. Setup сохранит 120.
Ruff использует настройку проекта. Для обновления шаблонов следуйте [инструкции по проверке изменений в Git](../how-to/update-base.md).
Чтобы сразу получить инструменты и уровни проверок, [создайте проект из шаблона](../how-to/bootstrap-project.md).
