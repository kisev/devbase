# Выбор компонентов

**Язык:** [English](../../en/how-to/adopt-components.md) | Русский

Начните с [подключения проверенной версии](../tutorials/getting-started.md). Добавьте эти поля
в существующий раздел `vars` файла `taskfile.yml`, сохранив версию и контрольную сумму.
В примере есть обычный файл `tombi.toml` в корне проекта. Проект сам поддерживает этот файл
и использует собственную команду тестирования.

```yaml
vars:
  DEVBASE_PROFILES: [python]
  DEVBASE_COMPONENTS: [docs.tombi]
  DEVBASE_EXCLUDE_COMPONENTS: [core.gates, core.license, python.pytest]
  DEVBASE_OVERRIDES:
    map:
      paths:
        ruff: ['vendor/**']
      project_owned_configs: [tombi.toml]
```

Замените `DEVBASE_PRESETS` из руководства на `DEVBASE_PROFILES`, который добавляет `core`.
Пример добавляет Python и Tombi, сохраняет лицензию проекта
и отключает уровни DevBase. Тесты проекта остаются обязательными. Исключение `python.pytest`
убирает только общую команду pytest. Фильтр Ruff влияет на предлагаемый шаблон.
Обе проверки Tombi используют ваши правила, включая `[[overrides]]` и `[files]`.
Так отказаться от обновления можно только для `tombi.toml` при выбранном компоненте `docs.tombi`.

Перед обновлением проверьте [версии инструментов](install-toolchain.md) и
[условия безопасной замены файлов](update-base.md).

```bash
task dev:sync -- --dry-run
task dev:sync
git status --short
git diff
task --offline dev:check
task --offline dev:check-docs-tombi-lint
task --offline dev:check-docs-tombi-format
```

Отдельно проверьте новые файлы. Сравните `.pre-commit-config.yaml` с выбранными фрагментами
из `templates/hooks/`, сохраните локальные задания и после проверки активных хуков запустите
`task dev:setup`. Запустите выбранные проверки и обязательные проверки CI. Исключённый компонент
перестаёт предлагать файлы. Устаревшие настройки и задания удаляйте отдельно после проверки.

Для стандартных уровней оставьте `core.gates` и определите `fast`, `pre-push` и `full`
в корневом Taskfile. См. [состав проверок](../reference/gates.md). Сценарии `ci.github`
требуют эти задачи и при собственных уровнях проекта. Для отдельных проверок выберите
`ci.actionlint` и `ci.zizmor`. Наборы `node` и `typescript` используют одни и те же настройки
Oxc. Выберите один набор или исключите конфликтующие компоненты. См. [каталог](../reference/components.md).

## Кеш Task

Запускайте процессы Task 3.55.0 с общим кешем Git последовательно. Даже `task --list-all`
может конфликтовать с параллельной загрузкой. Проверьте новую контрольную сумму до обновления
якоря YAML. Если используется `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main`,
изменение включаемого файла может остановить проверку до запуска команд.
Загрузка исходного кода по-прежнему привязана к `DEVBASE_COMMIT`.

### Параллельные вызовы Task в Linux

Для обычной настройки и последовательных запусков достаточно `task`. Дополнительные файлы не нужны.

Загружайте Task 3.55.0 с общим кешем Git по очереди, даже в разных проектах. Если обычный
хук с `--offline` запустится во время онлайн-клонирования, временный каталог клона может исчезнуть.
Для онлайн-проверок одновременно с прогретыми офлайн-хуками используйте скрипт ниже.

Для независимых онлайн-команд скопируйте `scripts/task_isolated.py` из проверенного коммита DevBase,
в котором есть этот файл. Откройте `https://raw.githubusercontent.com/kisev/devbase/<SHA>/scripts/task_isolated.py`,
подставив полный идентификатор коммита. Проверьте файл и сохраните его по тому же пути в проекте.
Скрипту нужны Python 3 и Task. Локальная копия DevBase и изменения в sync не требуются.

```sh
python3 scripts/task_isolated.py --list-all
python3 scripts/task_isolated.py dev:check
```

Запускайте каждый процесс через отдельный вызов скрипта. Он изолирует кеши Git и удалённых Taskfile
до загрузки include и удаляет их при выходе. Каждый запуск начинает с пустого кеша, поэтому Task
может снова запросить подтверждение. Для автоматизации закрепите проверенную `checksum`.
Обычный `task dev:setup` и офлайн-хуки запускайте по очереди с привычными кешами.
Не запускайте параллельно запись в один проект или вложенные процессы Task.

Перед `dev:check` выполните обычный `task dev:setup`. Обновлённый include берёт среду DevBase
из исходного каталога кеша, который скрипт сохраняет в `DEVBASE_ORIGINAL_CACHE_HOME`.
Не задавайте эту переменную в оболочке. Перед запуском проверяются закреплённая ревизия
и содержимое среды. При ошибке изучите кеш и повторите обычную настройку.
Скрипт стартует с пустыми кешами Task и не прогревает обычный офлайн-кеш include.

Дочерние инструменты наследуют временный `XDG_CACHE_HOME`. Заранее укажите пути к их кешам
или задайте `XDG_CACHE_HOME="$DEVBASE_ORIGINAL_CACHE_HOME"` для отдельной команды инструмента,
которой нужен исходный кеш. Для самого Task оставьте временный путь XDG.

## Вызов Task из хука проекта

В связанном рабочем дереве Git может передать `GIT_DIR` в хук. Тогда Task ищет `main` в проекте
и сообщает `invalid ref` или пытается выполнить checkout в чужом дереве. Task загружает Git include
до того, как удалённая команда сможет изолировать собственный checkout.

Если хук проекта вызывает Task, очищайте окружение только для каждого такого вызова в скрипте хука.
Эта функция для POSIX-оболочки передаёт исходную задачу и её аргументы:

```sh
project_task() (
  unset GIT_DIR GIT_COMMON_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_IMPLICIT_WORK_TREE
  unset GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_QUARANTINE_PATH
  unset GIT_PREFIX GIT_GRAFT_FILE GIT_SHALLOW_FILE GIT_REPLACE_REF_BASE GIT_NAMESPACE
  exec task "$@"
)
```

В скрипте проекта вызовите `project_task --offline pre-push`. Заранее подготовьте обычный кеш Task.
Для отправок, которые проверяет prek, задайте `stages: [pre-push]`, `always_run: true` и `pass_filenames: false`.
До установки добавьте `pre-push` в `default_install_hook_types`. Линт файлов из индекса выполняйте независимо от Task.
