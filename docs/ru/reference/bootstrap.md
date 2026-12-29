# Шаблоны bootstrap

**Язык:** [English](../../en/reference/bootstrap.md) | Русский

Необязательный пакет bootstrap рендерит скелет нового проекта и один стековый шаблон из локальной копии DevBase.

`scripts/bootstrap.py` — CLI на стандартной библиотеке Python 3.12+. Он работает офлайн, не обращается к сети и
записывает только запланированные файлы проекта.

Сначала отрендерите скелет, затем запустите `task dev:setup` в созданном проекте, чтобы материализовать управляемые
файлы DevBase. Созданные проекты используют удалённые include из GitHub. Им не нужна локальная копия DevBase,
символическая ссылка или путь `source`.

## CLI рендерера

`list` динамически обнаруживает каталоги шаблонов в `templates/bootstrap/` в отсортированном порядке. Он пропускает
`_common` и скрытые каталоги.

Имена шаблонов никогда не захардкожены. Будущий каталог шаблона, добавленный отдельным изменением, появится в списке
и сможет рендериться без правки рендерера.

```text
python3 scripts/bootstrap.py list
python3 scripts/bootstrap.py render TEMPLATE --project NAME --holder HOLDER --year YEAR --output DIR [--force]
```

`render TEMPLATE` сначала собирает `_common`, затем накладывает выбранное дерево шаблона. Файлы шаблона
переопределяют одноимённые общие файлы.

Рендерер принимает:

- `@@PROJECT_NAME@@`;
- `@@COPYRIGHT_HOLDER@@`;
- `@@COPYRIGHT_YEAR@@`;
- необязательный `@@DEVBASE_SOURCE@@` для своих шаблонов через `--devbase-source`.

Для генерации не нужен путь к локальной копии. `task dev:setup` устанавливает офлайн-хук Git.

Текстовые шаблоны подставляются как UTF-8. Суффикс `.tmpl` снимается с имён назначений. Бинарные файлы проходят без
изменений.

### Валидация входных значений

Валидация входных значений завершается ошибкой до любой записи:

- Все четыре значения должны быть непустыми однострочными строками без управляющих символов.
- `--project` должен соответствовать `[A-Za-z0-9][A-Za-z0-9._-]*`.
- `--year` должен состоять из четырёх цифр.
- `--holder` не должен содержать двойные кавычки и обратные слэши. Это сохраняет валидность
  отрендеренных TOML и JSON.
- Неизвестные или неразрешённые токены `@@...@@` приводят к ошибке с именем токена.

### Сбор шаблона и вывод

Сбор шаблона отклоняет:

- абсолютные назначения;
- компоненты пути `..`;
- обратные слэши;
- символические ссылки;
- дублирующиеся назначения.

Дерево шаблона не должно определять `AGENTS.md`, потому что рендерер составляет его из шаблонов агентов. Рендеринг
также отклоняет существующий выходной путь, не являющийся каталогом.

Существующие запланированные назначения считаются конфликтами и прерывают работу до создания или изменения любого
файла. По умолчанию перезапись не выполняется.

Явный `--force` перезаписывает только запланированные назначения. Он сохраняет посторонние файлы, создаёт
недостающие родительские каталоги и никогда не удаляет файлы проекта.

## Общий скелет

`templates/bootstrap/_common/` содержит общий проектный скелет, который рендерится в каждый шаблон.

### `.devbase/config.toml`

- Выбирает профили `["core", "ci"]` плюс стековый профиль.
- Опускает `source` для удалённого подключения. Локальная копия DevBase не требуется.
- Записывает `[license] copyright_holder` и `copyright_year` без поля `spdx`. Поле `spdx` не требуется и не
  валидируется.
- Не добавляет устаревшие списки или исключения политики.
- Оставляет `[overrides]` универсальными.

### `.devbase/gates.toml`

Сопоставления:

- `core.sync-check` с `devbase-check`;
- `core.prek-validate` с `prek-validate`;
- `core.license-policy` с `dev:check-core-license-policy`;
- `ci.actionlint` с `dev:check-ci-actionlint`;
- `ci.zizmor` с `dev:check-ci-zizmor`.

Уровни:

- `test` остаётся в `required`/`pre-push`/`full`.
- Задача политики лицензий остаётся только в `required`/`pre-push`/`full` и никогда не появляется в `fast`.
- Обе CI-проверки остаются в `required`/`fast`/`pre-push`/`full`.
- Каждое сопоставление есть в `full`.

### `taskfile.yml`

- Подключает `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` с `flatten: true`.
- Задаёт согласованные обёртки `fast`, `pre-push` и `full`.
- Оставляет `full` обязательным гейтом перед слиянием.

Запускайте `task dev:setup` в новом проекте. Ref по умолчанию — `main`. Теги релиза становятся обычной формой после
релиза. Полный commit SHA необязателен.

### `.pre-commit-config.yaml`

- При первой синхронизации проект получает этот файл с выбранными офлайн-заданиями prek.
- Только `task dev:setup` устанавливает хуки. До установки проверьте действующие скрипты.
- CI задаёт `DEVBASE_TASKFILE` для локального подключения и не устанавливает хуки.
- Хуки коммита детерминированы, ограничены файлами и не содержат генеративного ревью.

### `mise.toml`

`mise.toml` закрепляет только permissive-инструменты core и ci:

- `task = "3.55.0"`;
- `"aqua:j178/prek" = "0.6.2"`;
- `python = "3.15.3"`;
- `gitleaks = "8.30.1"`;
- `trivy = "0.77.0"`;
- `"aqua:jqlang/jq" = "1.8.2"`;
- `"aqua:rhysd/actionlint" = "1.7.12"`;
- `"aqua:zizmorcore/zizmor" = "1.33.1"`.

Пина `bun` не существует.

### `.github/workflows/ci.yml`

`.github/workflows/ci.yml` — принадлежащий проекту вызыватель локально синхронизированных управляемых переиспользуемых
workflows:

- `devbase-fast.yml`;
- `devbase-pre-push.yml`;
- `devbase-full.yml`.

Вызыватель запускается на pull request, push в `main` и `workflow_dispatch`. Он использует минимальные разрешения
`contents: read` и ссылается только на локальные workflows. Он содержит комментарий
`# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support`. Он не использует `write-all` или
незакреплённые удалённые action.

Sync материализует управляемые workflows и составной setup action из компонента `ci.github`. Он никогда не пишет и
не управляет этим вызывателем. Вызыватель не запускает security- или docs-site-workflows.

### Начальная документация и журнал изменений

`docs/en/README.md` и `docs/ru/README.md` — двуязычные начальные документы. Они содержат взаимные ссылки переключения
языка, правило Conventional Commits 1.0.0 и руководство по ведению журнала изменений.

`CHANGELOG.md`, `changelog/en.md` и `changelog/ru.md` образуют начальный мультиязычный журнал изменений:

- корневой `CHANGELOG.md` служит выбором языка со ссылками на оба локализованных файла;
- каждый локализованный файл содержит ссылки переключения языка и секции в стиле Keep a Changelog
  `[Unreleased]`/`Added`;
- новые локали добавляют `changelog/<locale>.md` со ссылками переключения языка и записью в выборе языка.

### Переопределения стековых шаблонов

Стековые шаблоны переопределяют `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` и `mise.toml`.

Они выбирают свои профили и добавляют проверки стека в их заявленные уровни. Они сохраняют сопоставления выбранного
core и, где выбран, ci. Они также сохраняют обязательные CI-проверки, размещение политики лицензий и обязательный гейт
`full`.

`core.license-policy` работает только в `pre-push` и `full`, никогда в `fast`, без хука `pre-commit`. Устаревшие
security-проверки и декларативные манифесты профилей не генерируются.

## Композиция агентов

`AGENTS.md` никогда не является файлом шаблона. Рендерер читает обязательный `templates/agents/core.md`.

