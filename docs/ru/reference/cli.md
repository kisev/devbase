# CLI

**Язык:** [English](../../en/reference/cli.md) | Русский

Потребители подключают проект через:

- удалённый include Taskfile
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- удалённую конфигурацию `remotes` lefthook (`configs: [remote/lefthook.yml]`);
- `task dev:setup`.

Локальная копия DevBase, символическая ссылка или путь `source` не требуются.

После настройки потребляющий проект запускает синхронизированную копию инструмента на стандартной библиотеке:

```text
python3 .devbase/devbase.py setup|sync|check|measure|gates [--project DIR] [--devbase DIR] [--remote]
```

CLI политики лицензий живёт в отдельном license pack, а не в `.devbase/devbase.py`:

```text
python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]
```

## Аргументы и получение базы

`--project DIR` по умолчанию равен текущему каталогу.

Удалённые `dev:setup`/`dev:sync`/`dev:check` загружают выбранный ref во временный каталог или кэш инструмента и
передают `--devbase <checkout>` с `--remote`.

- Ref по умолчанию — `main`.
- Теги релиза становятся обычной формой после релиза.
- Полный commit SHA необязателен.
- `DEVBASE_SOURCE` — необязательное переопределение удалённой задачи для офлайн-тестов, fixtures и разработки
  DevBase. Оно никогда не является обязательной настройкой проекта.

Для `.devbase/devbase.py` `--devbase DIR` или `DEVBASE_HOME` переопределяет необязательный `[devbase] source`
переданной локальной или CI-копией базы.

Движок работает с переданной копией и сам не загружает `base_source` или конфигурацию. Хуки работают офлайн с
локальной конфигурацией, а удалённые include используют управляемые инструментом кэши.

У CLI license pack нет опции `--devbase`. Он принимает:

- `--project DIR` (по умолчанию текущий каталог);
- `--policy PATH` (по умолчанию `license-policy.toml` рядом со скриптом pack);
- `--format text|json`.

`dev:setup`, `dev:sync`, `dev:check`, `dev:gates` и `dev:measure` — управляемые задачи Taskfile. Аргументы после `--`
передаются через `CLI_ARGS` Task.

Задача `dev:check-core-license-policy` вызывает CLI license pack
`python3 .devbase/packs/licenses/license_policy.py licenses --project .` только в уровнях `pre-push` и `full`. Она не
входит в `fast` и не имеет хука `pre-commit`.

Выбранные компоненты `ci.actionlint`/`ci.zizmor` добавляют сгенерированные задачи `dev:check-ci-actionlint` и
`dev:check-ci-zizmor` в `fast` и `full`, с точными контрактами команд из `stacks/ci/checks.toml`.

## Команды

### `setup`

При отсутствии файла гейтов setup создаёт его по выбранным проверкам. Существующие сопоставления проверяются
и сохраняются. `dev:fast`, `dev:pre-push` и `dev:full` запускают задачи через Task. Проект может переопределить
короткие псевдонимы. Ref берётся из URL include. Для тега и SHA проверка сверяет точный коммит. При заданных
`CI` и `DEVBASE_SOURCE` команды check и sync используют переданный checkout в строгом режиме.

`setup` создаёт `.devbase/config.toml` по умолчанию при отсутствии и запускает sync. Удалённый `task dev:setup`
временно загружает выбранный ref и передаёт `--remote`, поэтому новым проектам не нужна существующая копия DevBase,
символическая ссылка или путь `source`.

### `sync [--dry-run] [--resolve overwrite]`

`sync` разрешает итоговый выбор компонентов. Он отклоняет коллизии назначений, например `node` вместе с `typescript`
на `.oxlintrc.json`/`.oxfmtrc.json`, fail-closed до записи. Ошибка называет назначение и оба компонента.

Он рендерит только шаблоны и фрагменты хуков выбранных компонентов. Он генерирует только задачи
`dev:check-<profile>-<id>` выбранных компонентов в `.devbase/taskfile.yml`, пишет только управляемые назначения и
записывает происхождение в `.devbase/manifest.json`.

Происхождение под `schema_version = 3`:

- выбранные `components`;
- `base_source`: `url = "https://github.com/kisev/devbase.git"` и полный 40-символьный `commit` в нижнем регистре
  (64 символа для SHA-256 репозиториев), разрешённый при sync. Движущиеся ссылки (теги или ветки) никогда не хранятся;
