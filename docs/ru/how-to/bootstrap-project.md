# Создание проекта через bootstrap

**Язык:** [English](../../en/how-to/bootstrap-project.md) | Русский

Используйте пакет bootstrap, чтобы детерминированно и офлайн отрендерить скелет нового проекта из локальной копии
DevBase. Затем запустите `task dev:setup` в созданном проекте, чтобы синхронизировать управляемые файлы DevBase и
запустить уровни проверки.

Рендерер работает на стандартной библиотеке Python 3.12+ и никогда не обращается к сети. Созданный проект подключает
DevBase через удалённые include из GitHub и не требует локальной копии DevBase.

## 1. Выберите шаблон

Выведите список шаблонов, обнаруженных в `templates/bootstrap/`:

```bash
python3 scripts/bootstrap.py list
```

Пакет bootstrap владеет рендерером, общим скелетом и базовыми стековыми шаблонами `python`, `typescript`, `rust` и
`go`.

Отдельные изменения `docs-site` и `tauri-rust-gui` добавляют необязательные деревья шаблонов `docs-site` и Tauri 2
Rust GUI `tauri-rust-gui` и дополняют эти страницы документации. У шаблона docs-site есть собственное руководство
[Создание сайта документации](bootstrap-docs-site.md). DevBase skill остаётся отдельным изменением.

Каталоги шаблонов обнаруживаются динамически при наличии без правки рендерера.

## 2. Отрендерите проект

Запустите рендерер из корня локальной копии DevBase. Пример рендерит шаблон Python в `../example-python` и передаёт все
четыре входа рендерера:

- `@@PROJECT_NAME@@`;
- `@@COPYRIGHT_HOLDER@@`;
- `@@COPYRIGHT_YEAR@@`;
- устаревший плейсхолдер `@@DEVBASE_SOURCE@@`.

Созданные проекты используют удалённые include и не хранят локальный источник. Значения валидируются до записи.
Неизвестные или неразрешённые плейсхолдеры завершаются ошибкой. Существующие файлы никогда не перезаписываются без
явного `--force`. `--force` заменяет только запланированные назначения, сохраняя посторонние файлы:

```bash
python3 scripts/bootstrap.py render python \
  --project example-python \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-python
```

Отрендеренный проект содержит:

- проектные конфигурацию и точки входа: `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml`,
  `mise.toml`;
- проектный CI-вызыватель `.github/workflows/ci.yml`;
- двуязычные начальные документы в `docs/en/` и `docs/ru/`;
- составной `AGENTS.md` с правилами core и Python.

Созданные проекты наследуют Conventional Commits 1.0.0 из правил агента core и отражают его в `AGENTS.md`,
`README.md` и обоих индексах документации. Формат: `<type>[optional scope]: <description>`.

- Типы: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` или `revert`.
- Краткое описание в повелительном наклонении на английском, необязательные тело и футер.
- Ломающие изменения помечаются `!` и/или `BREAKING CHANGE:`.
- Без секретов и без переписывания истории.

Правило — только задокументированное соглашение. Оно не добавляет нового гейта, хука, инструмента или автоматизации
коммитов. Коммиты остаются только по явной команде оператора.

## 3. Sync, check и fast

Отрендеренный `.devbase/config.toml` опускает `source`. Проектный `taskfile.yml` включает
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` с `flatten: true`.
Первая синхронизация создаёт `.pre-commit-config.yaml` для локальных хуков prek.

Запустите `task dev:setup` один раз, чтобы временно получить выбранный ref и синхронизировать управляемые файлы.
Затем используйте обёртки Taskfile:

```bash
cd ../example-python
mise install
uv sync --locked
task dev:setup -- --target-commit <full-sha>
task dev:sync -- --dry-run
task dev:check
task fast
```

Активируйте mise. Команда `uv sync --locked` подготовит pytest и pytest-xdist для проверки типов и тестов.
Команда `task test` запускает оба теста CLI параллельно без сети. Для последовательной отладки выполните
`uv run --locked --offline pytest -n 0`. Каждый из двух следующих уровней запускает тесты один раз.

