# Стековые профили и предпочтительные зависимости

**Язык:** [English](../../en/reference/stacks.md) | Русский

DevBase поставляет аддитивные стековые профили поверх централизованного каталога компонентов: `python` и `rust` —
расширенные пресеты из четырёх компонентов каждый, а `typescript` и `go` — необязательные профили. Legacy-профиль
`node` остаётся доступным. `core` применяется всегда, и только выбранные компоненты материализуют артефакты,
генерируемые задачи `dev:check-<profile>-<id>` и задания lefthook по компонентам. Полный каталог см. в
[Компонентах](components.md), правила уровней — в [Гейтах](gates.md).

## Выбор компонентов расширенных стеков

Выбор пресета стека эквивалентен явному выбору всех его компонентов. Отдельные компоненты можно подключать через
`components` или удалять через `exclude_components`; невыбранные компоненты не создают артефактов, задач и хуков:

```toml
[devbase]
profiles = ["core", "typescript"]
components = []
exclude_components = ["typescript.vitest"]
extensions = []
```

## Файлы в индексе

Установленный pre-commit и `task --offline dev:staged` проверяют активный индекс Git
даже при первом коммите. Если рабочая копия добавленного в индекс файла отсутствует,
проверка остановится до фильтрации путей. Восстановите файл или добавьте удаление в
индекс. При переименовании нужен только новый путь. Проверки дерева читают рабочие файлы.

Если файлы совпадают с индексом, проверки работают в каталоге проекта. При частичных
изменениях DevBase копирует видимые файлы проекта и активный индекс во временный каталог.
Содержимое и флаг исполнения из индекса получают только расходящиеся пути. Остальные
локальные правки видны. Отдельному заданию всё ещё может понадобиться удалённый файл,
например манифест пакета.

Метаданные Git остаются общими. Ссылки на игнорируемые данные могут позволять запись
в оригиналы. Даже `ruff check` может заполнить существующую игнорируемую `.ruff_cache`
через ссылку. Используйте доверенные задания, отдельные зависимости и одноразовые кеши.
Держите `TMPDIR` и постоянные журналы вне проекта. При явном `stage_fixed` Lefthook сам
прячет правки вне индекса и добавляет исправления в индекс. Для сравнения времени
сохраните одинаковые объекты в индексе и набор заданий, меняйте только байты вне индекса.

## Как сохранить правила Tombi проекта

Выберите ревизию DevBase с поддержкой `project_owned_configs`. Добавьте в Git обычный файл `tombi.toml`
в корне проекта. Объедините эти настройки с существующими в `.devbase/config.toml`:

```toml
[devbase]
profiles = ["core"]
components = ["docs.tombi"]
exclude_components = ["core.license"]

[overrides]
project_owned_configs = ["tombi.toml"]
```

В примере проект сохраняет свою лицензию. При первом подключении выполните `task dev:setup`. Если файл
гейтов уже существует, сопоставьте `docs.tombi-lint` и `docs.tombi-format` с `dev:check-docs-tombi-lint` и
`dev:check-docs-tombi-format` соответственно и включите обе задачи в `fast` и `full`.

Если DevBase уже управляет файлом, `task dev:sync` выведет `RELEASE tombi.toml` и удалит запись из манифеста,
сохранив файл без изменений. Устаревший комментарий в шапке удалите вручную. Выполните `task dev:check`
и повторите синхронизацию: ожидается `No changes`. Проверка отклонит отсутствующий файл, симлинк или каталог.
Чтобы вернуть файл под управление DevBase, уберите настройку и запустите синхронизацию. При конфликте
сравните свои правила с шаблоном перед заменой.

Поддерживается только `tombi.toml`. Обе задачи и хуки работают офлайн по правилам Tombi. Задайте исключения
прямо в файле, в том числе для управляемых файлов. `overrides.paths.tombi` влияет только на шаблон DevBase.

### Раздельные исключения для линта и форматирования

