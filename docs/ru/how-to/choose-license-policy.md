# Выбор лицензии проекта и политики зависимостей

**Язык:** [English](../../en/how-to/choose-license-policy.md) | Русский

DevBase по умолчанию создаёт новые проекты с лицензией MIT через лёгкий компонент `core.license`. Лицензии
зависимостей проверяет `core.license-policy`.

Лицензионный домен живёт в отдельном pack `packs/licenses/`, а не в core-логике. Pack содержит:

- `license_policy.py`, standalone CLI на стандартной библиотеке;
- `license-policy.toml`, каноническую таблицу;
- `LICENSE.tmpl`, шаблон MIT.

Это руководство помогает выбрать конфигурацию лицензии проекта, добавить проверенные переопределения политики и
разобрать сбои проверки лицензий без редактирования канонической таблицы политики.

## Лицензия проекта по умолчанию

Для нового проекта с пресетом `core` задайте детерминированные держателя и год лицензии MIT в
`.devbase/config.toml`:

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = []
deny = []
```

`core.license` лёгкий и только с артефактом. `LICENSE.tmpl` pack использует универсальные core-плейсхолдеры
конфигурации (`@@CONFIG:license.copyright_holder@@` и `@@CONFIG:license.copyright_year@@`) для канонического текста
лицензии MIT.

Поле `spdx` не требуется и не валидируется. Core не валидирует схему `[license]`, непустоту или однострочность
держателя и год из четырёх цифр.

При фактическом выборе `core.license` рендеринг универсального плейсхолдера валит `sync` и `check` до записи. Он
называет отсутствующий или нескалярный путь конфигурации, когда `license.copyright_holder` или
`license.copyright_year` отсутствует либо не является скаляром. Это fail-closed поведение без записи файлов.

Год никогда не выводится из системных часов или данных git.

При первом sync `core.license` материализует MIT `LICENSE` с `Copyright (c) 2026 Example Organization`. Он
записывает его как управляемый файл в `.devbase/manifest.json`.

Если у существующего проекта уже есть собственный `LICENSE`, синхронизация сообщает `CONFLICT LICENSE` и оставляет
файл нетронутым. Выберите один путь:

- оставьте существующую лицензию, исключив компонент через `exclude_components = ["core.license"]`;
- проверьте diff и выполните `task dev:sync -- --resolve overwrite`, чтобы принять сгенерированный файл MIT.

Когда `core.license` исключён, поля `copyright_holder` и `copyright_year` разрешено не указывать.

Управляемый `LICENSE`, изменённый локально, конфликтует как любой другой управляемый файл. Изменение держателя или
года в `[license]` обновляет его при sync, если текущее содержимое совпадает с хэшем в манифесте. См.
[Управление расхождениями](manage-drift.md).

## Политика зависимостей по умолчанию

`core.license-policy` запускает офлайн-проверку license pack и завершается fail-closed. Она работает только в
`pre-push` и `full`, не в `fast`, и не имеет хука `pre-commit`. Коммиты и внутренний цикл поэтому не зависят от
установленных метаданных зависимостей.

Уровни по умолчанию:

- разрешает permissive и public-domain лицензии, такие как `MIT`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`,
  `ISC`, `0BSD`, `Zlib`, `Unlicense` и `CC0-1.0`;
- запрещает сильный copyleft (GPL/AGPL/SSPL и подобные) как `deny-strong`;
- запрещает слабый copyleft (LGPL/MPL/EPL/EUPL/CDDL и подобные) как `deny-weak`;
- отклоняет отсутствующие, некорректные или не перечисленные лицензии как `UNKNOWN`.

Полная таблица уровней и правила SPDX `AND`/`OR`/`WITH` приведены в
[Справочнике по политике лицензий](../reference/license-policy.md).

### Офлайн-предусловия

Перед запуском проверки в `pre-push`/`full` подготовьте офлайн-предусловия:

- Инвентарь Node `package-lock.json` получает Trivy `0.77.0` офлайн. Основной поддерживаемый случай для Node —
  `package-lock.json` v2/v3.
- Метаданные Python читаются из `.venv` dist-info. При наличии Python-манифестов сначала выполните `uv sync`.
  Отсутствующие метаданные валят `pre-push`/`full` явным предусловием `uv sync` и не влияют на commit или `fast`.
- Метаданные Rust читаются из `cargo metadata --offline` или локального кэша реестра. При наличии
  `Cargo.toml`/`Cargo.lock` сначала выполните `cargo fetch --locked`. Отсутствующие метаданные валят `pre-push`/`full`
  явным предусловием `cargo fetch --locked` и не влияют на commit или `fast`.

### Подготовка независимых проектов

