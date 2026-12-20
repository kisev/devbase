# Архитектура

**Язык:** [English](../../en/explanation/architecture.md) | Русский

DevBase — тонкий, управляемый спецификациями общий слой разработки, а не оркестратор. Он материализует управляемые файлы
из локальной копии и никогда не загружает конфигурацию во время хука, поэтому коммиты и синхронизация работают офлайн.

## Компоненты и пресеты

Компоненты — первичные подключаемые единицы; профили (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`,
`go`, `ci`, `security`) — аддитивные пресеты над компонентами. Каталог профилей/компонентов централизован в
foundation-движке и файлах шаблонов/проверок профиля в `stacks/<profile>/`. `core` применяется всегда. Выбор пресета
профиля эквивалентен выбору всех его компонентов; проекты могут подключать отдельные компоненты через `components` и
исключать необязательные через `exclude_components`. Обязательные runtime-компоненты (`core.sync`, `core.taskfile`)
исключить нельзя. Пресет `python` разворачивается в `python.ruff`, `python.ty`, `python.uv` и `python.pytest`; `rust` —
в `rust.rustfmt`, `rust.clippy`, `rust.nextest` и `rust.deny`; необязательные профили `typescript` и `go` содержат по
четыре компонента; необязательный `ci` разворачивается в `ci.actionlint`, `ci.zizmor` и `ci.github`; необязательный
`security` — в компоненты только с проверками `security.secrets` и `security.vulnerabilities`; legacy `node` остаётся
без изменений. До записи sync и check валидируют итоговый выбор и отклоняют коллизии назначений fail-closed с
ошибкой, называющей назначение и оба компонента, например `node` вместе с `typescript` на
`.oxlintrc.json`/`.oxfmtrc.json`. См. [Справочник по компонентам](../reference/components.md) и
[Стековые профили и предпочтительные зависимости](../reference/stacks.md).

## Материализация и граница управляемых файлов

Исходные шаблоны, фрагменты хуков и исполняемые проверки находятся только в `stacks/<profile>/` и `templates/hooks/`.
Активные конфигурационные файлы в корне (`.editorconfig`, `.ryl.toml`, `tombi.toml`, `.markdownlint-cli2.jsonc`,
`.mdformat.toml`, `ruff.toml`, `ty.toml`, `.oxlintrc.json`, `.oxfmtrc.json`, `deny.toml`, `LICENSE`) и выбранные
управляемые workflow/action `ci.github` (`.github/workflows/devbase-{fast,pre-push,full,security,docs-site}.yml`,
`.github/actions/devbase-setup/action.yml`) — материализованные управляемые файлы из `.devbase/manifest.json`, а не
исходные шаблоны. DevBase владеет только
объявленными управляемыми назначениями; корневые `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml`,
`.devbase/gates.toml`, `mise.toml`, исходники, тесты и документация проекта остаются проектными. `task dev:sync` записывает
управляемые файлы; `task dev:check` сообщает о расхождениях, не меняя файлы.

Core не содержит лицензионной логики. Он рендерит универсальные плейсхолдеры `@@CONFIG:<path>@@` из
`.devbase/config.toml` и материализует объявленные артефакты внешних pack. Лицензионный домен живёт в отдельном pack
`packs/licenses/`: standalone CLI `license_policy.py` на стандартной библиотеке, каноническая таблица политики
`license-policy.toml` и шаблон `LICENSE.tmpl`. Выбранные лицензионные компоненты материализуют pack в
`.devbase/packs/licenses/`. `core.license` — лёгкий компонент только с артефактом, использующий
`[license] copyright_holder`/`copyright_year` (поле `spdx` не требуется и не валидируется); вычисление политики, таблицы
уровней и переопределения принадлежат pack. См. [Справочник по политике лицензий](../reference/license-policy.md).

## Лицензия по умолчанию и политика зависимостей

Пресет `core` включает два необязательных лицензионных компонента. `core.license` рендерит MIT `LICENSE` из шаблона
license pack через универсальные плейсхолдеры конфигурации и использует обычную защиту управляемых конфликтов;
существующий проект может исключить его, чтобы сохранить свою лицензию, или явно разрешить `CONFLICT LICENSE`.
`core.license-policy` запускает офлайн-проверку лицензий зависимостей через standalone CLI pack
(`python3 .devbase/packs/licenses/license_policy.py licenses --project .`) по `packs/licenses/license-policy.toml`
(allow / deny-strong / deny-weak / unknown fail-closed). Он работает только в `pre-push` и `full`, не в `fast`, и не
предоставляет хук `pre-commit`; коммиты и `fast` остаются работоспособными без метаданных зависимостей Python/Rust.
Pack читает `[license.policy]` allow/deny/exceptions из `.devbase/config.toml`.

Инвентарь и метаданные офлайн: Trivy `0.77.0` поставляет инвентарь Node `package-lock.json`, лицензии Python берутся из
`.venv` dist-info (предусловие `uv sync`), а лицензии Rust — из `cargo metadata --offline` или локального кэша реестра
(предусловие `cargo fetch --locked`). Отсутствующие метаданные валят `pre-push`/`full` явным предусловием и никогда не
дают ложный зелёный результат; `bun.lock`/`bun.lockb` остаются неподдерживаемыми fail-closed. Суженный вычислитель на
стандартной библиотеке плюс инвентарь Trivy предпочтительнее Grant/Syft или экосистемных сканеров, чтобы избежать
разрастания toolchain и держать контракт уровней/SPDX/переопределений в одном месте; новый пин инструмента не
добавляется. Стековые профили следуют той же permissive/офлайн-границе: Node LTS `22.24.0` с npm — закреплённый
default TypeScript, Bun необязателен и не закреплён (`NOASSERTION` плюс статически слинкованные компоненты LGPL), а
Bun-lockfiles остаются fail-closed; Rust `cargo-deny` ограничен офлайн bans/sources и никогда не заменяет
`core.license-policy`; Go `govulncheck` работает только в `full` с оговоркой о базе уязвимостей/сети; все пины имеют
явные backend и доказательства чистой установки/базовой линии. См.
[Стековые профили и предпочтительные зависимости](../reference/stacks.md) и
[Справочник по политике лицензий](../reference/license-policy.md).

## Необязательный профиль security

Необязательный профиль `security` аддитивен и подключается явно над компонентами только с проверками
`security.secrets` и `security.vulnerabilities`; один `core` его никогда не выбирает, а dogfooding DevBase хранит
`profiles = ["core", "ci"]` без security-задач. Обе проверки только для `full`, создают
`dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`) и
`dev:check-security-vulnerabilities`
(`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`),
сопоставляются в `[profile_checks]` в `full` и не добавляют артефактов, хуков или дублирующего хука секретов;
существующий staged-хук `secret-scan` в `core.lefthook` остаётся единственным хуком секретов. Проверка секретов
сохраняет обязательное редактирование и никогда не печатает значения секретов. Проверке уязвимостей нужен отдельно
подготовленный офлайн-кэш Trivy (`TRIVY_CACHE_DIR` с
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` на онлайн-шаге настройки), и она падает fail-closed
при отсутствии базы/кэша. Существующие пины `gitleaks = "8.30.1"` и `trivy = "0.77.0"`
переиспользуются без нового пина, а Trivy `0.77.0` остаётся единственным пином сканера, пока `packs/licenses/` и
`core.license-policy` остаются авторитетными и неизменными; security-команды никогда не сканируют лицензии и не
вызывают license pack. Файлы CI workflow и оркестрация кэша остаются границей интеграции `ci-pack`, стековые
security-проверки принадлежат `stack-expansion`, а профиль security не добавляет CI workflow в core. См.
[Профиль безопасности и проверки](../reference/security.md).

