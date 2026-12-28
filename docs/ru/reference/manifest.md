# Манифест

**Язык:** [English](../../en/reference/manifest.md) | Русский

После `task dev:sync` проверьте `.devbase/manifest.json` вместе с управляемыми файлами. Не правьте его вручную.
редактируйте его вручную.

Манифест — запись границы управляемых файлов и происхождения.

## Версия схемы 3

```json
{
  "schema_version": 3,
  "base_source": {
    "url": "https://github.com/kisev/devbase.git",
    "commit": "<full 40-char lowercase commit SHA>"
  },
  "runtime_sha256": "<64 lowercase hexadecimal digits>",
  "config_fingerprint": "<normalized config hash>",
  "check_keys": ["core.sync-check", "core.lefthook-validate", "core.license-policy"],
  "base_fingerprint": "<content fingerprint over selected base inputs>",
  "base_revision": "<diagnostic git HEAD>",
  "profiles": ["core"],
  "components": [
    "core.sync",
    "core.taskfile",
    "core.lefthook",
    "core.editorconfig",
    "core.license",
    "core.license-policy"
  ],
  "files": {
    ".editorconfig": {
      "source": "stacks/core/files/.editorconfig.tmpl",
      "profile": "core",
      "tool": "editorconfig",
      "sha256": "<rendered content hash>"
    }
  }
}
```

Поля:

- `schema_version = 3` обязательна для происхождения на основе содержимого с закреплённым base source.
- `base_source` — каноническая запись публичного источника.
  - `url` по умолчанию равен публичному HTTPS URL репозитория `https://github.com/kisev/devbase.git`. Токен или
    учётные данные не хранятся.
  - `commit` — полный 40-символьный commit SHA в нижнем регистре hexadecimal копии DevBase, использованной для sync.
    SHA-256 репозитории используют полный 64-символьный commit SHA в нижнем регистре.
  - Теги или ветки МОГУТ разрешаться в полный commit при sync (например `git rev-parse <tag>^{commit}`). Записывается
    только разрешённый полный commit. Движущиеся ссылки НЕ ДОЛЖНЫ храниться.
- `components` записывает итоговый выбранный список компонентов после разрешения пресетов, `components` и
  `exclude_components`.
- `profiles` записывает выбранные пресеты профилей.
- `files` записывает каждое управляемое назначение, его исходный шаблон или скрипт, профиль, инструмент и хэш
  отрендеренного содержимого.
- `base_fingerprint` — детерминированный хэш содержимого выбранных базовых входов:
  - исходные шаблоны и скрипты;
  - выбранные фрагменты хуков;
  - выбранные контракты `stacks/<profile>/checks.toml`;
  - выбранные исходники и таблица политики license pack (`packs/licenses/`);
  - `core/tools.toml`.
- `base_revision` — git HEAD источника DevBase при sync. Это только диагностические метаданные. Продвижение git HEAD
  без изменения содержимого базы не меняет `base_fingerprint` и не делает проект устаревшим.

`runtime_sha256` связывает коммит с отсортированными путями и хешами файлов: точками входа Task и Lefthook,
движком, адаптером хуков, выбранными шаблонами, проверками, метаданными инструментов и пакетами.
Значение содержит 64 шестнадцатеричные цифры в нижнем регистре. Схема 3 без этого поля устарела.
`license_policy.py` и `license-policy.toml` хранятся вместе во внешнем кеше.
`packs/licenses/LICENSE.tmpl` рендерит корневое управляемое назначение `LICENSE` и остаётся вне `.devbase/`.

## Совместимость схемы и явное обновление