- контентный `base_fingerprint`;
- диагностический `base_revision`.

Повторный sync с неизменными входами — no-op. `--dry-run` печатает планируемые создания, обновления и удаления и
ничего не записывает.

Разрешите коллизию назначений выбором одного профиля или исключением конфликтующего компонента через
`exclude_components`.

Если управляемый файл был отредактирован локально, sync отказывается его перезаписывать и называет конфликт.
`--resolve overwrite` явно заменяет его, не затрагивая проектные файлы.

Явный `task dev:sync`, включая удалённую задачу, которая получает выбранный ref, — проверенный процесс обновления для
изменённого содержимого базы. Он записывает обновлённые управляемые файлы плюс новое происхождение
`base_source`/`base_fingerprint`/`base_revision`.

Закреплённый CI sync (`--devbase <checkout>` без удалённой семантики) падает fail-closed до записи при несовпадении
отпечатка или `base_source.commit`. Он требует чистого no-op состояния. Любой дрейф управляемых файлов, планируемое
изменение или изменение манифеста падают до записи. Запустите `dev:check`, исправьте дрейф и используйте явный
локальный процесс или процесс обновления вместо auto-sync.

### `check`

`check` разрешает переданную копию базы (`source`, `--devbase DIR`, `DEVBASE_HOME` или временную загрузку удалённой
задачи).

Без удалённой семантики он пересчитывает `base_fingerprint` перед отчётом. Он падает fail-closed при несовпадении с
записанным и текущим отпечатками до любой записи или `OK`. Он сообщает fail-closed:

- отсутствующие или изменённые управляемые файлы;
- ошибки сопоставления гейтов;
- устаревшее или некорректное происхождение манифеста;
- устаревшее содержимое базы (`STALE_BASE`/`OUTDATED`).

Он выходит с ненулевым кодом, не изменяя файлы.

С `--remote` более новый commit upstream `main` нормален и сам по себе не валит проверку. Изменённые или
отсутствующие управляемые файлы, ошибки гейтов и некорректные или устаревшие манифесты по-прежнему падают fail-closed.

