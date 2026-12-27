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

Проверки расширенных стеков сохраняют объявленные уровни: `python.ruff`, `python.ty`, `python.uv` (`uv lock --check`),
`typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc`, `rust.rustfmt`, `go.gofmt`, `go.vet` и `go.staticcheck`
работают в `fast`/`full`; `python.pytest` (`uv run pytest`), `typescript.vitest` (`vitest run`), `rust.clippy`,
`rust.nextest` (`cargo nextest run`) и `rust.deny` (`cargo deny --offline check bans sources`) — в `pre-push`/`full` без
commit-хуков; `go.govulncheck` (`govulncheck ./...`) — только в `full` без записи в `pre-push` и без хука. Выбранные CI-проверки
`ci.actionlint` (`actionlint -no-color -shellcheck= -pyflakes=`) и `ci.zizmor`
(`zizmor --offline --format plain --no-progress --color never .github/workflows`) обязательны в `fast` и `full` без
обхода; `ghalint` — только необязательная рекомендация и никогда не пин, задача, хук, задание workflow или заменяющий
гейт. Выбранные необязательные security-проверки `security.secrets` (gitleaks с редактированием) и
`security.vulnerabilities` (офлайн Trivy `--scanners vuln`) работают только в `full`, без записи в `pre-push` и без
хука; они отсутствуют в `fast`, используют точные команды из [Профиля безопасности и проверки](security.md), требуют
отдельно подготовленный офлайн-кэш Trivy и падают fail-closed при его отсутствии.
`fast` никогда не запускает проверку политики лицензий, тесты, `vitest`, `pytest`, `nextest`, `cargo-deny`,
`govulncheck` или security-проверки.

## Компактная запись уровней

Если `fast` и `pre-push` повторяют начало `full`, перечислите задачи один раз в `.devbase/gates.toml`.
Пример для проекта с профилем `core` и собственными задачами `test` и `build`:

```toml
required = [
  "dev:check-core-sync-check",
  "dev:check-core-lefthook-validate",
  "dev:check-core-license-policy",
  "test",
  "build",
]

[tier_end]
fast = "dev:check-core-lefthook-validate"
pre-push = "test"
```

Обе границы включительны. В примере уровни выполняют 2, 4 и 5 задач соответственно. `full` всегда
выполняет весь список. Границы могут совпадать. `fast` не может заканчиваться после `pre-push`.
Проверки только для `pre-push` и `full` размещайте между границами, а проверки только для `full` — после
обеих. Указывайте уникальные имена задач без флагов, присваиваний и рекурсивных вызовов гейтов.
Не совмещайте `[tier_end]` с массивами уровней.

Только в этой форме DevBase автоматически сопоставляет выбранные проверки с их стандартными задачами
из `required`. Для обёртки проекта добавьте после границ `[profile_checks]` и укажите задачу из
`required`. Явные сопоставления имеют приоритет. Подмена проверки другой стандартной задачей
`dev:check-*` или отсутствие обязательной проверки вызывает ошибку.
Для независимых уровней, повторов или другого порядка сохраните явные массивы и сопоставления.

Явные объявления проверяются целиком до запуска любой задачи: каждый элемент `required`, `fast`, `pre-push` и
`full`, а также каждое значение выбранного сопоставления `[profile_checks]` должны быть непустым именем задачи без
встроенных байтов NUL (включая TOML-экранирование), флагов, присваиваний переменных и прямых рекурсивных вызовов
гейтов (`fast`, `pre-push`, `full`, их формы `dev:` и `dev:measure`). `gates`, `check`, `measure` и каждый уровень
применяют эту проверку даже к незапрошенным уровням. Диагностика указывает файл гейтов, ключ и позицию с единицы или
ключ сопоставления, не выводя отклонённое имя.
Имена с пространствами имён, повторы, порядок и независимые уровни остаются допустимыми. Для компактных объявлений
действуют правила выше.

## `[profile_checks]`