Обе проверки остаются обязательными. В собственном `tombi.toml` проекта используйте `[[overrides]]`,
чтобы отключить одну проверку для выбранных файлов. Пример сохраняет линт в импортированных Python-манифестах,
проверяет только форматирование `root.toml` и исключает манифесты Cargo и `.devbase` из обеих проверок:

```toml
[files]
exclude = [".devbase/**", "**/Cargo.toml"]

[lint.rules]
key-empty = "error"

[[overrides]]
files.include = ["vendor/**/pyproject.toml"]
format.enabled = false

[[overrides]]
files.include = ["root.toml"]
lint.enabled = false
```

Для проверки дерева запустите `task dev:check-docs-tombi-lint` и `task dev:check-docs-tombi-format`.
Локальные и удалённые задания pre-commit применяют те же правила к путям из индекса, в том числе к вложенным
файлам с `glob_matcher: doublestar`. Tombi открывает файлы по относительным путям проекта.
Обе проверки оставляют файлы без изменений.

### Проверка tool.uv по закреплённой схеме

Обычный `tombi lint --offline` может предупредить об отсутствии внешней схемы и завершиться
успешно. Чтобы даже на свежей машине обнаруживать строку `package = "invalid"` в `[tool.uv]`,
выберите `docs.tombi` и добавьте точные пути в существующую секцию `[overrides]` файла `.devbase/config.toml`:

```toml
[overrides]
tombi_uv = ["pyproject.toml", "vendor/with space/pyproject.toml"]
```

Укажите существующие обычные файлы относительно корня проекта. Повторы, маски, неоднозначные
пути, символьные ссылки и отсутствие рабочих копий приводят к ошибке. После изменения списка
выполните `task dev:sync`. По умолчанию ключ отсутствует или равен `[]`, дополнительных запусков нет.

`task --offline dev:check-docs-tombi-lint` сначала запускает обычный линт. После успеха один
дополнительный `tombi lint --offline --no-cache --error-on-warnings` проверяет приватные копии
с теми же относительными путями. Временная секция `[[schemas]]` привязывает оригинальную схему
uv 0.14.0 только к `tool.uv`. Схема и лицензия MIT входят в проверяемый runtime. Устанавливать
uv и скачивать схему не требуется. Отсутствие или порча входных файлов блокирует проверку.
Для восстановления runtime выполните `task dev:setup` с проверенной ревизией.

Дополнительный проход использует фильтры файлов и переключатели линта `[[overrides]]` корневого
`tombi.toml`. При обходе дерева действует `files.include`. Хук передаёт Tombi только пути из списка,
попавшие в staged, с обычными для явных путей правилами и содержимым из индекса. Исключения файлов
и отключение линта сохраняются. Отключение только форматирования оставляет линт активным.
Удалите конфликтующие директивы `#:schema` или `# tombi:` в выбранных файлах. Дополнительный проход
считает предупреждения ошибками. Обычные линт и форматирование сохраняют свои настройки и кеш.
Остальные внешние схемы, например Ruff и Mypy, по-прежнему зависят от доступности для обычного Tombi.

## Форматирование shell-скриптов

Можно выбрать `shell.shfmt` отдельно и сохранить отступы проекта без подключения ShellCheck. Пример для
нового проекта со своим `.editorconfig`:

```toml
[devbase]
profiles = ["core"]
components = ["shell.shfmt"]
exclude_components = ["core.editorconfig"]

[overrides]
exclude = ["**/generated/*.sh"]

[overrides.paths]
shfmt = ["vendor/**"]
```

`task dev:check-shell-shfmt` проверяет рабочие копии обычных отслеживаемых файлов `.sh` в `fast` и `full`.
Добавляйте новые скрипты через `git add`. Проверка пропускает неотслеживаемые зависимости, символьные ссылки
и файлы в каталогах `.agents`, `.git` и `.devbase`. Хук pre-commit читает изменённые скрипты из активного
индекса Git, в том числе при частичной индексации. Оба режима используют доступные в проекте настройки
EditorConfig. Проверка не записывает файлы.

