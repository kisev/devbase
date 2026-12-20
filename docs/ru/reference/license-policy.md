# Политика лицензий

**Язык:** [English](../../en/reference/license-policy.md) | Русский

DevBase по умолчанию задаёт новым проектам на пресете `core` лицензию MIT через `core.license` и проверяет лицензии
сторонних зависимостей офлайн через `core.license-policy`. Лицензионный домен живёт в отдельном pack `packs/licenses/`,
а не в core: pack владеет standalone CLI `license_policy.py` на стандартной библиотеке, канонической таблицей уровней
`license-policy.toml` и шаблоном `LICENSE.tmpl`. Core не содержит лицензионной логики и рендерит только универсальные
плейсхолдеры `@@CONFIG:<path>@@` из `.devbase/config.toml`; Trivy `0.77.0` — единственный сканер инвентаря, и license
pack не добавляет новых пинов инструментов.

## Лицензия проекта MIT по умолчанию

`core.license` — необязательный компонент в пресете `core`, намеренно лёгкий и только с артефактом. Он материализует
`LICENSE` из шаблона license pack `packs/licenses/LICENSE.tmpl` — канонический текст лицензии MIT с одной
детерминированной строкой `Copyright (c) <year> <holder>`. Шаблон использует универсальные core-плейсхолдеры
конфигурации (`@@CONFIG:license.copyright_holder@@` и `@@CONFIG:license.copyright_year@@`), разрешаемые из проектной
таблицы `[license]` в `.devbase/config.toml`.

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

- Поле `spdx` не требуется и не валидируется. У core нет валидации лицензионной схемы (нет проверки непустого или
  однострочного держателя и проверки года из четырёх цифр); артефакт `LICENSE.tmpl` pack — это лицензия MIT.
- `copyright_holder` — скалярное значение, подставляемое через универсальный плейсхолдер
  `@@CONFIG:license.copyright_holder@@` при фактическом выборе `core.license`; явное значение по соглашению остаётся
  детерминированным.
- `copyright_year` — скалярное значение, подставляемое через `@@CONFIG:license.copyright_year@@`. Core не проверяет,
  что год состоит из четырёх цифр, и год никогда не выводится из системных часов, git-метаданных или идентичности хоста.
- При выборе `core.license` отсутствующий путь конфигурации или нескалярное значение (например, отсутствующий
  `license.copyright_holder`/`license.copyright_year` или массив/таблица) валит рендеринг универсального плейсхолдера
  до записи любого файла и называет путь конфигурации и плейсхолдер; это fail-closed поведение для `sync` и `check`.
  При исключённом `core.license` шаблон `LICENSE.tmpl` не рендерится, и поля можно опустить.

Отрендеренный `LICENSE` — управляемое назначение, записанное в `.devbase/manifest.json`, и следует обычным правилам
drift и конфликтов. Существующий неуправляемый `LICENSE` никогда не перезаписывается молча: sync сообщает
`CONFLICT LICENSE` и оставляет его без изменений. Сохраните существующую лицензию проекта, исключив `core.license` через
`exclude_components = ["core.license"]`, или просмотрите файл и выполните `task dev:sync -- --resolve overwrite`, чтобы
принять артефакт MIT. Управляемый `LICENSE`, отредактированный локально, конфликтует как любой другой управляемый файл;
изменение держателя или года в `[license]` обновляет `LICENSE` при sync, когда текущий файл всё ещё совпадает с
записанным хэшем манифеста.

См. [Управление расхождениями](../how-to/manage-drift.md) для разрешения конфликтов и [Конфигурацию](config.md) для схемы
`[license]` и универсальных плейсхолдеров конфигурации.

## License pack и интеграция

Отдельный license pack берётся из `packs/licenses/` и материализуется для выбранных лицензионных компонентов в
`.devbase/packs/licenses/`:

- `packs/licenses/license_policy.py` — standalone CLI на стандартной библиотеке Python; вычислитель лицензий
  зависимостей, сверка инвентаря и валидация политики живут здесь, а не в `.devbase/devbase.py`.