Ключи имеют вид `<profile>.<check_id>` и сопоставляются с задачей, запускаемой в `full`. Валидация проверяет только
проверки выбранных компонентов и падает, называя недостающую проверку, когда обязательная проверка или обязательная
проверка выбранного компонента не сопоставлена или отсутствует в `full`. Выбранная проверка не может сопоставляться с
чужой сгенерированной задачей `dev:check-*` в компактной или явной форме; проектные обёртки и собственная
сгенерированная задача допустимы. Содержимое обёртки статически не анализируется; проверьте её реальным запуском.
Проверка с `strict_tiers = true` в `stacks/<profile>/checks.toml` требует, чтобы сопоставленная задача и отдельно
запланированная собственная сгенерированная задача входили во все объявленные уровни и не входили в необъявленные;
остальные явные массивы сохраняют независимые уровни, порядок и повторы. Для выбора из учебника (`core` плюс компоненты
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

Дополнительные проверки компонентов сопоставляются только при выборе их компонентов, с ключами вроде
`"python.uv-lock" = "dev:check-python-uv-lock"`, `"python.pytest" = "dev:check-python-pytest"`,
`"typescript.tsc" = "dev:check-typescript-tsc"`, `"typescript.vitest" = "dev:check-typescript-vitest"`,
`"rust.nextest" = "dev:check-rust-nextest"`, `"rust.deny" = "dev:check-rust-deny"`,
`"go.gofmt" = "dev:check-go-gofmt"` и `"go.govulncheck" = "dev:check-go-govulncheck"`. Выбранные CI-компоненты
сопоставляют `"ci.actionlint" = "dev:check-ci-actionlint"` и `"ci.zizmor" = "dev:check-ci-zizmor"`, и обе
сгенерированные задачи должны присутствовать в `fast` и `full`; отсутствие сопоставления или удаление задачи из
`full` валит валидацию гейтов с именем проверки. Их инструменты обязательны, пока компоненты выбраны, и не могут быть
исключены через `overrides.excluded_tools`. Выбранные необязательные security-компоненты сопоставляют
`"security.secrets" = "dev:check-security-secrets"` и
`"security.vulnerabilities" = "dev:check-security-vulnerabilities"` только в `full`; отсутствие сопоставления или
удаление задачи из `full` валит валидацию гейтов с именем ключа `security.*`, а исключение security-компонента через
`exclude_components` удаляет только его собственную задачу и требование гейта. Их проверки переиспользуют
существующие пины `gitleaks`/`trivy`, не добавляют хуков или артефактов и требуют подготовленный офлайн-кэш Trivy.
Сводная таблица и ID компонентов — в
[Стековых профилях и предпочтительных зависимостях](stacks.md), [Справочнике CI](ci.md) и
[Профиле безопасности и проверки](security.md).

## Гейт политики лицензий

Поскольку `core` применяется всегда, `core.license-policy` выбирается по умолчанию, если не исключён. Лицензионный
домен живёт в отдельном pack `packs/licenses/`, и его ключ проверки `core.license-policy` сопоставляется со
сгенерированной задачей `dev:check-core-license-policy` (команда
`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`).
Проверка работает **только в `pre-push` и
`full`** (не в `fast`) и не добавляет хук `pre-commit`. В `stacks/core/checks.toml` она отмечена `strict_tiers`,
поэтому валидация требует, чтобы целевая задача из `[profile_checks]` и отдельно запланированная
`dev:check-core-license-policy` входили в `pre-push` и `full` и не входили в `fast`. Проектная обёртка допустима в
сопоставлении и проверяется реальным запуском. Валидация падает, называя `core.license-policy`, если он не
сопоставлен, сопоставленная задача нарушает уровни или его сгенерированная задача запланирована вне них отдельно.
Валидация никогда не переписывает гейты. `task --offline dev:gates` проверяет гейты установленным runtime проекта
(`dev:check` также сообщает о гейтах для этого runtime). Для предварительной диагностики против проверенной целевой
ревизии DevBase вызовите её движок напрямую из временного или существующего пути; постоянный checkout и загрузка из
сети не требуются:

```bash
python3 -I -B "$target_devbase/scripts/devbase.py" gates \
  --project "$project" --devbase "$target_devbase"
```

Команда читает целевые `stacks/*/checks.toml` и проектный `.devbase/gates.toml`, перечисляет нарушения без
перезаписи гейтов и не исполняет сопоставленные обёртки или задачи. Проектная обёртка считается доверенной при
валидации; проверьте её реальным запуском и убедитесь, что она по-прежнему падает при сбое нижележащей политики.
Dogfooding DevBase помещает `dev:check-core-license-policy` в `required`, `pre-push` и `full` и сопоставляет обе
обязательные CI-проверки
`"ci.actionlint" = "dev:check-ci-actionlint"` и `"ci.zizmor" = "dev:check-ci-zizmor"` с задачами в `required`, `fast`,
`pre-push` и `full`.

`core.license-policy` и `core.license` — необязательные компоненты: исключение `core.license-policy` через
`exclude_components` удаляет сгенерированную задачу, требование pack и требование гейта; исключение `core.license`
удаляет артефакт `LICENSE` (и требование holder/year в `[license]`) без влияния на проверку политики. `rust.deny`
(`cargo deny --offline check bans sources`) ограничен bans и sources и никогда не заменяет, не ослабляет и не
дублирует `core.license-policy`; при выбранном `core.license-policy` задача `dev:check-core-license-policy` остаётся
обязательной в `full`. Исключение `rust.deny` удаляет только проверку bans/sources и артефакт `deny.toml`.
Необязательные security-компоненты также никогда не заменяют, не ослабляют и не дублируют `core.license-policy`: их
команды не запускают сканирование лицензий (`--scanners license` запрещён) и не вызывают license pack, а выбор,
исключение или сбой security-компонента никогда не удаляет и не обходит выбранную задачу политики лицензий или её
сопоставление `pre-push`/`full`. Отсутствие
метаданных Python `.venv` или кэша Rust cargo не влияет на commit или `fast`; оно валит `pre-push`/`full` явным
предусловием `uv sync`/`cargo fetch --locked` и никогда не сообщает ложный зелёный результат. Переопределения политики в
`[license.policy]`, читаемые pack, могут только ужесточать правила или явно делать исключение для отдельных пакетов с
причиной и никогда не удаляют проверку из `full`. См. [Политику лицензий](license-policy.md) и
[Выбор политики лицензий](../how-to/choose-license-policy.md).

## Сам DevBase

Корневой `taskfile.yml` передаёт каждый публичный уровень соответствующей задаче `dev:` в офлайн-режиме.
Порядок задаётся в `.devbase/gates.toml`. Две локальные обёртки требуют явного сопоставления.
Имена сгенерированных проверок определяются автоматически. Теперь `dev:fast` запускает `devbase-check`
и `lefthook-validate` перед линтерами CI. Последняя из 13 быстрых проверок — ty. `dev:pre-push` и
`dev:full` теперь начинают с этих проверок, затем проверяют лицензии, запускают тесты и проверяют
OpenSpec. Ошибка конфигурации может остановить запуск до первой задачи. Для диагностики вызовите
`task --offline dev:check` напрямую.

`dev:measure` запускает 16 задач вместо 45. Два последних уровня используют один результат измерения.
Каждый самостоятельный гейт по-прежнему запускается отдельно и останавливается на первой ошибке.
Для итоговой приёмки нужны `task fast`, `task pre-push` и `task full`.

## Commit-хуки и ревью

Commit-хуки детерминированы и ограничены файлами. Хука политики лицензий в `pre-commit` нет; проверка политики остаётся
в `pre-push`/`full`. Генеративное LLM/OCR ревью — отдельный этап ревью и НЕ ДОЛЖНО запускаться в `pre-commit` или
`pre-push` как блокирующий хук. `task fast` — гейт внутреннего цикла, `task pre-push` добавляет unit-тесты, валидацию
OpenSpec и проверку политики лицензий, а `task full` — полный гейт перед merge. Используйте `task dev:measure` для
длительностей уровней; см. [Измерение гейтов](../how-to/measure-gates.md) и [CLI](cli.md).