Общие исключения и исключения shfmt складываются. Шаблоны задаются от корня проекта с учётом регистра.
`*`, `?` и классы символов действуют внутри одного сегмента пути. `**` соответствует нулю или нескольким
сегментам. Чтобы сузить выборку, укажите точные пути от корня проекта после `--`. Абсолютные пути и `..`
недопустимы.

Task передаёт `DEVBASE_RUNTIME` в проверку. Примеры внутреннего CLI:

```text
python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" check-shfmt -- "tools/build app.sh"
python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" check-shfmt --staged -- "tools/build app.sh"
```

Хук использует закреплённую версию до `task dev:sync`. При исключении компонента sync может
удалить ранее управляемый `.editorconfig`. Перед сменой владельца сохраните нужные настройки.

## Python: uv, ruff, ty и pytest

Профиль `python` содержит `python.ruff`, `python.ty`, `python.uv` и `python.pytest`.

| Компонент | ID проверки | Команда | Уровни | Хук |
| --- | --- | --- | --- | --- |
| `python.ruff` | `ruff-check`, `ruff-format` | `ruff check .`, `ruff format --check .` | `fast`, `full` | `python.ruff` на индексируемых файлах |
| `python.ty` | `ty` | `ty check .` | `fast`, `full` | нет |
| `python.uv` | `uv-lock` | `uv lock --check` | `fast`, `full` | `python.uv` на `pyproject.toml`/`uv.lock` |
| `python.pytest` | `pytest` | `uv run pytest` | `pre-push`, `full` | нет |

Предпочтительный стек: используйте `uv` для окружений, lockfile и запуска команд (`uv sync`, `uv lock --check`,
`uv run`), `ruff` для lint и форматирования, `ty` для проверки типов и `pytest`, когда проект добавляет тесты.
Стартовые проекты остаются только на стандартной библиотеке (`argparse`/`unittest`) без сторонних runtime-зависимостей;
подключайте `python.pytest`, только когда тестам нужен pytest. `python.uv` закрепляет `uv = "0.14.0"` (backend mise
registry, Apache-2.0 OR MIT), а `python.pytest` — `"pipx:pytest" = "9.2.0"` (backend pipx, MIT). `pytest` не входит в
`fast` и commit-хуки.

Отклонённые альтернативы с большим разрастанием инструментов: не добавляйте второй менеджер окружений или lockfile
(`Poetry`, Conda или `pip-tools`) вдобавок к `uv`, второй набор lint/format (`Black`, `isort`, `Flake8` или `Pylint`)
вдобавок к `ruff`, другую проверку типов (например `mypy` или `pyright`) вдобавок к `ty` либо второй test runner или
параллельный тестовый стек вдобавок к `pytest`. Держите один инструмент на роль: предпочитайте
`uv`/`ruff`/`ty`/`pytest`, когда они выбраны, и избегайте сторонних runtime-зависимостей для стартовых проектов на
стандартной библиотеке (`argparse`/`unittest`).

## TypeScript: один стек Oxc, tsc и Vitest на Node LTS/npm

Профиль `typescript` содержит `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` и `typescript.vitest`. Он
материализует `.oxlintrc.json` из `stacks/typescript/files/.oxlintrc.json.tmpl` и `.oxfmtrc.json` из
`stacks/typescript/files/.oxfmtrc.json.tmpl`.

| Компонент | ID проверки | Команда | Уровни | Хук |
| --- | --- | --- | --- | --- |
| `typescript.oxlint` | `oxlint` | `oxlint .` | `fast`, `full` | `typescript.oxlint` на индексируемых файлах |
| `typescript.oxfmt` | `oxfmt-format` | `oxfmt --check .` | `fast`, `full` | нет |
| `typescript.tsc` | `tsc` | `tsc --noEmit` | `fast`, `full` | нет |
| `typescript.vitest` | `vitest` | `vitest run` | `pre-push`, `full` | нет |

