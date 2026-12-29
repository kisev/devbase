# Dogfooding DevBase

**Язык:** [English](../../en/how-to/dogfood-devbase.md) | Русский

DevBase использует собственную модель компонентов через `.devbase/config.toml` и синхронизирует себя из локальной
копии. Потребители вместо этого используют удалённый Taskfile с `task dev:setup` и без локальной
копии DevBase.

Исходные шаблоны и исполняемые проверки лежат только в:

- `stacks/<profile>/` (`files/` шаблоны, фрагменты хуков и `stacks/<profile>/checks.toml` с полем `component`);
- отдельном паке лицензий в `packs/licenses/` (`license_policy.py`, `LICENSE.tmpl`).

Активные корневые конфигурационные файлы репозитория — **материализованные управляемые файлы**, записанные в
`.devbase/manifest.json`, а не исходники шаблонов. К ним относятся:

- `.editorconfig`, `.ryl.toml`, `tombi.toml`, `.markdownlint-cli2.jsonc`, `.mdformat.toml`, `ruff.toml`, `ty.toml` и
  `LICENSE`;
- `.devbase/manifest.json`, `config.toml`, `gates.toml`.

Sync записывает их материализованными управляемыми файлами, перечисленными в `.devbase/manifest.json`.

## Как запустить тесты DevBase

Активируйте mise и выполните команды в корне DevBase. При изменении файла `uv.lock` повторите
`uv sync --locked`. Даже для `task fast` нужно окружение разработки, чтобы `ty` мог проверить импорты в тестах.

```bash
mise install
uv sync --locked
task test
```

По умолчанию DevBase запускает `uv run --locked --offline pytest` с pytest-xdist. Для последовательной
отладки отдельного модуля выполните `uv run --locked --offline pytest -n 0 tests/test_toolchain.py`.
Команды `task pre-push` и `task full` запускают тесты по одному разу. Хуки коммита и `task fast` их пропускают.

## Собственный выбор DevBase

DevBase использует dogfooding выбора компонентов с пресетами `core` и `ci` плюс явные компоненты docs и python,
которые реально применяет, и `exclude_components = []`. Shell-компоненты опущены, потому что в репозитории нет
shell-скриптов:

```toml
[devbase]
profiles = ["core", "ci"]
components = [
  "docs.ryl",
  "docs.tombi",
  "docs.markdownlint",
  "docs.mdformat",
  "python.ruff",
  "python.ty",
]
exclude_components = []
source = "."
extensions = []

[license]
copyright_holder = "<copyright holder>"
copyright_year = "2026"
```

Change stack-expansion добавляет расширенные компоненты Python/Rust и необязательные стековые профили
TypeScript/Go. CI pack добавляет необязательный профиль `ci` над `ci.actionlint`, `ci.zizmor` и `ci.github`.

DevBase использует dogfooding явного набора компонентов docs и python (`docs.*`, `python.ruff`, `python.ty`) и
выбирает `profiles = ["core", "ci"]`. Он не выбирает `python.uv`, `python.pytest`, `rust.*`, `typescript.*`, `go.*`
или shell-компоненты, и явный набор компонентов docs/python остаётся неизменным.

Изменения движка, проверок, пинов и документации меняют `base_fingerprint`. Явный resync через `task dev:sync`
обновляет `.devbase/manifest.json` и выбранные управляемые выходы без изменения выбранного
набора компонентов. См. [Стековые профили и предпочтительные зависимости](../reference/stacks.md) и
[Справочник CI](../reference/ci.md).

## Компоненты лицензий и проверки CI

Поскольку `core` применяется всегда, итоговый выбор включает `core.license` и `core.license-policy`.

Core не содержит лицензионной логики. Он рендерит универсальные плейсхолдеры `@@CONFIG:<path>@@` из
`.devbase/config.toml`. Пак `packs/licenses/` поставляет `LICENSE.tmpl` и адаптер `license_policy.py`.

`core.license` — лёгкий компонент только с артефактом. Он использует `[license] copyright_holder` и
`copyright_year` без поля `spdx`, которое не требуется и не валидируется, и материализует корневой `LICENSE`.

Корневой `.devbase/gates.toml` сопоставляет
`"core.license-policy" = "dev:check-core-license-policy"` в `required`, `pre-push` и `full` только (не в `fast`). Эта
проверка запускает `python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`
без хука `pre-commit`.

Он также сопоставляет выбранные проверки CI:

- `"ci.actionlint" = "dev:check-ci-actionlint"`;
- `"ci.zizmor" = "dev:check-ci-zizmor"`.

Обе сгенерированные задачи присутствуют в `required`, `fast`, `pre-push` и `full`.

Дерево исходников использует этот выбор для материализации:

- активных корневых конфигов и `LICENSE`;
- управляемых файлов pack;
- управляемых workflow `.github/workflows/devbase-*.yml`;
- `.github/actions/devbase-setup/action.yml`.

Принадлежащий проекту `.github/workflows/ci.yml` никогда не создаётся и не управляется.

Для проверки состояния self-hosted репозитория:

```bash
task dev:sync -- --dry-run
task dev:check
task fast
task --offline dev:check-core-license-policy
```

`task dev:sync -- --dry-run` должен быть no-op, а `task dev:check` должен проходить, когда управляемые файлы совпадают
с исходными шаблонами и выбранными компонентами. Управляемые workflow `devbase-*.yml` и action `devbase-setup`
никогда не редактируются вручную.

## Происхождение self-hosted репозитория

Self-hosted DevBase использует `source = "."`. Его манифест использует `schema_version = 3` с:

- `base_source`: `url = "https://github.com/kisev/devbase.git"` и полный 40-символьный commit SHA в нижнем регистре
  (64 символа для SHA-256 репозиториев), разрешённый из локальной копии при sync. Теги разрешаются в полные коммиты,
  а движущиеся ссылки никогда не хранятся;
- `base_fingerprint`;
- диагностический `base_revision`.

`dev:check` пересчитывает `base_fingerprint` из переданной локальной копии и сообщает `STALE_BASE` или устаревшее
происхождение fail-closed без записи.

Явный `dev:sync` — проверенный процесс обновления. Закреплённый CI sync (`--devbase` без удалённой семантики) падает
fail-closed до записи, если commit, отпечаток и дерево/манифест не образуют чистый no-op. Офлайн-проверка только по
манифесту отклоняется.

## Удалённые потребители

Удалённые потребители используют:

- удалённый include Taskfile
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- проектный файл `.pre-commit-config.yaml` для prek;
- `task dev:setup`.

Потребителям не нужна локальная копия DevBase.
`task dev:setup` настраивает новый проект, а в существующем клоне восстанавливает `base_source.commit`.
Эта команда устанавливает офлайн-хук Git. Закреплённую версию обновляет только `task dev:sync`.
Движок использует проверенные локальные файлы и сам не загружает `base_source`.
CI задаёт `DEVBASE_SOURCE` и `DEVBASE_TASKFILE` до запуска Task.

Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` устарели и требуют явного
`task dev:sync` для обновления. Неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к манифесту
и версии.

Коммит, меняющий только `HEAD`, не создаёт `STALE_BASE`. Незакоммиченное локальное содержимое представлено отпечатком,
пока `base_source.commit` остаётся точным HEAD. Изменённое содержимое базы, включая
`packs/licenses/license_policy.py`, требует явного sync.

## Границы CI и офлайна

Выбранный компонент `ci.github` материализует `.github/actions/devbase-setup/action.yml`. Он делает checkout точного
публичного HTTPS `base_source.commit` без токена в каталог cache/temp с ключом из URL и commit, проверяет commit и
передаёт `--devbase <checkout>` в `dev:check`/`dev:sync`.

Закреплённый CI `sync` печатает `No changes` или падает fail-closed при несовпадении или дрейфе. Требуется явный
проверенный процесс обновления вместо auto-sync.

Security workflow использует сгенерированные задачи секретов и офлайн-уязвимостей необязательного профиля security с
явной границей кэша Trivy. Он никогда не дублирует `core.license-policy`.

Docs-site workflow собирает статический вывод Node LTS/npm для Pages без пина Bun, core-пина VitePress или серверного
runtime.

Офлайн-аудит лицензий сообщает о неполных данных и неподдерживаемых входах, включая `bun.lock` и `bun.lockb`.
Нехватка метаданных или конфликт не блокируют тесты, CI и выпуск. Изучите отчёт и отдельно подготовьте инструменты.
Старые настройки `[license.policy]` в существующих файлах игнорируются. Повреждение среды исполнения или
отсутствие обязательной задачи по-прежнему приводит к ошибке проверки.

См. [Справочник по компонентам](../reference/components.md), [Справочник по конфигурации](../reference/config.md),
[Справочник по политике лицензий](../reference/license-policy.md) и [Архитектуру](../explanation/architecture.md).
