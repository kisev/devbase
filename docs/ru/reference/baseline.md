# Базовая линия DevBase foundation, license-пакета и base-source

**Язык:** [English](../../en/reference/baseline.md) | Русский

Записано 2026-12-19 для `devbase-foundation` с применёнными переработанным `license-policy`-пакетом и изменением
`base-source`, включая компонентную модель, `python.ty`, миграцию `docs.ryl`, автономный пакет `packs/licenses/`,
исправленный MIT-артефакт `LICENSE`, закреплённое происхождение `base_source` и рекомендательную проверку OpenSpec
verify. Изменения заархивированы по порядку в `openspec/changes/archive/2026-12-19-devbase-foundation`,
`openspec/changes/archive/2026-12-19-license-policy` и `openspec/changes/archive/2026-12-19-base-source`;
в `openspec/changes/` нет активных изменений, а `openspec/specs/` содержит шесть спек (`gates`, `governance`,
`licenses`, `planning-rules`, `profiles`, `sync`).

## Окружение и выбор компонентов

- Ревизия git репозитория (только диагностика): `7432acb4f2f3c49608a6f89a155008b19268dd170078958ea95f05e0cb15a838`.
  Манифест использует `schema_version = 3` с
  `base_source` с `url = "https://github.com/kisev/devbase.git"` и полным
  `commit = "7432acb4f2f3c49608a6f89a155008b19268dd170078958ea95f05e0cb15a838"`,
  `base_fingerprint` на основе содержимого `93d97c3694a3d638b9c27ad1e5ce896505b50a160cf34c2792a5cbb0e60d9e1e`,
  диагностическим `base_revision` и выбранными `components`. Движок принимает полные 40- или 64-символьные
  шестнадцатеричные SHA коммитов в нижнем регистре (SHA-1 или SHA-256); теги разрешаются в полный коммит при sync,
  а перемещаемые ссылки отклоняются.
- DevBase догфудит `profiles = ["core"]` с явными компонентами `docs.ryl`, `docs.tombi`, `docs.markdownlint`,
  `docs.mdformat`, `python.ruff` и `python.ty` и локальным `source = "."`. Эффективно выбраны `core.sync`,
  `core.taskfile`, `core.lefthook`, `core.editorconfig`, `core.license`, `core.license-policy` и эти docs/python
  компоненты. Shell-скриптов в DevBase нет, поэтому компоненты shell не выбираются.
- Вся доменная логика лицензий находится в автономном пакете `packs/licenses/` (стандартная библиотека —
  `license_policy.py`, `license-policy.toml`, `LICENSE.tmpl`, `README.md` и независимые `tests/test_pack_license.py`).
  В ядре `scripts/devbase.py` нет лицензионной логики, ветвей SPDX/Trivy/`.venv`/cargo/Bun или валидации схемы
  лицензий; оно рендерит общие плейсхолдеры `@@CONFIG:license.copyright_holder@@`/`@@CONFIG:license.copyright_year@@`.
- `core.license` — только артефакт: рендерит фиксированный MIT `LICENSE` из `packs/licenses/LICENSE.tmpl` с
  `[license] copyright_holder` и `copyright_year` (поле `spdx` не требуется и не валидируется) и записывается в
  `.devbase/manifest.json`. `core.license-policy` — тонкий дескриптор, который материализует
  `.devbase/packs/licenses/license_policy.py` и `.devbase/packs/licenses/license-policy.toml` и даёт проверку
  `core.license-policy` как `dev:check-core-license-policy`
  (`python3 .devbase/packs/licenses/license_policy.py licenses --project .`) только в `pre-push` и `full`. Её нет в
  `fast`, и хука `pre-commit` для неё нет. Оба компонента необязательны и могут быть исключены; `core.sync` и
  `core.taskfile` остаются обязательными runtime-компонентами.
- Исходные шаблоны и проверки находятся в `stacks/`; активные корневые конфиги линтеров — материализованные
  управляемые файлы, записанные в `.devbase/manifest.json`.
- Профиль Node ограничен `node.oxlint` и `node.oxfmt` (обязательный форматтер); Prettier не поставляется. Node не
  выбран в DevBase.
