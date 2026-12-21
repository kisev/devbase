# Начало работы с DevBase

**Язык:** [English](../../en/tutorials/getting-started.md) | Русский

Этот учебник подключает DevBase в новом проекте через удалённые include из GitHub.

Компоненты — первичные подключаемые единицы. Профили — аддитивные пресеты над компонентами. Локальная копия
DevBase, символическая ссылка или путь `source` не требуются. Удалённый Taskfile временно загружает выбранный ref
для задач настройки и обслуживания. Хуки работают офлайн с локальной конфигурацией.

## Предварительные требования

- Сетевой доступ к GitHub, когда удалённые задачи загружают выбранный ref DevBase (по умолчанию `main`), и `git`.
- Python 3.12+ для инструмента DevBase (только стандартная библиотека). После настройки проект использует
  управляемую копию `.devbase/devbase.py`.
- `task` для контракта Taskfile и `lefthook` для локальных git-хуков.
- Установленный набор инструментов из явных версий mise в `mise.toml`. См.
  [Установку инструментов](../how-to/install-toolchain.md) и [Справочник по инструментам](../reference/toolchain.md).
- Инициализированный OpenSpec-проект для фиксации подключения и отклонений. См.
  [Управление](../explanation/governance.md).

## 1. Настройте компоненты

Создайте `.devbase/config.toml` (принадлежит проекту). Пример выбирает обязательный пресет `core`, отдельные
компоненты docs и python и не выбирает компоненты shell.

Удалённое подключение опускает `source`: это только локальное переопределение. Пресет `core` включает необязательные
`core.license` (MIT `LICENSE`) и `core.license-policy` (офлайн-проверка лицензий зависимостей) по умолчанию.
`[license]` задаёт детерминированных держателя и год, а поле `spdx` не требуется:

```toml
[devbase]
profiles = ["core"]
components = [
  "docs.ryl",
  "docs.tombi",
  "docs.markdownlint",
  "docs.mdformat",
  "python.ruff",
  "python.ty",
]
exclude_components = []
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = []
deny = []

[overrides]
exclude = []

[overrides.paths]
ruff = [".devbase"]
ty = []
```

Ключевые настройки:

