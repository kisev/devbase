# Начало работы с DevBase

**Язык:** [English](../../en/tutorials/getting-started.md) | Русский

Этот учебник подключает DevBase в новом проекте через удалённые include из GitHub.

Компоненты — первичные подключаемые единицы. Профили — аддитивные пресеты над компонентами. Локальная копия
DevBase, символическая ссылка или путь `source` не требуются. Удалённый Taskfile временно загружает выбранный ref
для задач настройки и обслуживания. Хуки работают офлайн с локальной конфигурацией.

## Предварительные требования

- Сетевой доступ к GitHub, когда удалённые задачи загружают выбранный ref DevBase (по умолчанию `main`), и `git`.
- Python 3.12+ (только стандартная библиотека).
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

CI задаёт `DEVBASE_TASKFILE` до чтения файлов Task и передаёт `--devbase <checkout>` движку.

Манифест использует `schema_version = 3` с
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-character lowercase commit SHA>" }`.
URL — публичный HTTPS без токена. Для SHA-256 репозиториев используется полный 64-символьный commit SHA в нижнем
регистре. Теги релиза разрешаются в полный commit при sync, а движущиеся ссылки никогда не хранятся. Манифест также
записывает `base_fingerprint` и диагностический `base_revision`.

`task --offline dev:check` пересчитывает `base_fingerprint`, состав проверок и ожидаемые файлы по проверенным
данным. Обновления `main` применяет только `task dev:sync`. При расхождениях проверка завершается ошибкой.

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

vars:
  DEVBASE_TASKFILE_SHA256: &devbase_include_sha256 "<sha256-of-reviewed-remote-taskfile>"
includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE | default "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main"}}'
    flatten: true
    checksum: *devbase_include_sha256

tasks:
  test:
    desc: Project-owned smoke test
    cmds:
      - python3 -c "print('fixture test ok')"

  devbase-check:
    desc: Check DevBase managed files and gates for drift
    cmds:
      - task --offline dev:check

  lefthook-validate:
    desc: Validate lefthook configuration
    cmds:
      - lefthook validate
```

Проект и подключаемый Taskfile содержат исполняемый код. Проверьте их перед подтверждением доверия или
сменой контрольной суммы. Task загружает файл до проверки движка. Запускайте Task 3.55.0 с общим кешем
последовательно. Не добавляйте кеши в Git.

## 4. Настройте Lefthook

Добавьте в `lefthook.yml` следующие настройки, сохранив задания проекта:

```yaml
no_auto_install: true
remotes:
  - git_url: https://github.com/kisev/devbase.git
    ref: main
    configs: [remote/lefthook.yml]
pre-commit:
  jobs:
    - name: devbase-guard
      run: task --offline dev:hook-check
```

Для тега релиза замените `main` в обоих примерах. Для привязки к коммиту укажите полный SHA в `ref`
и в адресе Task по умолчанию: `https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml`.

## 5. Установите и проверьте

В корне Git-проекта выполните:

```bash
task dev:setup -- --target-commit <full-sha>
task --offline dev:check
task --offline dev:gates
task --offline fast
```

При первом запуске setup временно получает выбранную версию, создаёт недостающие настройки и гейты,
синхронизирует управляемые файлы. В `.devbase/` остаются только `.devbase/config.toml`, `.devbase/gates.toml`
и `.devbase/manifest.json`. Движок, проверки и пакеты хранятся во внешнем приватном кеше.
Перед запуском DevBase сверяет его содержимое с `runtime_sha256`.
Setup устанавливает хук Git pre-commit, который вызывает `task --offline dev:hook` даже для пустого коммита.
До запуска заданий проекта хук проверяет движок и файл запуска Lefthook. Тот вызывает
`task --offline dev:staged` с исходным индексом Git. При прямом запуске Lefthook защита действует
для подготовленных файлов и не гарантирует проверку пустого коммита.

После клонирования или потери кеша `task dev:setup` восстанавливает записанный коммит без правок отслеживаемых
файлов. Перед `task dev:sync` просмотрите план через `task dev:sync -- --dry-run`. Sync обновляет файлы
без переустановки хуков. Для старого пилотного проекта начните с [миграции](../how-to/update-base.md).

`task dev:check` сообщает о расхождениях (`STALE_BASE` при изменении базы). `task dev:gates` проверяет гейты.
`task dev:measure` выводит время выполнения в JSON. Неизвестные и невыбранные `dev:check-*` завершаются ошибкой.
Движок сам не загружает `base_source`. Одного манифеста для проверки недостаточно.
Манифесты с `schema_version = 1`, `schema_version = 2` или без контрольной суммы среды устарели (`outdated`).

### Офлайн-проверка лицензий

Task передаёт `DEVBASE_RUNTIME` дочерним процессам. Внутренние команды CLI:

```text
python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" setup|sync|check|measure|gates [--project DIR] [--devbase DIR] [--remote]
python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses [--project DIR] [--policy PATH] [--format text|json]
```

Запускайте выбранную проверку из корня проекта:

```bash
task --offline dev:check-core-license-policy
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
