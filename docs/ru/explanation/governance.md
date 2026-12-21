# Управление мета-спецификациями

**Язык:** [English](../../en/explanation/governance.md) | Русский

DevBase развивается через OpenSpec. Его `openspec/specs/` — **мета-спецификации** для потребляющих проектов.

Эта страница объясняет, как проекты принимают общие требования по ссылке, фиксируют отклонения, отслеживают
содержимое базы, а также как DevBase проверяет собственные изменения и допускает принятие другими репозиториями.

## Связь мета-спецификаций

Возможности DevBase (`profiles`, `sync`, `gates`, `planning-rules`, `governance`, `licenses`, `ci`) живут в
`openspec/specs/` DevBase.

Потребляющий проект хранит собственные `openspec/specs/` для проектного поведения. Он НЕ ДОЛЖЕН копировать или
дублировать общие требования DevBase. Вместо этого проект ссылается на применимую возможность DevBase и фиксирует
локальное сопоставление и любое намеренное отклонение в своём OpenSpec change.

### Ссылка на происхождение

`task dev:sync` записывает закреплённые `base_source` и `base_fingerprint` в `.devbase/manifest.json`.

Манифест `schema_version = 3` хранит:

- `base_source` с публичным HTTPS `url = "https://github.com/kisev/devbase.git"` (без учётных данных или токенов) и
  точным полным 40-символьным `commit` SHA в нижнем регистре переданной копии DevBase (64 символа для SHA-256
  репозиториев).
- `base_fingerprint` — детерминированный хэш содержимого выбранных базовых входов: исходных шаблонов и скриптов,
  выбранных фрагментов хуков, выбранных контрактов `stacks/<profile>/checks.toml`, выбранных исходников и таблицы
  политики license pack в `packs/licenses/`, а также `core/tools.toml`.
- Итоговые выбранные `components`, чтобы проект знал, какому содержимому мета-спецификаций DevBase и какому выбору
  компонентов соответствуют синхронизированные файлы и сгенерированные задачи проверок.
- `base_revision` — git HEAD источника DevBase на момент sync.

Теги могут разрешаться в полный commit при sync. Записывается только разрешённый commit. Движущиеся ссылки никогда не
хранятся. `base_revision` — только диагностические метаданные. Продвижение git HEAD без изменения содержимого базы не
меняет `base_fingerprint` и не делает проект устаревшим.

Компоненты — первичные подключаемые единицы. Профили — пресеты над централизованным каталогом foundation. Пресеты
профилей в `.devbase/config.toml` и `components`/`exclude_components` разрешаются в записанный итоговый список
компонентов.

### Удалённое подключение и границы движка

Потребители подключают DevBase через удалённые include GitHub:

- корневой `taskfile.yml` включает
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` с `flatten: true`.
- корневой `lefthook.yml` содержит запись `remotes` с `git_url: https://github.com/kisev/devbase.git`, `ref: main` и
  `configs: [remote/lefthook.yml]`.
- `task dev:setup` временно получает выбранный ref и синхронизирует проект.

Локальная копия DevBase, символическая ссылка или путь `source` не требуются. Ref по умолчанию — `main`. Теги релиза
становятся обычной формой после релиза, а полный commit SHA необязателен.

Перед сообщением результата движок разрешает переданную копию базы (`source`, `--devbase DIR` или `DEVBASE_HOME`) и
пересчитывает `base_fingerprint`.

Удалённые `dev:setup`/`dev:sync`/`dev:check` загружают выбранный ref во временный каталог или кэш инструмента и
передают `--devbase <checkout>` с `--remote`.

Удалённый `dev:check` по-прежнему сообщает об изменённых или отсутствующих управляемых файлах и падает fail-closed на
ошибках гейтов. Более новый commit upstream `main` нормален и сам по себе не валит проверку. Явный `task dev:sync` —
проверенный процесс обновления, записывающий обновлённые управляемые файлы и происхождение.

Для закреплённого ref или явной локальной копии `dev:check` сообщает `STALE_BASE` или устаревшее происхождение
fail-closed без записи. Закреплённый CI sync (`--devbase` без удалённой семантики) падает fail-closed до записи при
несовпадении отпечатка или commit либо при дрейфе и требует чистого no-op.

