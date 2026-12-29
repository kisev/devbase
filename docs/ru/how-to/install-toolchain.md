# Установка инструментов

**Язык:** [English](../../en/how-to/install-toolchain.md) | Русский

Укажите инструменты в `mise.toml` проекта с явными backend-идентификаторами там, где выбор реестра неоднозначен.
`dev:check` сверяет версии с `core/tools.toml` и предупреждает о расхождениях без перезаписи `mise.toml`.

В DevBase и шаблоне Python mise поставляет Python и uv. Активируйте mise, выполните `mise install`, затем
`uv sync --locked`. Команда установит pytest и pytest-xdist в общее окружение проекта, чтобы `ty` мог проверить
импорты в тестах. Для проверки установки выполните `uv run --locked --offline pytest --version`.

## Закрепление инструментов

Выбирающий проект повторяет канонические версии для выбранных компонентов, включая `ty = "1.5.0"` для `python.ty`,
`uv = "0.14.0"` для `python.uv`, `"pipx:pytest" = "9.2.0"` для отдельной установки pytest, `trivy = "0.77.0"` для
офлайн-инвентаря license pack, пины `npm:*` (`npm:oxlint`, `npm:oxfmt`, `npm:typescript`, `npm:vitest`) для `node` и
`typescript`, `cargo-nextest = "0.9.154"`/`cargo-deny = "0.22.3"` для `rust` и `go = "1.27.5"`,
`staticcheck = "2026.2.2"` и `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` для `go`, а также
`"aqua:rhysd/actionlint" = "1.7.12"`/`"aqua:zizmorcore/zizmor" = "1.33.1"` для `ci.actionlint`/`ci.zizmor` с явными
backend aqua в mise и лицензиями MIT. Пин `bun`, VitePress или `ghalint` не добавляется. Node LTS `26.15.1` с npm и
`package-lock.json` — закреплённый TypeScript default; legacy `node` сохраняет `npm:oxlint` и обязательный форматтер
`npm:oxfmt`. Bun необязателен, устанавливается пользователем и не закреплён (оговорка `NOASSERTION`/LGPL), а
для `bun.lock` и `bun.lockb` аудит лицензий сообщает о неполном охвате без блокировки проверок.

Каждый выбранный инструмент должен иметь проверенную permissive/allow-tier лицензию и явный backend-идентификатор там,
где реестр не подразумевается: mise registry для `uv`/`node`/`cargo-nextest`/`cargo-deny`/`go`/`staticcheck` (`uv`
Apache-2.0 OR MIT, `node` MIT, `cargo-nextest`/`cargo-deny` MIT OR Apache-2.0, `go` BSD-3-Clause, `staticcheck` MIT),
aqua для `"aqua:rhysd/actionlint"`/`"aqua:zizmorcore/zizmor"` (MIT),
pipx для `"pipx:pytest"` (MIT), npm для `"npm:*"` (`npm:typescript` Apache-2.0; `npm:oxlint`/`npm:oxfmt`/`npm:vitest`
MIT) и go для `"go:golang.org/x/vuln/cmd/govulncheck"` (BSD-3-Clause). Для аудита сохраните Trivy и добавьте
`"aqua:jqlang/jq" = "1.8.2"` в раздел `[tools]` проекта. Полный список пинов и правила проверки см. в
[Справочнике по инструментам](../reference/toolchain.md),
[Стековых профилях и предпочтительных зависимостях](../reference/stacks.md) и [Базовой линии](../reference/baseline.md).

## Проверка чистого окружения

Установите из пинов проекта в чистом окружении и запустите каждый выбранный бинарник:

```bash
mise install
mise exec -- ty --version
mise exec -- ruff --version
mise exec -- uv --version
mise exec -- node --version
mise exec -- tsc --version
mise exec -- vitest --version
mise exec -- cargo nextest --version
mise exec -- cargo deny --version
mise exec -- go version
mise exec -- staticcheck -version
mise exec -- govulncheck -version
mise exec -- actionlint --version
mise exec -- zizmor --version
```

Объявления только в реестре, версии-заглушки и неустановленные shim не принимаются; unit-тесты сами по себе не
доказывают установку или вызов инструментов. Записывайте точные результаты установки и запуска бинарников в базовую
линию проекта, включая каждый новый пин стека, `actionlint`/`zizmor` и Trivy `0.77.0`; правило permissive-лицензии плюс
чистой
установки/запуска бинарника/базовой линии применяется к каждому новому или сохранённому пину. Офлайн-fixtures и
unit-тесты проверяют задокументированные примеры без сети и секретов. Сгенерированный `ty.toml` настраивает проверку
типов Python 3.12 и исключает `.devbase/`; компонент `docs.markdownlint` управляет `.markdownlint-cli2.jsonc`. Для
справочного аудита лицензий проверьте Trivy `0.77.0` и [библиотеку совместимости](../reference/license-policy.md).
Отчёт укажет на пробелы, если инструменты недоступны. `govulncheck`
работает только в `full`; в офлайн-средах подготовьте заранее заполненный кэш модулей Go и локальную базу уязвимостей
(`-db` или зеркало), а недоступную базу считайте сбоем.