- Новые манифесты используют `schema_version = 3`.
- Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` читаются явно как устаревшие для
  схемы и base source. Они требуют явного локального `task dev:sync` для обновления.
- `dev:check` сообщает об устаревшем манифесте fail-closed без записи и не переписывает его молча.
- Неизвестные или неподдерживаемые версии схемы манифеста падают fail-closed с понятной ошибкой, называющей путь к
  манифесту и версию.

## Проверка отпечатка и обновления

### Удалённое подключение

Потребители подключают DevBase через:

- удалённый include Taskfile
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- удалённую запись `remotes` lefthook (`configs: [remote/lefthook.yml]`);
- `task dev:setup`.

Локальная копия DevBase, символическая ссылка или путь `source` не требуются.

`task dev:setup` настраивает новый проект, а в существующем клоне восстанавливает `base_source.commit`.
Эта команда устанавливает офлайн-хук Git. Закреплённую версию обновляет только `task dev:sync`.
Движок использует проверенные локальные файлы и сам не загружает `base_source`.
CI задаёт `DEVBASE_SOURCE` и `DEVBASE_TASKFILE` до запуска Task.

- Ref по умолчанию — `main`.
- Теги релиза становятся обычной формой после релиза.
- Полный commit SHA необязателен.

### Поведение check и sync

`task --offline dev:check` пересчитывает `base_fingerprint`, состав проверок и ожидаемые файлы по проверенным
данным. Обновления `main` применяет только `task dev:sync`. При расхождениях проверка завершается ошибкой.

`config_fingerprint` отражает настройки после нормализации. `check_keys` хранит выбранные проверки. Пример ошибки:
`STALE_BASE recorded <recorded> current <current>` с записанным и текущим отпечатками. Устаревшее происхождение также
падает fail-closed. Команда выходит с ненулевым кодом и никогда не записывает файлы.

Явный `task dev:sync` после проверки `--dry-run` — проверенный процесс обновления. Он записывает обновлённые
управляемые файлы, новое происхождение `base_source`/`base_fingerprint`/`base_revision` и `.devbase/manifest.json`
одним проверяемым diff.

Закреплённый CI sync (`--devbase <checkout>` без удалённой семантики) падает fail-closed до записи при несовпадении
отпечатка или `base_source.commit`. Он требует чистого no-op состояния:

- любой дрейф управляемых файлов;
- любое запланированное создание, обновление или удаление;
- изменение манифеста;

всё это падает до записи. CI запускает `dev:check`, исправляет дрейф и использует явный локальный процесс или процесс
обновления вместо auto-sync.

Коммит self-source с неизменным содержимым оставляет `dev:sync` no-op, а `dev:check` — чистым.

### Локальный self-hosted DevBase

Локальный self-hosted DevBase хранит `source = "."`. Его локальная копия поставляет точный записанный
`base_source.commit` и отпечаток содержимого.

Незакоммиченное локальное содержимое представлено `base_fingerprint`, пока `base_source.commit` остаётся точным HEAD.
Коммит, меняющий только `HEAD` с неизменным содержимым, не создаёт `STALE_BASE`.

Одного манифеста недостаточно. Для проверки нужны файлы среды или проверенные исходники.

## Контракт checkout источника в CI

Компонент `ci.github` необязательного профиля `ci` материализует composite action
`.github/actions/devbase-setup/action.yml`. Этот action использует данный контракт для публичной HTTPS-настройки.

Без токена или секрета он:

- проверяет `base_source.url == "https://github.com/kisev/devbase.git"`;
- проверяет полный 40-символьный `base_source.commit` в нижнем регистре (64 символа для SHA-256 репозиториев);
- делает checkout точно этого commit, никогда ветки или движущегося тега, в каталог cache/temp с ключом из URL и
  commit;
- проверяет копию;
- передаёт каталог как `--devbase <checkout>` в `dev:check` и `dev:sync`.

CI setup падает fail-closed на отсутствующем, legacy или некорректном происхождении, несовпадении commit копии или
пересчитанного отпечатка. Задача DevBase или прямой вызов движка при `CI=true` дополнительно требует совпадающую
локальную пару `DEVBASE_SOURCE`/`DEVBASE_TASKFILE` и падает до получения источника, чтения runtime или записи, если
пара отсутствует, неполна или не совпадает; прямые операции также требуют совпадающий `--devbase`, отклоняют
`--remote` и отказывают `setup`, а загрузка include самой Task и проектные задачи без вызова DevBase остаются
отдельными.

В CI `sync` разрешён только в чистом no-op состоянии, печатающем `No changes`. Commit и пересчитанный отпечаток должны
совпадать с манифестом, и не должно быть незавершённого дрейфа управляемых файлов или изменения манифеста. Любое
несовпадение, дрейф или изменение манифеста падает до записи и требует явного проверенного процесса обновления
(локальный sync или отдельный pull request обновления), но не auto-sync.

Выбранные управляемые назначения workflow и action `ci.github` записываются в `files`. Принадлежащий проекту
`.github/workflows/ci.yml` никогда не управляется.

В CI шаг setup — единственный путь checkout источника базы. Локально удалённые задачи настройки получают выбранный ref
явно. Команды движка работают с переданной копией и не загружают `base_source`. Хуки работают офлайн с локальной
конфигурацией и управляемым инструментом кэшем удалённых include.

См. [Обновление содержимого базы](../how-to/update-base.md), [Конфигурацию](config.md), [CLI](cli.md),
[Справочник CI](ci.md) и [Архитектуру](../explanation/architecture.md).
