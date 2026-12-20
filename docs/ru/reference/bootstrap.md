# Шаблоны bootstrap

**Язык:** [English](../../en/reference/bootstrap.md) | Русский

Необязательный пакет bootstrap рендерит скелет нового проекта и один стековый шаблон из локальной копии DevBase.
`scripts/bootstrap.py` — CLI на стандартной библиотеке Python 3.12+, который работает офлайн, не обращается к сети и
записывает только запланированные файлы проекта. Сначала отрендерите скелет, затем материализуйте управляемые файлы
DevBase через `task dev:sync`.

## CLI рендерера

`list` динамически обнаруживает каталоги шаблонов в `templates/bootstrap/` в отсортированном порядке, пропуская
`_common` и скрытые каталоги. Имена шаблонов никогда не захардкожены, поэтому будущий каталог шаблона, добавленный
отдельным изменением, появится в списке и сможет рендериться без правки рендерера.

```text
python3 scripts/bootstrap.py list
python3 scripts/bootstrap.py render TEMPLATE --project NAME --holder HOLDER --year YEAR --devbase-source PATH --output DIR [--force]
```

`render TEMPLATE` сначала собирает `_common`, затем накладывает выбранное дерево шаблона: файлы шаблона переопределяют
одноимённые общие файлы. Поддерживаются только плейсхолдеры `@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`,
`@@COPYRIGHT_YEAR@@` и `@@DEVBASE_SOURCE@@`. Текстовые шаблоны подставляются как UTF-8, суффикс `.tmpl` снимается с
имён назначений, а бинарные файлы проходят без изменений.

Валидация входных значений завершается ошибкой до любой записи:

- Все четыре значения должны быть непустыми однострочными строками без управляющих символов.
- `--project` должен соответствовать `[A-Za-z0-9][A-Za-z0-9._-]*`; `--year` должен состоять из четырёх цифр.
- `--holder` и `--devbase-source` не должны содержать двойные кавычки и обратные слэши, чтобы отрендеренные TOML и
  JSON оставались валидными.
- Неизвестные или неразрешённые токены `@@...@@` приводят к ошибке с именем токена.

Сбор шаблона отклоняет абсолютные назначения, компоненты пути `..`, обратные слэши, символические ссылки и
дублирующиеся назначения. Дерево шаблона не должно определять `AGENTS.md`; рендерер составляет его из шаблонов
агентов. Рендеринг также отклоняет существующий выходной путь, не являющийся каталогом. Существующие запланированные
назначения считаются конфликтами и прерывают работу до создания или изменения любого файла; по умолчанию
перезапись не выполняется. Явный `--force` перезаписывает только запланированные назначения, сохраняет посторонние
файлы, создаёт недостающие родительские каталоги и никогда не удаляет файлы проекта.

## Общий скелет

`templates/bootstrap/_common/` содержит общий проектный скелет, который рендерится в каждый шаблон:

- `.devbase/config.toml` выбирает профили `["core", "ci"]` плюс стековый профиль, задаёт `source` равным
  `@@DEVBASE_SOURCE@@`, записывает `[license] copyright_holder` и `copyright_year` без поля `spdx` (оно не требуется
  и не валидируется), оставляет `[license.policy] allow`/`deny` пустыми и `[overrides]` универсальными.
- `.devbase/gates.toml` сопоставляет `core.sync-check` с `devbase-check`, `core.lefthook-validate` с
  `lefthook-validate`, `core.license-policy` с `dev:check-core-license-policy`, обязательные CI-проверки
  `ci.actionlint` с `dev:check-ci-actionlint` и `ci.zizmor` с `dev:check-ci-zizmor`, а `test` оставляет в
  `required`/`pre-push`/`full`. Задача политики лицензий остаётся только в `required`/`pre-push`/`full` и никогда не
  появляется в `fast`; обе CI-проверки остаются в `required`/`fast`/`pre-push`/`full`; каждое сопоставление есть в
  `full`.
- `taskfile.yml` локально подключает `.devbase/taskfile.yml` с `flatten: true` и задаёт согласованные обёртки
  `fast`, `pre-push` и `full`; `full` остаётся обязательным гейтом перед слиянием.
