# Конфигурация

**Язык:** [English](../../en/reference/config.md) | Русский

В корневом `taskfile.yml` укажите компоненты и проверенную версию DevBase. Проект сам ведёт
настройки инструментов, задачи, хуки и вызывающий workflow CI. Для подключения только Ruff нужны
Git, Task, Python 3.12+, prek и Ruff. Сначала выберите проверенную ревизию с поддержкой `DEVBASE_PRESETS`.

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

Укажите один и тот же полный SHA коммита из 40 или 64 строчных шестнадцатеричных символов в обоих
местах. Для проверенной версии выполните `sha256sum remote/taskfile.yml` и запишите 64 цифры
в `DEVBASE_TASKFILE_SHA256`. Якорь YAML передаёт ту же сумму во встроенный `checksum` Task.
Сохраните имя `includes.devbase`, `flatten: true` и локальную подстановку для CI. Для Git include
вроде `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` тоже нужны точный коммит
и контрольная сумма. Перемещение тега не меняет цель setup и sync.

## Выбор компонентов

Используйте обычные списки и словари Task. Источник и выбор задавайте явно.

- `DEVBASE_PRESETS` подключает только перечисленные [пресеты](components.md). Пустой список ничего
  не добавляет. Один `DEVBASE_PROFILES` (даже пустой) или отсутствие обеих переменных сохраняет `core`.
  Одновременно задавать их нельзя.
- `DEVBASE_COMPONENTS` добавляет отдельные компоненты. `DEVBASE_EXCLUDE_COMPONENTS` исключает их
  последним шагом. `core.sync` и `core.taskfile` обязательны. Неизвестные имена и совпадения путей
  вызывают ошибку.
- `core` включает `core.gates`. Исключите его для прямых проверок или добавьте отдельно для
  [задач уровней](gates.md). Сохраняйте имеющиеся проверки и хуки проекта.
- `DEVBASE_REQUIRED_TASKS: [test]` требует вызова существующей задачи проекта в `full` при выборе
  уровней. Перенесите все прежние обязательные проверки и проверьте их реализацию.

Чтобы подключить пресет Python и форматирование shell без pytest, замените выбор в `vars`
из первого примера следующими строками. Проект сам готовит окружение Python и файл блокировки.

```yaml
vars:
  DEVBASE_PRESETS: [python]
  DEVBASE_COMPONENTS: [shell.shfmt]
  DEVBASE_EXCLUDE_COMPONENTS: [python.pytest]
```

Состав пресета меняется только при явном обновлении проверенной ревизии. Отдельно выбранные
компоненты остаются независимыми. С `DEVBASE_PRESETS` команда `task dev:sync -- --dry-run` покажет
компоненты, необходимые команды и пути даже без изменений файлов. Если в Git доступна предыдущая
версия, сравните результаты. Вручную сверьте хуки и вызовы исключённых проверок.

## Настройки инструментов

Добавьте нужные значения в существующий блок `vars`. Выбирайте `core.license`, только если нужен
шаблон MIT. Подставьте имя правообладателя, год и ожидаемые файлы зависимостей.

```yaml
vars:
  DEVBASE_LICENSE:
    map:
      copyright_holder: Fixture
      copyright_year: '2026'
      inventory:
        required_locks: [uv.lock]
  DEVBASE_OVERRIDES:
    map:
      paths:
        ruff: ['vendor/**']
```

`DEVBASE_LICENSE.map.inventory.required_locks` задаёт ожидаемый охват [аудита](license-policy.md).
`DEVBASE_OVERRIDES.map.exclude` добавляет общие исключения в шаблоны, а `paths` задаёт их для
отдельных инструментов. После установки меняйте настройки в самих файлах инструментов. Параметры
`project_owned_configs` и `tombi_uv` описаны в [справочнике по стекам](stacks.md).
Переопределения не должны отключать обязательную проверку.

Чтобы принять обновление, [просмотрите и объедините изменения](../how-to/update-base.md) через Git.
Проекты со [старым манифестом](manifest.md) переходят на новую схему вручную.
