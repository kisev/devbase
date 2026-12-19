# Компоненты и профили

**Язык:** [English](../../en/reference/components.md) | Русский

Компоненты — первичные подключаемые единицы. Профили (`core`, `docs`, `shell`, `python`, `rust`, `node`) — аддитивные
пресеты над компонентами профиля; `core` применяется всегда. Пресет профиля по-прежнему эквивалентен выбору всех его
компонентов. Только выбранные компоненты материализуют файлы, генерируют задачи `dev:check-<profile>-<id>` и
разворачивают задания lefthook по компонентам. Каталог foundation централизован: профили и компоненты определяются
движком и файлами проверок/шаблонов профиля в `stacks/<profile>/`.

## Каталог компонентов

| Компонент | Пресет профиля | Артефакты | Проверки / генерируемые задачи | Задания хуков |
| --- | --- | --- | --- | --- |
| `core.sync` | `core` (обязательный runtime) | `.devbase/devbase.py` и контракт sync | `core.sync-check` -> `dev:check-core-sync-check` | нет |
| `core.taskfile` | `core` (обязательный runtime) | `.devbase/taskfile.yml` | нет (фасад `dev:sync`, `dev:check`, `dev:measure`) | нет |
| `core.lefthook` | `core` | `.devbase/lefthook.yml` | `core.lefthook-validate` -> `dev:check-core-lefthook-validate` | общая проводка заданий |
| `core.editorconfig` | `core` | `.editorconfig` | нет | нет |
| `core.license` | `core` | `LICENSE` (MIT) | нет (лёгкий компонент только с артефактом; без валидации `spdx`) | нет |
| `core.license-policy` | `core` | нет (CLI/политика license pack в `.devbase/packs/licenses/`) | `core.license-policy` -> `dev:check-core-license-policy` (`python3 .devbase/packs/licenses/license_policy.py licenses --project .`, `pre-push`/`full`) | нет |
| `docs.ryl` | `docs` | `.ryl.toml` | `docs.ryl-check`, `docs.ryl-format` -> `dev:check-docs-ryl-check`, `dev:check-docs-ryl-format` | `ryl-check`, `ryl-format` |
| `docs.tombi` | `docs` | `tombi.toml` | `docs.tombi-lint`, `docs.tombi-format` -> `dev:check-docs-tombi-lint`, `dev:check-docs-tombi-format` | `tombi-lint`, `tombi-format` |
| `docs.markdownlint` | `docs` | `.markdownlint-cli2.jsonc` | `docs.markdownlint` -> `dev:check-docs-markdownlint` | `markdownlint` |
| `docs.mdformat` | `docs` | `.mdformat.toml` | `docs.mdformat` -> `dev:check-docs-mdformat` | `mdformat` |
| `shell.shellcheck` | `shell` | `.shellcheckrc` | `shell.shellcheck` -> `dev:check-shell-shellcheck` | `shellcheck` |
| `shell.shfmt` | `shell` | нет (использует `.shellcheckrc`, если выбран) | `shell.shfmt` -> `dev:check-shell-shfmt` | `shfmt` |
| `python.ruff` | `python` | `ruff.toml` | `python.ruff-check`, `python.ruff-format` -> `dev:check-python-ruff-check`, `dev:check-python-ruff-format` | `ruff-check`, `ruff-format` |
| `python.ty` | `python` | `ty.toml` | `python.ty` -> `dev:check-python-ty` (`ty check .`) | нет (типы работают в уровнях) |
| `rust.rustfmt` | `rust` | `rustfmt.toml` | `rust.rustfmt` -> `dev:check-rust-rustfmt` | `rustfmt` |
| `rust.clippy` | `rust` | `clippy.toml` | `rust.clippy` -> `dev:check-rust-clippy` | нет (clippy работает в уровнях) |
| `node.oxlint` | `node` | `.oxlintrc.json` | `node.oxlint` -> `dev:check-node-oxlint` | `oxlint` |
| `node.oxfmt` | `node` | `.oxfmtrc.json` (обязательный форматтер) | `node.oxfmt` -> `dev:check-node-oxfmt` | нет (проверка работает в уровнях `fast`/`full`) |

Пресет `core` включает два лицензионных компонента по умолчанию: `core.license` — лёгкий компонент только с
артефактом, рендерящий MIT `LICENSE` из шаблона `packs/licenses/LICENSE.tmpl` с универсальными значениями
`@@CONFIG:<path>@@` для `[license] copyright_holder` и `copyright_year` (поле `spdx` не требуется и не валидируется),
а `core.license-policy` запускает офлайн-проверку лицензий зависимостей через отдельный pack `packs/licenses/`.
Лицензионный домен не входит в core-логику: у core нет валидации лицензий или встроенного вычислителя, а pack владеет
`license_policy.py`, `license-policy.toml` и `LICENSE.tmpl`. `core.license-policy` работает только в `pre-push` и
`full` (не в `fast`) и не имеет хука `pre-commit`. Существующие проекты могут исключить `core.license`, чтобы сохранить
свою лицензию, и исключить `core.license-policy`, чтобы убрать его задачу, pack и требование гейта. См.
[Справочник по политике лицензий](license-policy.md) для уровней, переопределений, офлайн-метаданных, поведения CLI и
границы pack.

Профиль Node имеет ровно два компонента: `node.oxlint` и `node.oxfmt`. `oxfmt` — обязательный форматтер; никаких
дополнительных компонентов форматтера, шаблонов, проверок, хуков или канонических пинов не поставляется. Проверка типов
Python-профиля — `python.ty` с `ty.toml` для Python 3.12 и исключением `.devbase`.

## Обязательные runtime-компоненты

`core.sync` и `core.taskfile` нельзя исключить. Неизвестные компоненты и исключение обязательных валят `sync` и `check`
до записи любого файла. `exclude_components` удаляет необязательные компоненты из итогового выбора; например
`exclude_components = ["core.license"]` сохраняет существующий неуправляемый `LICENSE` без настройки `[license]`.

## Контракты проверок

Каждый `stacks/<profile>/checks.toml` объявляет исполняемые контракты с полями `id`, `component`, `tool`,
`description`, `command` и `tiers`. `sync` рендерит только проверки выбранных компонентов как управляемые задачи
`dev:check-<profile>-<id>` в `.devbase/taskfile.yml`. Каждая обязательная проверка выбранного компонента должна быть
сопоставлена в `[profile_checks]` в `.devbase/gates.toml` с задачей, входящей в `full`; ключи проверок имеют вид
`<profile>.<check_id>`. Проверка `core.license-policy` — проверка `pre-push`/`full`, и её нельзя помещать в `fast` или
commit-хук. См. [Конфигурацию](config.md), [Гейты](gates.md) и [CLI](cli.md).