Офлайн-проверка только по манифесту отклоняется, потому что не может обнаружить дрейф базы или пересчитать отпечаток.
Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` считаются устаревшими и требуют явного
`task dev:sync` для обновления. Неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к манифесту
и версии.

Локальный self-hosted DevBase хранит `source = "."`. Его локальная копия поставляет точный commit и отпечаток.

Движок работает с переданной копией и сам не загружает `base_source`. Удалённые задачи настройки получают выбранный ref
явно. Хуки работают офлайн с локальной конфигурацией и управляемым инструментом кэшем удалённой конфигурации lefthook.

Пример ссылки на delta-spec в проектном change (ссылка, не дублирование общих требований):

```markdown
## Adoption notes

- Shared behavior: references DevBase capability `gates` at base fingerprint `<manifest base_fingerprint>` (diagnostic
  base revision `<manifest base_revision>`).
- Local tier mapping: `fast` = `fmt lint`, `pre-push` = `unit`, `full` = `fmt lint unit e2e build`.
- Shared behavior: references DevBase capability `sync`.
  Managed files and generated `dev:check-<profile>-<id>` tasks for selected components come from `task dev:sync`.
- Deviation: none.
```

## Фиксация отклонений

Проект МОЖЕТ использовать переопределения `.devbase/config.toml` для фильтров путей, исключений, выбора
`components`/`exclude_components` и расширений. Переопределения НЕ ДОЛЖНЫ молча удалять обязательные проверки или менять
семантику общих гейтов.

Выбор отдельных компонентов вместо пресета профиля — явный выбор компонентов, а не ослабление гейта. Проверки
выбранных компонентов остаются обязательными.

Фиксируйте каждое намеренное отклонение от общего требования DevBase в OpenSpec change проекта с указанием:

- возможности или требования спецификации DevBase, от которого происходит отклонение, и записанного
  `base_fingerprint`.
- причины, по которой общее требование невозможно соблюсти.
- компенсирующего локального поведения и его проверки.
- подтверждения, что ни одна обязательная предшествующая проверка или проверка выбранного компонента не удалена и
  `full` остаётся гейтом merge.

Проекты ссылаются на общие семантики происхождения `base_source` (`url` и точный полный commit) и `base_fingerprint`
в своём OpenSpec change. Они фиксируют любое намеренное отклонение в закреплении или обновлении, например другую
политику проверенной копии базы. Публичное HTTPS-разрешение без токена — общий default.

Удалённые задачи получают выбранный ref явно. Команды движка работают с переданной копией и не загружают
`base_source` сами. Хуки работают офлайн с локальной конфигурацией и управляемым инструментом кэшем удалённой
конфигурации. Намеренные обновления используют явный проверяемый процесс sync вместо автоматического CI sync при
несовпадении.

### Отклонения политики лицензий

Отклонения политики лицензий явны и проверяемы. Записывайте причину и проверку в OpenSpec change проекта, если:

- существующая лицензия проекта сохраняется через исключение `core.license`.
- исключается `core.license-policy`.
- добавляются записи `[license.policy] allow/deny`.
- добавляются записи `[[license.policy.exceptions]] package/license/reason`.

Проектный `deny` важнее allow и исключений. Исключения требуют непустой причины. Переопределения никогда не могут
удалить выбранную проверку политики лицензий из `full` или перенести её из `pre-push`/`full` в `fast` либо commit-хук.

`core.license` — лёгкий компонент только с артефактом. Его шаблон использует `[license] copyright_holder` и
`copyright_year` без валидации `spdx`.

Отдельный pack `packs/licenses/` читает `[license.policy]` из `.devbase/config.toml` и владеет standalone-вычислителем,
таблицей политики и CLI лицензий.

Будущие дополнения toolchain DevBase должны иметь проверенную permissive или allow-tier лицензию (Trivy `0.77.0` —
Apache-2.0) и быть записаны в toolchain и доказательства baseline до закрепления. Non-permissive инструменты не
допускаются. Grant/Syft или экосистемные лицензионные сканеры отклонены, чтобы избежать разрастания toolchain.

## Процесс принятия

Принятие DevBase — обычный OpenSpec change в потребляющем проекте:

1. Создайте OpenSpec change в проекте. Сошлитесь на возможности DevBase по имени, текущие `base_source` DevBase (`url` и
   точный полный commit SHA) и `base_fingerprint`. Не дублируйте требования DevBase как новые спецификации проекта.
   Явно фиксируйте любое отклонение в закреплении или обновлении.

2. Добавьте проектные файлы, описанные в [уроке по началу работы](../tutorials/getting-started.md):

   - `.devbase/config.toml` с таблицей `[license]` и детерминированными `copyright_holder` и `copyright_year` для
     стандартного MIT `LICENSE`. Используйте `exclude_components = ["core.license"]` для сохранения существующей
     лицензии. Поле `spdx` не требуется. Удалённое подключение опускает `source`.
   - `.devbase/gates.toml`.
   - удалённый include в корневом `taskfile.yml`
     `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` с `flatten: true`.
   - запись `remotes` в корневом `lefthook.yml` с `git_url: https://github.com/kisev/devbase.git`, `ref: main` и
     `configs: [remote/lefthook.yml]`.

   Существующие неуправляемые файлы `LICENSE` защищены обработкой конфликтов sync. Фиксируйте любое переопределение
   или исключение политики лицензий как отклонение.

