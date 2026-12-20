# CLI

**Язык:** [English](../../en/reference/cli.md) | Русский

После bootstrap потребляющий проект запускает синхронизированную копию инструмента на стандартной библиотеке:

```text
python3 .devbase/devbase.py sync|check|measure|gates [--project DIR] [--devbase DIR]
```

CLI политики лицензий находится в отдельном license pack, а не в `.devbase/devbase.py`:

```text
python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]
```

Bootstrap один раз использует исходный скрипт локальной копии:
`python3 ../devbase/scripts/devbase.py sync --project .`. `--project DIR` по умолчанию — текущий каталог. Для
`.devbase/devbase.py` `--devbase DIR` переопределяет `[devbase] source` переданной локальной/CI-копией базы и не
нужен, когда конфигурация указывает на локальную копию. У CLI license pack нет опции `--devbase`: он принимает
`--project DIR` (по умолчанию текущий каталог), `--policy PATH` (по умолчанию `license-policy.toml` рядом со скриптом
pack) и `--format text|json`. Движок и хуки никогда не загружают `base_source` или конфигурацию по сети. `dev:sync`,
`dev:check` и
`dev:measure` — управляемые задачи Taskfile; аргументы после `--` передаются через `CLI_ARGS` Task.
`dev:check-core-license-policy` вызывает CLI license pack
`python3 .devbase/packs/licenses/license_policy.py licenses --project .` только в уровнях `pre-push` и `full` (не в
`fast`, без хука `pre-commit`).

Выбранные компоненты `ci.actionlint`/`ci.zizmor` добавляют сгенерированные задачи
`dev:check-ci-actionlint` и `dev:check-ci-zizmor` в `fast` и `full` с точными контрактами команд из
`stacks/ci/checks.toml`.

## Команды

- `sync [--dry-run] [--resolve overwrite]` разрешает итоговый выбор компонентов, отклоняет коллизии назначений
  (например `node` вместе с `typescript` на `.oxlintrc.json`/`.oxfmtrc.json`) fail-closed до записи с ошибкой,
  называющей назначение и оба компонента, рендерит только шаблоны и фрагменты хуков выбранных компонентов, генерирует
  только задачи `dev:check-<profile>-<id>` выбранных компонентов в `.devbase/taskfile.yml`, пишет только управляемые
  назначения и записывает происхождение в `.devbase/manifest.json`.
  `schema_version = 3` записывает выбранные `components`, `base_source` (`url = "https://github.com/kisev/devbase.git"`
  и полный 40-символьный `commit` в нижнем регистре, разрешённый при sync; движущиеся ссылки тега/ветки никогда не
  хранятся), `base_fingerprint` на основе содержимого и диагностический `base_revision`. Повторный sync с неизменными
  входами — no-op. `--dry-run` печатает запланированные создания/обновления/удаления и ничего не пишет. Разрешите
  коллизию назначений выбором одного профиля или исключением конфликтующего компонента через `exclude_components`. Если
  управляемый файл отредактирован локально, sync отказывается его перезаписывать и называет конфликт;
  `--resolve overwrite` явно заменяет его, не затрагивая проектные файлы. Локальный явный `task dev:sync` (без
  `--devbase`) — проверенный процесс обновления изменённого базового содержимого: он записывает обновлённые управляемые
  файлы и новое происхождение `base_source`/`base_fingerprint`/`base_revision`. Закреплённый CI sync
  (`--devbase <checkout>`) падает fail-closed до записи при несовпадении отпечатка или `base_source.commit` и требует
  чистого no-op состояния: любой дрейф управляемых файлов, запланированное изменение или изменение манифеста падает до
  записи; запустите `dev:check`, устраните дрейф и используйте явный локальный/процесс обновления вместо auto-sync.
- `check` пересчитывает `base_fingerprint` из переданной локальной/CI-копии базы перед сообщением результата и падает
  fail-closed при несовпадении с записанным и текущим отпечатками до любой записи или `OK`; он сообщает отсутствующие
  или изменённые управляемые файлы, ошибки маппинга гейтов, устаревшее/некорректное происхождение манифеста и устаревшее
  базовое содержимое (`STALE_BASE`/`OUTDATED`) fail-closed, выходя ненулевым кодом без изменения файлов. Он сообщает
  `STALE_BASE recorded <recorded> current <current>`, когда записанный и текущий `base_fingerprint` различаются; другой
  `base_revision` сам по себе не является устареванием. Legacy-манифесты `schema_version = 1` и `schema_version = 2` без
  `base_source` читаются как устаревшие, требующие явного локального sync, а неизвестные или неподдерживаемые версии
  падают fail-closed с указанием пути к манифесту и версии. Офлайн-проверка только по манифесту без копии базы
  отклоняется, потому что не может обнаружить дрейф базы или пересчитать отпечаток. `check` также валидирует
  `.devbase/gates.toml` и сравнивает пины `mise.toml` с `core/tools.toml`, сообщая drift версий инструментов (включая
  квалифицированные ключи) как некритичное предупреждение, которое никогда не перезаписывает `mise.toml`.
- `measure` запускает маппинг уровней и печатает машиночитаемый JSON с общей длительностью каждого уровня и
  длительностью каждой задачи без изменения исходных файлов.
