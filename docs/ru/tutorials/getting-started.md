# Начало работы с DevBase

**Язык:** [English](../../en/tutorials/getting-started.md) | Русский

Этот учебник подключает DevBase из локальной копии в новом проекте. Компоненты — первичные подключаемые единицы;
профили — аддитивные пресеты над компонентами. Работа идёт офлайн: хуки никогда не загружают DevBase или
конфигурацию по сети.

## Предварительные требования

- Локальная копия DevBase (например `../devbase` рядом с проектом).
- Python 3.12+ для инструмента DevBase (только стандартная библиотека): начальная загрузка запускает
  `../devbase/scripts/devbase.py`, затем проект использует управляемую копию `.devbase/devbase.py`.
- `task` для контракта Taskfile и `lefthook` для локальных git-хуков.
- Установленный набор инструментов из явных версий mise в `mise.toml`; см.
  [Установка инструментов](../how-to/install-toolchain.md) и [Справочник по инструментам](../reference/toolchain.md).
- Инициализированный OpenSpec-проект для фиксации подключения и отклонений; см.
  [Управление](../explanation/governance.md).

## 1. Настройте компоненты

Создайте `.devbase/config.toml` (принадлежит проекту). Пример выбирает обязательный пресет `core`, отдельные
компоненты docs и python и не выбирает компоненты shell. Пресет `core` включает необязательные `core.license` (MIT
`LICENSE`) и `core.license-policy` (офлайн-проверка лицензий зависимостей) по умолчанию; `[license]` задаёт
детерминированных держателя и год, а поле `spdx` не требуется:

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
source = "../devbase"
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