- `packs/licenses/license-policy.toml` — каноническая таблица уровней политики (версия схемы 1), входит в отпечаток
  содержимого при выборе.
- `packs/licenses/LICENSE.tmpl` — шаблон канонического артефакта лицензии MIT, рендеримый лёгким компонентом
  `core.license` с помощью универсальных плейсхолдеров `@@CONFIG:<path>@@`.

`core.license-policy` — необязательный компонент в пресете `core`. Он не материализует проектный конфигурационный артефакт
помимо выбранных файлов pack и предоставляет:

- проверку `core.license-policy` в `stacks/core/checks.toml`, рендеримую как сгенерированную задачу
  `dev:check-core-license-policy` с командой
  `python3 .devbase/packs/licenses/license_policy.py licenses --project .` только в уровнях `pre-push` и `full`. Она
  **не** входит в `fast`;
- отсутствие хука `pre-commit`. Коммиты и `fast` остаются независимыми от метаданных лицензий зависимостей и не требуют
  состояния Python `.venv` или кэша Rust cargo;
- обязательный маппинг гейта в `[profile_checks]` как `"core.license-policy" = "dev:check-core-license-policy"`, где
  сопоставленная задача присутствует в `full` (dogfooding DevBase помещает её в required, `pre-push` и `full`, не в
  `fast`).

Исключение `core.license-policy` удаляет его сгенерированную задачу, требование pack и требование гейта. Он использует
Trivy `0.77.0` как обязательный инструмент при выборе: `trivy` нельзя отключить через `overrides.excluded_tools`, пока
выбран `core.license-policy`, хотя сам компонент можно исключить. Переопределения политики живут в проектной таблице
`.devbase/config.toml` `[license.policy]` и читаются CLI pack; валидация core их не интерпретирует.

## Канонические уровни политики

Каноническая базовая таблица — `packs/licenses/license-policy.toml` (версия схемы 1), входящая в `base_fingerprint` как
базовый вход. Каждая лицензия зависимости классифицируется в один из этих уровней; отсутствующие, неразбираемые или
неперечисленные лицензии падают fail-closed как `unknown`:

| Уровень | Действие по умолчанию | Лицензии |
| --- | --- | --- |
| `allow` | пропуск | `MIT`, `MIT-0`, `Apache-2.0`, `Apache-2.0 WITH LLVM-exception`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `0BSD`, `Zlib`, `Unlicense`, `CC0-1.0`, `BSL-1.0`, `PSF-2.0`, `Python-2.0` |
| `deny-strong` | ошибка | `AGPL-1.0-only`, `AGPL-1.0-or-later`, `AGPL-3.0-only`, `AGPL-3.0-or-later`, `GPL-1.0-only`, `GPL-1.0-or-later`, `GPL-2.0-only`, `GPL-2.0-or-later`, `GPL-3.0-only`, `GPL-3.0-or-later`, `SSPL-1.0`, `OSL-3.0` |
| `deny-weak` | ошибка по умолчанию (нужно явное исключение) | `LGPL-2.0-only`, `LGPL-2.0-or-later`, `LGPL-2.1-only`, `LGPL-2.1-or-later`, `LGPL-3.0-only`, `LGPL-3.0-or-later`, `MPL-1.0`, `MPL-1.1`, `MPL-2.0`, `EPL-1.0`, `EPL-2.0`, `EUPL-1.1`, `EUPL-1.2`, `CDDL-1.0`, `CDDL-1.1`, `CPL-1.0` |
| `unknown` | fail closed | отсутствующие метаданные лицензии, не-SPDX/неразбираемое выражение или любой ID/выражение, не перечисленные выше |

`CC0-1.0` намеренно находится в permissive/public-domain allow-tier для данных и ассетов; добавьте её в проектный
`[license.policy] deny` для более строгой code-only политики.

## Вычисление SPDX-выражений