3. Запустите `task dev:setup`. Она загружает выбранный ref во временный каталог или кэш инструмента и синхронизирует
   проект.

   - Ref по умолчанию — `main`. Теги релиза становятся обычной формой после релиза, а полный commit SHA
     необязателен.
   - Локальная копия DevBase, символическая ссылка или путь `source` не требуются.
   - `DEVBASE_SOURCE` — необязательное переопределение для офлайн-тестов и разработки DevBase.
   - `--devbase DIR` или `DEVBASE_HOME` переопределяет переданную CI-копию.
   - Тег может разрешиться в полный commit при sync. Записывается только разрешённый commit SHA.

4. Проверьте и закоммитьте сгенерированные управляемые файлы и `.devbase/manifest.json` (`schema_version = 3`,
   `base_source` URL и точный полный commit, `base_fingerprint` и диагностический `base_revision`).

   - Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` устарели и требуют этого явного
     sync для обновления.
   - Неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к манифесту и версии.
   - Проектные файлы остаются нетронутыми sync: исходники, документация, корневой `taskfile.yml`, корневой
     `lefthook.yml`, `.devbase/config.toml`, `.devbase/gates.toml` и `mise.toml`.
   - Sync записывает только артефакты выбранных компонентов, задания хуков и задачи `dev:check-<profile>-<id>` в
     управляемом `.devbase/taskfile.yml`.
   - Исходные шаблоны и проверки лежат только в `stacks/`.
   - License pack лежит в `packs/licenses/` и материализуется в `.devbase/packs/licenses/` для выбранных лицензионных
     компонентов.
   - Корневые конфигурационные файлы — материализованные управляемые файлы, записанные в манифесте.

5. Сопоставьте существующие обязательные проверки с `fast`/`pre-push`/`full` в `.devbase/gates.toml`, сохраняя каждую
   ранее обязательную проверку в `full`.

   - Сопоставьте каждую обязательную проверку выбранного компонента в `[profile_checks]` с задачей, работающей в
     `full`. Ключи сохраняют форму `<profile>.<check_id>`.
   - Включите `"core.license-policy" = "dev:check-core-license-policy"`, если компонент выбран.
   - С необязательным профилем/компонентами `ci` включите `"ci.actionlint" = "dev:check-ci-actionlint"` и
     `"ci.zizmor" = "dev:check-ci-zizmor"`, обе задачи в `fast`/`full`.
   - Проверка политики лицензий работает только в `pre-push` и `full`, не в `fast`, и не имеет хука `pre-commit`.
   - Валидация проверяет только проверки выбранных компонентов и падает с указанием любой отсутствующей проверки
     профиля.
   - Запустите `task dev:measure` до и после для воспроизводимых замеров.

6. Установите выбранный toolchain из явных mise backend-пинов в чистом окружении и проверьте запуск каждого выбранного
   бинарника, включая Trivy `0.77.0` (Apache-2.0) для офлайн-инвентаря лицензий. Запишите точные команды, коды выхода
   и длительности в доказательства принятия проекта. Одних юнит-тестов недостаточно, чтобы доказать установку и запуск
   инструментов профиля.

   - Запустите `python3 .devbase/packs/licenses/license_policy.py licenses --project .` в контексте `pre-push`/`full` и
     запишите результат офлайн-политики лицензий, включая любое явное исключение.
   - Отсутствие метаданных Python `.venv` (`uv sync`) или кэша Rust cargo (`cargo fetch --locked`) не влияет на commit
     и `fast`. Оно валит `pre-push`/`full` явным предусловием и никогда не даёт ложный зелёный результат.
   - `bun.lock`/`bun.lockb` остаются неподдерживаемыми и падают fail-closed.

7. Запишите поля планирования change по `templates/planning-rules/`, если он включает параллельную реализацию.

8. Валидируйте через `openspec validate --all`. До архивации или объявления change готовым запустите рекомендательную
   проверку соответствия реализации артефактам `openspec-verify-change` (`opsx verify`), исправьте CRITICAL-находки и
   запишите результат. Verify рекомендателен и не заменяет тесты, `task full` или `openspec validate --all`.
   Архивируйте проектный change только явной командой оператора.

### Интеграция CI

Компонент `ci.github` необязательного профиля `ci` материализует `.github/actions/devbase-setup/action.yml`.

Action разрешает канонический публичный HTTPS `base_source.url` без токена или секрета. Он валидирует точный полный
commit, делает checkout `base_source.commit` в каталог cache/temp с ключом из URL и commit, проверяет commit и передаёт
`--devbase <checkout>` в `dev:check` и `dev:sync`.

Отсутствующее, legacy или некорректное происхождение, а также несовпадение commit или отпечатка падают fail-closed до
записи. Закреплённый CI sync — согласованный no-op, печатающий `No changes`, либо падает fail-closed до записи. Любой
дрейф требует явного проверенного процесса обновления вместо auto-sync.

Управляемые `.github/workflows/devbase-*.yml` и setup action никогда не редактируются вручную. Принадлежащий проекту
`.github/workflows/ci.yml` и его триггеры никогда не записываются sync.

Security workflow требует сгенерированные задачи секретов и офлайн-уязвимостей необязательного профиля security с явной
границей кэша Trivy. Он никогда не дублирует `core.license-policy`.

Docs-site workflow собирает статический вывод Node LTS/npm для Pages без пина Bun, core-пина VitePress или серверного
runtime.

Теги релиза следуют ручной политике неизменяемых полных `major.minor.patch` и движущихся `major.minor` без префикса
`v`. Закрепление SHA потребителем разрешено.

## Обновление содержимого базы

`task dev:check` получает выбранную базу для удалённых проверок. В не удалённом режиме он пересчитывает
`base_fingerprint` из переданной локальной/CI-копии перед отчётом и падает fail-closed при несовпадении записанного и
текущего отпечатков до любой записи или `OK`.

В удалённой семантике более новый commit upstream `main` нормален и сам по себе не валит проверку. Изменённые или
отсутствующие управляемые файлы по-прежнему падают fail-closed.

В не удалённом режиме команда сообщает
`STALE_BASE recorded <fingerprint> current <fingerprint>`, когда записанный `base_fingerprint` проекта отличается от
текущих выбранных входов DevBase. Она останавливается там и никогда не переписывает файлы.

Отличие только `base_revision` никогда не делает проект устаревшим. Коммит self-source с неизменным содержимым
оставляет `dev:check` чистым, а `dev:sync` — no-op.

Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` устарели и требуют явного sync.
Неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к манифесту и версии. Офлайн-проверка
только по манифесту отклоняется, потому что не может обнаружить дрейф базы или пересчитать отпечаток.