Он определяет агента стека из необязательных метаданных `.bootstrap.toml` (`schema_version = 1` и
`agent = "<stem>"`). Если метаданных нет, он использует `templates/agents/<template>.md`.

`.bootstrap.toml` никогда не материализуется в отрендеренный проект. Следующие случаи завершаются ошибкой:

- неизвестные ключи;
- неподдерживаемые версии схемы;
- объявленный агент без `templates/agents/<stem>.md`.

Рендерер подставляет поддерживаемые плейсхолдеры и соединяет непустые секции пустой строкой. Он сохраняет H1 из
core и детерминированно понижает H1 в необязательной секции стека до H2. Setext-заголовки H1 также понижаются.
Отрендеренный `AGENTS.md` содержит ровно один H1 верхнего уровня.

Отсутствие файла агента стека по умолчанию даёт только правила core. Деревья шаблонов, определяющие `AGENTS.md`,
завершаются ошибкой.

Правила core охватывают:

- процесс OpenSpec, owned paths и поля планирования;
- английские артефакты и отсутствие секретов;
- обязательный `full`;
- офлайн-детерминированные хуки без генеративного ревью;
- `core.license-policy`;
- удалённые include и владение управляемыми файлами в `dev:setup`/`dev:sync`/`dev:check` без обязательной локальной
  копии DevBase;
- границы файлов проекта;
- Conventional Commits 1.0.0 и ведение мультиязычного журнала изменений.

Агенты стеков добавляют рекомендации стека, не ослабляя гейты, правило коммитов и правило журнала изменений.

## Унаследованное правило Conventional Commits 1.0.0

Каждый будущий коммит в DevBase и в проектах, созданных или запущенных через DevBase, следует Conventional Commits
1.0.0 с `<type>[optional scope]: <description>`.

Детали правила:

- Тип — один из `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` или `revert`.
- Область необязательна.
- Описание — краткое описание в повелительном наклонении на английском языке (English imperative description).
- Тело и футер необязательны.
- Ломающие изменения помечаются `!` и/или футером `BREAKING CHANGE:`.
- Секреты в сообщениях коммитов запрещены.
- Правило гласит: история не переписывается.

Созданные проекты наследуют правило через составной `AGENTS.md` из `templates/agents/core.md`. Они отражают его в
`README.md`, `docs/en/README.md` и `docs/ru/README.md`.

Это только задокументированное соглашение. Оно не добавляет commitlint, новый обязательный гейт, CI-проверку, хук,
инструмент или автоматизацию коммитов. Коммиты создаются только по явной команде оператора.

Корневые `AGENTS.md`, root docs и `templates/planning-rules/**` (включая `templates/planning-rules/commits.md`)
DevBase принадлежат отдельному изменению `conventional-commits` и в bootstrap не редактируются.

## Унаследованное правило мультиязычного журнала изменений

Каждый отрендеренный проект получает `CHANGELOG.md`, `changelog/en.md` и `changelog/ru.md` со ссылками выбора и
переключения языка и начальными записями `[Unreleased]`. Его составленный `AGENTS.md` содержит правило core об их
ведении.

Видимые пользователю изменения используют:

- секции в стиле Keep a Changelog: `Unreleased`, версия/дата при релизе, `Added`, `Changed`, `Fixed`, `Removed` и
  `Security`;
- краткие написанные вручную записи.

Новые локали добавляют `changelog/<locale>.md` со ссылками переключения языка.

Каноническое правило находится в
[`templates/planning-rules/changelog.md`](../../../templates/planning-rules/changelog.md). Сообщения коммитов следуют
Conventional Commits 1.0.0. Записи журнала никогда не генерируются автоматически и не добавляют генератор,
инструмент, хук, задачу, CI-проверку или новый обязательный гейт. Sync не управляет `CHANGELOG.md` и `changelog/`.

## Шаблоны

