# Стековые профили и предпочтительные зависимости

**Язык:** [English](../../en/reference/stacks.md) | Русский

DevBase поставляет аддитивные стековые профили поверх централизованного каталога компонентов: `python` и `rust` —
расширенные пресеты из четырёх компонентов каждый, а `typescript` и `go` — необязательные профили. Legacy-профиль
`node` остаётся доступным. С `DEVBASE_PRESETS` набор `core` необязателен. Только выбранные компоненты дают артефакты,
генерируемые задачи `dev:check-<profile>-<id>` и задания prek по компонентам. Полный каталог см. в
[Компонентах](components.md), правила уровней — в [Гейтах](gates.md).

## Выбор компонентов стека

Корневой [Taskfile](config.md) задаёт профили и отдельные компоненты. Пресет включает все
свои компоненты до применения исключений. Проверки доступны напрямую. Распределение по уровням
на этой странице относится только к `core.gates`. Пример исключает Vitest.

```yaml
vars:
  DEVBASE_PROFILES: [core, typescript]
  DEVBASE_EXCLUDE_COMPONENTS: [typescript.vitest]
```

## Файлы в индексе

Git запускает prek с файлом проекта `.pre-commit-config.yaml`. Штатные фильтры выбирают файлы из индекса.
Локальные задания работают офлайн с подготовленными инструментами. Если нужного инструмента нет,
соответствующая проверка завершится ошибкой. Для обычного линта из индекса не нужны подключение Task,
движок DevBase или кеш хуков. Для гейта проекта, вызывающего Task перед отправкой, нужен офлайн-кеш Task.

Для обычных текстовых файлов prek временно скрывает правки вне индекса и восстанавливает их после
успеха или ошибки. Для параллельных правок используйте отдельные рабочие деревья. После прерывания
проверьте локальные изменения. У DevBase нет собственного механизма снимков и восстановления.
Проверки дерева читают рабочие копии.

## Как сохранить правила Tombi проекта

С выбранным `docs.tombi` исключите обычный файл `tombi.toml` в корне из явных обновлений
через `project_owned_configs`. Это единственный поддерживаемый путь. Отсутствие файла
или ссылка приводят к ошибке. Проверки рабочего дерева и индекса используют правила проекта.
Уберите параметр для возврата к обновлению с защитой через Git. Добавьте настройки в Taskfile.

```yaml
vars:
  DEVBASE_COMPONENTS: [docs.tombi]
  DEVBASE_OVERRIDES:
    map:
      project_owned_configs: [tombi.toml]
```

### Раздельные исключения для линта и форматирования

Обе проверки остаются обязательными. В собственном `tombi.toml` проекта используйте `[[overrides]]`,
чтобы отключить одну проверку для выбранных файлов. Пример сохраняет линт в импортированных Python-манифестах,
проверяет только форматирование `root.toml` и исключает манифесты Cargo из обеих проверок:

```toml
[files]
exclude = ["**/Cargo.toml"]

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
Задания pre-commit передают Tombi относительные пути подходящих файлов в корне проекта и подкаталогах.
Для файлов из индекса действуют те же исключения.
Обе проверки оставляют файлы без изменений.

### Проверка tool.uv по закреплённой схеме

Чтобы проверять `tool.uv` даже при отсутствии внешней схемы, выберите `docs.tombi` и укажите
точные пути от корня проекта. Поддерживаются существующие обычные файлы `pyproject.toml`.
Чтобы отключить дополнительную проверку, уберите список или задайте `[]`.

```yaml
vars:
  DEVBASE_OVERRIDES:
    map:
      tombi_uv: [pyproject.toml, 'vendor/with space/pyproject.toml']
```

`task --offline dev:check-docs-tombi-lint` сначала запускает обычный линт. После успеха один
дополнительный `tombi lint --offline --no-cache --error-on-warnings` проверяет приватные копии
с теми же относительными путями. Временная секция `[[schemas]]` привязывает оригинальную схему
uv 0.14.0 только к `tool.uv`. Схема и лицензия MIT входят в проверяемый runtime. Устанавливать
uv и скачивать схему не требуется. Отсутствие или порча входных файлов блокирует проверку.
Для восстановления runtime выполните `task dev:setup` с проверенной ревизией.

Дополнительный проход использует фильтры файлов и переключатели линта `[[overrides]]` корневого
`tombi.toml`. При обходе дерева действует `files.include`. Дополнительная проверка схемы входит только
в `fast` и `full`. В хуках выполняются лишь обычные линт и форматирование Tombi. Исключения файлов
и отключение линта сохраняются. Отключение только форматирования оставляет линт активным.
Удалите конфликтующие директивы `#:schema` или `# tombi:` в выбранных файлах. Дополнительный проход
считает предупреждения ошибками. Обычные линт и форматирование сохраняют свои настройки и кеш.
Остальные внешние схемы, например Ruff и Mypy, по-прежнему зависят от доступности для обычного Tombi.