Обновление изменённого содержимого базы или закреплённого источника базы требует явного проверяемого sync. Запустите
`task dev:sync -- --dry-run`, проверьте diff, затем запустите `task dev:sync`. См.
[Обновление содержимого базы](../how-to/update-base.md).

Sync записывает `schema_version = 3`, `base_source` с публичным HTTPS URL и точным полным commit SHA, разрешённым из
копии, новый `base_fingerprint` и диагностический `base_revision`.

Локальный self-hosted DevBase использует `source = "."` и разрешает всё из локальной копии офлайн. Удалённые задачи
настройки получают выбранный ref явно. Команды движка работают с переданной копией и не загружают `base_source` сами.
Хуки работают офлайн с управляемым инструментом кэшем удалённых include.

## Порядок изменений и границы core

DevBase архивирует собственные OpenSpec change в порядке зависимостей и только по явной команде оператора:

1. Архивируйте `devbase-foundation` первым, чтобы спецификации foundation существовали как база для потребителей.
2. Архивируйте `license-policy` только после существования спецификаций foundation и валидации его `MODIFIED`
   delta-спецификаций против них.
3. Архивируйте `base-source` только после архивации `license-policy` и валидации его `MODIFIED` delta-спецификаций
   против архивных требований foundation.
4. Только после этого принимайте необязательные pack или другие отдельные change в порядке зависимостей.

Go/TypeScript/Python/Rust тестовые инструменты, CI workflow и composite setup, security, VitePress docs-site,
bootstrap, Tauri и `npx skills` — отдельные проверяемые pack или change, а не core.

