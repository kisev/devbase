# Создание проекта через bootstrap

**Язык:** [English](../../en/how-to/bootstrap-project.md) | Русский

Используйте пакет bootstrap, чтобы детерминированно и офлайн отрендерить скелет нового проекта из локальной копии
DevBase, затем синхронизируйте управляемые файлы DevBase и запустите уровни проверки. Рендерер работает на
стандартной библиотеке Python 3.12+ и никогда не обращается к сети.

## 1. Выберите шаблон

Выведите список шаблонов, обнаруженных в `templates/bootstrap/`:

```bash
python3 scripts/bootstrap.py list
```

Пакет bootstrap владеет рендерером, общим скелетом и базовыми стековыми шаблонами `python`, `typescript`, `rust` и
`go`; отдельные изменения `docs-site` и `tauri-rust-gui` добавляют необязательные деревья шаблонов `docs-site` и
Tauri 2 Rust GUI `tauri-rust-gui` и дополняют эти страницы документации. У шаблона docs-site есть собственное
руководство [Создание сайта документации](bootstrap-docs-site.md), а DevBase skill остаётся отдельным изменением;
каталоги шаблонов обнаруживаются динамически при наличии без правки рендерера.

## 2. Отрендерите проект

Запустите рендерер из корня локальной копии DevBase. Пример рендерит шаблон Python в `../example-python` и передаёт
все четыре плейсхолдера (`@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` и `@@DEVBASE_SOURCE@@`).
Значения валидируются до записи; неизвестные или неразрешённые плейсхолдеры завершаются ошибкой, существующие файлы
никогда не перезаписываются без явного `--force`, а `--force` заменяет только запланированные назначения, сохраняя
посторонние файлы:

```bash
python3 scripts/bootstrap.py render python \
  --project example-python \
  --holder "Example Organization" \
  --year 2026 \
  --devbase-source ../devbase \
  --output ../example-python
```

Отрендеренный проект содержит проектные конфигурацию и точки входа (`.devbase/config.toml`, `.devbase/gates.toml`,
`taskfile.yml`, `lefthook.yml`, `mise.toml`), проектный CI-вызыватель `.github/workflows/ci.yml`, двуязычные
начальные документы в `docs/en/` и `docs/ru/` и составной `AGENTS.md` с правилами core и Python. Созданные проекты
наследуют Conventional Commits 1.0.0 из правил агента core и отражают его в `AGENTS.md`, `README.md` и обоих
индексах документации: `<type>[optional scope]: <description>` с типом `feat`, `fix`, `docs`, `style`, `refactor`,
`perf`, `test`, `build`, `ci`, `chore` или `revert`, краткое описание в повелительном наклонении на английском,
необязательные тело/футер, `!` и/или `BREAKING CHANGE:` для ломающих изменений, без секретов и без переписывания
истории. Правило — только задокументированное соглашение, без нового гейта, хука, инструмента или автоматизации
коммитов; коммиты остаются только по явной команде оператора.

## 3. Sync, check и fast

Отрендеренный `.devbase/config.toml` указывает `source` на локальную копию DevBase. Выполните начальную явную
локальную синхронизацию один раз CLI из исходной копии, затем используйте обёртки Taskfile:

```bash
cd ../example-python
python3 ../devbase/scripts/devbase.py sync --project .
task dev:check
task fast
```

`task dev:sync` показывает план через `task dev:sync -- --dry-run`, материализует управляемые файлы и проверяет дрейф
через `task dev:check`. `task fast` запускает проверку дрейфа DevBase (`task dev:check`), валидацию хуков,
обязательные CI-проверки `actionlint`/`zizmor` и выбранные быстрые проверки стека. `core.license-policy`
(`dev:check-core-license-policy`) работает только в `pre-push` и `full`, никогда в `fast`, и не имеет commit-хука.
Запустите более тяжёлые уровни перед слиянием:

```bash
task pre-push
task full
```

`full` — обязательный гейт перед слиянием и включает каждую проверку выбранных компонентов, сопоставленную в
`[profile_checks]`. Для Node-проектов создайте lockfile до проверки политики лицензий (`npm install` создаёт
`package-lock.json`); Bun необязателен и устанавливается только пользователем с оговорками `NOASSERTION`/LGPL, а
`bun.lock`/`bun.lockb` и `package.json` без lockfile остаются неподдерживаемыми и fail-closed.

## Проект Tauri 2 Rust GUI

Чтобы отрендерить стартовый шаблон Rust GUI по умолчанию, используйте `tauri-rust-gui`. Tauri 2 — стек Rust GUI по
умолчанию, Electron не включается; Rune — только будущий стек, который стоит пересмотреть позже, без крейтов, файлов,
скриптов или реализации Rune. Шаблон выбирает `profiles = ["core", "ci", "rust", "typescript"]` и объявляет
метаданные `.bootstrap.toml` (`schema_version = 1`, `agent = "rust"`), поэтому рендерер составляет `AGENTS.md` из
`templates/agents/core.md` (единственный H1) и `templates/agents/rust.md`, понижённого (включая Setext H1, если он
присутствует) до H2; отдельного агента Tauri нет, а Conventional Commits 1.0.0 наследуется через правила core.

```bash
python3 scripts/bootstrap.py render tauri-rust-gui \
  --project example-tauri \
  --holder "Example Organization" \
  --year 2026 \
  --devbase-source ../devbase \
  --output ../example-tauri
```