- `lefthook.yml` локально расширяет `.devbase/lefthook.yml` без удалённого include; хуки детерминированы, офлайн и не
  содержат генеративного ревью.
- `mise.toml` закрепляет только permissive-инструменты core и ci: `task = "3.55.0"`, `lefthook = "2.3.3"`,
  `python = "3.12"`, `gitleaks = "8.30.1"`, `trivy = "0.77.0"`, `"aqua:rhysd/actionlint" = "1.7.12"` и
  `"aqua:zizmorcore/zizmor" = "1.33.1"`. Пина `bun` не существует.
- `.github/workflows/ci.yml` — принадлежащий проекту вызыватель локально синхронизированных управляемых переиспользуемых
  workflows `devbase-fast.yml`, `devbase-pre-push.yml` и `devbase-full.yml`. Он запускается на pull request, push в
  `main` и `workflow_dispatch`, использует минимальные разрешения `contents: read`, ссылается только на локальные
  workflows с комментарием `# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support` и не содержит
  `write-all` или незакреплённых удалённых action. Sync материализует управляемые workflows и составной setup action
  из компонента `ci.github` и никогда не пишет и не управляет этим вызывателем. Вызыватель не запускает security- или
  docs-site-workflows.
- `docs/en/README.md` и `docs/ru/README.md` — двуязычные начальные документы с взаимными ссылками переключения языка,
  правилом Conventional Commits 1.0.0 и руководством по ведению журнала изменений.
- `CHANGELOG.md`, `changelog/en.md` и `changelog/ru.md` — начальный мультиязычный журнал изменений: корневой
  `CHANGELOG.md` служит выбором языка со ссылками на оба локализованных файла, каждый файл содержит ссылки
  переключения языка и секции в стиле Keep a Changelog `[Unreleased]`/`Added`. Новые локали добавляют
  `changelog/<locale>.md` со ссылками переключения языка и записью в выборе языка.

Стековые шаблоны переопределяют `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` и `mise.toml`, чтобы
выбрать свои профили, добавляют проверки стека в их заявленные уровни и сохраняют сопоставления выбранного core (и,
где выбран, ci), обязательные CI-проверки, размещение политики лицензий и обязательный гейт `full`.
`core.license-policy` работает только в `pre-push` и `full`, никогда в `fast`, без хука `pre-commit`. Устаревшие
security-проверки и декларативные манифесты профилей не генерируются.

## Композиция агентов

`AGENTS.md` никогда не является файлом шаблона. Рендерер читает обязательный `templates/agents/core.md` и определяет
агента стека из необязательных метаданных `.bootstrap.toml` (`schema_version = 1` и `agent = "<stem>"`) либо, если
метаданных нет, использует `templates/agents/<template>.md`. `.bootstrap.toml` никогда не материализуется в
отрендеренный проект; неизвестные ключи, неподдерживаемые версии схемы и объявленный агент без
`templates/agents/<stem>.md` завершаются ошибкой. Рендерер подставляет поддерживаемые плейсхолдеры, соединяет непустые
секции пустой строкой, сохраняет H1 из core и детерминированно понижает H1 (включая Setext-заголовки H1) в
необязательной секции стека до H2, поэтому отрендеренный `AGENTS.md` содержит ровно один H1 верхнего уровня.
Отсутствие файла агента стека по умолчанию даёт только правила core. Деревья шаблонов, определяющие `AGENTS.md`,
завершаются ошибкой.

Правила core охватывают процесс OpenSpec, owned paths и поля планирования, английские артефакты, отсутствие секретов,
обязательный `full`, офлайн-детерминированные хуки без генеративного ревью, `core.license-policy`, владение
управляемыми файлами в `dev:sync`/`dev:check`, границы файлов проекта, Conventional Commits 1.0.0 и ведение
мультиязычного журнала изменений. Агенты стеков добавляют рекомендации стека, не ослабляя гейты, правило коммитов и
правило журнала изменений.

## Унаследованное правило Conventional Commits 1.0.0

