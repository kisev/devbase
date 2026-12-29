# Инструменты

**Язык:** [English](../../en/reference/toolchain.md) | Русский

DevBase закрепляет выбранные инструменты в `core/tools.toml`. Потребляющий проект закрепляет собственный проектный
`mise.toml` на те же версии с явными backend-идентификаторами там, где реестр не подразумевается.

`dev:check` сравнивает пины с `core/tools.toml`, включая квалифицированные ключи. Сравнимый пин — строка или таблица
с одной строкой `version` ровно из трёх ASCII-числовых компонентов через точку. Расхождения печатают нефатальное
`TOOL_DRIFT` с проектной и канонической версиями; диапазоны, `latest`, неполные версии и прочие неоднозначные или
несравнимые формы печатают `TOOL_AMBIGUOUS <tool>` без значения пина и не считаются совпадением. Ни одно из
предупреждений не переписывает `mise.toml`.

## Пример пинов

```toml
[tools]
"aqua:j178/prek" = "0.6.2"
python = "3.15.3"
tombi = "1.12.1"
node = "26.15.1"
gitleaks = "8.30.1"
trivy = "0.77.0"
"aqua:jqlang/jq" = "1.8.2"
"aqua:owenlamont/ryl" = "0.30.1"
"npm:markdownlint-cli2" = "0.25.0"
"pipx:mdformat" = "1.0.0"
ty = "1.5.0"
shellcheck = "0.12.0"
shfmt = "3.15.0"
ruff = "0.17.8"
uv = "0.14.0"
"pipx:pytest" = "9.2.0"
rust = "1.100.1"
cargo-nextest = "0.9.154"
cargo-deny = "0.22.3"
"npm:oxlint" = "1.99.0"
"npm:oxfmt" = "0.84.0"
"npm:typescript" = "7.1.2"
"npm:vitest" = "5.1.2"
"npm:@tauri-apps/cli" = "2.13.1"
go = "1.27.5"
staticcheck = "2026.2.2"
"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"
"aqua:rhysd/actionlint" = "1.7.12"
"aqua:zizmorcore/zizmor" = "1.33.1"
```

### Python

- `python.ty` использует `ty = "1.5.0"`. Его сгенерированный `ty.toml` настраивает Python 3.12 и исключает
  `.devbase/`.
- `python.uv` закрепляет `uv = "0.14.0"` (mise registry, Apache-2.0 OR MIT).
- `"pipx:pytest" = "9.2.0"` позволяет установить pytest отдельно (backend pipx, MIT).
- DevBase и шаблон Python используют одно окружение uv с pytest 9.2.0 и pytest-xdist 3.9.0
  (оба под MIT). Активируйте Python из mise и выполните `uv sync --locked` до проверки типов или тестов.
- Предпочтительный набор: `uv`/`ruff`/`ty`/pytest.
- CLI из шаблона использует только стандартную библиотеку.
- Pytest не входит в `fast` и commit-хуки.

### Node и TypeScript

`node` использует node `26.15.1` с `npm:oxlint` и обязательным форматтером `npm:oxfmt`. Пин Prettier не
поставляется.

Профиль TypeScript использует Node LTS `26.15.1` с npm и `package-lock.json` как закреплённый runtime по умолчанию.
Его пины:

- `"npm:oxlint" = "1.99.0"` (npm, MIT);
- `"npm:oxfmt" = "0.84.0"` (npm, MIT);
- `"npm:typescript" = "7.1.2"` (npm, Apache-2.0);
- `"npm:vitest" = "5.1.2"` (npm, MIT).

Предпочитайте один стек Oxc с `tsc --noEmit` и Vitest.

Legacy `node` сохранён. Конфликт назначений `node`/`typescript` на `.oxlintrc.json`/`.oxfmtrc.json` падает
fail-closed до записи. Ошибка называет назначение и компоненты.

### Bun

**Bun не закреплён и не используется по умолчанию.** Он необязателен и устанавливается только пользователем. GitHub
сообщает `NOASSERTION` для лицензии Bun и статически слинкованных компонентов LGPL, вне permissive allow-tier правила
toolchain.

В `core/tools.toml`, `mise.toml` или `[profile_tools]` нет ключа `bun`. `bun.lock`, `bun.lockb` и `package.json` без
lock-файла остаются неподдерживаемыми. Аудит сообщает о пробеле без блокировки проверок.

### Tauri 2 Rust GUI

Шаблон `tauri-rust-gui` зеркалирует канонический пин `"npm:@tauri-apps/cli" = "2.13.1"` (backend npm, Apache-2.0 OR
MIT, бинарник `tauri`) в проектном `mise.toml`.

Tauri 2 — стек Rust GUI по умолчанию. Electron не включается. Rune — только будущий стек, который стоит пересмотреть
позже, без крейтов, файлов, скриптов или реализации Rune.

Минимальный TypeScript + Vite frontend использует Node LTS `26.15.1` + `npm` с закоммиченным `package-lock.json`.
Точные пины:

- `vite` `7.3.8` (MIT);
- `typescript` `7.1.2` (Apache-2.0);
- `vitest` `5.1.2` (MIT);
- `oxlint` `1.99.0` (MIT);
- `oxfmt` `0.84.0` (MIT).

`src-tauri/Cargo.toml` использует ограничения версий линии Tauri 2 `tauri` `2.13.1` и `tauri-build` `2.8.1`
(Apache-2.0 OR MIT). Точные версии разрешаются через `Cargo.lock`.

Шаблон:

- выбирает `profiles = ["core", "ci", "rust", "typescript"]`;
- зеркалирует канонические CI-пины `"aqua:rhysd/actionlint" = "1.7.12"` и `"aqua:zizmorcore/zizmor" = "1.33.1"` в
  `mise.toml`;
- наследует правила агентов core + Rust через `templates/bootstrap/tauri-rust-gui/.bootstrap.toml` с
  `agent = "rust"`;
- имеет единственный H1 из core и H2 Rust, без отдельного агента Tauri;
- держит `core.license-policy` только в `pre-push`/`full` без хука;
- сопоставляет каждую выбранную проверку в `full`.

Обязательные проверки `ci.actionlint` и `ci.zizmor` работают в `fast`, `pre-push` и `full`. `ci.github` материализует
управляемые workflow `devbase-*.yml` и setup action `.github/actions/devbase-setup/action.yml` для принадлежащего
проекту вызывателя `.github/workflows/ci.yml`. Вызыватель ссылается на локальные workflow `devbase-fast.yml`,
`devbase-pre-push.yml` и `devbase-full.yml` и никогда не записывается sync.

`npm run tauri -- dev` и `npm run tauri -- build` запускают разработку и release-сборку. Capabilities работают по
принципу deny-by-default с одним `core:default` для окна `main`. Иконки генерируются через
`npm run tauri -- icon path/to/app-icon.png`, бинарные заглушки не коммитятся. Материал подписи остаётся в переменных
окружения `TAURI_SIGNING_PRIVATE_KEY` и `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` или CI-секретах.

Ни ключ Bun, Electron или VitePress не добавляется в шаблон или канонический toolchain. Bun остаётся необязательным и
устанавливаемым пользователем с оговорками `NOASSERTION`/LGPL и без поддержки lock-файлов Bun. Генерация docs-site на
VitePress `1.6.4` и security-проверки остаются отдельными границами, не зависимостями Tauri. Контракт профиля `ci`
приходит из `ci-pack`.

### Rust

`rust` использует:

- `rust = "1.100.1"`;
- `cargo-nextest = "0.9.154"` (mise registry, MIT OR Apache-2.0);
- `cargo-deny = "0.22.3"` (mise registry, MIT OR Apache-2.0).

Предпочитайте `clap` для разбора CLI.

`cargo-deny` ограничен офлайн-проверкой `cargo deny --offline check bans sources`. `deny.toml` ограничен
`[bans]`/`[sources]`. Секций `[licenses]`, `[advisories]` и URL базы advisories нет, потому что `core.license-policy`
отдельно формирует справочный отчёт. Ошибки проверок bans и sources по-прежнему блокируют сборку.

### Go

`go` использует:

- `go = "1.27.5"` (mise registry, BSD-3-Clause). `gofmt` и `go vet` поставляются с Go и не требуют отдельного пина.
- `staticcheck = "2026.2.2"` (mise registry, MIT);
- `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` (backend go, BSD-3-Clause).

Предпочитайте стандартную библиотеку Go и пакет `flag`.

`govulncheck` работает только в `full`, без хука и `pre-push`. Он требует базу уязвимостей Go. Офлайн-средам нужны
заранее заполненный кэш модулей и локальная база (`-db` или зеркало). Недоступная база — это сбой, а не успешное
сканирование.

### CI

`ci.actionlint` закрепляет `"aqua:rhysd/actionlint" = "1.7.12"` (backend aqua в mise, MIT, бинарник `actionlint`).
`ci.zizmor` закрепляет `"aqua:zizmorcore/zizmor" = "1.33.1"` (backend aqua в mise, MIT, бинарник `zizmor`).

`[profile_tools] ci` перечисляет оба канонических ключа. Обе проверки работают в `fast` и `full`.

`ghalint` — только необязательная рекомендация без пина, задачи, хука или задания workflow. Core-пины `bun`,
VitePress или `ghalint` не добавляются.

### Инструменты документации

`docs.ryl` использует `"aqua:owenlamont/ryl" = "0.30.1"`, рендерит `.ryl.toml` и запускает `ryl check .` и
`ryl format --check .`. Это единственный источник истины для lint и format YAML.

`docs.markdownlint` управляет `.markdownlint-cli2.jsonc`, соответствующим `markdownlint-cli2`. Инструменты
`docs.tombi`, `docs.mdformat`, `shell`, `rust`, `node`, `typescript`, `go` и `ci` используют указанные пины.

Все новые и сохранённые пины относятся к permissive/allow-tier:

- `uv` Apache-2.0 OR MIT;
- `pipx:pytest` MIT;
- `node` MIT;
- `npm:oxlint`/`npm:oxfmt`/`npm:vitest` MIT;
- `npm:typescript` Apache-2.0;
- `npm:@tauri-apps/cli` Apache-2.0 OR MIT;
- `cargo-nextest`/`cargo-deny` MIT OR Apache-2.0;
- `go` BSD-3-Clause;
- `staticcheck` MIT;
- `go:golang.org/x/vuln/cmd/govulncheck` BSD-3-Clause;
- `actionlint`/`zizmor` MIT.

Backend:

- mise registry для `uv`/`node`/`cargo-nextest`/`cargo-deny`/`go`/`staticcheck`;
- pipx для `pipx:pytest`;
- npm для `npm:*`, включая `npm:@tauri-apps/cli`;
- aqua для `aqua:rhysd/actionlint`/`aqua:zizmorcore/zizmor`;
- go для `go:golang.org/x/vuln/cmd/govulncheck`.

### Trivy и license pack

Канонический ключ — `trivy = "0.77.0"` с upstream mise registry backend `aqua:aquasecurity/trivy`. Trivy лицензирован
Apache-2.0 и является единственным сканером инвентаря лицензий зависимостей, используемым pack `packs/licenses/`.

Для поиска пар лицензий в снимке OSADL из поставки DevBase нужен `"aqua:jqlang/jq" = "1.8.2"`.
При недоступности инструментов или метаданных отчёт указывает на неполноту без остановки следующих задач.
См. [подготовку инструментов и ограничения](license-policy.md).

Каждый новый или сохранённый пин DevBase ДОЛЖЕН иметь:

- проверенную permissive/allow-tier лицензию;
- явный backend-идентификатор (например `"aqua:owenlamont/ryl" = "0.30.1"`, `"npm:markdownlint-cli2"`,
  `"pipx:pytest"`, `"go:golang.org/x/vuln/cmd/govulncheck"`);
- доказательства чистой установки и запуска бинарника в [Базовой линии](baseline.md).

Непермиссивные инструменты не добавляются.

### Профиль security

Необязательный профиль `security` сопоставляет `profile_tools.security = ["gitleaks", "trivy"]` над существующими
пинами:

- `gitleaks = "8.30.1"` (MIT, mise registry);
- `trivy = "0.77.0"` (Apache-2.0, `aqua:aquasecurity/trivy`).

Новый пин, backend или сканер не добавляются, а `mise.toml` остаётся без изменений.

- `security.secrets` запускает redacted-проверку `gitleaks dir . --redact --no-banner --exit-code 1` только в
  `full`.
- `security.vulnerabilities` запускает офлайн-команду Trivy `--scanners vuln` только в `full` из отдельно
  подготовленного кэша.

Задайте `TRIVY_CACHE_DIR` и выполните
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` на отдельном онлайн-шаге настройки. Проверка
уязвимостей падает fail-closed при отсутствии базы или кэша.

Trivy `0.77.0` остаётся единственным пином сканера. License pack сохраняет свою семантику `core.license-policy`.
Security-проверка уязвимостей никогда не запускает `--scanners license` и не вызывает license pack.

Профиль security не добавляет хук или CI workflow. Интеграция с CI принадлежит `ci-pack`. См.
[Профиль безопасности и проверки](security.md).

## Требование чистой установки

Чистое окружение должно установить выбранный toolchain и успешно запустить каждый выбранный бинарник. Это включает:

- Trivy `0.77.0` для офлайн-инвентаря лицензий и jq `1.8.2` для поиска по данным OSADL.
- каждый новый пин: `uv`, `pipx:pytest`, `npm:typescript`, `npm:vitest`, `npm:@tauri-apps/cli` `2.13.1`,
  `cargo-nextest`, `cargo-deny`, `go`, `staticcheck`, `go:golang.org/x/vuln/cmd/govulncheck`, `actionlint` `1.7.12` и
  `zizmor` `1.33.1`.

Для ограничений версий линии Tauri 2 `tauri` `2.13.1` и `tauri-build` `2.8.1` также записывается чистая проверка
Cargo metadata/build с фиксацией точных версий, разрешённых через `Cargo.lock`. Unit-тесты никогда не запускают
сетевые установки npm или Cargo.

Объявления только в реестре, версии-заглушки и неустановленные shim не принимаются. Unit-тесты сами по себе не
доказывают установку или вызов инструментов.

Записывайте точные команды, коды выхода и длительности в [Базовую линию](baseline.md). До записи базовой линии
проверьте чистой установкой и запуском бинарника `ty = "1.5.0"`, `trivy = "0.77.0"`, пины расширения стеков,
`actionlint`/`zizmor` и пин Tauri CLI.

Офлайн-fixtures и unit-тесты никогда не используют сеть или секреты. См.
[Установку инструментов](../how-to/install-toolchain.md),
[Стековые профили и предпочтительные зависимости](stacks.md), [Политику лицензий](license-policy.md) и
[Справочник CI](ci.md).