Выполните `uv sync --locked` в каждом каталоге со своим `uv.lock`. Для общего workspace выполните
`uv sync --locked --all-packages` в его корне. При установке подключите нужные дополнительные зависимости и группы.
Например, `uv.lock` может закреплять `httpx@0.29.0`, а `scripts/uv.lock` — `httpx@0.28.1`.
Храните `scripts/.venv` отдельно от `.venv`.

Для недостающей версии найдите её запись `[[package]]` в `uv.lock` владельца. На этапе подготовки проверьте
источники и скачайте все файлы из `wheels` этой записи в локальный каталог `wheelhouse` либо получите их
из доверенного зеркала. После `uv sync --locked` в каталоге lock-файла скопируйте их в кэш по хешу:

```bash
(
  set -e
  mkdir -p .venv/devbase-wheels
  for wheel in wheelhouse/*.whl; do
    digest=$(sha256sum < "$wheel")
    cp "$wheel" ".venv/devbase-wheels/${digest%% *}.whl"
  done
)
```

Не добавляйте оба каталога в Git. Офлайн-проверка сверит файлы с хешами из lock-файла. Повторите подготовку
для каждого владельца после изменения lock-файла или пересоздания окружения. Если для недостающей версии
указано несколько wheel, одного файла для текущей платформы недостаточно.

Второй способ подходит и для версий без wheel или SHA-256. Подготовьте окружение по тому же lock-файлу на
целевой платформе. Скопируйте установленные каталоги `*.dist-info` с сохранением структуры в
`.venv/<target>` владельца, например в
`scripts/.venv/win32/Lib/site-packages`. Обновляйте копии при изменении lock-файла. При конфликте метаданных
пересоберите окружения по одному lock-файлу. Сохраните все версии в проверке.

При подготовке выполните `cargo fetch --locked` в каждом workspace Cargo и `pnpm install --frozen-lockfile` в каждом
проекте pnpm. Найти проблемный проект можно по пути `lock` в отчёте. Сама проверка работает офлайн.

Для pnpm v9 сверьте `scope=project` со всеми зависимостями разработки, транзитивными пакетами и вариантами
для разных платформ. Проверка автоматически включает зависимости разработки. Разберите `scope=package-manager`
отдельно: Trivy 0.77.0 не предоставляет лицензии для этого документа. При политике по умолчанию `UNKNOWN`
блокирует проверку даже при полном охвате проекта.

Для недостающих условий подготовьте исходный `.tgz` после установки в каждом каталоге с `pnpm-lock.yaml`.
Задайте `archive` как путь к локальному архиву. Копируйте только пакеты с соответствующим хешем SHA-512
в lock-файле и обычным файлом `package.json` непосредственно в единственном корневом каталоге архива.

```bash
mkdir -p node_modules/.devbase-archives
digest=$(sha512sum < "$archive")
cp "$archive" "node_modules/.devbase-archives/${digest%% *}.tgz"
```

Повторите офлайн-проверку лицензий. Сверьте `source=pnpm-archive`, владельца, область и хеш.
Проверка не загружает и не извлекает файлы. Пропуск пакета проекта в Trivy по-прежнему приводит к ошибке.

При `no locked wheels` проверьте все входящие маркеры и обсудите разрешение версий с владельцем lock-файла.
При отсутствии файла в кэше добавьте указанный wheel. Сохраните все версии в проверке. Разберите неоднозначные
вложенные уведомления, проверьте путь, владельца и `RECORD` для каждого `BUNDLED_FIXTURE`. Другие установки
по-прежнему учитываются.

### Bun и другие инструменты

`bun.lock` и `bun.lockb` остаются неподдерживаемыми и падают fail-closed ошибкой неподдерживаемого манифеста. Они не
превращаются в ложный зелёный результат.

Bun необязателен и устанавливается только пользователем. DevBase его не закрепляет. Bun несёт лицензионную оговорку
`NOASSERTION`/статически слинкованные LGPL вне permissive allow-tier правила. Вместо него используйте Node LTS с npm и
`package-lock.json`.

`rust.deny` (`cargo deny --offline check bans sources`) остаётся ограниченным bans/sources и никогда не заменяет
`core.license-policy`.

## Добавление проверенного переопределения политики

Храните переопределения в `.devbase/config.toml`. License pack читает `[license.policy]` оттуда и никогда не
редактирует каноническую таблицу политики. Фиксируйте переопределения как отклонения в OpenSpec-изменении проекта.

Проектный `deny` побеждает `allow` и исключения. Исключения требуют идентификатора пакета, точной лицензии (или
`UNKNOWN`) и непустой причины. Служебный маркер `UNKNOWN` нельзя включить через проектный `allow` или `allow` таблицы
`--policy`: он отклоняется до сканирования, поэтому используйте исключение пакета с причиной.