Каждый будущий коммит в DevBase и в проектах, созданных или запущенных через DevBase, следует Conventional Commits
1.0.0: `<type>[optional scope]: <description>` с типом `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`,
`build`, `ci`, `chore` или `revert`; необязательная область; краткое описание в повелительном наклонении на
английском языке (English imperative description); необязательные тело и футер; ломающие изменения помечаются `!`
и/или футером `BREAKING CHANGE:`; секреты в сообщениях коммитов запрещены; история не переписывается. Созданные
проекты наследуют правило через составной `AGENTS.md` из `templates/agents/core.md` и отражают его в
`README.md`, `docs/en/README.md` и `docs/ru/README.md`. Это только задокументированное соглашение: commitlint, новый
обязательный гейт, CI-проверка, хук, инструмент или автоматизация коммитов не добавляются, а коммиты создаются только
по явной команде оператора. Корневые `AGENTS.md`, root docs и `templates/planning-rules/**` (включая
`templates/planning-rules/commits.md`) DevBase принадлежат отдельному изменению `conventional-commits` и в bootstrap
не редактируются.

## Унаследованное правило мультиязычного журнала изменений

Каждый отрендеренный проект получает `CHANGELOG.md`, `changelog/en.md` и `changelog/ru.md` со ссылками выбора и
переключения языка и начальными записями `[Unreleased]`, а его составленный `AGENTS.md` содержит правило core об их
ведении. Видимые пользователю изменения используют секции в стиле Keep a Changelog (`Unreleased`, версия/дата при
релизе, `Added`, `Changed`, `Fixed`, `Removed`, `Security`) и краткие написанные вручную записи; новые локали
добавляют `changelog/<locale>.md` со ссылками переключения языка. Каноническое правило находится в
[`templates/planning-rules/changelog.md`](../../../templates/planning-rules/changelog.md); сообщения коммитов следуют
Conventional Commits 1.0.0, но записи журнала никогда не генерируются автоматически и не добавляют генератор,
инструмент, хук, задачу, CI-проверку или новый обязательный гейт. Sync не управляет `CHANGELOG.md` и `changelog/`.

## Шаблоны

Пакет bootstrap владеет рендерером, общим скелетом и базовыми стековыми шаблонами (`python`, `typescript`, `rust`,
`go`); отдельные изменения `docs-site` и `tauri-rust-gui` добавляют необязательные деревья шаблонов и дополняют эти
страницы документации. Четыре базовых стековых шаблона выбирают `core`, `ci` и свой профиль; `tauri-rust-gui`
выбирает `core`, `ci`, `rust` и `typescript`, а `docs-site` — `core`, `docs` и `ci`. Каждый шаблон сохраняет
сопоставления выбранных `core` и `ci`, обязательные CI-проверки, гейт `full` и размещение политики лицензий только в
`pre-push`/`full`.

### Python

`python` выбирает `profiles = ["core", "ci", "python"]` с `exclude_components = ["python.pytest"]`. Шаблон содержит
метаданные uv (`pyproject.toml`, минимальный `uv.lock`, `[tool.uv] package = false`), CLI на стандартной библиотеке
`argparse` в `src/app/` и тесты на `unittest` в `tests/` без сторонних runtime-зависимостей и без требования
`pytest`/`typer`/`pydantic`. Гейты сопоставляют `python.ruff-check`, `python.ruff-format`, `python.ty` и
`python.uv-lock` в `fast`/`pre-push`/`full`; `task test` запускает
`python3 -m unittest discover -s tests -v`; mise закрепляет `ruff = "0.17.8"`, `ty = "1.5.0"` и `uv = "0.14.0"` без
пина pytest, пока `python.pytest` исключён.

### TypeScript

`typescript` выбирает `profiles = ["core", "ci", "typescript"]`. Node LTS `22.24.0` с `npm` — закреплённый runtime и
пакетный менеджер по умолчанию; `package.json` заявляет `engines.node = "22.24.0"`, диапазон npm, строгий
`tsconfig.json`, `src/index.ts`, Vitest `tests/index.test.ts` и скрипты для `oxlint .`, `oxfmt .`, `oxfmt --check .`,
`tsc --noEmit`, `vitest run` и `tsc -p tsconfig.json`. Точные devDependencies совпадают с пинами DevBase:
`oxfmt = "0.80.0"`, `oxlint = "1.95.0"`, `typescript = "7.1.2"` и `vitest = "5.1.2"`; runtime-зависимости не
добавляются. Mise закрепляет Node и четыре npm-инструмента; шаблон не содержит ключа `bun`, Bun-скрипта,
`bun.lock`, `bun.lockb`, `package-lock.json` или `node_modules`. Гейты сопоставляют `typescript.oxlint`,
`typescript.oxfmt-format` и `typescript.tsc` в `fast`/`pre-push`/`full`, а `typescript.vitest` в `pre-push`/`full`;
`task test` запускает `npm test`.