Минимальный TypeScript + Vite frontend использует Node LTS `22.24.0` с `npm` и закоммиченным `package-lock.json`
(lockfile v3); шаблон не содержит Bun-зависимости, пина Bun и поддержки Bun lockfile. Bun необязателен и
устанавливается только пользователем, с оговорками `NOASSERTION` и статически слинкованных компонентов LGPL вне
permissive-only правила инструментов; `bun.lock`, `bun.lockb` и `package.json` без lockfile остаются
неподдерживаемыми и fail-closed в `core.license-policy`. Точные пины: `@tauri-apps/cli` `2.13.1` (Apache-2.0 OR MIT),
`oxfmt` `0.80.0` (MIT), `oxlint` `1.95.0` (MIT), `typescript` `7.1.2` (Apache-2.0), `vite` `8.4.4` (MIT), `vitest`
`5.1.2` (MIT), `tauri` `2.13.1` (Apache-2.0 OR MIT) и `tauri-build` `2.8.1` (Apache-2.0 OR MIT). Крейты Tauri
используют ограничения версий линии Tauri 2 `tauri` `2.13.1` и `tauri-build` `2.8.1`, а точные версии разрешаются
через `Cargo.lock`. Отрендеренный `mise.toml` зеркалирует канонические пины `"npm:@tauri-apps/cli" = "2.13.1"`,
`"aqua:rhysd/actionlint" = "1.7.12"` и `"aqua:zizmorcore/zizmor" = "1.33.1"`; `[license]` содержит только
`copyright_holder` и `copyright_year` без поля `spdx`.

Синхронизируйте отрендеренный проект и запустите уровни проверки, установив закреплённые npm-зависимости через
`npm ci` перед командами frontend или Tauri:

```bash
cd ../example-tauri
python3 ../devbase/scripts/devbase.py sync --project .
npm ci
task dev:check
task fast
```

`task fast` запускает проверку дрейфа DevBase (`task dev:check`), валидацию хуков, обязательные проверки `ci.actionlint`
и `ci.zizmor`, `rust.rustfmt`, `typescript.oxlint`, `typescript.oxfmt-format` и `typescript.tsc`. Запустите
`task pre-push` и `task full` перед слиянием; `pre-push` и `full` добавляют `rust.clippy`, `rust.nextest`,
`rust.deny` (`cargo deny --offline check bans sources`), `typescript.vitest`, `test` (`npm test` и
`cargo nextest run`) и `dev:check-core-license-policy`
(`python3 .devbase/packs/licenses/license_policy.py licenses --project .`); обе CI-проверки остаются в `fast`,
`pre-push` и `full`. `core.license-policy` работает только в `pre-push` и `full`, никогда в `fast`, без хука и
остаётся авторитетным лицензионным гейтом; `deny.toml` ограничен `[bans]` и `[sources]` без правил лицензий или
advisories. `ci.github` материализует управляемые workflow `devbase-*.yml` и setup action
`.github/actions/devbase-setup/action.yml`; принадлежащий проекту вызыватель `.github/workflows/ci.yml` ссылается на
локальные workflow `devbase-fast.yml`, `devbase-pre-push.yml` и `devbase-full.yml`, и sync никогда его не записывает.
`full` остаётся обязательным гейтом перед слиянием.

Запустите desktop-приложение разработки и соберите release-пакет командами Tauri 2 CLI:

```bash
npm run tauri -- dev
npm run tauri -- build
```

`src-tauri/tauri.conf.json` связывает `beforeDevCommand = "npm run dev"`, `beforeBuildCommand = "npm run build"`,
`devUrl` `http://127.0.0.1:1420` и `frontendDist` `../dist`. Capabilities работают по принципу deny-by-default:
`src-tauri/capabilities/default.json` выдаёт окну `main` только `core:default`, поэтому добавляйте разрешения узко.
`src-tauri/icons/` содержит только `src-tauri/icons/README.md` без бинарных заглушек-иконок; сгенерируйте ожидаемые
иконки из собственного квадратного PNG проекта командой `npm run tauri -- icon path/to/app-icon.png`. Ключи подписи
остаются вне репозитория в переменных окружения или CI-хранилищах секретов: используйте `TAURI_SIGNING_PRIVATE_KEY` и
`TAURI_SIGNING_PRIVATE_KEY_PASSWORD`, а также платформенные секреты подписи для notarization macOS и подписи
сертификатом Windows, и никогда не коммитьте и не печатайте ключевой материал.

Генерация docs-site на VitePress `1.6.4` и security-проверки — отдельные границы, а не зависимости Tauri; выбранный
профиль `ci` приходит из `ci-pack` и материализует управляемые workflow и setup action. См.
[справочник docs-site](../reference/docs-site.md) для отдельного шаблона сайта.

## Дальнейшие шаги

- [Справочник bootstrap](../reference/bootstrap.md) — CLI, плейсхолдеры, валидация, общий скелет, шаблоны, композиция
  агентов и унаследованные правила коммитов.
- [Стековые профили](../reference/stacks.md) — компоненты, проверки, уровни, пины и оговорки стеков.
- [Гейты](../reference/gates.md) и [Политика лицензий](../reference/license-policy.md) — сопоставление уровней и
  офлайн-гейт лицензий зависимостей.
- [Конфигурация](../reference/config.md) — `.devbase/config.toml`, `[license]`, `[license.policy]` и переопределения.

DevBase skill и корневые `AGENTS.md`, root docs и `templates/planning-rules/**` (включая
`templates/planning-rules/commits.md`) DevBase остаются во владении отдельных изменений, включая изменение
`conventional-commits`.