Не коммитьте и не архивируйте change без явной команды оператора.

Этот репозиторий остаётся тонким core плюс отдельный license pack `packs/licenses/`. Не расширяйте core для новых
стеков, шаблонов bootstrap, генерации docs-site, skills или других необязательных возможностей в рамках изменений
license-policy или base-source. Необязательные возможности принадлежат отдельным проверяемым pack или change, запускаемым
после появления спецификаций foundation, license-policy и base-source.

## Собственное управление и гейты DevBase

Каждое поведенческое изменение в DevBase проходит через OpenSpec change в `openspec/changes/<name>/` (proposal,
delta-спецификации, design, tasks) и архивируется в `openspec/specs/` с прохождением `openspec validate --all` до и
после. Чисто гигиенические изменения записывают `skip_specs: true` с причиной. Изменения общего поведения требуют полных
delta-спецификаций и проверки design. Небольшие локальные исправления могут использовать минимальную запись планирования.

### Рекомендательная проверка

До архивации или объявления change готовым запустите рекомендательную проверку соответствия реализации артефактам
`openspec-verify-change` (`opsx verify`). Исправьте CRITICAL-находки и запишите результат.

Verify только рекомендателен. Он не заменяет тесты, `task fast`, `task pre-push`, `task full` или
`openspec validate --all`. Он не становится обязательным гейтом или шагом CI. Он никогда не разрешает commit или архив
без явного подтверждения оператора.

Если skill отсутствует, включите его через `openspec config profile` и `openspec update`. DevBase поставляет эту
инструкцию завершения в копируемых фрагментах `templates/planning-rules/`, `AGENTS.md` и документации. Потребляющие
проекты копируют её в собственный `AGENTS.md` и OpenSpec workflow, потому что sync не управляет `AGENTS.md`,
документацией или `openspec/config.yaml`.

### Dogfooding компонентов

DevBase использует dogfooding выбора компонентов. Его собственный `.devbase/config.toml` выбирает:

```toml
profiles = ["core", "ci"]
components = ["docs.ryl", "docs.tombi", "docs.markdownlint", "docs.mdformat", "python.ruff", "python.ty"]
exclude_components = []
source = "."
```

Shell-компоненты опущены, потому что в репозитории нет shell-скриптов. Потребители вместо этого подключают удалённые
include Taskfile и lefthook и запускают `task dev:setup` без локальной копии DevBase.

Его манифест использует `schema_version = 3` с `base_source` (`url = "https://github.com/kisev/devbase.git"` и точный
полный commit SHA из его локальной копии), контентным `base_fingerprint` и диагностическим `base_revision`.

Движок работает с переданной копией и не загружает `base_source` сам. Хуки работают офлайн с локальной конфигурацией.
Локальное незакоммиченное содержимое представлено отпечатком, пока `base_source.commit` остаётся точным HEAD.

Пресет `core` также поставляет необязательные компоненты `core.license` и `core.license-policy`. DevBase материализует
собственный MIT `LICENSE` из конфигурации `[license]` holder/year (без поля `spdx`) и запускает офлайн-проверку
политики лицензий через pack `packs/licenses/`.

Исходные шаблоны и проверки лежат только в `stacks/`. License pack лежит в `packs/licenses/`. Активные корневые
конфигурационные файлы и `LICENSE` — материализованные управляемые файлы в `.devbase/manifest.json`, а не исходники
шаблонов.

Проверки компонентов объявлены в `stacks/<profile>/checks.toml` с полем `component`. Sync генерирует их как задачи
`dev:check-<profile>-<id>` в `.devbase/taskfile.yml` только для выбранных компонентов.

Сопоставление задач, принадлежащих DevBase:

| Задача | Уровень(и) | Фактическая команда |
| --- | --- | --- |
| `devbase-check` | `fast`, `pre-push`, `full` | `task dev:check` (сопоставлено с `core.sync-check`) |
| `lefthook-validate` | `fast`, `pre-push`, `full` | `lefthook validate` (сопоставлено с `core.lefthook-validate`) |
| `dev:check-core-license-policy` | `pre-push`, `full` | `python3 .devbase/packs/licenses/license_policy.py licenses --project .` (сопоставлено с `core.license-policy`) |
| `dev:check-ci-actionlint` | `fast`, `pre-push`, `full` | `actionlint -no-color -shellcheck= -pyflakes=` (сопоставлено с `ci.actionlint`) |
| `dev:check-ci-zizmor` | `fast`, `pre-push`, `full` | `zizmor --offline --format plain --no-progress --color never .github/workflows` (сопоставлено с `ci.zizmor`) |
| `dev:check-docs-ryl-check` | `fast`, `pre-push`, `full` | `ryl check .` |
| `dev:check-docs-ryl-format` | `fast`, `pre-push`, `full` | `ryl format --check .` |
| `dev:check-docs-tombi-lint` | `fast`, `pre-push`, `full` | `tombi lint --offline .` |
| `dev:check-docs-tombi-format` | `fast`, `pre-push`, `full` | `tombi format --check --offline .` |
| `dev:check-docs-markdownlint` | `fast`, `pre-push`, `full` | `markdownlint-cli2 "**/*.md" "#.agents/**" "#.git/**" "#.devbase/**"` |
| `dev:check-docs-mdformat` | `fast`, `pre-push`, `full` | `find . -type d \( -name .git -o -name .agents -o -name .devbase -o -name node_modules \) -prune -o -type f -name '*.md' -print0 \| xargs -0 -r mdformat --check --exclude 'skills/**'` |
| `dev:check-python-ruff-check` | `fast`, `pre-push`, `full` | `ruff check .` |
| `dev:check-python-ruff-format` | `fast`, `pre-push`, `full` | `ruff format --check .` |
| `dev:check-python-ty` | `fast`, `pre-push`, `full` | `ty check .` |
| `test` | `pre-push`, `full` | `python3 -m unittest discover -s tests -p 'test_*.py' -v` |
| `openspec-validate` | `pre-push`, `full` | `openspec validate --all` |

`task fast` — гейт внутреннего цикла. Он запускает `devbase-check`, `lefthook-validate`, выбранные проверки компонентов
docs и python и обязательные CI-проверки `dev:check-ci-actionlint`/`dev:check-ci-zizmor`. Он не запускает проверку
политики лицензий.

`task pre-push` добавляет к fast юнит-тесты, валидацию OpenSpec и `dev:check-core-license-policy`.

`task full` — полный гейт merge: fast, политика лицензий, тесты и валидация OpenSpec. Он остаётся обязательным перед
merge.

Таблица `[profile_checks]` сопоставляет:

- `"core.sync-check"` с `devbase-check`.
- `"core.lefthook-validate"` с `lefthook-validate`.
- `"core.license-policy"` с `dev:check-core-license-policy`.
- `"ci.actionlint"` с `dev:check-ci-actionlint`.
- `"ci.zizmor"` с `dev:check-ci-zizmor`.
- каждую обязательную проверку выбранных компонентов docs и python с её сгенерированной задачей
  `dev:check-<profile>-<id>`.

Валидация проверяет только проверки выбранных компонентов. Ключи сохраняют форму `<profile>.<component_id>`, и каждая
сопоставленная задача должна присутствовать в `full`.

### Граница skill-пакета

Английский skill-пакет DevBase лежит в `skills/devbase/SKILL.md` с необязательными справочниками в
`skills/devbase/references/`. Он обнаруживается через `npx skills` только как явное действие оператора.

Skill — только рекомендации. Он не добавляет профиль, компонент, назначение sync, пин инструмента или обязательный гейт.

Полная проверка docs `mdformat` и staged-хук используют `--exclude 'skills/**'`, чтобы mdformat 1.0.0 на Python 3.12
сохранял YAML frontmatter. Markdownlint по-прежнему валидирует Markdown, и все обязательные гейты остаются в силе. См.
[Skill](../reference/skill.md) и [английскую версию](../../en/reference/skill.md).

### Команды проверки

DevBase проверяет себя через:

```bash
task hooks                 # install local lefthook hooks in the DevBase checkout
task fast                  # fast inner-loop gate
task pre-push              # pre-push gate
task full                  # full merge gate
openspec validate --all    # validate all specs and changes
```

Перераспределение уровней может переносить проверки, но никогда не должно удалять обязательную проверку. `full`
обязателен перед merge. Никакое ревью LLM/OCR не запускается как блокирующий commit-хук или push-хук.

## Соглашение о коммитах

Каждый последующий коммит в DevBase и в проектах, сгенерированных или запускаемых через DevBase, следует
Conventional Commits 1.0.0.