## Форматирование shell-скриптов

Если в проекте уже есть `.editorconfig`, такой фрагмент Taskfile сохранит его настройки.
Объедините его с [проверенным include и другими параметрами](config.md).

```yaml
vars:
  DEVBASE_COMPONENTS: [shell.shfmt]
  DEVBASE_EXCLUDE_COMPONENTS: [core.editorconfig]
  DEVBASE_OVERRIDES:
    map:
      exclude: ['**/generated/*.sh']
      paths:
        shfmt: ['vendor/**']
```

`task --offline dev:check-shell-shfmt` проверяет по одному разу рабочие копии обычных отслеживаемых
файлов `.sh`. Он пропускает символьные ссылки, неотслеживаемые зависимости, `.git` и `.agents`.
Общие шаблоны и шаблоны shfmt складываются. Задайте пути от корня проекта с учётом регистра.
`*`, `?` и классы символов действуют внутри сегмента, `**` соответствует нулю или нескольким сегментам.
Явные пути могут только сузить список. После изменения правил проверьте выражение `exclude`
в хуке. Хук передаёт подходящие файлы из индекса напрямую в shfmt. Обе проверки используют
EditorConfig и сохраняют файлы без изменений.

## Python: uv, ruff, ty и pytest

Профиль `python` содержит `python.ruff`, `python.ty`, `python.uv` и `python.pytest`.

| Компонент | ID проверки | Команда | Уровни | Хук |
| --- | --- | --- | --- | --- |
| `python.ruff` | `ruff-check`, `ruff-format` | `ruff check .`, `ruff format --check .` | `fast`, `full` | `python.ruff` на индексируемых файлах |
| `python.ty` | `ty` | `ty check .` | `fast`, `full` | нет |
| `python.uv` | `uv-lock` | `uv lock --check` | `fast`, `full` | `python.uv` на `pyproject.toml`/`uv.lock` |
| `python.pytest` | `pytest` | `uv run pytest` | `pre-push`, `full` | нет |

Используйте `uv` для окружений, фиксации версий и запуска команд (`uv sync`, `uv lock --check`, `uv run`),
`ruff` для линтинга и форматирования, `ty` для проверки типов и `pytest` для тестов. Шаблон Python включает
`python.pytest`. В DevBase и шаблоне команда `uv sync --locked` устанавливает pytest 9.2.0 и pytest-xdist 3.9.0
из `uv.lock` только для разработки. CLI на `argparse` использует стандартную библиотеку. Для параллельного запуска
выполните `task test`, для последовательной отладки — `uv run --locked --offline pytest -n 0`.
В `fast` и хуках коммита тесты не запускаются.

Mise поставляет `uv = "0.14.0"` (Apache-2.0 OR MIT). Отдельная версия `"pipx:pytest" = "9.2.0"` (MIT)
остаётся доступна другим проектам. Выбор компонента `python.pytest` сохраняет настройки pytest проекта.

Отклонённые альтернативы с большим разрастанием инструментов: не добавляйте второй менеджер окружений или lockfile
(`Poetry`, Conda или `pip-tools`) вдобавок к `uv`, второй набор lint/format (`Black`, `isort`, `Flake8` или `Pylint`)
вдобавок к `ruff`, другую проверку типов (например `mypy` или `pyright`) вдобавок к `ty` либо второй test runner
вдобавок к `pytest`. Предпочитайте `uv`/`ruff`/`ty`/`pytest` и избегайте сторонних runtime-зависимостей для CLI.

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
`DEVBASE_EXCLUDE_COMPONENTS`; неконфликтующие комбинации остаются допустимыми.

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

Каталог `core/tools.toml` содержит инструменты для `mise.toml`. Проверяйте способ установки и
лицензию permissive/allow-tier: `uv` (mise registry, Apache-2.0 OR MIT), `pipx:pytest` (pipx, MIT), `node` (mise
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
