# Подключение компонентов

**Язык:** [English](../../en/how-to/adopt-components.md) | Русский

Компоненты — первичные подключаемые единицы. Профили — аддитивные пресеты, объединяющие компоненты профиля.
`core` применяется всегда.

Профили: `core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci` и `security`. Профили и
компоненты определяются централизованным каталогом foundation.

В `.devbase/config.toml`:

- выбирайте пресеты через `profiles`;
- подключайте отдельные компоненты через `components`;
- удаляйте необязательные компоненты через `exclude_components`.

## Подключение одного компонента

Добавьте компонент без выбора всего пресета. Этот пример выбирает пресет `core` и только `docs.ryl`:

```toml
[devbase]
profiles = ["core"]
components = ["docs.ryl"]
exclude_components = []
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

После `task dev:sync` материализуются только:

- артефакты core, включая `LICENSE` из `core.license`;
- сгенерированная задача `dev:check-core-license-policy` из `core.license-policy`, поставляемая pack
  `packs/licenses/`;
- `.ryl.toml`;
- сгенерированные задачи `dev:check-docs-ryl-check` и `dev:check-docs-ryl-format`;
- задания хуков `docs.ryl`.

Другие артефакты, задачи или задания хуков docs не появляются.

## Исключение компонента из пресета

Удалите необязательный компонент из выбранного пресета:

```toml
[devbase]
profiles = ["core", "docs"]
components = []
exclude_components = ["docs.tombi"]
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

Артефакты, проверки и задания хуков Tombi опускаются, остальные компоненты docs остаются.

Исключение обязательного runtime-компонента (`core.sync`, `core.taskfile`) или неизвестного компонента падает до
записи любого файла.

## Расширенные стековые компоненты и коллизии

Пресет `python` разворачивается в:

- `python.ruff`;
- `python.ty`;
- `python.uv` (`uv lock --check` плюс staged-file хук);
- `python.pytest` (`uv run pytest` в `pre-push`/`full`, без хука).

Пресет `rust` разворачивается в:

- `rust.rustfmt`;
- `rust.clippy`;
- `rust.nextest` (`cargo nextest run`);
- `rust.deny` (`cargo deny --offline check bans sources` с `deny.toml`, ограниченным `[bans]`/`[sources]`;
  `core.license-policy` отдельно сообщает о лицензиях).

Необязательный профиль `typescript` предоставляет `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` и
`typescript.vitest` на Node LTS `26.15.1` с npm как закреплённым default. Предпочитайте один стек Oxc плюс
`tsc --noEmit` и Vitest.

Bun необязателен, устанавливается пользователем и не закреплён (оговорка `NOASSERTION`/LGPL). Если в проекте
есть `bun.lock` или `bun.lockb`, аудит сообщает об ограничении охвата и не блокирует тесты и выпуск.

Необязательный профиль `go` предоставляет `go.fmt`, `go.vet`, `go.staticcheck` и только-для-`full` `go.govulncheck`.
Предпочитайте стандартную библиотеку Go и пакет `flag`. Документируйте оговорку о базе/сети `govulncheck`.

Каждый компонент отдельно выбирается через `components` и удаляется через `exclude_components`.

Legacy-профиль `node` остаётся без изменений. `node.oxlint`/`node.oxfmt` и `typescript.oxlint`/`typescript.oxfmt`
материализуют `.oxlintrc.json`/`.oxfmtrc.json`.

Выбор коллидирующих компонентов, включая `node` вместе с `typescript`, падает fail-closed до записи. Ошибка называет
назначение и компоненты. Разрешите её выбором одного профиля или исключением конфликтующего компонента. См.
[Стековые профили и предпочтительные зависимости](../reference/stacks.md) для проверок, уровней, хуков, пинов,
backend и лицензий.

Необязательный профиль `ci` содержит `ci.actionlint`, `ci.zizmor` и `ci.github`.

Обе проверки `actionlint` и `zizmor` обязательны в `fast`/`full`. Они сопоставляются в `[profile_checks]` как
`ci.actionlint`/`ci.zizmor`, закрепляют `"aqua:rhysd/actionlint" = "1.7.12"` и `"aqua:zizmorcore/zizmor" = "1.33.1"`
(MIT aqua backend) и запускают детерминированные офлайн-хуки с ограничением по файлам.

`ci.github` материализует управляемые workflow `devbase-*.yml` и action `devbase-setup`. Принадлежащий проекту
`.github/workflows/ci.yml` и его триггеры остаются вашими. Управляемые выходы никогда не редактируются вручную.
`ghalint` — только необязательная рекомендация. См. [Справочник CI](../reference/ci.md).

## Необязательный профиль security