- `task dev:setup` загружает выбранный ref DevBase (по умолчанию `main`) и синхронизирует проект без локальной копии,
  символической ссылки или пути `source`.
- `task dev:sync -- --dry-run` показывает планируемые изменения.
- `task dev:sync` материализует управляемые файлы.
- `task dev:check` проверяет дрейф.
- `task fast` запускает проверку дрейфа DevBase (`task dev:check`), валидацию хуков, обязательные CI-проверки
  `actionlint`/`zizmor` и выбранные быстрые проверки стека.

`core.license-policy` (`dev:check-core-license-policy`) работает только в `pre-push` и `full`, никогда в `fast`. Он не
имеет commit-хука. Запустите более тяжёлые уровни перед слиянием:

```bash
task pre-push
task full
```

`full` — обязательный гейт перед слиянием и включает каждую проверку выбранных компонентов, сопоставленную в
`[profile_checks]`.

Для инвентаризации Node-проектов используйте `package-lock.json`. Его создаёт команда `npm install`.

Bun необязателен и устанавливается только пользователем с оговорками `NOASSERTION`/LGPL. `bun.lock`/`bun.lockb` и
`package.json` без lock-файла вызывают предупреждения о неполном охвате без блокировки сборки.

## Проект Tauri 2 Rust GUI

Чтобы отрендерить стартовый шаблон Rust GUI по умолчанию, используйте `tauri-rust-gui`.

Tauri 2 — стек Rust GUI по умолчанию. Electron не включается. Rune — только будущий стек, который стоит пересмотреть
позже, без крейтов, файлов, скриптов или реализации Rune.

Шаблон выбирает `profiles = ["core", "ci", "rust", "typescript"]` и объявляет метаданные `.bootstrap.toml`
(`schema_version = 1`, `agent = "rust"`). Рендерер составляет `AGENTS.md` из `templates/agents/core.md`
(единственный H1) и `templates/agents/rust.md`, понижённого до H2, включая Setext H1, если он присутствует.
Отдельного агента Tauri нет. Conventional Commits 1.0.0 наследуется через правила core.

```bash
python3 scripts/bootstrap.py render tauri-rust-gui \
  --project example-tauri \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-tauri
```

### Frontend и пины

Минимальный TypeScript + Vite frontend использует Node LTS `26.15.1` с `npm` и закоммиченным `package-lock.json`
(lockfile v3). Шаблон не содержит Bun-зависимости, пина Bun и поддержки Bun lockfile.

Bun необязателен и устанавливается только пользователем, с оговорками `NOASSERTION` и статически слинкованных
компонентов LGPL вне permissive-only правила инструментов. `bun.lock`, `bun.lockb` и `package.json` без lockfile
вызывают предупреждения о неполном охвате в `core.license-policy` без блокировки сборки.

Точные пины:

- `@tauri-apps/cli` `2.13.1` (Apache-2.0 OR MIT);
- `oxfmt` `0.84.0` (MIT);
- `oxlint` `1.99.0` (MIT);
- `typescript` `7.1.2` (Apache-2.0);
- `vite` `7.3.8` (MIT);
- `vitest` `5.1.2` (MIT);
- `tauri` `2.13.1` (Apache-2.0 OR MIT);
- `tauri-build` `2.8.1` (Apache-2.0 OR MIT).

Крейты Tauri используют ограничения версий линии Tauri 2 `tauri` `2.13.1` и `tauri-build` `2.8.1`. Точные версии
разрешаются через `Cargo.lock`.

Отрендеренный `mise.toml` зеркалирует канонические пины `"npm:@tauri-apps/cli" = "2.13.1"`,
`"aqua:rhysd/actionlint" = "1.7.12"` и `"aqua:zizmorcore/zizmor" = "1.33.1"`. `[license]` содержит только
`copyright_holder` и `copyright_year` без поля `spdx`.

### Sync и гейты

Синхронизируйте отрендеренный проект и запустите уровни проверки. Установите закреплённые npm-зависимости через
`npm ci` перед командами frontend или Tauri:

```bash
cd ../example-tauri
task dev:setup -- --target-commit <full-sha>
npm ci
task dev:check
task fast
```