Pack валидирует переопределения и исключения `[license.policy]` с понятными ошибками при запуске проверки в
`pre-push`/`full`. Core `sync` и `check` не валидируют форму политики. Некорректные записи сообщаются при запуске
проверки, а не во время sync. Неверная политика падает fail-closed во время проверки:

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = ["Unicode-DFS-2016"]
deny = ["CC0-1.0"]

[[license.policy.exceptions]]
package = "npm:example-package@1.2.3"
license = "GPL-3.0-only"
reason = "Approved legal exception for internal compatibility; review 2026-12-19"
```

- `Unicode-3.0` уже разрешена. В примере проект отдельно проверил `Unicode-DFS-2016`.
- `allow` принимает проверенные SPDX-идентификаторы или выражения, сохраняя канонические запреты и правила `UNKNOWN`.
  Служебный маркер `UNKNOWN`, включая варианты с пробелами, отклоняется до сканирования в проектном `allow` и в
  `allow` таблицы `--policy`.
- `deny` добавляет более строгие проектные запреты. Проектный запрет применяется раньше `allow` и исключений.
- `[[license.policy.exceptions]]` сопоставляет `package` (`ecosystem:name@version` или явно записанный шаблон вроде
  `pypi:legacy-*`) и точный токен `license` (`GPL-3.0-only`, выражение SPDX или `UNKNOWN`).
- Отсутствующие, пустые или нестроковые `package`, `license` или `reason` отклоняются валидацией pack с понятными
  ошибками при запуске проверки в `pre-push`/`full`, а не во время sync.
- Исключения переопределяют канонические `deny-strong`, `deny-weak` и `unknown` только для этой пары пакет/лицензия.
  Проектный `deny` они переопределить не могут.

Переопределения — проверяемые изменения конфигурации. Они не ослабляют проверку, не удаляют её из `full` и не
переносят её из `pre-push`/`full` в `fast` или commit-хук.

Если компонент не нужен, явно исключите `core.license-policy`. Это удаляет его сгенерированную задачу, требование
pack и требование гейта.

## Запуск и чтение проверки

```bash
task --offline dev:check-core-license-policy
```

Task задаёт `DEVBASE_RUNTIME` для дочерних процессов. Внутренний CLI поддерживает два формата вывода:

```text
python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project . --format text
python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project . --format json
```

Команда находится в license pack, а не в `scripts/devbase.py`. Она не записывает файлы и не обращается к сети.

Текстовый вывод детерминирован и отсортирован по идентичности пакета. Он включает решения `ALLOWED`, `DENIED`,
`UNKNOWN` или `EXCEPTION`, идентичность пакета, выражение лицензии, тир и причину. `--format json` выдаёт
`schema_version = 1`, `ok`, `no_manifest` и массив `findings`.

Код выхода `0` означает один из вариантов:

- зависимости соответствуют политике;
- чистый проект без манифестов (`OK no dependency manifests found`);
- манифесты без зависимостей (`OK no dependency packages found`).

Ненулевой код означает один из вариантов:

- нарушение или `UNKNOWN`;
- неверная конфигурация или политика;
- ошибка сканера;
- отсутствующее предусловие `uv sync`/`cargo fetch --locked`;
- один из fail-closed случаев манифестов ниже.

### Fail-closed случаи манифестов

Неподдерживаемые корневые манифесты включают:

- `bun.lock`, `bun.lockb`, `deno.lock`;
- `composer.json`, `composer.lock`;
- `Gemfile`, `Gemfile.lock`, `Package.resolved`;
- `mix.lock`;
- `go.work`;
- `package.json` без поддерживаемого JavaScript lockfile.

Они выходят с кодом `1`:

- текстовый режим печатает
  `unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet` для каждого файла в
  отсортированном порядке;
- JSON-режим печатает `error = "unsupported dependency manifests"`, `ok = false`, `no_manifest = false`,
  `unsupported_manifests = [...]`, `findings = []`.

`package.json` рядом с поддерживаемым JavaScript lockfile (`package-lock.json`, `npm-shrinkwrap.json`,
`pnpm-lock.yaml`, `yarn.lock`) остаётся допустимым.

Распознаваемые манифесты, объявляющие зависимости, но дающие пустой инвентарь, выходят с кодом `1`:

- текстовый режим печатает
  `dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies` для каждого
  манифеста;
- JSON-режим печатает `error = "dependency inventory is empty"`, `ok = false`, `no_manifest = false`,
  `inventory_manifests = [...]`, `findings = []`.

Записывайте каждое переопределение лицензии или намеренное отклонение в OpenSpec-изменении проекта с базовым
отпечатком, причиной и компенсирующей проверкой, как описано в [Управлении](../explanation/governance.md).