- Переработка лицензий и base-source не добавила новых закреплённых инструментов. Trivy остаётся
  `trivy = "0.77.0"`, лицензия `Apache-2.0`, бэкенд реестра mise `aqua:aquasecurity/trivy`; это единственный сканер
  инвентаря лицензий. Grant/Syft и экосистемные сканеры по-прежнему отклонены ради избежания разрастания тулчейна.
- OpenSpec: 2.4.1. Task: 3.55.0. Lefthook: 2.3.3. `python3` в PATH: Python 3.15.3; `mise.toml` закрепляет Python
  `3.12` (чистая изолированная установка даёт `Python 3.12.16`); `scripts/devbase.py` и
  `packs/licenses/license_policy.py` требуют только стандартную библиотеку Python 3.12+.

### Пилот миграции YAML

Компонент `docs.ryl` заменяет прежнюю проверку YAML на основе `.yamllint.yml`: проект мигрирует с `.yamllint.yml` на
`.ryl.toml` как единственный источник истины для линтинга и форматирования YAML. `docs.ryl` запускает `ryl check .` и
`ryl format --check .`; закреплённый инструмент — `"aqua:owenlamont/ryl" = "0.30.1"`. Миграция перенесла прежние
правила в `.ryl.toml`: `ryl check .` завершился с кодом `0` с прежним предупреждением о длине строки в
`.devbase/taskfile.yml` (`78:121`, `170 > 120 characters`), а `ryl format --check .` сообщил
`18 files already formatted` (код выхода `0`).

## Чистая установка инструментов и запуск бинарников

Закреплённые версии инструментов не изменились при переработке лицензий и base-source; полный набор был заново
установлен в чистый временный каталог с копией `mise.toml` этого репозитория и изолированными `MISE_DATA_DIR`,
`MISE_CACHE_DIR` и `MISE_CONFIG_DIR`:

```bash
env MISE_DATA_DIR="$PWD/data" MISE_CACHE_DIR="$PWD/cache" \
  MISE_CONFIG_DIR="$PWD/config" MISE_TRUSTED_CONFIG_PATHS="$PWD" mise install
```

- Результат: код выхода `0`, установлено `17/17` инструментов за 50.5 s (новых версий переработка не добавляла).
- `mise install --dry-run` в этом окружении: код выхода `0` (`mise all tools are installed`).
- Каждый закреплённый бинарник запущен с кодом выхода `0` через `mise exec -- <binary> --version`:

| Инструмент / идентификатор mise | Наблюдаемая версия |
| --- | --- |
| `task` | `3.55.0` |
| `lefthook` | `2.3.3` |
| `python` | `Python 3.12.16` |
| `node` | `v22.24.0` |
| `gitleaks` | `8.30.1` |
| `trivy` | `0.77.0` |
| `aqua:owenlamont/ryl` | `0.30.1` |
| `tombi` | `1.12.0` |
| `npm:markdownlint-cli2` | `0.24.2` (markdownlint `0.42.2`) |
| `pipx:mdformat` | `1.0.0` |
| `shellcheck` | `0.12.0` |
| `shfmt` | `3.15.0` |
| `ruff` | `0.17.8` |
| `ty` | `1.5.0` |
| `rust` | `1.88.0` |
| `npm:oxlint` | `1.95.0` |
| `npm:oxfmt` | `0.80.0` |

Версии и бэкенды находятся в `mise.toml` и `core/tools.toml`; `tests/test_toolchain.py` сверяет их и проверяет запуск
выбранных бинарников.

## Сопоставление гейтов (`.devbase/gates.toml`)

- `required`: `test`, `openspec-validate`, `devbase-check`, `lefthook-validate`, `dev:check-core-license-policy` и все
  остальные проверки выбранных компонентов (`dev:check-docs-ryl-check`, `dev:check-docs-ryl-format`,
  `dev:check-docs-tombi-lint`, `dev:check-docs-tombi-format`, `dev:check-docs-markdownlint`,
  `dev:check-docs-mdformat`, `dev:check-python-ruff-check`, `dev:check-python-ruff-format`, `dev:check-python-ty`).
- `fast`: только `devbase-check`, `lefthook-validate` и выбранные docs/python проверки (11 задач); он явно не
  включает `dev:check-core-license-policy`.
- `pre-push` и `full`: `test`, `openspec-validate` и проверки `fast` плюс `dev:check-core-license-policy`
  (по 14 задач); `full` обязателен перед merge.