Необязательный профиль `security` добавляет компоненты только с проверками `security.secrets` и
`security.vulnerabilities`. Он подключается явно, и один `core` его никогда не выбирает. Выберите пресет или
отдельные компоненты явно:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = []
```

После `task dev:sync` создаются только две задачи:

- `dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`);
- `dev:check-security-vulnerabilities`
  (`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`).

Обе работают только в `full`, не в `fast`/`pre-push`. Они сопоставляются в `[profile_checks]` как `security.secrets` и
`security.vulnerabilities` и должны присутствовать в `full`.

Они не добавляют артефактов, хуков или дублирующего хука секретов. Существующий staged-хук `secret-scan` в
`core.prek` остаётся единственным хуком секретов.

`security.vulnerabilities` требует заранее подготовленный офлайн-кэш Trivy. Задайте `TRIVY_CACHE_DIR` и выполните
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` на отдельном онлайн-шаге настройки. Проверка падает
fail-closed при отсутствии базы или кэша.

Исключите один компонент, чтобы удалить только его задачу и требование гейта:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = ["security.secrets"]
```

Справочный аудит `core.license-policy` независим от блокирующих проверок безопасности. Эти проверки не
запускают лицензионное сканирование (`--scanners license` запрещён), не вызывают license pack и не добавляют новые
пины инструментов. См. [Справочник security](../reference/security.md).

## Существующая лицензия и компоненты политики лицензий

Пресет `core` включает два необязательных лицензионных компонента из отдельного pack `packs/licenses/`.

`core.license` — лёгкий MIT `LICENSE` только с артефактом. Он использует `[license] copyright_holder` и
`copyright_year` через универсальные плейсхолдеры `@@CONFIG:<path>@@`. Поле `spdx` не требуется и не валидируется.

`core.license-policy` запускает офлайн-проверку лицензий зависимостей. Она генерирует `dev:check-core-license-policy`
только в `pre-push`/`full`, без хука `pre-commit`.

Проект с собственной лицензией `LICENSE` может сохранить её через исключение `core.license`. Тогда `[license]`
holder/year можно опустить, и sync не сообщает о конфликте `LICENSE`:

```toml
[devbase]
profiles = ["core"]
components = []
exclude_components = ["core.license"]
extensions = []
```

Если `LICENSE` неуправляем, а `core.license` остаётся выбранным, sync сообщает `CONFLICT LICENSE` и никогда его не
перезаписывает. Оставьте файл через исключение выше или явно выполните `task dev:sync -- --resolve overwrite` для
принятия MIT.

Исключение `core.license-policy` убирает задачу, требование пака и сопоставление в гейтах. Сохраните задачу,
чтобы видеть пробелы в охвате. При отсутствии Trivy аудит предупредит о неполноте данных. Если выбрана
проверка уязвимостей через Trivy, отсутствие инструмента по-прежнему приводит к ошибке этой проверки.

См. [Переход на аудит лицензий](choose-license-policy.md) и
[Справочник по аудиту лицензий](../reference/license-policy.md).

## Base source и воспроизводимость

Потребители подключают DevBase через удалённые include GitHub:

- корневой `taskfile.yml` включает
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` с `flatten: true`;
- если нет `.pre-commit-config.yaml`, sync создаст файл проекта с локальными заданиями prek. Обновляйте
  его при смене компонентов. Если исключить `core.prek`, независимые хуки и закреплённый prek сохранятся.
- `task dev:setup` временно получает выбранный ref перед sync.

Локальная копия DevBase, символическая ссылка или путь `source` не требуются. Ref по умолчанию — `main`; теги релиза
становятся обычной формой после релиза, а полный commit SHA необязателен.

Удалённое подключение опускает `source` в `.devbase/config.toml`. Локальный self-hosted DevBase хранит
`source = "."`. `--devbase DIR` или `DEVBASE_SOURCE` переопределяет базу для CI, тестов и разработки DevBase.

После `task dev:sync` `.devbase/manifest.json` использует `schema_version = 3`. Он записывает
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-char lowercase commit SHA>" }`
вместе с `base_fingerprint` и диагностическим `base_revision`.

Sync сохраняет короткие списки идентификаторов в одну строку с настройками Oxfmt по умолчанию:
ширина 100 символов и отступ в два пробела. Проверьте изменение формата при следующем явном sync.
Команда `oxfmt --check .devbase/manifest.json` проверяет файл без перезаписи.