Bun необязателен и устанавливается только пользователем, он никогда не используется по умолчанию и не закреплён:
GitHub сообщает `NOASSERTION` и статически слинкованные компоненты LGPL, что выходит за пределы правила permissive-only.
Политика лицензий остаётся неизменной и fail-closed для Bun-манифестов (`bun.lock`, `bun.lockb`) и `package.json`
без lockfile. Запустите `npm install`, чтобы создать и закоммитить `package-lock.json` до проверки политики лицензий.

### Rust

`rust` выбирает `profiles = ["core", "ci", "rust"]`. Шаблон содержит бинарный пакет Cargo с
`clap = { version = "4.6.10", features = ["derive"] }` (MIT OR Apache-2.0), рекомендации по `anyhow`/`thiserror`/`serde`,
`src/main.rs`, `src/lib.rs` с unit-тестами, интеграционный тест `tests/cli.rs`, проектный `.config/nextest.toml`,
README и инструкции агента. `deny.toml` побайтно идентичен управляемому шаблону стека Rust и ограничен `[bans]` и
`[sources]` без секций `[licenses]` или `[advisories]`; `cargo-deny` запускает
`cargo deny --offline check bans sources`, а `core.license-policy` остаётся авторитетным гейтом лицензий
зависимостей и не дублируется и не ослабляется `cargo-deny`. Гейты сопоставляют `rust.rustfmt` в
`fast`/`pre-push`/`full`, а `rust.clippy`, `rust.nextest` и `rust.deny` в `pre-push`/`full`; `task test` запускает
`cargo nextest run`; mise закрепляет `rust = "1.88.0"`, `cargo-nextest = "0.9.154"` и `cargo-deny = "0.22.3"`.
`cargo fetch --locked` наполняет локальный кэш для офлайн-метаданных и проверки лицензий.

### Go

`go` выбирает `profiles = ["core", "ci", "go"]`. Шаблон содержит `go.mod` с модулем `example.com/@@PROJECT_NAME@@` и
`go 1.27.5` без блока `require`, тонкий `cmd/app/main.go`, CLI-поведение на стандартном `flag` в `internal/app/` и
тесты на `testing` в `internal/app/app_test.go`. Предпочитайте стандартную библиотеку и избегайте сторонних
CLI-фреймворков без записанной причины. Гейты сопоставляют `go.gofmt`, `go.vet` и `go.staticcheck` в
`fast`/`pre-push`/`full`, а `go.govulncheck` только в `full`; `task test` запускает `go test ./...`; mise закрепляет
`go = "1.27.5"`, `staticcheck = "2026.2.2"` и `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`. Инструменты:
`gofmt -l .`/`gofmt -w .`, `go vet ./...`, `staticcheck ./...` и `govulncheck ./...`. `govulncheck` запускается
только в `full` и требует базы уязвимостей Go; офлайн-средам нужны заранее заполненный кэш модулей и локальная база
уязвимостей через `-db` или внутреннее зеркало, а недоступная база уязвимостей — это сбой, а не успешное
сканирование. `core.license-policy` читает метаданные `go.mod`/`go.sum` офлайн.

### Tauri 2 Rust GUI

`tauri-rust-gui` — стартовый шаблон Rust GUI по умолчанию. Tauri 2 — оболочка рабочего стола и стек Rust GUI по
умолчанию; Electron не включается ни в одну зависимость, файл, скрипт или конфигурацию. Rune — только будущий стек,
который стоит пересмотреть позже: в шаблоне и отрендеренном проекте нет ни крейтов, ни файлов, ни скриптов, ни
зависимостей, ни реализации Rune. Его метаданные `.bootstrap.toml` объявляют `schema_version = 1` и
`agent = "rust"`, поэтому `AGENTS.md` составляется из `templates/agents/core.md` и `templates/agents/rust.md`;
отдельного агента Tauri нет, H1 из core остаётся единственным H1 верхнего уровня, а H1 из Rust понижается до H2.
Conventional Commits 1.0.0 наследуется через правила core.

