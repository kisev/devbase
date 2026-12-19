# Подключение компонентов

**Язык:** [English](../../en/how-to/adopt-components.md) | Русский

Компоненты — первичные подключаемые единицы. Профили (`core`, `docs`, `shell`, `python`, `rust`, `node`) — пресеты,
объединяющие компоненты своего профиля; `core` применяется всегда. Профили и компоненты определяются централизованным
foundation-каталогом. Проекты выбирают пресеты через `profiles`, подключают отдельные компоненты через `components` и
удаляют необязательные через `exclude_components` в `.devbase/config.toml`.

## Подключение одного компонента

Добавьте компонент без выбора всего его пресета. Этот пример выбирает пресет `core` и только `docs.ryl`:

```toml
[devbase]
profiles = ["core"]
components = ["docs.ryl"]
exclude_components = []
source = "../devbase"
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

После `task dev:sync` материализуются только core-артефакты (включая `LICENSE` из `core.license` и сгенерированную
задачу `dev:check-core-license-policy` из `core.license-policy`, поставляемую pack `packs/licenses/`) плюс `.ryl.toml`,
сгенерированные задачи `dev:check-docs-ryl-check` и `dev:check-docs-ryl-format` и задания хуков `docs.ryl`. Никакие
другие артефакты, задачи или задания хуков docs не появляются.

## Исключение компонента из пресета

Удалите необязательный компонент из выбранного пресета:

```toml
[devbase]
profiles = ["core", "docs"]
components = []
exclude_components = ["docs.tombi"]
source = "../devbase"
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

Артефакты, проверки и задания хуков Tombi опускаются, пока остальные компоненты docs остаются. Исключение обязательного
runtime-компонента (`core.sync`, `core.taskfile`) или неизвестного компонента валит проверку до записи любого файла.

## Существующие компоненты лицензии и политики лицензий

Пресет `core` включает два необязательных лицензионных компонента из отдельного pack `packs/licenses/`: `core.license`
(лёгкий MIT `LICENSE` только с артефактом, использующий `[license] copyright_holder` и `copyright_year` через
универсальные плейсхолдеры `@@CONFIG:<path>@@`; поле `spdx` не требуется и не валидируется) и `core.license-policy`
(офлайн-проверка лицензий зависимостей и сгенерированная задача `dev:check-core-license-policy` только в
`pre-push`/`full`, без хука `pre-commit`). Проект, уже имеющий собственный `LICENSE`, может сохранить его, исключив
`core.license`; тогда holder/year в `[license]` можно опустить, и sync не сообщает конфликт `LICENSE`:

```toml
[devbase]
profiles = ["core"]
components = []
exclude_components = ["core.license"]
source = "../devbase"
extensions = []
```

Если `LICENSE` неуправляем, а `core.license` остаётся выбранным, sync сообщает `CONFLICT LICENSE` и никогда его не
перезаписывает, пока вы либо сохраняете файл через исключение выше, либо явно выполняете
`task dev:sync -- --resolve overwrite`, чтобы принять MIT. Исключение `core.license-policy` удаляет его сгенерированную
задачу, требование pack и требование гейта; в отличие от `trivy`, сам компонент можно исключить (Trivy — обязательный
инструмент, пока компонент выбран). Pack читает `[license.policy] allow/deny` и `[[license.policy.exceptions]]` из
`.devbase/config.toml`; эти переопределения описаны в [Выборе политики лицензий](choose-license-policy.md) и
[Справочнике по политике лицензий](../reference/license-policy.md).

## Base source и воспроизводимость

`source = "../devbase"` указывает на переданную локальную копию DevBase; `--devbase DIR` переопределяет её другой
локальной копией (например точной commit-копией из CI). Движок и хуки никогда не загружают base source или конфигурацию
по сети. После `task dev:sync` `.devbase/manifest.json` использует `schema_version = 3` и записывает
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-char lowercase commit SHA>" }` наряду
с `base_fingerprint` и диагностическим `base_revision`. Тег может разрешаться в полный commit при sync, но записывается
только разрешённый commit; движущиеся ссылки никогда не хранятся. Локальный self-hosted DevBase хранит `source = "."` и
разрешает `base_source` из своей локальной копии.

Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` сообщаются как устаревшие и требуют
явного локального `task dev:sync` для обновления; неизвестные или неподдерживаемые версии падают fail-closed с
указанием пути к манифесту и версии. `dev:check` пересчитывает `base_fingerprint` из переданной копии и сообщает
`STALE_BASE`/устаревшее происхождение fail-closed без записи. Локальный явный `dev:sync` — проверенный процесс
обновления, записывающий обновлённые управляемые файлы/происхождение; закреплённый CI sync (`--devbase`) падает
fail-closed до записи при несовпадении или дрейфе и требует чистого no-op. Офлайн-проверка только по манифесту
отклоняется, потому что не может обнаружить дрейф базы или пересчитать отпечаток.

Будущий необязательный CI pack (не поставляемый core в этом изменении) разрешает публичный HTTPS `base_source.url` без
токена, делает checkout точно `base_source.commit` в каталог `cache/temp` с ключом из URL и commit, проверяет
commit и передаёт `--devbase <checkout>` в `dev:check` и `dev:sync`. CI `sync` разрешён только когда пересчитанный
отпечаток совпадает с манифестом; несовпадение падает fail-closed и требует явного проверенного процесса обновления,
но не auto-sync.

## Руководство по процессу OpenSpec verify

Подключившиеся проекты копируют рекомендованный процесс OpenSpec verify в собственные `AGENTS.md` и закрытие
OpenSpec: запускайте `openspec-verify-change` (`opsx verify`) перед архивированием, исправляйте находки CRITICAL и
записывайте результат. Он рекомендательный, а не обязательный гейт или CI-шаг; `task full` и
`openspec validate --all` остаются обязательными. Если навык отсутствует, включите его через `openspec config profile`
и `openspec update`. Sync не управляет `AGENTS.md`, документацией или `openspec/config.yaml`, поэтому копируйте
копируемые фрагменты из `templates/planning-rules/` и см. [Управление](../explanation/governance.md).

## Пресеты и валидация

Выбор пресета профиля эквивалентен выбору всех его компонентов: `core` даёт `core.sync`, `core.taskfile`,
`core.lefthook`, `core.editorconfig`, `core.license` и `core.license-policy`; `docs` даёт `docs.ryl`, `docs.tombi`,
`docs.markdownlint` и `docs.mdformat`; `shell` даёт `shell.shellcheck` и `shell.shfmt`; `python` даёт `python.ruff` и
`python.ty`; `rust` даёт `rust.rustfmt` и `rust.clippy`; `node` даёт только `node.oxlint` и `node.oxfmt`, причём
`oxfmt` — обязательный форматтер. Каждая обязательная проверка выбранного компонента должна быть сопоставлена в
`[profile_checks]` в `.devbase/gates.toml`, включая `"core.license-policy" = "dev:check-core-license-policy"` в
`pre-push`/`full`; см. [Справочник по гейтам](../reference/gates.md) и
[Справочник по компонентам](../reference/components.md).