- `gates` валидирует `.devbase/gates.toml` (`required`, `fast`, `pre-push`, `full` и `[profile_checks]`); он отклоняет
  маппинги, которые удаляют обязательную проверку, не включают обязательную проверку в `full`, не сопоставляют
  обязательную проверку выбранного компонента или сопоставляют профильную проверку с задачей, отсутствующей в `full`.
- `licenses [--project DIR] [--policy PATH] [--format text|json]` (только CLI license pack) вычисляет лицензии
  зависимостей офлайн по канонической таблице политики pack (по умолчанию `license-policy.toml` рядом со скриптом
  pack; `--policy PATH` выбирает альтернативную таблицу), проектным переопределениям `[license.policy]` и исключениям,
  прочитанным из `.devbase/config.toml`. Он не пишет проектные файлы и не делает сетевых запросов. Текстовый вывод
  детерминирован и отсортирован по идентичности пакета с решениями `ALLOWED`, `DENIED`, `UNKNOWN` или `EXCEPTION`,
  идентичностью пакета,
  выражением лицензии, тиром и необязательными выбранной ветвью/причиной; JSON-вывод имеет `schema_version = 1`, `ok`,
  `no_manifest` и массив `findings`. Неподдерживаемые корневые манифесты (`bun.lock`, `bun.lockb`, `deno.lock`,
  `composer.json`, `composer.lock`, `Gemfile`, `Gemfile.lock`, `Package.resolved`, `mix.lock`, `go.work` и `package.json`
  без поддерживаемого JavaScript lockfile) падают fail-closed с кодом `1`: в текстовом режиме печатается
  `unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet` для каждого файла в
  отсортированном порядке, а в JSON-режиме — `schema_version = 1`, `ok = false`, `no_manifest = false`,
  `error = "unsupported dependency manifests"`, `unsupported_manifests = [...]`, `findings = []`. Чистый путь без
  манифестов (`OK no dependency manifests found` или JSON `ok = true`, `no_manifest = true`, `findings = []`, код `0`)
  применяется только когда нет ни распознаваемых, ни неподдерживаемых манифестов. Распознаваемые манифесты с нулём
  пакетов остаются чистыми для манифестов без зависимостей (`OK no dependency packages found`, код `0`), но падают
  fail-closed для манифестов, объявляющих зависимости: текст печатает
  `dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies`, JSON печатает
  `schema_version = 1`, `ok = false`, `no_manifest = false`, `error = "dependency inventory is empty"`,
  `inventory_manifests = [...]`, `findings = []`, код `1`. Офлайн-предусловия: Trivy (`trivy = "0.77.0"`, upstream mise
  backend `aqua:aquasecurity/trivy`) для инвентаря Node `package-lock.json`, Python `.venv` dist-info (`uv sync` при
  отсутствии) и Rust `cargo metadata --offline` или кэш реестра (`cargo fetch --locked` при отсутствии). Отсутствующие
  метаданные не влияют на commit или `fast`; они валят `pre-push`/`full` явным предусловием и никогда не дают ложный
  зелёный результат. Отсутствующие/не-SPDX/неперечисленные метаданные — `UNKNOWN` fail-closed. См.
  [Политику лицензий](license-policy.md).

## Контракт CI-копии источника

Компонент `ci.github` необязательного профиля `ci` материализует composite action
`.github/actions/devbase-setup/action.yml`, который разрешает публичный HTTPS `base_source.url` без токена или
секрета, делает checkout точно полного `base_source.commit` (никогда ветки или движущегося тега) в каталог
`cache/temp` с ключом из URL и commit, проверяет этот commit и передаёт `--devbase <checkout>` в `dev:check` и
`dev:sync`. CI-настройка падает fail-closed при несовпадении commit или отпечатка. В CI `sync` разрешён только в чистом
no-op состоянии, печатающем `No changes`, когда commit копии и пересчитанный отпечаток совпадают с манифестом и нет
ожидающего дрейфа управляемых файлов или изменения манифеста; любое несовпадение или дрейф падает fail-closed до
записи и требует явного проверенного процесса обновления (локальный sync или отдельный pull request обновления), но не
auto-sync. Принадлежащий проекту `.github/workflows/ci.yml` и его триггеры никогда не создаются и не управляются sync;
управляемые `.github/workflows/devbase-*.yml` и `.github/actions/devbase-setup/action.yml` никогда не редактируются
вручную. Локальный self-hosted DevBase хранит `source = "."` и разрешает `base_source` из своей локальной копии
офлайн. См. [Справочник CI](ci.md).

## Коды выхода

`0` означает успех, чистый check или соответствующую политике проверку лицензий (включая чистые пути без манифестов и
манифестов без зависимостей); ненулевой код означает провал валидации, drift, сообщение об устаревшем/неподходящем
происхождении базы или несовпадении отпечатка, конфликт, заблокировавший sync, проваленную измеренную задачу, либо
нарушения политики/`UNKNOWN`, неподдерживаемые манифесты зависимостей, пустой инвентарь зависимостей для объявляющих
манифестов, неверную конфигурацию/политику, ошибку сканера, отсутствующее предусловие `uv sync`/`cargo fetch` или другую
fail-closed ошибку. `task dev:sync -- --dry-run` не должен изменять файлы. См. [Гейты](gates.md),
[Политику лицензий](license-policy.md), [Манифест](manifest.md) и
[Управление расхождениями](../how-to/manage-drift.md).