Пакет bootstrap владеет рендерером, общим скелетом и базовыми стековыми шаблонами (`python`, `typescript`, `rust`,
`go`). Отдельные изменения `docs-site` и `tauri-rust-gui` добавляют необязательные деревья шаблонов и дополняют эти
страницы документации.

Четыре базовых стековых шаблона выбирают `core`, `ci` и свой профиль. `tauri-rust-gui` выбирает `core`, `ci`, `rust`
и `typescript`. `docs-site` выбирает `core`, `docs` и `ci`.

Каждый шаблон сохраняет сопоставления выбранных `core` и `ci`, обязательные CI-проверки, гейт `full` и размещение
политики лицензий только в `pre-push`/`full`.

### Python

Шаблон Python выбирает `profiles = ["core", "ci", "python"]`, включая `python.pytest`.
Для CLI на `argparse` в `src/app/` достаточно стандартной библиотеки.
Файлы `pyproject.toml` и `uv.lock` принадлежат проекту. В группу зависимостей для разработки входят pytest 9.2.0
и pytest-xdist 3.9.0. Mise закрепляет `ruff = "0.17.8"`, `ty = "1.5.0"` и `uv = "0.14.0"`.

Перед первой проверкой выполните `uv sync --locked`. Во все три уровня входят `python.ruff-check`,
`python.ruff-format`, `python.ty` и `python.uv-lock`. Уровни `pre-push` и `full` также запускают тесты по одному
разу. Команда `task test` вызывает `dev:check-python-pytest`, чтобы параллельно запустить два теста приветствия из
`tests/` без сети. Для отладки используйте `uv run --locked --offline pytest -n 0`.
В существующих проектах по-прежнему можно исключить pytest через `exclude_components`.

### TypeScript

`typescript` выбирает `profiles = ["core", "ci", "typescript"]`.

Node LTS `26.15.1` с `npm` — закреплённый runtime и пакетный менеджер по умолчанию. `package.json` заявляет:

- `engines.node = "26.15.1"`;
- диапазон npm;
- строгий `tsconfig.json`;
- `src/index.ts` и Vitest `tests/index.test.ts`;
- скрипты для `oxlint .`, `oxfmt .`, `oxfmt --check .`, `tsc --noEmit`, `vitest run` и `tsc -p tsconfig.json`.

Точные devDependencies совпадают с пинами DevBase: `oxfmt = "0.84.0"`, `oxlint = "1.99.0"`, `typescript = "7.1.2"`
и `vitest = "5.1.2"`. Runtime-зависимости не добавляются.

Mise закрепляет Node и четыре npm-инструмента. Шаблон не содержит ключа `bun`, Bun-скрипта, `bun.lock`,
`bun.lockb`, `package-lock.json` или `node_modules`.

Гейты сопоставляют `typescript.oxlint`, `typescript.oxfmt-format` и `typescript.tsc` в `fast`/`pre-push`/`full`.
`typescript.vitest` сопоставляется в `pre-push`/`full`. `task test` запускает `npm test`.

Bun необязателен и устанавливается только пользователем, никогда не используется по умолчанию и не закреплён. GitHub
сообщает `NOASSERTION` и статически слинкованные компоненты LGPL, что выходит за пределы правила permissive-only.

Аудит сообщает о неполном охвате для `bun.lock`, `bun.lockb` и `package.json` без lock-файла.
Создайте `package-lock.json` командой `npm install` для инвентаризации npm.

### Rust

`rust` выбирает `profiles = ["core", "ci", "rust"]`.

Шаблон предоставляет:

- бинарный пакет Cargo с `clap = { version = "4.6.10", features = ["derive"] }` (MIT OR Apache-2.0);
- рекомендации по `anyhow`/`thiserror`/`serde`;
- `src/main.rs` и `src/lib.rs` с unit-тестами;
- интеграционный тест `tests/cli.rs`;
- проектный `.config/nextest.toml`, README и инструкции агента.

`deny.toml` побайтно идентичен управляемому шаблону стека Rust. Он ограничен `[bans]` и `[sources]` без секций
`[licenses]` или `[advisories]`.