Тег может разрешиться в полный commit при sync. Записывается только разрешённый commit; движущиеся ссылки никогда не
хранятся. SHA-256 репозитории используют полный 64-символьный commit SHA в нижнем регистре. Локальный self-hosted
DevBase хранит `source = "."` и разрешает `base_source` из локальной копии.

Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` считаются устаревшими и требуют явного
`task dev:sync` для обновления. Неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к манифесту
и версии.

`task --offline dev:check` пересчитывает `base_fingerprint`, состав проверок и ожидаемые файлы по проверенным
данным. Обновления `main` применяет только `task dev:sync`. При расхождениях проверка завершается ошибкой.

Явный `task dev:sync` — проверенный процесс обновления, записывающий обновлённые управляемые файлы и происхождение.
Закреплённый CI sync (`--devbase` без удалённой семантики) падает fail-closed до записи при несовпадении или дрейфе и
требует чистого no-op. Офлайн-проверка только по манифесту отклоняется, потому что не может обнаружить дрейф базы или
пересчитать отпечаток.

Компонент `ci.github` необязательного профиля `ci` материализует `.github/actions/devbase-setup/action.yml`.

Action разрешает канонический публичный HTTPS `base_source.url` без токена. Он делает checkout точного полного
`base_source.commit` в каталог cache/temp с ключом из URL и commit, проверяет commit и передаёт
`--devbase <checkout>` в `dev:check` и `dev:sync`.

Закреплённый CI `sync` печатает ровно `No changes` либо падает fail-closed до записи при несовпадении commit или
отпечатка либо при дрейфе. Несовпадение требует явного проверенного процесса обновления, а не auto-sync. Sync никогда
не записывает принадлежащий проекту `.github/workflows/ci.yml`.

`task dev:setup` настраивает новый проект, а в существующем клоне восстанавливает `base_source.commit`.
Эта команда устанавливает офлайн-хук Git. Закреплённую версию обновляет только `task dev:sync`.
Движок использует проверенные локальные файлы и сам не загружает `base_source`.
CI задаёт `DEVBASE_SOURCE` и `DEVBASE_TASKFILE` до запуска Task.

## Кеш Task и контрольные суммы

Запускайте процессы Task с общим кешем Git include по очереди. В Task 3.55.0 при одновременной
загрузке даже `task --list-all` может сообщить об отсутствии файлов кеша или `not a git repository`.
Дождитесь завершения остальных процессов и повторите каждую упавшую команду. Блокировка внутри
задачи DevBase сработала бы слишком поздно.

Поле `checksum` рядом с `flatten: true` закрепляет SHA-256 только для `remote/taskfile.yml`; задайте один
YAML anchor в `vars.DEVBASE_TASKFILE_SHA256` и используйте `checksum: *alias` (Task 3.55.0 не шаблонизирует
`checksum`). Для движущегося ref применение требует явный `--target-commit`. SHA в URL должен совпадать с целью.
При `ref=main` остальные файлы репозитория продолжают обновляться. Если файл изменился, Task отклонит
include ещё до запуска `dev:check` или `dev:sync`. Проверьте содержимое файла в выбранном коммите,
вычислите `sha256sum remote/taskfile.yml` для этих же байтов и явно обновите контрольную сумму в проекте.
Не копируйте неожиданное значение из сообщения об ошибке без проверки.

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
Для гейта при каждой отправке задайте `stages: [pre-push]`, `always_run: true` и `pass_filenames: false`.
До установки добавьте `pre-push` в `default_install_hook_types`. Линт файлов из индекса выполняйте независимо от Task.

## Рекомендации по OpenSpec verify

Принятые проекты копируют рекомендательный процесс OpenSpec verify в собственный `AGENTS.md` и завершение OpenSpec.
Запускайте `openspec-verify-change` (`opsx verify`) перед архивацией, исправляйте CRITICAL-находки и записывайте
результат.

Он рекомендателен, а не обязательный гейт или шаг CI. `task full` и `openspec validate --all` остаются обязательными.
Если skill отсутствует, включите его через `openspec config profile` и `openspec update`.

Sync не управляет `AGENTS.md`, документацией или `openspec/config.yaml`. Копируйте фрагменты из
`templates/planning-rules/` и см. [Управление](../explanation/governance.md).

## Пресеты и валидация

Выбор пресета профиля эквивалентен выбору всех его компонентов:

- `core`: `core.sync`, `core.taskfile`, `core.prek`, `core.editorconfig`, `core.license` и `core.license-policy`;
- `docs`: `docs.ryl`, `docs.tombi`, `docs.markdownlint` и `docs.mdformat`;
- `shell`: `shell.shellcheck` и `shell.shfmt`;
- `python`: `python.ruff`, `python.ty`, `python.uv` и `python.pytest`;
- `rust`: `rust.rustfmt`, `rust.clippy`, `rust.nextest` и `rust.deny`;
- `node`: только `node.oxlint` и `node.oxfmt`, с `oxfmt` как обязательным форматтером;
- `typescript`: `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` и `typescript.vitest`;
- `go`: `go.fmt`, `go.vet`, `go.staticcheck` и `go.govulncheck`;
- `ci`: `ci.actionlint`, `ci.zizmor` и `ci.github`;
- необязательный `security`: компоненты только с проверками `security.secrets` и `security.vulnerabilities` (явно,
  проверки только в `full`).

Каждая обязательная проверка выбранного компонента должна быть сопоставлена в `[profile_checks]` в
`.devbase/gates.toml`. Сюда входят `"core.license-policy" = "dev:check-core-license-policy"` в `pre-push`/`full` и
каждая выбранная стековая проверка в `full`.

См. [Справочник по гейтам](../reference/gates.md), [Справочник по компонентам](../reference/components.md),
[Стековые профили и предпочтительные зависимости](../reference/stacks.md), [Справочник security](../reference/security.md)
и [Справочник CI](../reference/ci.md).
