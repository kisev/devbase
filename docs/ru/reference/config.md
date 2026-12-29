# Конфигурация

**Язык:** [English](../../en/reference/config.md) | Русский

В корневом `taskfile.yml` укажите компоненты и проверенную версию DevBase. Проект сам ведёт
настройки инструментов, задачи, хуки и вызывающий workflow CI. В примере проект сохраняет свою
лицензию и вызывает Ruff напрямую. Остальные настройки `core` действуют по умолчанию.

```yaml
version: '3'
vars:
  DEVBASE_REPO: https://github.com/kisev/devbase.git
  DEVBASE_COMMIT: "<SHA>"
  DEVBASE_TASKFILE_SHA256: &digest "<SHA256>"
  DEVBASE_COMPONENTS: [python.ruff]
  DEVBASE_EXCLUDE_COMPONENTS: [core.gates, core.license]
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

- `DEVBASE_PROFILES` объединяет [пресеты](components.md). Без списка или с пустым списком остаётся `core`.
- `DEVBASE_COMPONENTS` добавляет отдельные компоненты. `DEVBASE_EXCLUDE_COMPONENTS` исключает их
  последним шагом. `core.sync` и `core.taskfile` обязательны. Неизвестные имена и совпадения путей
  вызывают ошибку.
- `core.gates` входит в набор по умолчанию. Сохраните его вместе с [задачами уровней](gates.md)
  или явно исключите для прямых вызовов. Хуки и обязательства проекта сохраняются.
- `DEVBASE_REQUIRED_TASKS: [test]` требует вызова существующей задачи проекта в `full` при выборе
  уровней. Перенесите все прежние обязательные проверки и проверьте их реализацию.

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
