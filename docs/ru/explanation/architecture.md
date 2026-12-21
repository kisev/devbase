# Архитектура

**Язык:** [English](../../en/explanation/architecture.md) | Русский

DevBase — тонкий, управляемый спецификациями общий слой разработки, а не оркестратор. Потребители добавляют удалённые
include Taskfile и lefthook из GitHub и запускают `task dev:setup`. Эта задача временно загружает выбранный ref.
Локальная копия DevBase, символическая ссылка или путь `source` не требуются.

Управляемые файлы детерминированы. Хуки ограничены файлами и работают офлайн с локальной конфигурацией. Команды
движка работают с переданной копией базы.

## Компоненты и пресеты

Компоненты — первичные подключаемые единицы. Профили (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`,
`go`, `ci`, `security`) — аддитивные пресеты над компонентами. `core` применяется всегда.

Каталог профилей и компонентов централизован в foundation-движке. Шаблоны и проверки профиля лежат в
`stacks/<profile>/`.

Проекты выбирают пресеты через `profiles`. Отдельные компоненты подключаются через `components`, а необязательные
удаляются через `exclude_components`. Обязательные runtime-компоненты (`core.sync`, `core.taskfile`) исключить нельзя.

Пресет `python` разворачивается в `python.ruff`, `python.ty`, `python.uv` и `python.pytest`. Пресет `rust` — в
`rust.rustfmt`, `rust.clippy`, `rust.nextest` и `rust.deny`. Необязательные профили `typescript` и `go` содержат по
четыре компонента. Необязательный `ci` разворачивается в `ci.actionlint`, `ci.zizmor` и `ci.github`. Необязательный
`security` — в компоненты только с проверками `security.secrets` и `security.vulnerabilities`. Legacy-профиль `node`
остаётся без изменений.

До записи sync и check валидируют итоговый выбор. Коллизии назначений падают fail-closed с ошибкой, называющей
назначение и оба компонента. Например, `node` вместе с `typescript` конфликтуют на
`.oxlintrc.json`/`.oxfmtrc.json`. См. [Справочник по компонентам](../reference/components.md) и
[Стековые профили и предпочтительные зависимости](../reference/stacks.md).

## Материализация и граница управляемых файлов

Исходные шаблоны, фрагменты хуков и исполняемые проверки находятся только в `stacks/<profile>/` и
`templates/hooks/`. Активные корневые конфигурационные файлы — материализованные управляемые файлы из
`.devbase/manifest.json`, а не исходники шаблонов.

Управляемые корневые файлы включают `.editorconfig`, `.ryl.toml`, `tombi.toml`, `.markdownlint-cli2.jsonc`,
`.mdformat.toml`, `ruff.toml`, `ty.toml`, `.oxlintrc.json`, `.oxfmtrc.json`, `deny.toml` и `LICENSE`. Выбранные
workflow и setup action `ci.github` тоже управляемы: `.github/workflows/devbase-{fast,pre-push,full,security,docs-site}.yml`
и `.github/actions/devbase-setup/action.yml`.

DevBase владеет только объявленными управляемыми назначениями. Проектными остаются:

- `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml`, `.devbase/gates.toml` и `mise.toml`;
- исходники, тесты и документация проекта;
- принадлежащие проекту вызыватели `.github/workflows/ci.yml`.

`task dev:sync` записывает управляемые файлы. `task dev:check` сообщает о расхождениях без записи.

## Граница license pack

Core не содержит лицензионной логики. Он рендерит универсальные плейсхолдеры `@@CONFIG:<path>@@` из
`.devbase/config.toml` и материализует объявленные артефакты внешних pack.

Лицензионный домен живёт в отдельном pack `packs/licenses/`:

- standalone CLI `license_policy.py` на стандартной библиотеке;
- каноническая таблица политики `license-policy.toml`;
- шаблон `LICENSE.tmpl`.

Выбранные лицензионные компоненты материализуют pack в `.devbase/packs/licenses/`.

`core.license` — лёгкий компонент только с артефактом, использующий `[license] copyright_holder` и
`copyright_year`. Поле `spdx` не требуется и не валидируется. Вычисление политики, таблицы уровней и переопределения
принадлежат pack. См. [Справочник по политике лицензий](../reference/license-policy.md).

## Лицензия по умолчанию и политика зависимостей

Пресет `core` включает два необязательных лицензионных компонента.

`core.license` рендерит MIT `LICENSE` из шаблона license pack через универсальные плейсхолдеры конфигурации. Он
использует обычную защиту управляемых конфликтов. Существующий проект может исключить его, чтобы сохранить свою
лицензию, или явно разрешить `CONFLICT LICENSE`.

`core.license-policy` запускает офлайн-проверку лицензий зависимостей через standalone CLI pack
(`python3 .devbase/packs/licenses/license_policy.py licenses --project .`). Проверка идёт по
`packs/licenses/license-policy.toml` с уровнями `allow`, `deny-strong`, `deny-weak` и fail-closed `unknown`.

Проверка работает только в `pre-push` и `full`, не в `fast`. Хука `pre-commit` нет, поэтому коммиты и `fast` остаются
работоспособными без метаданных зависимостей Python и Rust. Pack читает `[license.policy]` allow, deny и exceptions
из `.devbase/config.toml`.

Инвентарь и метаданные офлайн:

- Trivy `0.77.0` поставляет инвентарь Node `package-lock.json`;
- лицензии Python берутся из `.venv` dist-info (предусловие `uv sync`);
- лицензии Rust — из `cargo metadata --offline` или локального кэша реестра (предусловие `cargo fetch --locked`).

Отсутствующие метаданные валят `pre-push`/`full` явным предусловием. Они никогда не дают ложный зелёный результат.
`bun.lock` и `bun.lockb` остаются неподдерживаемыми и падают fail-closed.

Суженный вычислитель на стандартной библиотеке плюс инвентарь Trivy предпочтительнее Grant/Syft или экосистемных
сканеров. Это держит контракт уровней, SPDX и переопределений в одном месте и избегает разрастания toolchain. Новый
пин инструмента не добавляется.

Стековые профили следуют той же permissive и офлайн-границе. Node LTS `22.24.0` с npm — закреплённый default
TypeScript. Bun необязателен и не закреплён: GitHub сообщает `NOASSERTION` плюс статически слинкованные компоненты
LGPL, поэтому Bun-lockfiles падают fail-closed. Rust `cargo-deny` ограничен офлайн bans/sources и никогда не заменяет
`core.license-policy`. Go `govulncheck` работает только в `full` с оговоркой о базе уязвимостей/сети. Все пины имеют
явные backend и доказательства чистой установки. См.
[Стековые профили и предпочтительные зависимости](../reference/stacks.md) и
[Справочник по политике лицензий](../reference/license-policy.md).

## Необязательный профиль security

Необязательный профиль `security` аддитивен и подключается явно над компонентами только с проверками
`security.secrets` и `security.vulnerabilities`. Один `core` его никогда не выбирает. Dogfooding DevBase хранит
`profiles = ["core", "ci"]` без security-задач.

Обе проверки только для `full`. Они создают `dev:check-security-secrets`
(`gitleaks dir . --redact --no-banner --exit-code 1`) и `dev:check-security-vulnerabilities`
(`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`).
Обе сопоставляются в `[profile_checks]` в `full`.

Они не добавляют артефактов, хуков или дублирующего хука секретов. Существующий staged-хук `secret-scan` в
`core.lefthook` остаётся единственным хуком секретов. Проверка секретов сохраняет обязательное редактирование и
никогда не печатает значения секретов.

Проверке уязвимостей нужен отдельно подготовленный офлайн-кэш Trivy. Задайте `TRIVY_CACHE_DIR` и выполните
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` на онлайн-шаге настройки. Отсутствующая база или кэш
падают fail-closed.

Существующие пины `gitleaks = "8.30.1"` и `trivy = "0.77.0"` переиспользуются без нового пина. Trivy `0.77.0`
остаётся единственным пином сканера. `packs/licenses/` и `core.license-policy` остаются авторитетными и неизменными;
security-команды никогда не сканируют лицензии и не вызывают license pack.

Файлы CI workflow и оркестрация кэша остаются границей интеграции `ci-pack`. Стековые security-проверки
принадлежат `stack-expansion`. Профиль security не добавляет CI workflow в core. См.
[Профиль безопасности и проверки](../reference/security.md).

## Происхождение и base source

Манифест `schema_version = 3` хранит выбранные `components`, `base_source`, `base_fingerprint` и диагностический
`base_revision`.

`base_source` закрепляет канонический публичный HTTPS `url` (`https://github.com/kisev/devbase.git`, без учётных
данных или токенов) и точный полный 40-символьный `commit` SHA в нижнем регистре переданной копии (64 символа для
SHA-256 репозиториев). Теги могут разрешаться в полный commit при sync. Записывается только разрешённый commit;
движущиеся ссылки никогда не хранятся.

`base_fingerprint` — детерминированный хэш содержимого выбранных базовых входов:

- исходные шаблоны и скрипты;
- выбранные фрагменты хуков;
- выбранные контракты `stacks/<profile>/checks.toml`;
- выбранные исходники и таблица политики license pack в `packs/licenses/`;
- `core/tools.toml`.

`base_revision` — только диагностические метаданные git HEAD.

Потребители подключают DevBase через удалённый include Taskfile
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`), удалённую запись `remotes`
lefthook (`git_url: https://github.com/kisev/devbase.git`, `ref: main`, `configs: [remote/lefthook.yml]`) и
`task dev:setup`. Локальная копия DevBase, символическая ссылка или путь `source` не требуются. Ref по умолчанию —
`main`. Теги релиза становятся обычной формой после релиза, а полный commit SHA необязателен.

Перед сообщением результата движок разрешает переданную копию базы (`source`, `--devbase DIR` или `DEVBASE_HOME`),
проверяет commit источника и пересчитывает `base_fingerprint`. Удалённые `dev:setup`/`dev:sync`/`dev:check` загружают
выбранный ref во временный каталог или кэш инструмента и передают `--devbase <checkout>` с `--remote`.

В удалённой семантике `dev:check` по-прежнему сообщает об изменённых или отсутствующих управляемых файлах и ошибках
гейтов fail-closed. Более новый commit upstream `main` нормален и сам по себе не валит проверку. Явный `task dev:sync`
— проверенный процесс обновления, записывающий обновлённые управляемые файлы и происхождение.

Для закреплённого ref или явной локальной копии `dev:check` сообщает `STALE_BASE` или устаревшее происхождение
fail-closed без записи. Закреплённый CI sync (`--devbase` без удалённой семантики) падает fail-closed до записи при
несовпадении отпечатка или commit либо при дрейфе и требует чистого no-op.

Офлайн-проверка только по манифесту без копии базы отклоняется, потому что не может обнаружить дрейф базы или
пересчитать отпечаток. Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` устарели и
требуют явного sync. Неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к манифесту и
версии.

Локальный self-hosted DevBase использует `source = "."`. Его локальная копия поставляет точный записанный commit и
отпечаток. Незакоммиченное содержимое представлено отпечатком, пока `base_source.commit` остаётся точным HEAD. Коммит,
меняющий только `HEAD` с неизменным содержимым, не создаёт `STALE_BASE`.

Движок работает с переданной копией и сам не загружает `base_source` или конфигурацию. Удалённые задачи настройки —
явный путь получения базы локально. Хуки работают офлайн с локальной конфигурацией и управляемым инструментом кэшем
удалённой конфигурации lefthook.

Компонент `ci.github` необязательного профиля `ci` материализует `.github/actions/devbase-setup/action.yml`. Без
токена он проверяет публичный HTTPS URL и полный commit, делает checkout точно этого commit в каталог `cache/temp` с
ключом из URL и commit, проверяет commit и передаёт каталог через `--devbase <checkout>` в `dev:check`/`dev:sync`. Он
падает fail-closed на отсутствующем, legacy или некорректном происхождении либо на несовпадении commit или отпечатка.

Закреплённый CI `sync` разрешён только как согласованный no-op, печатающий `No changes`. Любое несовпадение или дрейф
требует явного проверенного процесса обновления вместо auto-sync. Управляемые `.github/workflows/devbase-*.yml` и
setup action никогда не редактируются вручную. Принадлежащий проекту `.github/workflows/ci.yml` никогда не
записывается sync. См. [Справочник по манифесту](../reference/manifest.md) и [Справочник CI](../reference/ci.md).

## Гейты и хуки

Каждая обязательная проверка выбранного компонента создаётся как `dev:check-<profile>-<id>`. Она сопоставляется в
`[profile_checks]` задаче в `full`. Это включает `dev:check-core-license-policy` для выбранного компонента
`core.license-policy`.

`fast`, `pre-push` и `full` разделяют проверки без удаления обязательных. `full` обязателен перед merge. Проверка
политики лицензий относится только к `pre-push`/`full`, не является проверкой `fast` и не имеет staged-хука
`pre-commit`.

Выбранные проверки `ci.actionlint` и `ci.zizmor` обязательны в `fast`/`full`. Они сопоставляются с
`dev:check-ci-actionlint`/`dev:check-ci-zizmor`, опираются на обязательные неисключаемые инструменты и используют
офлайн-хуки с ограничением по файлам. `ghalint` — только необязательная рекомендация.

Проверки отдельного необязательного профиля security работают только в `full` без хука. Граница его security
workflow `ci-pack` использует только сгенерированные задачи с явным офлайн-кэшем Trivy и никогда не дублирует
`core.license-policy`. Никакой security workflow не является частью core или профиля.

Docs-site workflow собирает статический вывод Node LTS/npm для Pages без пина Bun, core-пина VitePress или серверного
runtime.

Хуки коммита детерминированы и ограничены файлами. Удалённые задания lefthook проверяют выбранные компоненты перед
запуском и пропускают невыбранные инструменты. Генеративное ревью LLM/OCR выполняется на отдельном этапе и никогда как
блокирующий хук `pre-commit` или `pre-push`. См. [Справочник по гейтам](../reference/gates.md).
