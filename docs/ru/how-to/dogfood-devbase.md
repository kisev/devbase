# Dogfooding DevBase

**Язык:** [English](../../en/how-to/dogfood-devbase.md) | Русский

DevBase использует собственную компонентную модель через `.devbase/config.toml` и синхронизирует себя из локальной
копии. Исходные шаблоны и исполняемые проверки лежат только в `stacks/<profile>/` (шаблоны `files/`, фрагменты хуков и
`stacks/<profile>/checks.toml` с полем `component`) плюс отдельный license pack в `packs/licenses/` (`license_policy.py`,
`license-policy.toml`, `LICENSE.tmpl`). Активные проектные конфигурационные файлы в корне репозитория — `.editorconfig`,
`.ryl.toml`, `tombi.toml`, `.markdownlint-cli2.jsonc`, `.mdformat.toml`, `ruff.toml`, `ty.toml`, `LICENSE` и
управляемые файлы `.devbase/`, включая `.devbase/packs/licenses/`, — **материализованные управляемые файлы**:
материализованными управляемыми файлами они записаны в `.devbase/manifest.json`, а не являются исходниками шаблонов.

## Собственный выбор DevBase

DevBase применяет dogfooding выбора компонентов с пресетами `core` и `ci` плюс явные компоненты docs и python,
которые реально использует, и `exclude_components = []`. Он не выбирает shell-компоненты, потому что в репозитории нет shell-скриптов:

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

[license.policy]
allow = []
deny = []
```

Изменение stack-expansion добавляет расширенные компоненты Python/Rust и необязательные стековые профили
TypeScript/Go, а CI pack добавляет необязательный профиль `ci` над `ci.actionlint`, `ci.zizmor` и `ci.github`.
DevBase применяет dogfooding явного набора компонентов docs и python (`docs.*`, `python.ruff`, `python.ty`) и выбирает
`profiles = ["core", "ci"]`; он не выбирает `python.uv`, `python.pytest`, `rust.*`, `typescript.*`, `go.*` или
shell-компоненты, и явный набор компонентов docs/python не меняется. Изменения движка, проверок, пинов и документации
меняют `base_fingerprint`, поэтому явный `task dev:sync` обновляет `.devbase/devbase.py`, `.devbase/manifest.json` и
выбранные управляемые результаты без изменения выбранного набора компонентов. См.
[Стековые профили и предпочтительные зависимости](../reference/stacks.md) и [Справочник CI](../reference/ci.md).

Поскольку `core` применяется всегда, итоговый выбор включает `core.license` и `core.license-policy`. У core нет
лицензионной логики: он рендерит универсальные плейсхолдеры `@@CONFIG:<path>@@` из `.devbase/config.toml`, а pack
`packs/licenses/` поставляет `LICENSE.tmpl`, standalone CLI `license_policy.py` и `license-policy.toml`. `core.license`
лёгкий и только с артефактом, используя `[license] copyright_holder` и `copyright_year` без поля `spdx`, которое не
требуется и не валидируется; он материализует корневой `LICENSE`. Корневой `.devbase/gates.toml` сопоставляет
`"core.license-policy" = "dev:check-core-license-policy"` в `required`, `pre-push` и `full` (не в `fast`), и эта проверка
запускает `python3 .devbase/packs/licenses/license_policy.py licenses --project .` без хука `pre-commit`. Он также
сопоставляет выбранные CI-проверки `"ci.actionlint" = "dev:check-ci-actionlint"` и
`"ci.zizmor" = "dev:check-ci-zizmor"` с обеими сгенерированными задачами в `required`, `fast`, `pre-push` и `full`.
Дерево исходников с этим выбором материализует активные корневые конфиги, лицензию, управляемые файлы pack, управляемые
workflow `.github/workflows/devbase-*.yml` и `.github/actions/devbase-setup/action.yml`; принадлежащий проекту
`.github/workflows/ci.yml` никогда не создаётся и не управляется. Для проверки self-hosted состояния:

```bash
task dev:sync -- --dry-run
task dev:check
task fast
python3 .devbase/packs/licenses/license_policy.py licenses --project .
```

`task dev:sync -- --dry-run` должен быть no-op, а `task dev:check` — проходить, когда управляемые файлы совпадают с
исходными шаблонами и выбранными компонентами. Управляемые workflow `devbase-*.yml` и action `devbase-setup` никогда не
редактируются вручную. Self-hosted DevBase использует `source = "."`; его манифест использует
`schema_version = 3` и записывает `base_source` (`url = "https://github.com/kisev/devbase.git"` и полный 40-символьный
commit SHA в нижнем регистре, разрешённый из локальной копии при sync; теги разрешаются в полные commit, а движущиеся
ссылки никогда не хранятся) наряду с `base_fingerprint` и диагностическим `base_revision`. `dev:check` пересчитывает
`base_fingerprint` из переданной локальной копии и сообщает `STALE_BASE`/устаревшее происхождение fail-closed без
записи; локальный явный `dev:sync` — проверенный процесс обновления, а закреплённый CI sync (`--devbase`) падает
fail-closed до записи, если commit, отпечаток и дерево/манифест не образуют чистый no-op. Офлайн-проверка только по
манифесту отклоняется. Движок и хуки никогда не обращаются к сети. Legacy-манифесты `schema_version = 1` и
`schema_version = 2` без `base_source` устарели и требуют явного локального `task dev:sync` для обновления;
неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к манифесту и версии.

Коммит, меняющий только `HEAD`, не сообщает `STALE_BASE`; незакоммиченное локальное содержимое представлено отпечатком,
пока `base_source.commit` остаётся точным HEAD. Изменённое базовое содержимое (включая `packs/licenses/license-policy.toml`)
требует явного sync. Выбранный компонент `ci.github` материализует `.github/actions/devbase-setup/action.yml`, который
делает checkout точно публичного HTTPS `base_source.commit` без токена в каталог `cache/temp` с ключом из URL и
commit, проверяет commit и передаёт `--devbase <checkout>` в `dev:check`/`dev:sync`; закреплённый CI `sync` печатает
`No changes` или падает fail-closed при несовпадении/дрейфе, а вместо auto-sync требуется явный проверенный процесс
обновления. Security workflow использует сгенерированные задачи секретов/офлайн-уязвимостей необязательного профиля
security с явной границей кэша Trivy и никогда не дублирует `core.license-policy`; docs-site workflow собирает
статический вывод Node LTS/npm для Pages без пина Bun, core-пина VitePress или серверного runtime. Отсутствующие
метаданные Python `.venv` (`uv sync`) или кэша Rust cargo
(`cargo fetch --locked`) не влияют на commit или `task fast`; они валят `pre-push`/`full` явным предусловием и никогда не
дают ложный зелёный результат. Офлайн-проверка лицензий не пишет файлы и выходит с `0`, когда лицензии зависимостей
соответствуют политике или когда нет распознаваемых/неподдерживаемых манифестов зависимостей; она падает fail-closed на
неподдерживаемых манифестах (включая `bun.lock` и `bun.lockb`) или объявляющих манифестах с пустым инвентарём
зависимостей. См. [Справочник по компонентам](../reference/components.md),
[Справочник по конфигурации](../reference/config.md),
[Справочник по политике лицензий](../reference/license-policy.md) и
[Архитектуру](../explanation/architecture.md).