`tauri-rust-gui` выбирает `profiles = ["core", "ci", "rust", "typescript"]` без нового профиля, компонента, записи
каталога, проверки или хука и переопределяет `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` и
`mise.toml`. Выбранный профиль `ci` приходит из `ci-pack` и добавляет обязательные проверки `ci.actionlint` и
`ci.zizmor`, пины mise `"aqua:rhysd/actionlint" = "1.7.12"` и `"aqua:zizmorcore/zizmor" = "1.33.1"`, а также
управляемые workflow `ci.github` и setup action `.github/actions/devbase-setup/action.yml`; принадлежащий проекту
вызыватель `.github/workflows/ci.yml` ссылается только на локальные workflow `devbase-fast.yml`,
`devbase-pre-push.yml` и `devbase-full.yml`, и sync никогда его не записывает. Отрендеренный `mise.toml` зеркалирует
канонические пины core, ci, Rust и TypeScript, а также `"npm:@tauri-apps/cli" = "2.13.1"`. `[license]` содержит только
`copyright_holder` и `copyright_year` (поле `spdx` не требуется и не валидируется); allow/deny в `[license.policy]`
остаются пустыми, а overrides настраивают пути `oxlint`/`oxfmt`. Минимальный
TypeScript + Vite frontend использует Node LTS `22.24.0` с `npm` и закоммиченным `package-lock.json` (lockfile v3) как
закреплённые runtime и пакетный менеджер по умолчанию, с `engines.node = "22.24.0"`, диапазоном npm и скриптами `dev`,
`build`, `preview`, `lint`, `format`, `format:check`, `typecheck`, `test`, `check` и `tauri`. Точные devDependencies
совпадают с каноническими пинами: `@tauri-apps/cli` `2.13.1` (Apache-2.0 OR MIT), `oxfmt` `0.80.0` (MIT), `oxlint`
`1.95.0` (MIT), `typescript` `7.1.2` (Apache-2.0), `vite` `8.4.4` (MIT) и `vitest` `5.1.2` (MIT), без runtime-,
Bun-, Bun lockfile-, Electron- или VitePress-зависимости. Vite привязывается к `127.0.0.1:1420` с `strictPort` и
пишет в `dist`; `tsconfig.json` включает strict/noEmit/DOM настройки; `src/main.ts` экспортирует `greeting` с защитой
монтирования DOM, а `src/main.test.ts` — smoke-тест Vitest.

Bun необязателен и устанавливается только пользователем, никогда не используется по умолчанию и не закреплён: GitHub
сообщает `NOASSERTION` и статически слинкованные компоненты LGPL, что выходит за пределы permissive-only правила
инструментов. В шаблонном `mise.toml` нет ключа `bun`; `bun.lock`, `bun.lockb` и `package.json` без lockfile остаются
неподдерживаемыми и fail-closed в `core.license-policy`.

Rust-бэкенд использует корневой workspace `Cargo.toml` (`resolver = "2"`, `members = ["src-tauri"]`) и
`src-tauri/Cargo.toml` с ограничениями версий линии Tauri 2 `tauri` `2.13.1` и `tauri-build` `2.8.1` (Apache-2.0 OR
MIT; точные версии разрешаются через `Cargo.lock`), edition `2021`, `rust-version = "1.88"`, лицензией MIT и
библиотекой `tauri_app_lib` (`cdylib`/`rlib`/`staticlib`). `src-tauri/build.rs` вызывает `tauri_build::build()`,
`src-tauri/src/main.rs` вызывает `tauri_app_lib::run()` с атрибутом подсистемы Windows, а `src-tauri/src/lib.rs`
собирает `tauri::Builder::default()` с `tauri::generate_context!()`, функцией `greeting` и unit-тестом.
`src-tauri/tauri.conf.json` использует схему
`https://schema.tauri.app/config/2` с отрендеренными product name/identifier, `beforeDevCommand = "npm run dev"`,
`devUrl = "http://127.0.0.1:1420"`, `beforeBuildCommand = "npm run build"`, `frontendDist = "../dist"`,
`withGlobalTauri = false`, окном `main` и иконками сборки.