`check` сообщает `STALE_BASE recorded <recorded> current <current>`, когда записанный и текущий `base_fingerprint`
различаются. Отличие только `base_revision` не означает устаревание.

Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` читаются как устаревшие и требуют
явного sync. Неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к манифесту и версии.

Офлайн-проверка только по манифесту без копии базы отклоняется, потому что не может обнаружить дрейф базы или
пересчитать отпечаток.

`check` также валидирует `.devbase/gates.toml` и сравнивает пины `mise.toml` с `core/tools.toml`. Он сообщает о
расхождении версий инструментов, включая составные ключи, как о нефатальном предупреждении, которое никогда не
переписывает `mise.toml`.

### `measure`

`measure` выполняет сопоставление уровней и печатает машиночитаемый JSON с общей длительностью каждого уровня и
длительностью каждой задачи. Он не изменяет исходные файлы.

### `gates`

`gates` валидирует `.devbase/gates.toml` (`required`, `fast`, `pre-push`, `full` и `[profile_checks]`).

Он отклоняет маппинги, которые:

- удаляют обязательную проверку;
- исключают обязательную проверку из `full`;
- не сопоставляют обязательную проверку выбранного компонента;
- сопоставляют проверку профиля с задачей, отсутствующей в `full`.

### `licenses` (только CLI license pack)

CLI license pack оценивает лицензии зависимостей офлайн. Он использует:

- каноническую таблицу политики pack, по умолчанию `license-policy.toml` рядом со скриптом pack;
- `--policy PATH` для выбора другой таблицы;
- проектные переопределения и исключения `[license.policy]` из `.devbase/config.toml`.

Он не записывает проектные файлы и не делает сетевых запросов.

Текстовый вывод детерминирован и отсортирован по идентичности пакета. Он включает решения `ALLOWED`, `DENIED`,
`UNKNOWN` или `EXCEPTION`, идентичность пакета, выражение лицензии, уровень и необязательную выбранную ветку или
причину.

JSON-вывод имеет `schema_version = 1`, `ok`, `no_manifest` и массив `findings`.

Неподдерживаемые корневые манифесты падают fail-closed с кодом `1`. К ним относятся `bun.lock`, `bun.lockb`,
`deno.lock`, `composer.json`, `composer.lock`, `Gemfile`, `Gemfile.lock`, `Package.resolved`, `mix.lock`, `go.work` и
`package.json` без поддерживаемого JavaScript lockfile.

- В текстовом режиме CLI печатает
  `unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet` для каждого
  отсортированного файла.
- В JSON-режиме он печатает `schema_version = 1`, `ok = false`, `no_manifest = false`,
  `error = "unsupported dependency manifests"`, `unsupported_manifests = [...]`, `findings = []`.

Чистый путь без манифестов (`OK no dependency manifests found`, или JSON `ok = true`, `no_manifest = true`,
`findings = []`, код `0`) применяется только когда нет ни распознаваемых, ни неподдерживаемых манифестов.

Распознанные манифесты с нулём пакетов остаются чистыми для манифестов без зависимостей. Для них печатается
`OK no dependency packages found`, код `0`. Они падают fail-closed для манифестов, объявляющих зависимости:

- текст печатает
  `dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies`;
- JSON печатает `schema_version = 1`, `ok = false`, `no_manifest = false`, `error = "dependency inventory is empty"`,
  `inventory_manifests = [...]`, `findings = []`, код `1`.

Офлайн-предусловия:

- Trivy (`trivy = "0.77.0"`, upstream mise backend `aqua:aquasecurity/trivy`) для инвентаря Node `package-lock.json`;
- Python `.venv` dist-info (`uv sync` при отсутствии);
- Rust `cargo metadata --offline` или кэш реестра (`cargo fetch --locked` при отсутствии).

Отсутствующие метаданные не влияют на commit или `fast`. Они валят `pre-push`/`full` явным предусловием и никогда не
дают ложный зелёный результат. Отсутствующие, не-SPDX или неуказанные метаданные — `UNKNOWN` fail-closed. См.
[Политику лицензий](license-policy.md).

## Контракт checkout источника в CI

Компонент `ci.github` необязательного профиля `ci` материализует composite action
`.github/actions/devbase-setup/action.yml`.

Action разрешает публичный HTTPS `base_source.url` без токена или секрета. Он делает checkout точного полного
`base_source.commit`, никогда ветки или движущегося тега, в каталог cache/temp с ключом из URL и commit. Он проверяет
этот commit и передаёт `--devbase <checkout>` в `dev:check` и `dev:sync`.

CI setup падает fail-closed при несовпадении commit или отпечатка.

В CI `sync` разрешён только в чистом no-op состоянии, печатающем `No changes`. Commit копии и пересчитанный отпечаток
должны совпадать с манифестом, и не должно быть незавершённого дрейфа управляемых файлов или изменения манифеста.
Любое несовпадение или дрейф падает fail-closed до записи и требует явного проверенного процесса обновления (локальный
sync или отдельный pull request обновления), но не auto-sync.

Принадлежащий проекту `.github/workflows/ci.yml` и его триггеры никогда не создаются и не управляются sync.
Управляемые `.github/workflows/devbase-*.yml` и `.github/actions/devbase-setup/action.yml` никогда не редактируются
вручную.

Закреплённый CI sync — единственный путь checkout точного commit в CI. Локально удалённые задачи получают выбранный ref
явно. Команды движка работают с переданной копией и не загружают `base_source`. Хуки работают офлайн с управляемым
инструментом кэшем удалённых include.

Локальный self-hosted DevBase хранит `source = "."` и разрешает `base_source` из локальной копии офлайн. См.
[Справочник CI](ci.md).

## Коды выхода

`0` означает успех, чистый check или соответствующую политике проверку лицензий. Сюда входят чистые пути без
манифестов и без зависимостей.

Ненулевой код означает:

- провал валидации, дрейф либо устаревшее происхождение базы или несовпадение отпечатка;
- конфликт заблокировал sync;
- измеренная задача провалилась;
- проверка лицензий нашла нарушения политики или `UNKNOWN`;
- неподдерживаемые манифесты зависимостей или пустой инвентарь для объявляющих манифестов;
- некорректная конфигурация или политика;
- ошибка сканера;
- отсутствие предусловия `uv sync`/`cargo fetch`.

`task dev:sync -- --dry-run` не должен изменять файлы. См. [Гейты](gates.md), [Политику лицензий](license-policy.md),
[Манифест](manifest.md) и [Управление дрейфом](../how-to/manage-drift.md).