Отрендеренный проект использует удалённый Taskfile и не требует локальной копии DevBase,
символической ссылки или пути `source`. `task dev:setup` временно получает выбранный ref (по умолчанию `main`) и
синхронизирует управляемые файлы.

`task fast` запускает проверку дрейфа DevBase (`task dev:check`), валидацию хуков, обязательные проверки
`ci.actionlint` и `ci.zizmor`, `rust.rustfmt`, `typescript.oxlint`, `typescript.oxfmt-format` и `typescript.tsc`.

Запустите `task pre-push` и `task full` перед слиянием. `pre-push` и `full` добавляют:

- `rust.clippy`;
- `rust.nextest`;
- `rust.deny` (`cargo deny --offline check bans sources`);
- `typescript.vitest`;
- `test` (`npm test` и `cargo nextest run`);
- `dev:check-core-license-policy`
  (`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`).

Обе CI-проверки остаются в `fast`, `pre-push` и `full`.

`core.license-policy` запускается только в `pre-push` и `full`, вне `fast` и хуков. Отчёт справочный.
`deny.toml` ограничен `[bans]` и `[sources]` без правил лицензий или advisories. Эти проверки остаются блокирующими.

`ci.github` материализует управляемые workflow `devbase-*.yml` и setup action
`.github/actions/devbase-setup/action.yml`. Принадлежащий проекту вызыватель `.github/workflows/ci.yml` ссылается на
локальные workflow `devbase-fast.yml`, `devbase-pre-push.yml` и `devbase-full.yml`. Sync никогда его не записывает.
`full` остаётся обязательным гейтом перед слиянием.

### Desktop-команды, конфигурация и подпись

Запустите desktop-приложение разработки и соберите release-пакет командами Tauri 2 CLI:

```bash
npm run tauri -- dev
npm run tauri -- build
```

`src-tauri/tauri.conf.json` связывает `beforeDevCommand = "npm run dev"`, `beforeBuildCommand = "npm run build"`,
`devUrl` `http://127.0.0.1:1420` и `frontendDist` `../dist`.

Capabilities работают по принципу deny-by-default. `src-tauri/capabilities/default.json` выдаёт окну `main` только
`core:default`. Добавляйте разрешения узко.

`src-tauri/icons/` содержит только `src-tauri/icons/README.md` без бинарных заглушек-иконок. Сгенерируйте ожидаемые
иконки из собственного квадратного PNG проекта командой `npm run tauri -- icon path/to/app-icon.png`
до запуска тестов Rust или сборки. Проверьте сгенерированный Cargo.lock отдельно. Отсутствие сведений о лицензиях
крейтов и конфликты попадают в отчёт без остановки тестов продукта или публикации.

Ключи подписи остаются вне репозитория в переменных окружения или CI-хранилищах секретов. Используйте
`TAURI_SIGNING_PRIVATE_KEY` и `TAURI_SIGNING_PRIVATE_KEY_PASSWORD`, а также платформенные секреты подписи для
notarization macOS и подписи сертификатом Windows. Никогда не коммитьте и не печатайте ключевой материал.

Генерация docs-site на VitePress `1.6.4` и security-проверки — отдельные границы, а не зависимости Tauri. Выбранный
профиль `ci` приходит из `ci-pack` и материализует управляемые workflow и setup action. См.
[справочник docs-site](../reference/docs-site.md) для отдельного шаблона сайта.

## Дальнейшие шаги

- [Справочник bootstrap](../reference/bootstrap.md) — CLI, плейсхолдеры, валидация, общий скелет, шаблоны, композиция
  агентов и унаследованные правила коммитов.
- [Стековые профили](../reference/stacks.md) — компоненты, проверки, уровни, пины и оговорки стеков.
- [Гейты](../reference/gates.md) и [Политика лицензий](../reference/license-policy.md) — сопоставление уровней и
  справочный отчёт о лицензиях.
- [Конфигурация](../reference/config.md) — `.devbase/config.toml`, `[license]` и переопределения.

DevBase skill и корневые `AGENTS.md`, root docs и `templates/planning-rules/**` (включая
`templates/planning-rules/commits.md`) DevBase остаются во владении отдельных изменений, включая изменение
`conventional-commits`.