Node LTS `26.15.1` с npm и `package-lock.json` — закреплённый и используемый по умолчанию runtime и пакетный
менеджер. Дополнительные канонические пины: `"npm:oxlint" = "1.99.0"` (npm, MIT), `"npm:oxfmt" = "0.84.0"` (npm,
MIT), `"npm:typescript" = "7.1.2"` (npm, Apache-2.0) и `"npm:vitest" = "5.1.2"` (npm, MIT). Предпочтительный набор
зависимостей — один стек Oxc (`oxlint` плюс `oxfmt`) для lint и форматирования, `tsc --noEmit` для проверки типов и
Vitest для тестов; избегайте второго линтера, форматтера или test runner без конкретного ограничения, записанного
как отклонение проекта.

**Bun необязателен и устанавливается только пользователем.** DevBase не закрепляет Bun, не добавляет Bun в
инструменты профиля и не делает Bun runtime, пакетным менеджером, зависимостью шаблонов, хуков или проверок по
умолчанию. GitHub сообщает `NOASSERTION` для лицензии Bun и статически слинкованные компоненты LGPL, поэтому Bun не
соответствует правилу permissive allow-tier для закреплённых инструментов. Не добавляйте пин `bun` в `core/tools.toml`
или `mise.toml`. Аудит `core.license-policy` отмечает `bun.lock`, `bun.lockb` и `package.json` без lock-файла как
неподдерживаемые входы без блокировки работы. Для инвентаризации используйте npm с `package-lock.json`.

Legacy-профиль `node` (`node.oxlint`, `node.oxfmt`) сохранён без изменений. И `node`, и `typescript` материализуют
`.oxlintrc.json` и `.oxfmtrc.json`; выбор `node` вместе с `typescript`, `node.oxlint` вместе с `typescript.oxlint` или
`node.oxfmt` вместе с `typescript.oxfmt` падает fail-closed до записи с ошибкой, называющей конфликтующее назначение и
компоненты. Разрешите коллизию выбором одного профиля или исключением конфликтующего компонента через
`exclude_components`; неконфликтующие комбинации остаются допустимыми.

## Rust: rustfmt, clippy, cargo-nextest и cargo-deny bans/sources

Профиль `rust` содержит `rust.rustfmt`, `rust.clippy`, `rust.nextest` и `rust.deny`.

| Компонент | ID проверки | Команда | Уровни | Хук |
| --- | --- | --- | --- | --- |
| `rust.rustfmt` | `rustfmt` | `cargo fmt --all -- --check` | `fast`, `full` | `rust.rustfmt` на индексируемых файлах |
| `rust.clippy` | `clippy` | `cargo clippy --all-targets --all-features -- -D warnings` | `pre-push`, `full` | нет |
| `rust.nextest` | `nextest` | `cargo nextest run` | `pre-push`, `full` | нет |
| `rust.deny` | `deny` | `cargo deny --offline check bans sources` | `pre-push`, `full` | нет |

Предпочитайте `clap` для разбора аргументов и подкоманд Rust CLI вместо ручного разбора или дублирующих CLI-фреймворков.
Канонические пины: `cargo-nextest = "0.9.154"` (mise registry, MIT OR Apache-2.0) и `cargo-deny = "0.22.3"` (mise
registry, MIT OR Apache-2.0, вместе с сохранённым пином toolchain `rust = "1.100.1"`).

`rust.deny` управляет `deny.toml` из `stacks/rust/files/deny.toml.tmpl` и намеренно ограничен секциями `[bans]` и
`[sources]`: без секций `[licenses]` или `[advisories]`, без лицензионных правил и без URL базы advisories. Проверка
работает офлайн и никогда не загружает базу advisories. `core.license-policy`
(`dev:check-core-license-policy`) отдельно формирует справочный отчёт о лицензиях. Проверки bans/sources
в cargo-deny по-прежнему блокируют сборку при ошибке. Исключение `rust.deny` удаляет только эти проверки
и их артефакт. Ни `rust.nextest`, ни `rust.deny` не имеют commit-хука.

## Go: gofmt, go vet, staticcheck и govulncheck

Профиль `go` содержит `go.fmt`, `go.vet`, `go.staticcheck` и `go.govulncheck`.