Разработка и сборка используют node-модули, установленные через `npm ci`: `npm run dev` обслуживает Vite на
`http://127.0.0.1:1420`, `npm run build` проверяет типы и собирает frontend, `npm run tauri -- dev` запускает
desktop-приложение разработки Tauri 2, а `npm run tauri -- build` собирает release-пакет; `task dev` и `task build`
оборачивают две команды Tauri CLI. Capabilities работают по принципу deny-by-default:
`src-tauri/capabilities/default.json` использует desktop-схему capabilities Tauri 2 с идентификатором `default`,
окнами `["main"]` и разрешениями только `["core:default"]`; добавляйте разрешения узко, когда плагин в них нуждается.
`src-tauri/icons/` содержит только `src-tauri/icons/README.md` с инструкциями генерации и без бинарных
заглушек-иконок; сгенерируйте `32x32.png`, `128x128.png`, `128x128@2x.png`, `icon.icns` и `icon.ico` из собственного
квадратного PNG проекта командой `npm run tauri -- icon path/to/app-icon.png`. Ключи подписи остаются вне репозитория:
передайте `TAURI_SIGNING_PRIVATE_KEY` и `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` через переменные окружения или CI-хранилища
секретов, используйте платформенные хранилища секретов для notarization macOS и подписи сертификатом Windows и никогда
не коммитьте и не печатайте ключевой материал в файлах, документации, fixtures или логах.

`.devbase/gates.toml` сопоставляет каждую проверку выбранного компонента в `[profile_checks]` с задачей в `full`:
`core.sync-check`, `core.lefthook-validate`, `ci.actionlint`, `ci.zizmor`, `rust.rustfmt`, `rust.clippy`, `rust.nextest`,
`rust.deny`, `typescript.oxlint`, `typescript.oxfmt-format`, `typescript.tsc` и `typescript.vitest`, а также
`core.license-policy`. `fast` запускает проверку дрейфа DevBase (`task dev:check`) и валидацию хуков, `ci.actionlint`,
`ci.zizmor`, `rust.rustfmt`, `typescript.oxlint`, `typescript.oxfmt-format` и `typescript.tsc`; `pre-push` и `full`
добавляют `test` (`npm test` и `cargo nextest run`), `dev:check-core-license-policy`, `rust.clippy`, `rust.nextest`,
`rust.deny` и `typescript.vitest`; обе CI-проверки остаются в `fast`, `pre-push` и `full`. `core.license-policy`
работает только в `pre-push` и `full`, никогда в `fast`, не имеет хука и остаётся авторитетным лицензионным гейтом
(`python3 .devbase/packs/licenses/license_policy.py licenses --project .`). `deny.toml` совпадает с управляемым
шаблоном Rust и ограничен `[bans]` и `[sources]` без правил `[licenses]` или `[advisories]`; `core.license-policy`
не дублируется и не ослабляется. `full` остаётся обязательным гейтом перед слиянием. Шаблон не добавляет компонент
`docs`: генерация docs-site на VitePress `1.6.4` и security-проверки остаются отдельными границами, а не
зависимостями Tauri, тогда как контракт профиля `ci` приходит из `ci-pack`.

## Динамическое обнаружение и отдельные изменения

Динамическое обнаружение каталогов и необязательные метаданные `.bootstrap.toml` готовы к будущим шаблонам без правки
рендерера. Пакет bootstrap владеет рендерером, общим скелетом и базовыми шаблонами (`python`, `typescript`, `rust`,
`go`); отдельные изменения `docs-site` и `tauri-rust-gui` добавляют необязательные деревья шаблонов и дополняют эти
страницы документации, а отдельное изменение DevBase skill владеет пакетом и страницами навыка. Генерация docs-site на
VitePress `1.6.4` и security-проверки остаются отдельными границами, не зависимостями Tauri; `ci-pack` владеет
контрактом выбранного профиля `ci`. Корневые `AGENTS.md`, root docs и `templates/planning-rules/**` остаются во
владении отдельного изменения `conventional-commits`.

См. [Создание проекта через bootstrap](../how-to/bootstrap-project.md), [Стековые профили](stacks.md),
[Гейты](gates.md), [Конфигурация](config.md) и [Политика лицензий](license-policy.md).