`cargo-deny` запускает `cargo deny --offline check bans sources` и сохраняет блокирующие ошибки.
Задача `core.license-policy` формирует отдельный справочный отчёт.

Гейты сопоставляют `rust.rustfmt` в `fast`/`pre-push`/`full`. `rust.clippy`, `rust.nextest` и `rust.deny`
сопоставляются в `pre-push`/`full`. `task test` запускает `cargo nextest run`.

Mise закрепляет `rust = "1.100.1"`, `cargo-nextest = "0.9.154"` и `cargo-deny = "0.22.3"`. `cargo fetch --locked`
наполняет локальный кэш для офлайн-команд Cargo. Охват лицензий при этом может оставаться неполным.

### Go

`go` выбирает `profiles = ["core", "ci", "go"]`.

Шаблон предоставляет:

- `go.mod` с модулем `example.com/@@PROJECT_NAME@@` и `go 1.27.5` без блока `require`;
- тонкий `cmd/app/main.go`;
- CLI-поведение на стандартном `flag` в `internal/app/`;
- тесты на `testing` в `internal/app/app_test.go`.

Предпочитайте стандартную библиотеку и избегайте сторонних CLI-фреймворков без записанной причины.

Гейты сопоставляют `go.gofmt`, `go.vet` и `go.staticcheck` в `fast`/`pre-push`/`full`. `go.govulncheck`
сопоставляется только в `full`. `task test` запускает `go test ./...`.

Mise закрепляет `go = "1.27.5"`, `staticcheck = "2026.2.2"` и
`"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`.

Инструменты: `gofmt -l .`/`gofmt -w .`, `go vet ./...`, `staticcheck ./...` и `govulncheck ./...`.

`govulncheck` запускается только в `full` и требует базы уязвимостей Go. Офлайн-средам нужны заранее заполненный кэш
модулей и локальная база уязвимостей через `-db` или внутреннее зеркало. Недоступная база уязвимостей — это сбой, а не
успешное сканирование.

`core.license-policy` читает метаданные `go.mod`/`go.sum` офлайн.

### Tauri 2 Rust GUI

`tauri-rust-gui` — стартовый шаблон Rust GUI по умолчанию. Tauri 2 — оболочка рабочего стола и стек Rust GUI по
умолчанию. Electron не включается ни в одну зависимость, файл, скрипт или конфигурацию.

Rune — только будущий стек, который стоит пересмотреть позже. В шаблоне и отрендеренном проекте нет реализации Rune:
ни крейтов, ни файлов, ни скриптов, ни зависимостей.

Его метаданные `.bootstrap.toml` объявляют `schema_version = 1` и `agent = "rust"`. `AGENTS.md` составляется из
`templates/agents/core.md` и `templates/agents/rust.md`. Отдельного агента Tauri нет. H1 из core остаётся
единственным H1 верхнего уровня, а H1 из Rust понижается до H2. Conventional Commits 1.0.0 наследуется через
правила core.

#### Конфигурация и CI

`tauri-rust-gui` выбирает `profiles = ["core", "ci", "rust", "typescript"]` без нового профиля, компонента, записи
каталога, проверки или хука. Он переопределяет `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` и
`mise.toml`.

Выбранный профиль `ci` приходит из `ci-pack`. Он добавляет:

- обязательные проверки `ci.actionlint` и `ci.zizmor`;
- пины mise `"aqua:rhysd/actionlint" = "1.7.12"` и `"aqua:zizmorcore/zizmor" = "1.33.1"`;
- управляемые workflow `ci.github` и setup action `.github/actions/devbase-setup/action.yml`.

Принадлежащий проекту вызыватель `.github/workflows/ci.yml` ссылается только на локальные workflow
`devbase-fast.yml`, `devbase-pre-push.yml` и `devbase-full.yml`. Sync никогда его не записывает.

Отрендеренный `mise.toml` зеркалирует канонические пины core, ci, Rust и TypeScript, а также
`"npm:@tauri-apps/cli" = "2.13.1"`.