- `[profile_checks]`: сопоставляет `"core.license-policy" = "dev:check-core-license-policy"` и остальные проверки
  выбранных компонентов. Sync создаёт задачи из `stacks/<profile>/checks.toml` выбранных компонентов в
  `.devbase/taskfile.yml`; в `.devbase/lefthook.yml` нет задачи-хука `license-policy`.

## Выполненные команды, коды выхода и длительности

Запускались последовательно из корня репозитория после `dev:sync`; длительности — миллисекунды реального времени на
этом хосте для сравнения до/после. Все команды ниже завершились с кодом `0`; unit-набор, `task pre-push`, `task full`
и `task dev:measure` проходят на обновлённых фикстурах `tests/test_templates_hooks.py`.

| Проверка | Команда | Выход | Длительность |
| --- | --- | --- | --- |
| sync dry-run | `task dev:sync -- --dry-run` | 0 | 140 ms |
| DevBase check (напрямую) | `python3 .devbase/devbase.py check --project .` | 0 | 98 ms |
| DevBase check | `task dev:check` | 0 | 139 ms |
| Валидация гейтов | `python3 .devbase/devbase.py gates --project .` | 0 | 93 ms |
| License policy | `task dev:check-core-license-policy` | 0 | 134 ms |
| lefthook | `lefthook validate` | 0 | 11 ms |
| YAML lint | `ryl check .` | 0 | 39 ms |
| YAML format | `ryl format --check .` | 0 | 41 ms |
| TOML lint | `tombi lint --offline .` | 0 | 193 ms |
| TOML format | `tombi format --check --offline .` | 0 | 208 ms |
| Markdown lint | `markdownlint-cli2 "**/*.md" "#.agents/**" "#.git/**" "#.devbase/**"` | 0 | 1268 ms |
| Markdown format | `find . -type d \( -name .git -o -name .agents -o -name .devbase -o -name node_modules \) -prune -o -type f -name '*.md' -print0 \| xargs -0 -r mdformat --check` | 0 | 1336 ms |
| Python lint | `ruff check .` | 0 | 16 ms |
| Python format | `ruff format --check .` | 0 | 21 ms |
| Python types | `ty check .` | 0 | 89 ms |
| Unit tests | `python3 -m unittest discover -s tests -p 'test_*.py' -q` | 0 | 54552 ms |
| OpenSpec | `openspec validate --all` | 0 | 848 ms |
| Staged whitespace | `git diff --cached --check` | 0 | 4 ms |
| Fast tier | `task fast` | 0 | 3873 ms |
| Pre-push tier | `task pre-push` | 0 | 61848 ms |
| Full tier | `task full` | 0 | 59857 ms |
| Measure | `task dev:measure` | 0 | 128735 ms |

Ключевые выводы: `task dev:sync -- --dry-run` напечатал `No changes`; `task dev:check` и прямой `devbase.py check`
напечатали `OK`; `python3 .devbase/devbase.py gates --project .` напечатал `ok`; `task dev:check-core-license-policy`
напечатал `OK no dependency manifests found`, а задача лицензий отсутствует в `task fast` и `.devbase/lefthook.yml`;
`lefthook validate` напечатал `all good`; `markdownlint-cli2` сообщил `0 issues in 91 files`; `mdformat --check`
завершился с кодом `0` без замечаний; `ryl format` сообщил `18 files already formatted`; `tombi` сообщил о 17
проверенных файлах и 17 файлах без изменений форматирования; `ruff format --check` сообщил
`115 files already formatted`; unit-набор выполнил `Ran 145 tests in 54.404s` и сообщил `OK`;
`openspec validate --all` сообщил `Totals: 6 passed, 0 failed (6 items)` для `spec/gates`, `spec/governance`,
`spec/licenses`, `spec/planning-rules`, `spec/profiles` и `spec/sync`, только с long-requirement WARNINGs (всего 10:
gates 1, governance 4, profiles 2, sync 3) и пустыми активными изменениями.

Детали фикстуры: `python3 -m unittest tests.test_templates_hooks -q` проходит (18 тестов OK). Обновлённые фикстуры
сначала выполняют явный локальный sync перед закреплённым CI check/sync, поэтому `task fast`, `task pre-push`,
`task full` и `task dev:measure` проходят; задача license policy по-прежнему отсутствует в `fast` и запускается в
`pre-push`/`full`.