`source` указывает на локальную копию DevBase относительно проекта или абсолютный путь; `--devbase DIR` переопределяет
его другой переданной локальной/CI-копией. Движок и хуки никогда не загружают `base_source` или конфигурацию по сети.
`profiles` выбирает пресеты (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci`, `security`),
и `core` применяется всегда;
`components` подключает отдельные компоненты, включая компоненты невыбранных профилей; `exclude_components` удаляет
необязательные компоненты. Обязательные runtime-компоненты `core.sync` и `core.taskfile` исключить нельзя. Выбранный
компонент `python.ty` рендерит `ty.toml` с Python 3.12 и исключением `.devbase`; `python.ruff` рендерит `ruff.toml`;
`docs.ryl` рендерит `.ryl.toml` с `ryl check .` и `ryl format --check .`, а остальные компоненты docs рендерят свои
конфиги и проверки. `task dev:sync` разрешает переданную копию в манифест `schema_version = 3` с
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-character lowercase commit SHA>" }`
(публичный HTTPS, без токена; теги разрешаются в полный commit при sync, а движущиеся ссылки никогда не хранятся),
наряду с `base_fingerprint` и диагностическим `base_revision`. Локальный self-hosted DevBase хранит `source = "."`.

Лицензионный домен живёт в отдельном pack `packs/licenses/` (`license_policy.py`, `license-policy.toml`,
`LICENSE.tmpl`), а не в core-логике. Core рендерит универсальные плейсхолдеры `@@CONFIG:<path>@@` из
`.devbase/config.toml`. `core.license` лёгкий и только с артефактом, используя `[license] copyright_holder` и
`copyright_year`; поле `spdx` не требуется и не валидируется. Существующие проекты со своим `LICENSE` либо сохраняют его
с `exclude_components = ["core.license"]` (тогда holder/year можно опустить), либо разрешают сообщённый конфликт
`CONFLICT LICENSE` через `task dev:sync -- --resolve overwrite`; sync никогда не перезаписывает неуправляемую лицензию
молча. `[license.policy] allow`/`deny` и `[[license.policy.exceptions]]` — проверенные проектные переопределения,
читаемые pack (см. [Выбор политики лицензий](../how-to/choose-license-policy.md)); проверка политики работает офлайн с
Trivy `0.77.0` для Node `package-lock.json`, метаданными Python `.venv` (предусловие `uv sync`) и метаданными Rust
cargo/кэша (предусловие `cargo fetch --locked`). Отсутствующие метаданные не влияют на commit/`fast`; они валят
`pre-push`/`full` явным предусловием и никогда не дают ложный зелёный результат. `bun.lock` и `bun.lockb`
неподдерживаемы и падают fail-closed. См. [Справочник по политике лицензий](../reference/license-policy.md).

## 2. Сопоставьте гейты

Сопоставьте проектные гейты в `.devbase/gates.toml` (принадлежит проекту). Каждая ранее обязательная проверка должна
остаться хотя бы в одном уровне, `full` должен содержать полный гейт перед merge, а `[profile_checks]` должен
сопоставить каждую обязательную проверку каждого выбранного компонента с задачей, входящей в `full`. Проверка политики
лицензий работает только в `pre-push` и `full` (не в `fast`) и не имеет хука `pre-commit`:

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

Ключи проверок имеют вид `<profile>.<check_id>`. Валидация проверяет только проверки выбранных компонентов и отклоняет
маппинг, который удаляет обязательную проверку, исключает проверку из `full`, оставляет проверку выбранного компонента
несопоставленной или сопоставляет её с задачей, отсутствующей в `full`.

## 3. Подключите локальный фрагмент Taskfile

Корневой `taskfile.yml` остаётся проектным и включает локально синхронизированный фрагмент с `flatten: true`. Это делает
управляемые задачи доступными под их именами `dev:*` без какого-либо сетевого include:

```yaml
version: '3'

includes:
  devbase:
    taskfile: .devbase/taskfile.yml
    flatten: true

tasks:
  test:
    desc: Project-owned smoke test
    cmds:
      - python3 -c "print('fixture test ok')"

  devbase-check:
    desc: Check DevBase managed files and content fingerprint for drift
    cmds:
      - task dev:check

  lefthook-validate:
    desc: Validate lefthook configuration
    cmds:
      - lefthook validate
```

## 4. Расширьте локальный фрагмент lefthook

Проектный `lefthook.yml` расширяет локально синхронизированный фрагмент хуков; общие задания локальны и детерминированы:

```yaml
# Project-owned entrypoint. The shared jobs are local; nothing is fetched.
extends:
  - .devbase/lefthook.yml
```

## 5. Выполните bootstrap и контракт Taskfile

Поскольку `.devbase/taskfile.yml` не существует до первого sync, выполните bootstrap один раз напрямую с локальной
копией:

```bash
python3 ../devbase/scripts/devbase.py sync --project .
```

`source = "../devbase"` разрешает локальную копию, поэтому `--devbase` не нужен, если только не переопределяется этот
источник. Затем используйте контракт Taskfile:

```bash
task dev:sync -- --dry-run
task dev:sync
task dev:sync -- --resolve overwrite
task dev:check
task dev:measure
```

CLI за этими задачами:

```text
python3 .devbase/devbase.py sync|check|measure|gates [--project DIR] [--devbase DIR]
python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]
```

`task dev:sync -- --dry-run` печатает запланированные изменения без записи. `task dev:sync` генерирует задачи
`dev:check-<profile>-<id>` и задания lefthook по компонентам только для выбранных компонентов, пишет только управляемые
назначения и записывает происхождение в `.devbase/manifest.json` (`schema_version = 3`, выбранные `components`,
`base_source` с публичным HTTPS URL и точным полным commit SHA, `base_fingerprint` на основе содержимого и
диагностический `base_revision`). Теги разрешаются в полный commit при sync, а движущиеся ссылки никогда не хранятся.
Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` устарели (`outdated`) и требуют явного
`task dev:sync` для обновления; неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к
манифесту и версии. Он создаёт
настроенный MIT `LICENSE`
через `core.license` и `dev:check-core-license-policy` через `core.license-policy` из pack `packs/licenses/`. Повторный
sync с неизменными входами — no-op.

`task dev:check` пересчитывает `base_fingerprint` из переданной локальной/CI-копии и сообщает отсутствующие или
изменённые управляемые файлы, ошибки маппинга гейтов, устаревшее происхождение и устаревшее базовое содержимое
(`STALE_BASE`) fail-closed, выходя ненулевым кодом при drift и никогда не изменяя файлы. Локальный явный
`task dev:sync` — проверенный процесс обновления, записывающий обновлённые управляемые файлы и происхождение;
закреплённый CI sync (`--devbase`) падает fail-closed до записи при несовпадении отпечатка/commit или дрейфе и требует
чистого no-op. Офлайн-проверка только по манифесту (`offline manifest-only check`) без копии базы отклоняется, потому
что не может обнаружить дрейф базы или пересчитать отпечаток.
`task dev:measure` печатает длительности уровней и задач как JSON. Валидируйте гейты напрямую через
`python3 .devbase/devbase.py gates --project .`. Запускайте офлайн-политику лицензий через CLI pack:
`python3 .devbase/packs/licenses/license_policy.py licenses --project .` (или `--format json`); она не пишет файлы,
печатает детерминированные отсортированные находки (`ALLOWED`, `DENIED`, `UNKNOWN`, `EXCEPTION`), выходит с `0` при
соответствии или когда нет распознаваемых/неподдерживаемых манифестов зависимостей, и выходит ненулевым кодом при
нарушениях, метаданных `UNKNOWN`, неподдерживаемых манифестах (включая `bun.lock` и `bun.lockb`), объявляющих манифестах
с пустым инвентарём, неверной политике/конфигурации, ошибках сканера или отсутствии предусловий
`uv sync`/`cargo fetch --locked`. Канонический список неподдерживаемых манифестов и точный формат ошибок см. в
[Справочнике по политике лицензий](../reference/license-policy.md).

В CI необязательный профиль `ci` материализует `.github/actions/devbase-setup/action.yml`, который делает checkout
точного публичного HTTPS `base_source.commit` без токена в каталог `cache/temp` с ключом из URL и commit, проверяет
commit и передаёт `--devbase <checkout>` в `dev:check`/`dev:sync`. Закреплённый CI `sync` печатает `No changes` или
падает fail-closed при несовпадении commit/отпечатка или дрейфе; иначе требуется явный проверенный процесс обновления
вместо auto-sync. Управляемые workflow `devbase-*.yml` и setup action никогда не редактируются вручную, принадлежащий
проекту `.github/workflows/ci.yml` владеет триггерами и никогда не записывается sync, а хуки и команды движка никогда
не загружают base source или конфигурацию по сети. См. [Настройку CI](../how-to/configure-ci.md) и
[Справочник CI](../reference/ci.md).

Необязательный профиль `security` — отдельный пресет с явным подключением над компонентами только с проверками
`security.secrets` и `security.vulnerabilities`; один `core` его никогда не выбирает. Он создаёт только
`dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`) и
`dev:check-security-vulnerabilities`
(`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`)
только в `full`, сопоставляет их в `[profile_checks]` в `full` без добавления артефактов или хуков и оставляет
`core.license-policy` и `packs/licenses/` авторитетными. Для сканирования уязвимостей нужен заранее заполненный
офлайн-кэш Trivy (`TRIVY_CACHE_DIR`, подготавливаемый на отдельном онлайн-шаге через
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`),
а при его отсутствии проверка падает fail-closed; интеграция с CI принадлежит `ci-pack`. См.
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
  `AGENTS.md` и закрытие OpenSpec: запускайте его перед архивом, исправляйте находки CRITICAL и записывайте
  результат. Он рекомендательный и никогда не является обязательным гейтом или CI-шагом; `task full` и
  `openspec validate --all` остаются обязательными. Sync не управляет `AGENTS.md`, документацией или
  `openspec/config.yaml`; включите навык через `openspec config profile` и `openspec update`, если он отсутствует.
  См. [Управление](../explanation/governance.md) и [Правила планирования](../explanation/planning-rules.md).
- [Справочник: компоненты](../reference/components.md), [стековые профили](../reference/stacks.md),
  [security](../reference/security.md), [конфигурация](../reference/config.md),
  [политика лицензий](../reference/license-policy.md), [CLI](../reference/cli.md), [гейты](../reference/gates.md) и
  [манифест](../reference/manifest.md).