- `profiles` выбирает пресеты (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci`,
  `security`). `core` применяется всегда.
- `components` подключает отдельные компоненты, включая компоненты невыбранных профилей.
- `exclude_components` удаляет необязательные компоненты. Обязательные runtime-компоненты `core.sync` и
  `core.taskfile` исключить нельзя.
- `python.ty` рендерит `ty.toml` с Python 3.12 и исключением `.devbase`.
- `python.ruff` рендерит `ruff.toml`.
- `docs.ryl` рендерит `.ryl.toml` с `ryl check .` и `ryl format --check .`.
- Остальные компоненты docs рендерят свои конфиги и проверки.

`source` необязателен: опускайте его для удалённого подключения. Локальный self-hosted DevBase хранит `source = "."`.
`--devbase DIR` переопределяет источник переданной копией для CI или тестов. `DEVBASE_SOURCE` — необязательное
переопределение удалённой задачи для офлайн-тестов, fixtures и разработки DevBase, а не часть конфигурации проекта по
умолчанию.

Удалённые задачи получают выбранный ref во временном каталоге или кэше инструмента и передают
`--devbase <checkout>` с удалённой семантикой в движок. `task dev:setup` создаёт `.devbase/config.toml` по умолчанию,
если он отсутствует, а затем синхронизирует управляемые файлы.

Манифест использует `schema_version = 3` с
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-character lowercase commit SHA>" }`.
URL — публичный HTTPS без токена. Для SHA-256 репозиториев используется полный 64-символьный commit SHA в нижнем
регистре. Теги релиза разрешаются в полный commit при sync, а движущиеся ссылки никогда не хранятся. Манифест также
записывает `base_fingerprint` и диагностический `base_revision`.

Поскольку ref по умолчанию — `main` (плавающий ref), более новый commit upstream ожидаем. Удалённый `dev:check` не
падает только из-за продвижения upstream и по-прежнему сообщает об изменённых или отсутствующих управляемых файлах.
Явный `task dev:sync` применяет обновления.

### Конфигурация лицензий

Лицензионный домен живёт в отдельном pack `packs/licenses/` (`license_policy.py`, `license-policy.toml`,
`LICENSE.tmpl`), а не в core-логике. Core рендерит универсальные плейсхолдеры `@@CONFIG:<path>@@` из
`.devbase/config.toml`.

`core.license` лёгкий и только с артефактом. Он использует `[license] copyright_holder` и `copyright_year`; поле
`spdx` не требуется и не валидируется.

Существующие проекты со своим `LICENSE` могут:

- сохранить его с `exclude_components = ["core.license"]` (тогда holder/year можно опустить);
- разрешить сообщённый `CONFLICT LICENSE` через `task dev:sync -- --resolve overwrite`.

Sync никогда не перезаписывает неуправляемую лицензию молча.

`[license.policy] allow`/`deny` и `[[license.policy.exceptions]]` — проверенные проектные переопределения, читаемые
pack. См. [Выбор политики лицензий](../how-to/choose-license-policy.md).

Проверка политики работает офлайн с Trivy `0.77.0` для Node `package-lock.json`, метаданными Python `.venv`
(предусловие `uv sync`) и метаданными Rust cargo/кэша (предусловие `cargo fetch --locked`). Отсутствующие метаданные
не влияют на commit или `fast`. Они валят `pre-push`/`full` явным предусловием и никогда не дают ложный зелёный
результат. `bun.lock` и `bun.lockb` неподдерживаемы и падают fail-closed. См.
[Справочник по политике лицензий](../reference/license-policy.md).

## 2. Сопоставьте гейты

Для нового проекта пример ниже можно пропустить. `task dev:setup` создаёт недостающий `.devbase/gates.toml`
по выбранным проверкам. Существующий файл проверяется и сохраняется. Добавьте в него проверки проекта и
обновляйте при подключении компонентов. Task предоставляет псевдонимы `fast`, `pre-push` и `full`. Одноимённые
задачи проекта имеют приоритет. Запустите `task dev:full`, чтобы выполнить все проверки из `full` напрямую.

Сопоставьте проектные гейты в `.devbase/gates.toml` (принадлежит проекту).

- Каждая ранее обязательная проверка должна остаться хотя бы в одном уровне.
- `full` должен содержать полный гейт перед merge.
- `[profile_checks]` должен сопоставить каждую обязательную проверку каждого выбранного компонента с задачей,
  входящей в `full`.
- Проверка политики лицензий работает только в `pre-push` и `full`, не в `fast`, и не имеет хука `pre-commit`.

```toml
required = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-docs-ryl-check",
  "dev:check-docs-ryl-format",
  "dev:check-docs-tombi-lint",
  "dev:check-docs-tombi-format",
  "dev:check-docs-markdownlint",
  "dev:check-docs-mdformat",
  "dev:check-python-ruff-check",
  "dev:check-python-ruff-format",
  "dev:check-python-ty",
]

fast = [
  "devbase-check",
  "lefthook-validate",
  "dev:check-docs-ryl-check",
  "dev:check-docs-ryl-format",
  "dev:check-docs-tombi-lint",
  "dev:check-docs-tombi-format",
  "dev:check-docs-markdownlint",
  "dev:check-docs-mdformat",
  "dev:check-python-ruff-check",
  "dev:check-python-ruff-format",
  "dev:check-python-ty",
]

pre-push = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-docs-ryl-check",
  "dev:check-docs-ryl-format",
  "dev:check-docs-tombi-lint",
  "dev:check-docs-tombi-format",
  "dev:check-docs-markdownlint",
  "dev:check-docs-mdformat",
  "dev:check-python-ruff-check",
  "dev:check-python-ruff-format",
  "dev:check-python-ty",
]

full = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-docs-ryl-check",
  "dev:check-docs-ryl-format",
  "dev:check-docs-tombi-lint",
  "dev:check-docs-tombi-format",
  "dev:check-docs-markdownlint",
  "dev:check-docs-mdformat",
  "dev:check-python-ruff-check",
  "dev:check-python-ruff-format",
  "dev:check-python-ty",
]

[profile_checks]
"core.sync-check" = "devbase-check"
"core.lefthook-validate" = "lefthook-validate"
"core.license-policy" = "dev:check-core-license-policy"
"docs.ryl-check" = "dev:check-docs-ryl-check"
"docs.ryl-format" = "dev:check-docs-ryl-format"
"docs.tombi-lint" = "dev:check-docs-tombi-lint"
"docs.tombi-format" = "dev:check-docs-tombi-format"
"docs.markdownlint" = "dev:check-docs-markdownlint"
"docs.mdformat" = "dev:check-docs-mdformat"
"python.ruff-check" = "dev:check-python-ruff-check"
"python.ruff-format" = "dev:check-python-ruff-format"
"python.ty" = "dev:check-python-ty"
```

Ключи проверок имеют вид `<profile>.<check_id>`. Валидация проверяет только проверки выбранных компонентов. Она
отклоняет маппинг, который удаляет обязательную проверку, исключает проверку из `full`, оставляет проверку выбранного
компонента несопоставленной или сопоставляет её с задачей, отсутствующей в `full`.

## 3. Подключите удалённый Taskfile

Корневой `taskfile.yml` остаётся проектным. Он подключает удалённый Taskfile DevBase с `flatten: true`. Это открывает
`dev:setup`, `dev:sync`, `dev:check`, `dev:gates`, `dev:measure` и сгенерированные проверки под именами `dev:*`.

Ref по умолчанию — `main`; теги релиза становятся обычной формой после релиза, а полный commit SHA необязателен:

```yaml
version: '3'

includes:
  devbase:
    taskfile: https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main
    flatten: true

tasks:
  test:
    desc: Project-owned smoke test
    cmds:
      - python3 -c "print('fixture test ok')"

  devbase-check:
    desc: Check DevBase managed files and gates for drift
    cmds:
      - task dev:check

  lefthook-validate:
    desc: Validate lefthook configuration
    cmds:
      - lefthook validate
```

Task кэширует загруженный удалённый Taskfile в кэше задач проекта. Этот кэш управляется инструментом и не является
принадлежащей проекту копией DevBase или коммитируемым файлом.

## 4. Добавьте удалённую конфигурацию lefthook

Проектный `lefthook.yml` ссылается на общую удалённую конфигурацию lefthook вместо локального фрагмента:

```yaml
# Project-owned entrypoint. Shared jobs come from the DevBase remote config;
# lefthook keeps its clone in its own git metadata cache.
remotes:
  - git_url: https://github.com/kisev/devbase.git
    ref: main
    configs:
      - remote/lefthook.yml
```

Общие задания детерминированы и ограничены файлами. Перед запуском они проверяют выбранные компоненты проекта, поэтому
инструменты невыбранных компонентов пропускаются, включая core-задания при исключении `core.lefthook`.

Генеративное LLM/OCR-ревью не выполняется в `pre-commit` или `pre-push`. Клон удалённой конфигурации lefthook — это
управляемые инструментом git-метаданные, а не принадлежащий проекту файл.

## 5. Выполните настройку и контракт Taskfile

Для тега замените `main` в обоих примерах. Task 3.55 и Lefthook 2.3.3 клонируют Git-источники по ветке или тегу.
Для коммита укажите `https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml` с полным SHA.
После настройки используйте `extends: [.devbase/lefthook.yml]` вместо `remotes` для синхронизированных хуков.
Проверьте источник при запросе доверия и данные лицензии, затем выполните `lefthook install` после настройки.

Запустите `task dev:setup` из корня проекта. Он временно загружает выбранный ref DevBase, записывает конфигурацию по
умолчанию при необходимости и синхронизирует выбранные управляемые файлы. Локальная копия, символическая ссылка или
путь source не требуются.

Затем используйте контракт Taskfile:

```bash
task dev:setup
task dev:sync -- --dry-run
task dev:sync
task dev:sync -- --resolve overwrite
task dev:check
task dev:gates
task dev:measure
```

CLI за этими задачами:

```text
python3 .devbase/devbase.py setup|sync|check|measure|gates [--project DIR] [--devbase DIR] [--remote]
python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]
```

### Sync, check и measure

`task dev:sync -- --dry-run` печатает запланированные изменения без записи.

`task dev:sync` временно загружает выбранный ref. Он:

- генерирует задачи `dev:check-<profile>-<id>` и задания lefthook по компонентам только для выбранных компонентов;
- пишет только управляемые назначения;
- создаёт настроенный MIT `LICENSE` через `core.license` и `dev:check-core-license-policy` через
  `core.license-policy` из pack `packs/licenses/`;
- записывает происхождение в `.devbase/manifest.json`.

Манифест содержит `schema_version = 3`, выбранные `components`, `base_source` с публичным HTTPS URL и точным полным
commit SHA, `base_fingerprint` на основе содержимого и диагностический `base_revision`. Теги разрешаются в полный
commit при sync, а движущиеся ссылки никогда не хранятся.

Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` устарели (`outdated`) и требуют явного
`task dev:sync` для обновления. Неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к
манифесту и версии. Повторный sync с неизменными входами — no-op.

`task dev:check` временно получает выбранную базу для удалённых проверок. В удалённой семантике более новый commit
upstream `main` нормален и сам по себе не валит проверку. Изменённые или отсутствующие управляемые файлы, ошибки
маппинга гейтов, устаревшие или неизвестные версии манифеста и диагностика по-прежнему падают fail-closed без записи.

Для закреплённого ref или явной локальной копии `dev:check` сообщает `STALE_BASE` и устаревшее происхождение
fail-closed. Он выходит ненулевым кодом при drift и никогда не изменяет файлы.

Явный `task dev:sync` — проверенный процесс обновления, записывающий обновлённые управляемые файлы и происхождение.
Закреплённый CI sync (`--devbase` без удалённой семантики) падает fail-closed до записи при несовпадении
отпечатка/commit или дрейфе и требует чистого no-op.

Офлайн-проверка только по манифесту (`offline manifest-only check`) без копии базы отклоняется, потому что не
может обнаружить дрейф базы или пересчитать отпечаток.

`task dev:measure` печатает длительности уровней и задач как JSON. Валидируйте гейты напрямую через
`python3 .devbase/devbase.py gates --project .`.

### Офлайн-политика лицензий

Запускайте офлайн-политику лицензий через CLI pack:

```bash
python3 .devbase/packs/licenses/license_policy.py licenses --project .
```

Используйте `--format json` для вывода JSON. Команда не пишет файлы и печатает детерминированные отсортированные
находки (`ALLOWED`, `DENIED`, `UNKNOWN`, `EXCEPTION`).

Она выходит с `0` при соответствии или когда нет распознаваемых либо неподдерживаемых манифестов зависимостей. Она
выходит с ненулевым кодом при:

- нарушениях или метаданных `UNKNOWN`;
- неподдерживаемых манифестах (включая `bun.lock` и `bun.lockb`);
- объявляющих манифестах с пустым инвентарём;
- неверной политике или конфигурации;
- ошибках сканера;
- отсутствии предусловий `uv sync`/`cargo fetch --locked`.

Канонический список неподдерживаемых манифестов и точный формат ошибок см. в
[Справочнике по политике лицензий](../reference/license-policy.md).

### Интеграция CI

В CI необязательный профиль `ci` материализует `.github/actions/devbase-setup/action.yml`. Он делает checkout точного
публичного HTTPS `base_source.commit` без токена в каталог cache/temp с ключом из URL и commit, проверяет commit и
передаёт `--devbase <checkout>` в `dev:check`/`dev:sync`.

Закреплённый CI `sync` печатает `No changes` или падает fail-closed при несовпадении commit или отпечатка либо при
дрейфе. Иначе требуется явный проверенный процесс обновления вместо auto-sync.

Управляемые workflow `devbase-*.yml` и setup action никогда не редактируются вручную. Принадлежащий проекту
`.github/workflows/ci.yml` владеет триггерами и никогда не записывается sync.

Удалённые задачи настройки получают выбранный ref явно. Команды движка работают с переданной копией и сами не
загружают `base_source`. Хуки работают офлайн с локальной конфигурацией и управляемым инструментом кэшем удалённой
конфигурации lefthook. См. [Настройку CI](../how-to/configure-ci.md) и [Справочник CI](../reference/ci.md).

### Необязательный профиль security

Необязательный профиль `security` — отдельный пресет с явным подключением над компонентами только с проверками
`security.secrets` и `security.vulnerabilities`. Один `core` его никогда не выбирает.

Он создаёт только две задачи в `full`:

- `dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`);
- `dev:check-security-vulnerabilities`
  (`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`).

Обе сопоставляются в `[profile_checks]` в `full` без добавления артефактов или хуков. `core.license-policy` и
`packs/licenses/` остаются авторитетными.

Для сканирования уязвимостей нужен заранее заполненный офлайн-кэш Trivy. Задайте `TRIVY_CACHE_DIR` и подготовьте его
на отдельном онлайн-шаге через `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`. Проверка падает
fail-closed при отсутствии кэша. Интеграция с CI принадлежит `ci-pack`. См.
[Профиль безопасности и проверки](../reference/security.md).

## Следующие шаги

- [Подключение компонентов](../how-to/adopt-components.md) — добавление или исключение отдельных компонентов, включая
  `core.license` и необязательный профиль `security`.
- [Выбор политики лицензий](../how-to/choose-license-policy.md) — настройка проектных переопределений политики и
  исключений.
- [Профиль безопасности и проверки](../reference/security.md) — необязательные security-компоненты, проверки только в
  `full` и офлайн-предусловие кэша Trivy.
- [Обновление базового содержимого](../how-to/update-base.md) и
  [Управление расхождениями](../how-to/manage-drift.md).
- Скопируйте рекомендованный процесс OpenSpec verify (`openspec-verify-change` / `opsx verify`) в собственные
  `AGENTS.md` и закрытие OpenSpec. Запускайте его перед архивом, исправляйте находки CRITICAL и записывайте результат.
  Он рекомендательный и никогда не является обязательным гейтом или CI-шагом; `task full` и
  `openspec validate --all` остаются обязательными. Sync не управляет `AGENTS.md`, документацией или
  `openspec/config.yaml`; включите навык через `openspec config profile` и `openspec update`, если он отсутствует.
  См. [Управление](../explanation/governance.md) и [Правила планирования](../explanation/planning-rules.md).
- Справочники: [компоненты](../reference/components.md), [стековые профили](../reference/stacks.md),
  [security](../reference/security.md), [конфигурация](../reference/config.md),
  [политика лицензий](../reference/license-policy.md), [CLI](../reference/cli.md), [гейты](../reference/gates.md) и
  [манифест](../reference/manifest.md).