`task dev:measure` сообщил машиночитаемые итоги уровней для проходящего запуска: `fast` 5037 ms (11 tasks, all
exit `0`), `pre-push` 61230 ms (14 tasks, all exit `0`), `full` 62317 ms (14 tasks, all exit `0`).

## Свидетельства офлайн-фикстур license-пакета

Временные каталоги фикстур созданы в `/tmp/opencode/devbase-license-baseline/` с минимальными проектными файлами
`.devbase/config.toml`, содержащими `[license.policy] allow = []` / `deny = []` и таблицы исключений где указано.
Файлы фикстур не коммитятся, сеть не использовалась. Команды фикстур запускались из корня репозитория с автономным
pack CLI (опции `--project`, `--policy`, `--format`; CLI пака использует `--policy`, не `--devbase`).
Команды фикстур использовали `--project "$FIXTURES/<case>"` и `FIXTURES=/tmp/opencode/devbase-license-baseline` с
реальным офлайн-бинарником Trivy `0.77.0`. Rust-фикстуры также
используют реальный `cargo metadata --offline` и локальный кэш реестра `CARGO_HOME` или vendored-источник.
Ненулевые коды — ожидаемые отказы политики/предусловий/неподдерживаемых манифестов/пустого инвентаря, а не сбои
базовой линии; каждый случай unknown/denied/unsupported/отсутствующего инвентаря возвращает ненулевой код (ложной
зелени нет).