| Компонент | ID проверки | Команда | Уровни | Хук |
| --- | --- | --- | --- | --- |
| `go.fmt` | `gofmt` | `files=$(gofmt -l .) && test -z "$files"` | `fast`, `full` | `go.fmt` на индексируемых `*.go` |
| `go.vet` | `vet` | `go vet ./...` | `fast`, `full` | нет |
| `go.staticcheck` | `staticcheck` | `staticcheck ./...` | `fast`, `full` | нет |
| `go.govulncheck` | `govulncheck` | `govulncheck ./...` | `full` | нет |

Команда `go.fmt` сохраняет код выхода и stderr `gofmt`. Неформатированные файлы, синтаксические ошибки Go и отсутствие
бинарника `gofmt` валят проверку, а не выдают пустой stdout за чистый результат.

Toolchain Go закреплён как `go = "1.27.5"` (mise registry, BSD-3-Clause); `gofmt` и `go vet` поставляются с Go и не
требуют отдельного пина. `staticcheck = "2026.2.2"` (mise registry, MIT) и
`"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` (backend go, BSD-3-Clause) — закреплённые инструментальные
зависимости, а не runtime-зависимости приложения.

Предпочитайте стандартную библиотеку Go и минимизируйте сторонние зависимости. Для Go CLI по умолчанию используйте
пакет стандартной библиотеки `flag`; добавляйте CLI-фреймворк только при конкретном ограничении. Хук есть только у
`go.fmt`.

`govulncheck ./...` работает только в `full`, никогда в `pre-push` или commit-хуке. По умолчанию он обращается к базе
уязвимостей Go, поэтому чистый запуск может требовать сети или локально доступной базы/кэша. Офлайн- или изолированным
средам нужны заранее заполненный кэш модулей и локальная база уязвимостей (например через опцию `-db` в `govulncheck`
или внутреннее зеркало) до запуска проверки. Недоступная база уязвимостей — это сбой, а не успешное сканирование;
вместо этого явно зафиксируйте проверенное исключение. Офлайн unit-fixtures никогда не вызывают `govulncheck` и не
требуют сетевого доступа.

## Пины, лицензии, чистая установка и офлайн-проверка

Каждый новый или сохранённый пин инструмента явно задан в `core/tools.toml` и зеркалирован в `mise.toml` с backend и
permissive/allow-tier лицензией: `uv` (mise registry, Apache-2.0 OR MIT), `pipx:pytest` (pipx, MIT), `node` (mise
registry, MIT), `npm:oxlint` (npm, MIT), `npm:oxfmt` (npm, MIT), `npm:typescript` (npm, Apache-2.0), `npm:vitest` (npm,
MIT), `cargo-nextest` (mise registry, MIT OR Apache-2.0), `cargo-deny` (mise registry, MIT OR Apache-2.0), `go` (mise
registry, BSD-3-Clause), `staticcheck` (mise registry, MIT) и `go:golang.org/x/vuln/cmd/govulncheck` (backend go,
BSD-3-Clause). Пина `bun` не существует.

Каждый выбранный пин должен чисто установиться в чистом окружении, запустить бинарник и быть записан с точными
командами, кодами выхода и длительностями в [Базовую линию](baseline.md) до того, как считается доказательством. Одни
unit-тесты не доказывают чистую установку или запуск бинарника. Офлайн-тесты стеков (`tests/test_stack_python.py`,
`tests/test_stack_typescript.py`, `tests/test_stack_rust.py`, `tests/test_stack_go.py`), общие тесты шаблонов/хуков/
офлайн-проекта и двуязычные тесты документации работают без сети и не содержат секретов. Документация стеков и
руководство в корневых README/AGENTS поддерживают английскую и русскую страницы и fenced-примеры в согласованном
состоянии.

Сообщения коммитов в DevBase и сгенерированных проектах следуют Conventional Commits 1.0.0; см. копируемый фрагмент
[commits.md](../../../templates/planning-rules/commits.md). Это по-прежнему документированное соглашение, а не новый
обязательный гейт, хук или инструмент.