## Происхождение и base source

Манифест `schema_version = 3` хранит выбранные `components`, `base_source`, `base_fingerprint` и диагностический
`base_revision`. `base_source` закрепляет канонический публичный HTTPS `url` (`https://github.com/kisev/devbase.git`,
без учётных данных или токенов) и точный полный 40-символьный `commit` SHA в нижнем регистре переданной копии: теги
могут разрешаться в полный commit при sync, но записывается только разрешённый commit, а движущиеся ссылки никогда не
хранятся. `base_fingerprint` — детерминированный хэш содержимого выбранных базовых входов: исходных шаблонов и скриптов,
выбранных фрагментов хуков, выбранных контрактов `stacks/<profile>/checks.toml`, выбранных исходников и таблицы
политики license pack в `packs/licenses/` и `core/tools.toml`. `base_revision` — только диагностические метаданные git
HEAD.

Перед сообщением результата движок разрешает переданную локальную копию базы (`source` или `--devbase DIR`),
проверяет commit источника и пересчитывает `base_fingerprint`. `dev:check` сообщает `STALE_BASE`/устаревшее
происхождение fail-closed без записи; локальный явный `dev:sync` — проверенный процесс обновления, записывающий
обновлённые управляемые файлы/происхождение; закреплённый CI sync (`--devbase`) падает fail-closed до записи при
несовпадении отпечатка/commit или дрейфе и требует чистого no-op. Офлайн-проверка только по манифесту без копии базы
отклоняется, потому что не может обнаружить дрейф базы или пересчитать отпечаток. Legacy-манифесты `schema_version = 1`
и `schema_version = 2` без `base_source` читаются как устаревшие, требующие явного локального sync; неизвестные или
неподдерживаемые версии падают fail-closed с указанием пути к манифесту и версии. Локальный self-hosted DevBase
использует `source = "."`; его локальная копия
поставляет точный записанный commit и отпечаток, незакоммиченное содержимое представлено отпечатком, пока
`base_source.commit` остаётся точным HEAD, а коммит, меняющий только `HEAD` с неизменным содержимым, не создаёт
`STALE_BASE`.