| Случай фикстуры / точный путь или окружение | Выход | Длительность | Краткий вывод |
| --- | --- | --- | --- |
| Node разрешён MIT (`node-mit`) | 0 | 178 ms | `ALLOWED npm:mit-lib@1.0.0 MIT tier=allow`; `OK 1 packages checked` |
| Node запрещён GPL (`node-gpl`) | 1 | 172 ms | `DENIED npm:gpl-lib@2.0.0 GPL-3.0-only tier=deny-strong` |
| Node запрещена слабая копилефт-лицензия (`node-mpl`) | 1 | 182 ms | `DENIED npm:mpl-lib@3.0.0 MPL-2.0 tier=deny-weak` |
| Node неизвестная/отсутствующая лицензия (`node-unknown`) | 1 | 181 ms | `UNKNOWN npm:unknown-lib@4.0.0 UNKNOWN tier=unknown` |
| Проектный allow Node не может переопределить канонический deny (`node-project-allow-deny`) | 1 | 182 ms | `DENIED npm:gpl-lib@2.0.0 GPL-3.0-only tier=deny-strong` |
| Node явное исключение (`node-exception`) | 0 | 174 ms | `EXCEPTION npm:gpl-lib@2.0.0 GPL-3.0-only tier=exception reason=Approved legal exception for internal compatibility`; `OK 1 packages checked` |
| Node нормализованное составное SPDX-исключение (`node-compound-exception`) | 0 | 179 ms | `EXCEPTION npm:compound-lib@1.0.0 MIT AND GPL-3.0-only tier=exception reason=Approved normalized compound expression exception`; `OK 1 packages checked` |
| Python разрешённый `.venv` dist-info (`python-pass`) | 0 | 181 ms | `ALLOWED pypi:apache-demo@2.0.0 Apache-2.0 tier=allow`; `ALLOWED pypi:demo@1.0.0 MIT tier=allow`; `OK 2 packages checked` |
| Python запрет GPL (`python-gpl`) | 1 | 186 ms | `DENIED pypi:gpl-demo@1.0.0 GPL-3.0-only tier=deny-strong` |
| Python неизвестные метаданные (`python-unknown`) | 1 | 180 ms | `UNKNOWN pypi:unknown-demo@1.0.0 UNKNOWN tier=unknown` |
| Python отсутствует `.venv` (`python-missing-uv-sync`) | 1 | 193 ms | `` error: Python dependency metadata missing in project .venv for pypi:demo@1.0.0; run `uv sync` to install Python dependencies before the license check `` |
| Python `.venv` union проверяет дополнительные пакеты (`python-env-union`) | 1 | 179 ms | `ALLOWED pypi:demo@1.0.0 MIT tier=allow`; `DENIED pypi:extra-gpl@1.0.0 GPL-3.0-only tier=deny-strong`; `UNKNOWN pypi:extra-unknown@1.0.0 UNKNOWN tier=unknown` |
| В установленном Python-окружении отсутствует закреплённый пакет (`python-env-missing`) | 1 | 190 ms | `` error: Python dependency metadata missing in project .venv for pypi:missing-demo@2.0.0; run `uv sync` to install Python dependencies before the license check `` |
| Rust разрешённые cargo metadata (`CARGO_HOME=/tmp/opencode/empty-cargo-home ... --project "$FIXTURES/rust-cargo-metadata-pass"`) | 0 | 410 ms | `ALLOWED cargo:demo@1.0.0 MIT OR Apache-2.0 tier=allow selected=MIT`; `OK 1 packages checked` |
| Rust разрешённый кэш реестра (`CARGO_HOME="$FIXTURES/rust-registry-cache-pass-cargo-home" ... --project "$FIXTURES/rust-registry-cache-pass"`) | 0 | 220 ms | `ALLOWED cargo:demo@1.0.0 MIT tier=allow`; `OK 1 packages checked` |
| Rust запрет GPL (`CARGO_HOME=/tmp/opencode/empty-cargo-home ... --project "$FIXTURES/rust-gpl"`) | 1 | 218 ms | `DENIED cargo:demo@1.0.0 GPL-3.0-only tier=deny-strong` |
| Rust отсутствуют метаданные (`CARGO_HOME=/tmp/opencode/empty-cargo-home ... --project "$FIXTURES/rust-missing-cargo-fetch"`) | 1 | 215 ms | `` error: Rust dependency metadata not found in local cargo registry cache for cargo:demo@1.0.0; run `cargo fetch --locked` to populate the local crate cache `` |
| Неподдерживаемый `bun.lock` (`unsupported-bun-lock`) | 1 | 92 ms | `unsupported dependency manifest: bun.lock; license policy cannot verify this ecosystem yet` |
| Неподдерживаемый `bun.lockb` (`unsupported-bun-lockb`) | 1 | 92 ms | `unsupported dependency manifest: bun.lockb; license policy cannot verify this ecosystem yet` |
| Неподдерживаемый `package.json` без JS lockfile (`unsupported-package-json`) | 1 | 91 ms | `unsupported dependency manifest: package.json; license policy cannot verify this ecosystem yet` |
| Отсутствуют манифесты (`absent-manifests`) | 0 | 94 ms | `OK no dependency manifests found` |
| Go объявленная зависимость без метаданных лицензии Trivy (`go-unknown`) | 1 | 170 ms | `UNKNOWN golang:example.invalid/demo@v1.0.0 UNKNOWN tier=unknown` |
| Пустой инвентарь для объявляющего манифеста (`empty-inventory-shrinkwrap`, text) | 1 | 173 ms | `dependency inventory is empty for manifest: npm-shrinkwrap.json; license policy cannot verify dependencies` |
| Пустой инвентарь для объявляющего манифеста (`empty-inventory-shrinkwrap`, `--format json`) | 1 | 177 ms | `{"error": "dependency inventory is empty", "findings": [], "inventory_manifests": ["npm-shrinkwrap.json"], "no_manifest": false, "ok": false, "schema_version": 1}` |
| Своя таблица политики через `--policy` (`--project "$FIXTURES/node-mit" --policy "$FIXTURES/deny-mit-policy.toml"`) | 1 | 178 ms | `DENIED npm:mit-lib@1.0.0 MIT tier=deny-strong` |

Тесты пака (`tests.test_pack_license`: `Ran 25 tests in 4.442s`, 25 тестов OK) покрывают уровни allow/deny/unknown,
слабый копилефт, SPDX `AND`/`OR`/`WITH` и скобки, некорректные выражения, приоритет проектного deny и проектный allow
против канонического deny, нормализованное сопоставление составного SPDX-исключения, union метаданных Python `.venv`
и проверку отсутствующих пакетов, fail-closed поведение при отсутствующем/некорректном Trivy, Go
`UNKNOWN` при отсутствующих метаданных, fail-closed при пустом инвентаре, ошибки сканера, переопределение пути
политики/ошибки и валидацию некорректной проектной политики; `packs/licenses/license_policy.py` не импортирует ядро и
не использует сеть.

## Свидетельства проверки base-source