- Формат: `<type>[optional scope]: <description>`.
- Типы: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` или `revert`.
- Краткое повелительное описание на английском, с необязательными телом и футером.
- `!` и/или футер `BREAKING CHANGE:` для ломающих изменений.
- Без секретов.

Правило применяется с момента принятия только к последующим коммитам. Существующая история не переписывается, а
коммиты по-прежнему требуют явной команды оператора.

Это документированное соглашение, а не новая обязательная задача, хук, CI-проверка или инструмент. Существующие гейты
не меняются.

Потребляющие проекты копируют каноническое правило из
[commits.md](../../../templates/planning-rules/commits.md) в собственный `AGENTS.md` или OpenSpec workflow.
Сгенерированные проекты получают то же правило через составленные инструкции агента. Sync не управляет `AGENTS.md`,
документацией или `openspec/config.yaml`, поэтому этот копируемый фрагмент — канал наследования, как и с
рекомендательной проверкой verify.

## Мультиязычные журналы изменений

Каждый проект в DevBase, потребляющие репозитории и проекты, сгенерированные или запускаемые через DevBase, ведёт
мультиязычный журнал изменений:

- локализованные `changelog/en.md` и `changelog/ru.md` со ссылками переключения языка.
- корневой `CHANGELOG.md` — выбор языка со ссылками на оба (как `docs/README.md`).
- для каждой новой локали — `changelog/<locale>.md` со ссылками переключения языка и записью в выборе.

Файлы журнала используют секции в стиле Keep a Changelog: `Unreleased`, версия/дата при релизе, `Added`, `Changed`,
`Fixed`, `Removed` и `Security`.

Записи для видимых пользователю изменений краткие и написанные вручную. Сообщения коммитов следуют
Conventional Commits 1.0.0, но записи журнала никогда не генерируются автоматически.

Правило журнала не добавляет автоматический генератор, инструмент, хук, задачу, CI-проверку или новый обязательный гейт.
Существующая история не переписывается.

Потребляющие проекты копируют каноническое правило из
[changelog.md](../../../templates/planning-rules/changelog.md) в собственный `AGENTS.md` или OpenSpec workflow.
Сгенерированные проекты получают начальные `CHANGELOG.md`, `changelog/en.md` и `changelog/ru.md` из скелета bootstrap
`_common` и наследуют правило через составленные инструкции агента.

Sync не управляет `CHANGELOG.md` или `changelog/`.

В выпуск `0.1.0` вошли основа DevBase и необязательные пакеты. Новые изменения записывайте в `Unreleased`
без выдуманных тегов или версий релизов. См. [Журнал изменений](../reference/changelog.md).

## Локальные навыки OpenSpec

В корне DevBase проверьте локальные изменения перед перезаписью проектных навыков с `--force`.
Git игнорирует `.agents/` и восемь сгенерированных ссылок Claude. Глобальные настройки сохраняются.

```bash
mise exec npm:@fission-ai/openspec@2.4.2 -- openspec init --force --scope project --tools opencode,codex,claude
```

## Доказательный baseline

DevBase записывает baseline в [Baseline](../reference/baseline.md) с точными командами, кодами выхода и длительностями
реальных запусков.

Baseline покрывает каждую обязательную команду выбранных компонентов:

- `ruff check` и `ruff format --check`.
- `ty check .`.
- `markdownlint-cli2`, `mdformat --check`.
- `ryl check .` и `ryl format --check .`.
- `tombi lint` и `tombi format --check`.
- `actionlint -no-color -shellcheck= -pyflakes=` и
  `zizmor --offline --format plain --no-progress --color never .github/workflows` для выбранных CI-проверок.
- офлайн-проверку политики лицензий через
  `python3 .devbase/packs/licenses/license_policy.py licenses --project .` в `pre-push`/`full`.
- набор юнит-тестов, `openspec validate --all`, `lefthook validate` и проверку no-op sync/check.
- shellcheck/shfmt, когда выбраны shell-компоненты.

Зелёный baseline требует успешного выполнения каждой обязательной команды. Прохождение одних юнит-тестов не может
скрыть проваленную проверку lint, форматирования, типов или политики лицензий.

`ty = "1.5.0"`, `trivy = "0.77.0"` и выбранные CI-пины `actionlint` `1.7.12`/`zizmor` `1.33.1` должны быть проверены
чистой установкой и запуском бинарника до записи baseline.

Доказательства политики лицензий должны записывать результаты allow, deny, unknown и исключений. Они также должны
записывать офлайн-предусловия Python/Rust/Node, fail-closed-поведение для неподдерживаемых манифестов (включая
`bun.lock`/`bun.lockb`) и лицензию Apache-2.0 у Trivy.

### Пины toolchain и управляемая конфигурация

Выбранный toolchain закреплён явными mise backend-идентификаторами:

- `"aqua:owenlamont/ryl"`.
- `"npm:markdownlint-cli2"` `0.25.0`.
- `"pipx:mdformat"` `1.0.0`.
- `"aqua:rhysd/actionlint"` `1.7.12`.
- `"aqua:zizmorcore/zizmor"` `1.33.1`.
- `ty = "1.5.0"`.
- node `26.15.1`.
- trivy `0.77.0` (Apache-2.0).
- инструменты `npm:*` node-профиля.

Toolchain должен установиться в чистом окружении и запустить каждый выбранный бинарник.

Компонент `docs.markdownlint` управляет `.markdownlint-cli2.jsonc` вместо `.markdownlint.json`. Сгенерированный
`ty.toml` настраивает проверку типов Python 3.12 и исключает `.devbase/`.

## Гейт готовности для отдельного принятия `vibe`

Гейт готовности для отдельного change принятия `vibe` требует следующего.

1. **Зелёный доказательный baseline**. Каждая обязательная команда выбранных компонентов имеет выполненный результат с
   кодом выхода и длительностью в [Baseline](../reference/baseline.md) и успешна.
   - Покрываются ruff check и format, `ty check .`, markdownlint, mdformat, ryl, tombi, проверка license pack в
     `pre-push`/`full` и тесты.
   - Тесты покрывают schema, загрузчик, CLI, check, sync base-source, профиль CI, workflow и setup fixtures, а также
     `openspec validate --all`, `lefthook validate`, выбранные проверки `actionlint`/`zizmor` и проверку sync для
     текущего выбора `core`/`ci`/docs/python.
   - Shellcheck/shfmt покрываются при выборе shell-компонентов.
   - Baseline записывает dogfooding MIT `LICENSE`, доказательства Trivy `0.77.0` Apache-2.0 и результаты политики
     лицензий allow/deny/unknown/исключения, а также поведение отсутствующих или неподдерживаемых манифестов.
   - Он также записывает base-source манифест v3, разрешение тегов, fail-closed отпечатка, локальный `source = "."`,
     удалённые include/setup и офлайн-доказательства хуков.
2. **Чистый toolchain**. Выбранный toolchain, включая `ty = "1.5.0"` для `python.ty`, устанавливается из явных mise
   backend-пинов в чистом окружении. Каждый выбранный бинарник запускается без неразрешённой записи реестра или
   неустановленного shim.
3. **No-op отпечатка содержимого и base-source sync/check**. `task dev:check` пересчитывает `base_fingerprint` из
   переданной локальной/CI-копии и чист. `task dev:sync` — no-op с `schema_version = 3`, точным `base_source` URL и
   полным commit, контентным `base_fingerprint` и диагностическим `base_revision`.
   - Изменение ревизии git с неизменным содержимым не создаёт `STALE_BASE`.
   - Изменённые входы базы или несовпадение отпечатка падают fail-closed до записи.
   - Офлайн-проверки только по манифесту отклоняются.
   - Legacy-манифесты v2 устарели и требуют явного sync.
   - Удалённые задачи настройки получают базу явно.
   - Хуки и движок остаются офлайн с переданной копией.
4. **Ни один потребляющий репозиторий не изменён**. Ни одно изменение этой стабилизации не модифицирует `vibe`,
   `gitlaw`, `skills` или другой потребляющий репозиторий.
5. **Отдельный change принятия в `vibe`**. `vibe` записывает принятие в собственном OpenSpec change со ссылкой на
   `base_source` DevBase (`url` и точный полный commit SHA) и `base_fingerprint` плюс выбранные `components`.
   - Он сопоставляет `[profile_checks]` для выбранных компонентов и уровней без удаления какой-либо предшествующей
     проверки из `full`.
   - Он включает проверку license pack в `pre-push`/`full`, не в `fast` и не в commit-хук.
   - Он включает результаты `task dev:measure` до и после.

Рекомендация: до архивации или объявления change принятия `vibe` готовым рекомендуется запустить
`openspec-verify-change` (`opsx verify`). Исправьте CRITICAL-находки и запишите результат.

Эта рекомендательная проверка оставляет зелёный доказательный baseline, `task full`, тесты и `openspec validate --all`
авторитетными. Она не добавляет обязательный гейт или шаг CI и не заменяет явное согласие оператора.

Порядок архивации остаётся `devbase-foundation` -> `license-policy` -> `base-source`.