`[license]` содержит только `copyright_holder` и `copyright_year`. Поле `spdx` не требуется и не валидируется.
Переопределения настраивают пути `oxlint`/`oxfmt`. Прежние настройки политики отсутствуют.

#### Frontend

Минимальный TypeScript + Vite frontend использует Node LTS `26.15.1` с `npm` и закоммиченным `package-lock.json`
(lockfile v3) как закреплённые runtime и пакетный менеджер по умолчанию. Он объявляет:

- `engines.node = "26.15.1"` и диапазон npm;
- скрипты `dev`, `build`, `preview`, `lint`, `format`, `format:check`, `typecheck`, `test`, `check` и `tauri`.

Точные devDependencies совпадают с каноническими пинами:

- `@tauri-apps/cli` `2.13.1` (Apache-2.0 OR MIT);
- `oxfmt` `0.84.0` (MIT);
- `oxlint` `1.99.0` (MIT);
- `typescript` `7.1.2` (Apache-2.0);
- `vite` `7.3.8` (MIT);
- `vitest` `5.1.2` (MIT).

[Ветка Vite 7.3](https://vite.dev/releases) получает важные исправления и обновления безопасности.
Фронтенду не нужна необязательная peer-зависимость lightningcss. Перед сменой версии проверьте весь lock-файл.

Нет runtime-, Bun-, Bun lockfile-, Electron- или VitePress-зависимостей.

Vite привязывается к `127.0.0.1:1420` с `strictPort` и пишет в `dist`. `tsconfig.json` включает strict/noEmit/DOM
настройки. `src/main.ts` экспортирует `greeting` с защитой монтирования DOM. `src/main.test.ts` — smoke-тест
Vitest.

Bun необязателен и устанавливается только пользователем, никогда не используется по умолчанию и не закреплён. GitHub
сообщает `NOASSERTION` и статически слинкованные компоненты LGPL, что выходит за пределы permissive-only правила
инструментов. В шаблонном `mise.toml` нет ключа `bun`. `bun.lock`, `bun.lockb` и `package.json` без lockfile остаются
неподдерживаемыми. Аудит предупреждает об этом без блокировки выпуска.

#### Rust-бэкенд и конфигурация

Rust-бэкенд использует корневой workspace `Cargo.toml` (`resolver = "2"`, `members = ["src-tauri"]`).

`src-tauri/Cargo.toml` использует ограничения версий линии Tauri 2: `tauri` `2.13.1` и `tauri-build` `2.8.1`
(Apache-2.0 OR MIT). Точные версии разрешаются через `Cargo.lock`. Он использует edition `2021`,
`rust-version = "1.88"`, лицензию MIT и библиотеку `tauri_app_lib` (`cdylib`/`rlib`/`staticlib`).

- `src-tauri/build.rs` вызывает `tauri_build::build()`.
- `src-tauri/src/main.rs` вызывает `tauri_app_lib::run()` с атрибутом подсистемы Windows.
- `src-tauri/src/lib.rs` собирает `tauri::Builder::default()` с `tauri::generate_context!()`, функцией `greeting` и
  unit-тестом.

`src-tauri/tauri.conf.json` использует схему `https://schema.tauri.app/config/2`. Он содержит:

- отрендеренные product name/identifier;
- `beforeDevCommand = "npm run dev"`;
- `devUrl = "http://127.0.0.1:1420"`;
- `beforeBuildCommand = "npm run build"`;
- `frontendDist = "../dist"`;
- `withGlobalTauri = false`;
- окно `main` и иконки сборки.

#### Разработка, capabilities и подпись

Разработка и сборка используют node-модули, установленные через `npm ci`:

- `npm run dev` обслуживает Vite на `http://127.0.0.1:1420`;
- `npm run build` проверяет типы и собирает frontend;
- `npm run tauri -- dev` запускает desktop-приложение разработки Tauri 2;
- `npm run tauri -- build` собирает release-пакет;
- `task dev` и `task build` оборачивают две команды Tauri CLI.

Capabilities работают по принципу deny-by-default. `src-tauri/capabilities/default.json` использует desktop-схему
capabilities Tauri 2 с идентификатором `default`, окнами `["main"]` и разрешениями только `["core:default"]`.
Добавляйте разрешения узко, когда плагин в них нуждается.

`src-tauri/icons/` содержит только `src-tauri/icons/README.md` с инструкциями генерации и без бинарных
заглушек-иконок. Сгенерируйте `32x32.png`, `128x128.png`, `128x128@2x.png`, `icon.icns` и `icon.ico` из собственного
квадратного PNG проекта командой `npm run tauri -- icon path/to/app-icon.png`.

Ключи подписи остаются вне репозитория:

- передайте `TAURI_SIGNING_PRIVATE_KEY` и `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` через переменные окружения или
  CI-хранилища секретов;
- используйте платформенные хранилища секретов для notarization macOS и подписи сертификатом Windows;
- никогда не коммитьте и не печатайте ключевой материал в файлах, документации, fixtures или логах.

#### Гейты

`.devbase/gates.toml` сопоставляет каждую проверку выбранного компонента в `[profile_checks]` с задачей в `full`:

- `core.sync-check`;
- `core.prek-validate`;
- `ci.actionlint`;
- `ci.zizmor`;
- `rust.rustfmt`;
- `rust.clippy`;
- `rust.nextest`;
- `rust.deny`;
- `typescript.oxlint`;
- `typescript.oxfmt-format`;
- `typescript.tsc`;
- `typescript.vitest`;
- `core.license-policy`.

`fast` запускает проверку дрейфа DevBase (`task dev:check`), валидацию хуков и эти проверки:

- `ci.actionlint`;
- `ci.zizmor`;
- `rust.rustfmt`;
- `typescript.oxlint`;
- `typescript.oxfmt-format`;
- `typescript.tsc`.

`pre-push` и `full` добавляют:

- `test` (`npm test` и `cargo nextest run`);
- `dev:check-core-license-policy`;
- `rust.clippy`;
- `rust.nextest`;
- `rust.deny`;
- `typescript.vitest`.

Обе CI-проверки остаются в `fast`, `pre-push` и `full`.

`core.license-policy` запускается только в `pre-push` и `full`, вне `fast` и хуков коммита.
Для справочного отчёта используется отдельный адаптер
(`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`).

`deny.toml` совпадает с управляемым шаблоном Rust и ограничен `[bans]` и `[sources]` без правил `[licenses]` или
`[advisories]`. `core.license-policy` не дублируется и не ослабляется.

`full` остаётся обязательным гейтом перед слиянием. Шаблон не добавляет компонент `docs`. Генерация docs-site на
VitePress `1.6.4` и security-проверки остаются отдельными границами, а не зависимостями Tauri. Контракт профиля `ci`
приходит из `ci-pack`.

## Динамическое обнаружение и отдельные изменения

Динамическое обнаружение каталогов и необязательные метаданные `.bootstrap.toml` готовы к будущим шаблонам без правки
рендерера.

Пакет bootstrap владеет рендерером, общим скелетом и базовыми шаблонами (`python`, `typescript`, `rust`, `go`).
Отдельные изменения `docs-site` и `tauri-rust-gui` добавляют необязательные деревья шаблонов и дополняют эти
страницы документации. Отдельное изменение DevBase skill владеет пакетом и страницами навыка.

Генерация docs-site на VitePress `1.6.4` и security-проверки остаются отдельными границами, не зависимостями Tauri.
`ci-pack` владеет контрактом выбранного профиля `ci`. Корневые `AGENTS.md`, root docs и
`templates/planning-rules/**` остаются во владении отдельного изменения `conventional-commits`.

См. [Создание проекта через bootstrap](../how-to/bootstrap-project.md), [Стековые профили](stacks.md),
[Гейты](gates.md), [Конфигурация](config.md) и [Политика лицензий](license-policy.md).