Движок и хуки никогда не загружают `base_source` или конфигурацию по сети. Компонент `ci.github` необязательного
профиля `ci` материализует `.github/actions/devbase-setup/action.yml`, который использует контракт копии: без токена
проверяет публичный HTTPS URL и полный commit, делает checkout точно этого commit в каталог `cache/temp` с ключом из
URL и commit, проверяет commit, передаёт каталог через `--devbase <checkout>` в `dev:check`/`dev:sync` и падает
fail-closed на отсутствующем/legacy/некорректном происхождении или несовпадении commit/отпечатка. Закреплённый CI
`sync` разрешён только как согласованный no-op, печатающий `No changes`; любое несовпадение или дрейф требует явного
проверенного процесса обновления вместо auto-sync. Управляемые `.github/workflows/devbase-*.yml` и setup action никогда
не редактируются вручную, а принадлежащий проекту `.github/workflows/ci.yml` никогда не записывается sync. См.
[Справочник по манифесту](../reference/manifest.md) и [Справочник CI](../reference/ci.md).

## Гейты и хуки

Каждая обязательная проверка выбранного компонента создаётся как `dev:check-<profile>-<id>` и сопоставляется в
`[profile_checks]` задаче в `full`; это включает `dev:check-core-license-policy` для выбранного компонента
`core.license-policy`. `fast`, `pre-push` и `full` разделяют проверки без удаления обязательных; `full` обязателен перед
merge. Проверка политики лицензий относится только к `pre-push`/`full` и не является проверкой `fast`; у неё нет
staged-хука `pre-commit`. Выбранные проверки `ci.actionlint`/`ci.zizmor` обязательны в `fast`/`full`, сопоставляются
с `dev:check-ci-actionlint`/`dev:check-ci-zizmor`, опираются на обязательные неисключаемые инструменты и офлайн-хуки с
ограничением по файлам, а `ghalint` — только необязательная рекомендация. Проверки отдельного необязательного профиля
security работают только в `full` без хука, а граница его security workflow `ci-pack` использует только сгенерированные
задачи с явным офлайн-кэшем Trivy и никогда не дублирует `core.license-policy`; никакой security workflow не является
частью core или профиля. Docs-site workflow собирает статический вывод Node LTS/npm для Pages без
пина Bun, core-пина VitePress или серверного runtime. Хуки коммита детерминированы и ограничены файлами; генеративное
ревью LLM/OCR выполняется на отдельном этапе и никогда как блокирующий хук `pre-commit` или `pre-push`. См.
[Справочник по гейтам](../reference/gates.md).