Поведение base-source проверялось локальными git-фикстурами в `tests/test_base_source.py`; команды ниже запускались из
корня репозитория и не используют сеть. `manifest-v3`, `v2-outdated-upgrade`, отклонение moving-ref и манифеста,
`fingerprint-mismatch-check`, `tag-to-commit`, закреплённые CI check/sync и несовпадение коммита, успешный clean
no-op и fail-closed при drift, локальное явное обновление, self-hosted `source = "."`, отклонение offline
manifest-only, checkout CI setup и hooks no-fetch — отдельные команды с точными наблюдаемыми длительностями ниже. Все
завершились с кодом `0` (`OK` в целевом unittest). Закреплённый CI sync требует существующего манифеста с
совпадающими `base_source.commit` и `base_fingerprint` и чистого no-op рабочего дерева/манифеста; закреплённый
`--devbase` без манифеста падает fail-closed с
`manifest not found; CI sync requires an existing manifest with a matching base fingerprint;` и
`run an explicit local sync first`.

| Случай | Команда | Выход | Длительность | Краткий вывод |
| --- | --- | --- | --- | --- |
| Форма/загрузчик манифеста v3 | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_sync_writes_schema_v3_manifest_with_base_source -q` | 0 | 321 ms | `OK`; схема 3, `base_source` URL + полный коммит, fingerprint 64 hex, check `OK` |
| Устаревший v2 и явное обновление | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_loader_reads_legacy_v2_as_outdated_and_sync_upgrades -q` | 0 | 481 ms | `OK`; check сообщает `OUTDATED .devbase/manifest.json` base_source/3 без записи; sync обновляет |
| Устаревший v2 падает в pinned CI sync | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_legacy_v2_manifest_fails_closed_for_pinned_ci_sync -q` | 0 | 421 ms | `OK`; check/sync падают fail-closed с именем `base_source`, снимок не изменён |
| Неизвестная схема манифеста fail-closed | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_unknown_manifest_schema_versions_fail_closed_naming_path_and_version -q` | 0 | 1121 ms | `OK`; названы путь и `unsupported schema_version`, без записи |
| Валидация 40/64 коммита + отклонение moving refs/URL | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_base_source_validation_rejects_moving_refs_and_non_public_urls -q` | 0 | 112 ms | `OK`; 40-символьный принят; moving refs/короткие/uppercase/непубличные/token URL отклонены |
| Прямая валидация 40- или 64-символьного SHA | `python3 -c 'import sys;sys.path.insert(0,"scripts");import devbase as d;print([d.validate_base_source({"url":d.BASE_SOURCE_URL,"commit":c})["commit"] for c in ("a"*40,"b"*64)])'` | 0 | 61 ms | приняты и 40-символьный, и 64-символьный lowercase коммит |
| Манифест с moving ref/token URL падает до записи | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_manifest_with_moving_ref_or_token_url_fails_closed_before_writes -q` | 0 | 1122 ms | `OK`; branch/tag/короткий/uppercase/token-url манифесты падают; `invalid manifest`, без записи |
| Тег разрешается в полный коммит | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_tag_resolves_to_full_commit_and_manifest_stores_commit_only -q` | 0 | 963 ms | `OK`; перемещаемый тег разрешается в полный коммит, манифест хранит только коммит, без тега/`main` |
| Несовпадение fingerprint без записи | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_check_reports_fingerprint_mismatch_without_writes -q` | 0 | 344 ms | `OK`; `STALE_BASE recorded <fingerprint> current <fingerprint>`, снимок не изменён |
| CI-гейтинг check/sync по fingerprint + явное обновление | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_pinned_ci_check_sync_fail_closed_on_fingerprint_mismatch_before_writes -q` | 0 | 1040 ms | `OK`; pinned check сообщает `STALE_BASE`, pinned sync — `base fingerprint mismatch`, без записи; локальный явный sync обновляет; совпадающий CI check/sync `No changes` |
| Несовпадение закреплённого коммита fail-closed | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_pinned_checkout_commit_mismatch_fails_closed_even_with_matching_fingerprint -q` | 0 | 639 ms | `OK`; `BASE_SOURCE_COMMIT`, `base_source.commit mismatch` до записи |
| Успешный clean no-op pinned CI sync | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_pinned_ci_sync_clean_state_is_noop_success -q` | 0 | 345 ms | `OK`; совпадающий checkout сообщает `No changes`, снимок не изменён |
| Fail-closed pinned CI sync при drift | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_pinned_ci_sync_fails_closed_on_drift_without_writes -q` | 0 | 708 ms | `OK`; изменённый/отсутствующий управляемый файл или diff манифеста падает fail-closed с требованием clean no-op state, без записи |
| Локальный явный sync обновляет fingerprint/коммит | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_local_explicit_sync_updates_fingerprint_and_source_commit -q` | 0 | 517 ms | `OK`; `STALE_BASE`, явный sync обновляет манифест и управляемый файл; check `OK` |
| Локальный self-hosted `source = "."` без stale-петли | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_local_self_hosted_source_dot_content_fingerprint_semantics -q` | 0 | 428 ms | `OK`; закоммиченные сгенерированные файлы меняют HEAD без stale, sync `No changes`, манифест не изменён |
| Отклонение offline manifest-only | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_offline_manifest_only_check_is_rejected -q` | 0 | 314 ms | `OK`; падает с упоминанием local base checkout, base drift, fingerprint verification, manifest-only check; без записи |
| Локальный git checkout для CI setup + `--devbase` | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_ci_setup_contract_local_git_checkout_and_devbase_override -q` | 0 | 819 ms | `OK`; detached checkout точного коммита в локальный кэш, публичный HTTPS URL без токена, `--devbase` check/sync `No changes`; новый checkout требует явного обновления |
| Хуки и движок не делают fetch | `python3 -m unittest tests.test_base_source.BaseSourceTests.test_hooks_and_engine_do_not_fetch_base_source -q` | 0 | 433 ms | `OK`; в lefthook нет base_source/fetch/curl/wget/remotes, check `OK`, sync `No changes`, remote не тронут |

