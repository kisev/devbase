# Гейты

**Язык:** [English](../../en/reference/gates.md) | Русский

`.devbase/gates.toml` сопоставляет задачи проекта с уровнями `fast`, `pre-push` и `full`, а `[profile_checks]`
сопоставляет каждую обязательную проверку выбранных компонентов с задачей, которая должна присутствовать в `full`.

## Уровни

- `fast` — форматирование, lint и проверки типов внутреннего цикла на изменённых поверхностях; без тяжёлой сборки, E2E,
  кросс-платформенной или сетевой работы.
- `pre-push` — ограниченная unit-проверка и быстрые статические проверки; тяжёлые проверки по умолчанию исключены.
  Здесь работает офлайн-проверка политики лицензий.
- `full` — полный гейт перед merge в CI или merge queue; включает каждую ранее обязательную проверку, включая проверку
  политики лицензий.

Перенос проверки на более тяжёлый уровень разрешён; удалять обязательную проверку нельзя. `full` остаётся обязательным
перед merge.

## `[profile_checks]`

Ключи имеют вид `<profile>.<check_id>` и сопоставляются с задачей, запускаемой в `full`. Валидация проверяет только
проверки выбранных компонентов и падает, называя недостающую проверку, когда обязательная проверка или обязательная
проверка выбранного компонента не сопоставлена или отсутствует в `full`. Для выбора из учебника (`core` плюс компоненты
docs и python, без shell; `core` включает `core.license` и `core.license-policy`):

- `"core.sync-check" = "devbase-check"`
- `"core.lefthook-validate" = "lefthook-validate"`
- `"core.license-policy" = "dev:check-core-license-policy"`
- `"docs.ryl-check" = "dev:check-docs-ryl-check"`
- `"docs.ryl-format" = "dev:check-docs-ryl-format"`
- `"docs.tombi-lint" = "dev:check-docs-tombi-lint"`
- `"docs.tombi-format" = "dev:check-docs-tombi-format"`
- `"docs.markdownlint" = "dev:check-docs-markdownlint"`
- `"docs.mdformat" = "dev:check-docs-mdformat"`
- `"python.ruff-check" = "dev:check-python-ruff-check"`
- `"python.ruff-format" = "dev:check-python-ruff-format"`
- `"python.ty" = "dev:check-python-ty"`

## Гейт политики лицензий

Поскольку `core` применяется всегда, `core.license-policy` выбирается по умолчанию, если не исключён. Лицензионный
домен живёт в отдельном pack `packs/licenses/`, и его ключ проверки `core.license-policy` сопоставляется со
сгенерированной задачей `dev:check-core-license-policy` (команда
`python3 .devbase/packs/licenses/license_policy.py licenses --project .`). Проверка работает **только в `pre-push` и
`full`** (не в `fast`) и не добавляет хук `pre-commit`. Она должна присутствовать в `full` через `[profile_checks]` и
не должна помещаться в `fast`; валидация падает, называя `core.license-policy`, когда он не сопоставлен или его задача
отсутствует в `full`. Dogfooding DevBase помещает `dev:check-core-license-policy` в `required`, `pre-push` и `full`.

`core.license-policy` и `core.license` — необязательные компоненты: исключение `core.license-policy` через
`exclude_components` удаляет сгенерированную задачу, требование pack и требование гейта; исключение `core.license`
удаляет артефакт `LICENSE` (и требование holder/year в `[license]`) без влияния на проверку политики. Отсутствие
метаданных Python `.venv` или кэша Rust cargo не влияет на commit или `fast`; оно валит `pre-push`/`full` явным
предусловием `uv sync`/`cargo fetch --locked` и никогда не сообщает ложный зелёный результат. Переопределения политики в
`[license.policy]`, читаемые pack, могут только ужесточать правила или явно делать исключение для отдельных пакетов с
причиной и никогда не удаляют проверку из `full`. См. [Политику лицензий](license-policy.md) и
[Выбор политики лицензий](../how-to/choose-license-policy.md).

## Commit-хуки и ревью

Commit-хуки детерминированы и ограничены файлами. Хука политики лицензий в `pre-commit` нет; проверка политики остаётся
в `pre-push`/`full`. Генеративное LLM/OCR ревью — отдельный этап ревью и НЕ ДОЛЖНО запускаться в `pre-commit` или
`pre-push` как блокирующий хук. `task fast` — гейт внутреннего цикла, `task pre-push` добавляет unit-тесты, валидацию
OpenSpec и проверку политики лицензий, а `task full` — полный гейт перед merge. Используйте `task dev:measure` для
длительностей уровней; см. [Измерение гейтов](../how-to/measure-gates.md) и [CLI](cli.md).