- `A AND B` разрешено, только когда разрешены все ветви.
- `A OR B` разрешено, когда разрешена хотя бы одна ветвь; отчёт записывает выбранную разрешённую ветвь.
- `A WITH exception` вычисляется как точный токен выражения, например `Apache-2.0 WITH LLVM-exception` находится в
  allow-tier; неперечисленные комбинации — `UNKNOWN`.
- Скобки и пробелы нормализуются. Несколько токенов лицензий Trivy для одного пакета вычисляются как `OR`-выражение из
  заключённых в скобки токенов.
- Некорректные или неподдерживаемые выражения становятся `UNKNOWN` и падают fail-closed.
- Проектный `[license.policy] deny` применяется до allow и исключений, поэтому проектное отрицание всегда побеждает.
  Исключения по пакетам переопределяют канонические `deny-strong`, `deny-weak` и `unknown` для их точной пары
  пакет/лицензия.

## Проектные переопределения и исключения

Проекты настраивают политику в `.devbase/config.toml`; license pack читает `[license.policy]` и никогда не редактирует
каноническую таблицу политики:

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = ["Unicode-3.0", "Unicode-DFS-2016"]
deny = ["CC0-1.0"]

[[license.policy.exceptions]]
package = "npm:example-package@1.2.3"
license = "GPL-3.0-only"
reason = "Approved legal exception for internal compatibility; review 2026-12-19"
```

- `[license.policy] allow` добавляет проверенные SPDX ID или выражения в проектный allow-список, пока канонические
  правила deny и unknown остаются в силе.
- `[license.policy] deny` добавляет проектные запреты; проектный deny побеждает allow и исключения.
- Записи `[[license.policy.exceptions]]` требуют непустых `package`, `license` и `reason`. `package` — идентичность
  инвентаря `ecosystem:name@version` (например `npm:example-package@1.2.3`, `pypi:requests@2.32.3`,
  `cargo:serde@1.0.0`); wildcard совпадает, только когда написан явно с `*`, `?` или `[...]`. `license` совпадает с
  точным SPDX ID/выражением или `UNKNOWN` (поэтому явное исключение `UNKNOWN` может покрыть отсутствующие/
  неперечисленные/неразбираемые метаданные); `reason` обязателен и сообщается вместе с находкой исключения.
- Неверные переопределения (отсутствующие/пустые поля, нестроковые элементы, неверная конфигурация) отклоняются
  валидацией license pack с понятными ошибками при запуске проверки в `pre-push`/`full`, а не во время sync; core
  `sync`/`check` не валидируют форму или уровни `[license.policy]`. Результат при неверной политике — fail-closed.
  Переопределения и исключения политики — проектные отклонения и должны быть записаны в OpenSpec-изменении проекта,
  как описано в [Управлении](../explanation/governance.md).

Отсутствующая, неперечисленная или некорректная лицензия сообщается как `UNKNOWN` с идентичностью пакета и выражением;
разрешите её, изменив или обновив зависимость для корректных метаданных либо добавив явное проверенное исключение с
`reason`, как выше. Выбирайте и документируйте переопределения по руководству
[Выбор политики лицензий](../how-to/choose-license-policy.md).

## Граница вычислителя и сканера

License pack использует собственный суженный вычислитель на стандартной библиотеке для классификации уровней, семантики
SPDX AND/OR/WITH, проектных переопределений, исключений и fail-closed обработки unknown, в сочетании с уже закреплённым
инвентарём Trivy `0.77.0`. Trivy лицензирован Apache-2.0 и остаётся единственным пином инструмента-сканера; pack не
добавляет нового инструмента toolchain. `--exit-code` Trivy не используется как результат политики, потому что он
считает permissive-уведомления ошибками, а `--ignored-licenses` не может выразить fail-closed обработку unknown или
исключения по пакетам с причинами.

Альтернативы были оценены и отклонены для этой границы:

- **Anchore Grant и Grant+Syft** лицензированы permissive, но добавили бы второй сканер (или два бинарника) в toolchain,
  дублировали бы уже закреплённый инвентарь Trivy, а у Grant нет записи в aqua registry. Они не дают обязательной здесь
  функции политики лицензий, которой не хватало бы суженному вычислителю.
- **Экосистемные сканеры**, такие как лицензии `cargo-deny`, `pip-licenses`, `licensecheck`,
  `license-checker-rseidelsohn` и `go-licenses`, добавляют разрастание инструментов по языкам, зависят от
  несогласованных входов установленного окружения или lockfile и не могут быть единым движком политики для всех
  профилей; офлайн-проверки лицензий Rust к тому же требуют заполненного индекса/кэша крейтов.
- **Универсальный сканер lockfile на стандартной библиотеке** должен был бы заново реализовать разбор lockfile и
  классификацию лицензий для каждой экосистемы и всё равно не смог бы восстановить ID лицензий, отсутствующие в
  lockfile Python/Rust.

## Офлайн-инвентарь и предусловия

Команда `licenses` не пишет проектные файлы и никогда не использует сеть. Она сначала проверяет канонические
неподдерживаемые манифесты, затем вычисляет распознаваемые манифесты в корне проекта и объединяет инвентарь Trivy с
локальными метаданными окружения:

- **Node `package-lock.json` через Trivy**: Trivy `0.77.0` работает офлайн с `--scanners license`, `--offline-scan`,
  `--skip-db-update`, `--skip-check-update`, `--skip-version-check`, `--format json` и временным каталогом кэша, читая
  инвентарь пакетов `Results[].Class == "lang-pkgs"` и метаданные `Licenses`. Метаданные лицензий Node
  `package-lock.json` v2/v3 вычисляются из этого инвентаря; пакеты без метаданных лицензии становятся `UNKNOWN`.
  Локальные проектные/workspace-пакеты (включая идентичность `package.json`) отфильтровываются.
- **Python (`.venv` dist-info)**: когда существует Python-манифест (`uv.lock`, `poetry.lock`, `Pipfile.lock`,
  `requirements*.txt`, `pyproject.toml`), метаданные лицензий читаются офлайн из `*.dist-info/METADATA` установленных
  пакетов в `.venv/lib/python*/site-packages` или `.venv/Lib/site-packages` с нормализованными по PEP 503 именами
  пакетов. Приоритет определения лицензии: PEP 639 `License-Expression`, затем заголовок `License` (SPDX ID/выражение
  или документированные псевдонимы вроде `MIT License` / `Apache License 2.0` либо вывод по тексту лицензии), затем
  сопоставленные trove-классификаторы `License::`; несколько классификаторов становятся `OR`-выражением. Отсутствующие
  метаданные окружения для закреплённых/объявленных зависимостей валят проверку понятным предусловием, называющим
  `uv sync` (выполните `uv sync`, чтобы установить зависимости в `.venv`), а не исключениями по пакетам. Установленные
  пакеты с отсутствующими, неперечисленными или некорректными метаданными остаются `UNKNOWN` и падают fail-closed.
- **Rust (`cargo metadata --offline` / кэш реестра)**: когда существует `Cargo.toml` или `Cargo.lock`, метаданные
  лицензий берутся из `cargo metadata --offline --format-version 1 --manifest-path <project>/Cargo.toml` с резервом в
  `$CARGO_HOME/registry/src/<registry>/<name>-<version>/Cargo.toml` (вывод по тексту `license` или `license-file`).
  Локальные workspace/path-крейты и локальные записи `Cargo.lock` без `source` пропускаются. Отсутствующие метаданные
  или кэш крейтов валят проверку понятным предусловием, называющим `cargo fetch` (`cargo fetch --locked`);
  отсутствующие/неверные метаданные лицензии для загруженного крейта остаются `UNKNOWN` fail-closed.
- **Сверка**: идентичности инвентаря — `ecosystem:name@version`. Метаданные окружения Python и Rust авторитетны для
  совпавших идентичностей и заменяют токены лицензий Trivy; пакеты, найденные в окружении, но отсутствующие в инвентаре
  Trivy, добавляются; Trivy остаётся авторитетным для Node и других lockfile-случаев. Локальные проектные/workspace-
  пакеты отфильтровываются из обоих источников.

Распознаваемые корневые манифесты: `package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml`, `yarn.lock`,
`Cargo.toml`, `Cargo.lock`, `uv.lock`, `poetry.lock`, `Pipfile.lock`, `pyproject.toml`, `requirements*.txt`, `go.mod` и
`go.sum`. Node `package-lock.json` — основной случай инвентаря Node; `package.json` рядом с любым поддерживаемым
JavaScript lockfile (`package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml`, `yarn.lock`) остаётся допустимым, а
его локальная идентичность отфильтровывается из инвентаря. `bun.lock` и `bun.lockb` неподдерживаемы и падают
fail-closed. Сам Bun необязателен и устанавливается только пользователем: DevBase не закрепляет runtime или инструмент
Bun, а лицензия `NOASSERTION`, которую сообщает GitHub, и статически слинкованные компоненты LGPL не позволяют Bun
соответствовать permissive allow-tier правилу toolchain; `package.json` без поддерживаемого lockfile также падает
fail-closed. Используйте Node LTS с npm и `package-lock.json`. Компонент профиля `rust.deny` запускает
`cargo deny --offline check bans sources` с `deny.toml`, ограниченным `[bans]`/`[sources]`, и никогда не заменяет, не
ослабляет и не дублирует этот гейт лицензионной политики.

Отсутствующие метаданные окружения Python/Rust не влияют на коммиты или `fast`; они валят `pre-push`/`full` явной
ошибкой предусловия `uv sync`/`cargo fetch --locked`. Это никогда не даёт ложный зелёный результат.

### Неподдерживаемые манифесты и пустой инвентарь

Неподдерживаемые корневые манифесты зависимостей падают fail-closed с кодом `1` до инвентаря. Канонический список
неподдерживаемых: `bun.lock`, `bun.lockb`, `deno.lock`, `composer.json`, `composer.lock`, `Gemfile`, `Gemfile.lock`,
`Package.resolved`, `mix.lock` и `go.work`; `package.json` также неподдерживаем, когда не существует ни одного из
`package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml` или `yarn.lock`. Текстовый режим печатает одну
отсортированную строку на неподдерживаемый файл:

```text
unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet
```

JSON-режим печатает объект ниже и выходит с кодом `1`:

```json
{
  "error": "unsupported dependency manifests",
  "findings": [],
  "no_manifest": false,
  "ok": false,
  "schema_version": 1,
  "unsupported_manifests": ["<file>"]
}
```

Чистый путь без манифестов применяется только когда нет ни распознаваемых, ни неподдерживаемых манифестов: текстовый
режим печатает `OK no dependency manifests found`, JSON-режим печатает объект ниже (отсортированные ключи), а код
выхода — `0`:

```json
{"findings": [], "no_manifest": true, "ok": true, "schema_version": 1}
```

Когда распознаваемые манифесты существуют, но дают ноль пакетов, манифесты без зависимостей (пустой lockfile,
`requirements` без требований или `pyproject.toml` без зависимостей) остаются чистыми: текст печатает
`OK no dependency packages found`, JSON сообщает `schema_version = 1`, `ok = true`, `no_manifest = false`,
`findings = []`, а код выхода — `0`. Если манифест объявляет зависимости, но инвентарь пуст, команда падает fail-closed
с кодом `1`: текст печатает одну строку на объявляющий манифест (в отсортированном порядке имён корневых файлов):

```text
dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies
```

JSON-режим печатает объект ниже и выходит с кодом `1`:

```json
{
  "error": "dependency inventory is empty",
  "findings": [],
  "inventory_manifests": ["<file>"],
  "no_manifest": false,
  "ok": false,
  "schema_version": 1
}
```

Отсутствующий/ненулевой/невалидный JSON Trivy, ошибки сканера и зависимости с отсутствующими/нераспознанными метаданными
лицензий падают fail-closed ненулевым кодом выхода. Сетевые обращения не выполняются. Отсутствующие манифесты чисты;
неподдерживаемые манифесты или объявляющие манифесты с пустым инвентарём никогда не идут по чистому пути, поэтому
команда не может сообщить ложный зелёный результат.

## Поведение CLI

```text
python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]
```

CLI лицензий предоставляется отдельным license pack, а не `.devbase/devbase.py`; `devbase.py` предоставляет только
`sync`, `check`, `measure` и `gates`. `--project DIR` по умолчанию — текущий каталог; `--policy PATH` выбирает
альтернативную таблицу политики и по умолчанию использует `license-policy.toml` рядом со скриптом pack. У CLI license
pack нет опции `--devbase`; `--devbase DIR` принадлежит только `.devbase/devbase.py` и переопределяет `[devbase] source`
переданной локальной/CI-копией базы. `--format text` — вывод по умолчанию, детерминированный и отсортированный по
идентичности пакета. Каждая текстовая находка имеет форму
`DECISION package license-expression tier=<tier> [selected=<branch>] [reason=<reason>]`, с решениями `ALLOWED`,
`DENIED`, `UNKNOWN` и `EXCEPTION`. `--format json` печатает объект с `schema_version = 1`, `ok`, `no_manifest` и
записями `findings`, содержащими `package`, `license`, `decision`, `tier`, `selected_license` и `reason`;
неподдерживаемые манифесты и пустой инвентарь зависимостей используют JSON-объекты ошибок, показанные выше (включая
`unsupported_manifests` или `inventory_manifests`). Код выхода `0` означает соответствие, чистый путь без манифестов
или манифесты без зависимостей; ненулевой означает нарушения политики или находки `UNKNOWN`, неподдерживаемые манифесты
зависимостей (включая `bun.lock`/`bun.lockb`), пустой инвентарь зависимостей для объявляющих манифестов, неверную
конфигурацию/политику, ошибку сканера, отсутствующее предусловие окружения Python/Rust или другую fail-closed ошибку.
Команда никогда не изменяет проектные файлы. См. [CLI](cli.md) для foundation-подкоманд и [Гейты](gates.md) для
маппинга уровней.

## Граница профиля безопасности

Необязательный профиль `security` (`security.secrets` и `security.vulnerabilities`) отделён от этого license pack и не
меняет `packs/licenses/`, `core.license-policy`, его уровни, переопределения, размещение в `pre-push`/`full` или
правило без хука. Security-компоненты не запускают сканирование лицензий: `security.vulnerabilities` использует Trivy
`0.77.0` только с `--scanners vuln` для офлайн-сканирования уязвимостей, а `--scanners license` и вызов license pack
запрещены в security-проверках. Trivy `0.77.0` остаётся единственным пином сканера для двух раздельных целей: этот pack
сохраняет собственную семантику инвентаря лицензий, включая Node `package-lock.json`, а security-проверка никогда не
заменяет, не ослабляет, не дублирует и не обходит `core.license-policy`, когда он выбран. Security-компоненты не
добавляют правил лицензий, исключений, хуков, CI workflow или новых пинов инструментов; отсутствующая офлайн-база
уязвимостей падает fail-closed. См. [Профиль безопасности и проверки](security.md).

## Правило инструментов

Канонический пин инструмента — `trivy = "0.77.0"` (upstream mise registry backend `aqua:aquasecurity/trivy`). Trivy
лицензирован Apache-2.0 и остаётся единственным сканером инвентаря лицензий; license pack не добавляет новых пинов
инструментов. Каждое будущее добавление в toolchain DevBase должно быть проверено как имеющее permissive/allow-tier
лицензию и записано в [Инструменты](toolchain.md) и доказательную базовую линию до закрепления. Непермиссивные
инструменты добавлять нельзя.