## Проверка контракта shell-профиля

DevBase не выбирает компоненты shell, но поставляемый контракт shell был выполнен на временной валидной фикстуре
`hello.sh`:

| Проверка | Команда | Выход | Длительность |
| --- | --- | --- | --- |
| shellcheck | `find . -type d \( -name .git -o -name .agents -o -name .devbase \) -prune -o -type f -name '*.sh' -print0 \| xargs -0 -r shellcheck` | 0 | 12 ms |
| shfmt | `find . -type d \( -name .git -o -name .agents -o -name .devbase \) -prune -o -type f -name '*.sh' -print0 \| xargs -0 -r shfmt -d` | 0 | 12 ms |

## Прочие подтверждённые свидетельства

- `task dev:sync -- --dry-run`: `No changes` и ничего не записывает; `task dev:check`: `OK`;
  `python3 .devbase/devbase.py gates --project .`: `ok`; `task dev:check-core-license-policy`:
  `OK no dependency manifests found` и подтверждено его отсутствие в `task fast` и хуках lefthook.
- Unit-набор: `Ran 145 tests in 54.404s` с 0 пропусков, все тесты проходят; тесты пака, base-source, core license,
  `tests.test_templates_hooks` и docs зелёные (`tests.test_pack_license`: `Ran 25 tests in 4.442s`, 25 тестов OK;
  `tests.test_base_source`: `Ran 17 tests in 8.113s`, 17 тестов OK; `tests.test_devbase_core`: 46 тестов OK;
  `tests.test_templates_hooks`: 18 тестов OK; `tests.test_docs_examples`: `Ran 25 tests in 10.748s`, 25 тестов OK,
  включая рекомендательную проверку workflow OpenSpec verify). Тесты читают `openspec/specs/governance/spec.md` и
  архивный путь foundation в `openspec/changes/archive/2026-12-19-devbase-foundation`. `packs/licenses/license_policy.py`
  и `scripts/devbase.py` остаются только стандартнобиблиотечными; в фикстурах/документации нет секретов; ни один
  потребляющий репозиторий не изменялся.
- `openspec validate --all`: `Totals: 6 passed, 0 failed (6 items)` для всех шести спек (`gates`, `governance`,
  `licenses`, `planning-rules`, `profiles`, `sync`) только с long-requirement WARNINGs (всего 10 в gates, governance,
  profiles и sync); после архивации foundation, license-policy и base-source по порядку в `openspec/changes/` нет
  активных изменений.
- Офлайн-фикстуры лицензий и локальные git-фикстуры base-source не использовали сеть.

## Следующий шаг

Пилот подключения `vibe` остаётся отдельным OpenSpec-изменением в `vibe`, допускаемым readiness gate во
[Управлении](../explanation/governance.md) и ссылающимся на `base_source`-коммит и `base_fingerprint` DevBase из
синхронизированного манифеста.
