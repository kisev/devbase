# Управление мета-спецификациями

**Язык:** [English](../../en/explanation/governance.md) | Русский

DevBase развивает себя через OpenSpec, а его `openspec/specs/` — **мета-спецификации** для потребляющих проектов. Эта
страница определяет, как проекты перенимают эти общие требования по ссылке, записывают отклонения, отслеживают общее
базовое содержимое и как DevBase проверяет свои изменения и открывает допуск для других репозиториев.

## Связь с мета-спецификациями

Возможности DevBase (`profiles`, `sync`, `gates`, `planning-rules`, `governance`, `licenses`, `ci`) находятся в
`openspec/specs/` DevBase. Потребляющий проект хранит собственные `openspec/specs/` для специфичного для проекта поведения
и НЕ ДОЛЖЕН копировать или дублировать туда общие требования DevBase. Вместо этого проект ссылается на применимую
возможность DevBase и записывает локальный маппинг и любое намеренное отклонение в собственном OpenSpec-изменении.

Ссылка на происхождение — закреплённые `base_source` и `base_fingerprint`, записанные в `.devbase/manifest.json` через
`task dev:sync`. Манифест `schema_version = 3` записывает `base_source` с публичным HTTPS
`url = "https://github.com/kisev/devbase.git"` (без учётных данных или токенов) и точным полным 40-символьным `commit`
SHA в нижнем регистре переданной копии DevBase; теги могут разрешаться в полный commit при sync, но записывается только
разрешённый commit, а движущиеся ссылки никогда не хранятся. `base_fingerprint` — детерминированный хэш содержимого
выбранных базовых входов: исходных шаблонов и скриптов, выбранных фрагментов хуков, выбранных контрактов
`stacks/<profile>/checks.toml`, выбранных исходников и таблицы политики license pack в `packs/licenses/` и
`core/tools.toml`. Манифест также записывает итоговый список выбранных `components`, поэтому сообщает проекту, какому
содержимому мета-спецификации DevBase и какому выбору компонентов соответствуют его синхронизированные файлы и
сгенерированные задачи проверок. Компоненты — первичные подключаемые единицы, профили — пресеты над централизованным
foundation-каталогом; пресеты профилей в `.devbase/config.toml` и `components`/`exclude_components` разрешаются в
записанный итоговый список компонентов. Манифест также записывает `base_revision` — git HEAD источника DevBase на момент
sync, но это значение является только диагностическими метаданными: продвижение git HEAD без изменения базового
содержимого не меняет `base_fingerprint` и не делает проект устаревшим.

Перед сообщением результата движок разрешает переданную локальную копию базы (`source` или `--devbase DIR`) и
пересчитывает `base_fingerprint`. `dev:check` сообщает `STALE_BASE`/устаревшее происхождение fail-closed без записи;
локальный явный `dev:sync` — проверенный процесс обновления, записывающий обновлённые управляемые файлы/происхождение;
закреплённый CI sync (`--devbase`) падает fail-closed до записи при несовпадении отпечатка/commit или дрейфе и требует
чистого no-op. Офлайн-проверка только по манифесту отклоняется, потому что не может обнаружить дрейф базы или
пересчитать отпечаток. Legacy-манифесты `schema_version = 1` и `schema_version = 2` без `base_source` читаются как
устаревшие, требующие явного локального `task dev:sync` для обновления, а неизвестные или неподдерживаемые версии
падают fail-closed с указанием пути к манифесту и версии. Локальный self-hosted DevBase хранит `source = "."`; его
локальная копия поставляет точный commit и отпечаток, а движок и хуки никогда не загружают `base_source` или
конфигурацию по сети.

Пример ссылки на delta-спецификацию в изменении проекта (ссылка, а не дублирование общих требований):

```markdown
## Adoption notes

- Shared behavior: references DevBase capability `gates` at base fingerprint `<manifest base_fingerprint>` (diagnostic
  base revision `<manifest base_revision>`).
- Local tier mapping: `fast` = `fmt lint`, `pre-push` = `unit`, `full` = `fmt lint unit e2e build`.
- Shared behavior: references DevBase capability `sync`; managed files and generated `dev:check-<profile>-<id>` tasks
  for selected components come from `task dev:sync`.
- Deviation: none.
```

## Запись отклонений

Проект МОЖЕТ использовать переопределения `.devbase/config.toml` для фильтров путей, исключений, выбора
`components`/`exclude_components` и расширений, но переопределения НЕ ДОЛЖНЫ молча удалять обязательные проверки или менять
общую семантику гейтов. Выбор отдельных компонентов вместо пресета профиля — явный выбор компонентов, а не ослабление
гейта: проверки выбранных компонентов остаются обязательными. Любое намеренное отклонение от общего требования DevBase
ДОЛЖНО быть записано в OpenSpec-изменении проекта с:

- возможностью/требованием спецификации DevBase, от которого оно отклоняется, и записанным `base_fingerprint`;
- причиной, по которой общее требование нельзя выполнить;
- компенсирующим локальным поведением и его проверкой;
- подтверждением, что ни одна ранее обязательная проверка или проверка выбранного компонента не удалена и `full` остаётся
  гейтом перед merge.

Проекты ссылаются на общую семантику происхождения `base_source` (`url` и точный полный commit) и `base_fingerprint` в
собственном OpenSpec-изменении и записывают любое намеренное отклонение закрепления или обновления (например другую
проверенную политику копии базы); публичное HTTPS-разрешение без токена — общее значение по умолчанию. Хуки и команды
движка никогда не загружают base source, а намеренные обновления используют явный проверяемый процесс sync вместо
автоматического CI sync при несовпадении.

Отклонения политики лицензий явны и проверяемы: сохранение существующей лицензии проекта через исключение
`core.license`, исключение `core.license-policy`, либо добавление записей `[license.policy] allow/deny` или
`[[license.policy.exceptions]] package/license/reason` ДОЛЖНЫ быть записаны в OpenSpec-изменении проекта с причиной и
проверкой. Проектный `deny` побеждает allow/exceptions, исключения требуют непустой причины, а переопределения никогда
не могут удалить выбранную проверку политики лицензий из `full` или перенести её из `pre-push`/`full` в `fast` или
commit-хук. `core.license` лёгкий и только с артефактом: его шаблон использует `[license] copyright_holder` и
`copyright_year` без валидации `spdx`, а отдельный pack `packs/licenses/` читает `[license.policy]` из
`.devbase/config.toml` и владеет standalone вычислителем, таблицей политики и CLI лицензий. Будущие добавления в
toolchain DevBase должны иметь проверенную permissive/allow-tier лицензию (Trivy `0.77.0` — Apache-2.0) и быть
записаны в доказательства toolchain и базовой линии до закрепления; непермиссивные инструменты не допускаются, а
Grant/Syft или экосистемные сканеры лицензий отклонены, чтобы избежать разрастания toolchain.

## Процесс подключения

Подключение DevBase — обычное OpenSpec-изменение в потребляющем проекте:

1. Создайте OpenSpec-изменение в проекте, ссылаясь на возможности DevBase по именам и текущие `base_source` (`url` и
   точный полный commit SHA) и `base_fingerprint` DevBase. Не дублируйте требования DevBase как новые спецификации
   проекта; записывайте любое отклонение закрепления или обновления явно.
2. Добавьте `.devbase/config.toml` (включая таблицу `[license]` с детерминированными `copyright_holder` и
   `copyright_year` для MIT `LICENSE` по умолчанию или `exclude_components = ["core.license"]` для сохранения
   существующей лицензии; поле `spdx` не требуется), `.devbase/gates.toml`, корневой include `taskfile.yml`
   (`flatten: true`) и точку входа `extends` в `lefthook.yml`, как описано в
   [учебнике начала работы](../tutorials/getting-started.md). Существующие неуправляемые файлы `LICENSE` защищены
   обработкой конфликтов sync; записывайте любое переопределение или исключение политики лицензий как отклонение.
3. Выполните bootstrap один раз с переданной локальной копией: `python3 ../devbase/scripts/devbase.py sync --project .`
   (`source` в `.devbase/config.toml` разрешает локальную копию; `--devbase DIR` переопределяет её другой локальной/CI-
   копией). Движок никогда не загружает base source по сети; тег может разрешаться в полный commit при sync, но
   записывается только разрешённый commit SHA.
4. Просмотрите и закоммитьте сгенерированные управляемые файлы и `.devbase/manifest.json` (`schema_version = 3`,
   `base_source` URL и точный полный commit, `base_fingerprint` и диагностический `base_revision`). Legacy-манифесты
   `schema_version = 1` и `schema_version = 2` без `base_source` устарели и требуют этого явного sync для обновления;
   неизвестные или неподдерживаемые версии падают fail-closed с указанием пути к манифесту и версии. Проектные файлы
   (исходники, документация, корневые
   `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml`, `.devbase/gates.toml`, `mise.toml`) остаются нетронутыми
   sync. Sync пишет только артефакты выбранных компонентов, задания хуков и задачи `dev:check-<profile>-<id>` в
   управляемом `.devbase/taskfile.yml`; исходные шаблоны и проверки лежат только в `stacks/`, license pack лежит в
   `packs/licenses/` и материализуется в `.devbase/packs/licenses/` для выбранных лицензионных компонентов, а корневые
   конфигурационные файлы — материализованные управляемые файлы, записанные в манифесте.
5. Сопоставьте существующие обязательные проверки в `fast`/`pre-push`/`full` в `.devbase/gates.toml`, сохраняя каждую
   ранее обязательную проверку в `full`, и сопоставьте каждую обязательную проверку выбранного компонента в
   `[profile_checks]` с задачей, запускаемой в `full` (ключи сохраняют вид `<profile>.<check_id>`), включая
   `"core.license-policy" = "dev:check-core-license-policy"` при выборе компонента и
   `"ci.actionlint" = "dev:check-ci-actionlint"`/`"ci.zizmor" = "dev:check-ci-zizmor"` с обеими задачами в
   `fast`/`full` при выборе необязательного профиля/компонентов `ci`. Проверка политики лицензий работает только в
   `pre-push` и `full`, не в `fast`, и не имеет хука `pre-commit`. Валидация проверяет только проверки выбранных
   компонентов и падает, называя любую отсутствующую профильную проверку. Запустите `task dev:measure` до и после для
   повторяемых измерений.
6. Установите выбранный toolchain из явных mise backend-пинов в чистом окружении и проверьте запуск каждого выбранного
   бинарника, включая Trivy `0.77.0` (Apache-2.0) для офлайн-инвентаря лицензий. Запишите точные команды, коды выхода и
   длительности в доказательства подключения проекта; unit-тесты сами по себе не доказывают установку или работу
   профильных инструментов. Запустите `python3 .devbase/packs/licenses/license_policy.py licenses --project .` в
   контексте `pre-push`/`full` и запишите офлайн-результат политики лицензий, включая любое явное исключение.
   Отсутствующие метаданные Python `.venv` (`uv sync`) или кэша Rust cargo (`cargo fetch --locked`) не влияют на
   commit/`fast`; они валят `pre-push`/`full` явным предусловием и никогда не дают ложный зелёный результат.
   `bun.lock`/`bun.lockb` остаются неподдерживаемыми fail-closed.
7. Запишите поля планирования изменения по `templates/planning-rules/`, если оно включает параллельную реализацию.
8. Проверьте через `openspec validate --all`. Перед архивированием или объявлением изменения готовым запустите
   рекомендованную `openspec-verify-change` (`opsx verify`) проверку соответствия реализации артефактам, исправьте
   находки CRITICAL и запишите результат; verify носит рекомендательный характер и не заменяет тесты, `task full` или
   `openspec validate --all`. Архивируйте изменение проекта только по явной команде оператора.

В CI компонент `ci.github` необязательного профиля `ci` материализует `.github/actions/devbase-setup/action.yml`,
который разрешает канонический публичный HTTPS `base_source.url` без токена или секрета, проверяет точный полный
commit, делает checkout `base_source.commit` в каталог `cache/temp` с ключом из URL и commit, проверяет commit и
передаёт `--devbase <checkout>` в `dev:check` и `dev:sync`. Отсутствующее/legacy/некорректное происхождение и
несовпадения commit или отпечатка падают fail-closed до записи. Закреплённый CI sync — чистый no-op, печатающий
`No changes`, либо падает fail-closed до записи; любой дрейф требует явного проверенного процесса обновления вместо
auto-sync. Управляемые `.github/workflows/devbase-*.yml` и setup action никогда не редактируются вручную, а
принадлежащий проекту `.github/workflows/ci.yml` и его триггеры никогда не записываются sync. Security workflow требует
сгенерированные задачи секретов/офлайн-уязвимостей отдельного необязательного профиля security с явной границей кэша
Trivy и никогда не дублирует `core.license-policy`; docs-site workflow собирает статический вывод Node LTS/npm для
Pages без пина Bun, core-пина VitePress или серверного runtime. Теги релизов следуют ручной политике неизменяемых полных
`major.minor.patch` / перемещаемых `major.minor` без префикса `v` и допустимого SHA-пиннинга потребителей.

## Обновление базового содержимого

`task dev:check` пересчитывает `base_fingerprint` из переданной локальной/CI-копии перед сообщением и падает fail-closed
при несовпадении с записанным и текущим отпечатками до любой записи или `OK`; он также сообщает
`STALE_BASE recorded <fingerprint> current <fingerprint>`, когда записанный в проекте `base_fingerprint` отличается от
текущих выбранных входов DevBase, и на этом останавливается; он никогда не перезаписывает файлы. Другой `base_revision`
сам по себе никогда не является устареванием, поэтому self-source коммит с неизменным содержимым оставляет
`dev:check` чистым, а `dev:sync` — no-op. Legacy-манифесты `schema_version = 1` и `schema_version = 2` без
`base_source` устарели и требуют явного sync; неизвестные или неподдерживаемые версии падают fail-closed с указанием
пути к манифесту и версии. Офлайн-проверка
только по манифесту отклоняется, потому что не может обнаружить дрейф базы или пересчитать отпечаток. Обновление
изменённого базового содержимого или закреплённого base source требует явного, проверяемого sync: выполните
`task dev:sync -- --dry-run`, просмотрите diff, затем `task dev:sync`, как описано в
[Обновлении базового содержимого](../how-to/update-base.md). Sync записывает `schema_version = 3`, `base_source` с
публичным HTTPS URL и точным полным commit SHA, разрешённым из копии, новый `base_fingerprint` и диагностический
`base_revision`; локальный self-hosted DevBase использует `source = "."` и разрешает из своей локальной копии офлайн.
Движок и хуки никогда не загружают base source.

## Порядок изменений и границы core

DevBase архивирует собственные OpenSpec-изменения в порядке зависимостей и только по явной команде оператора:

1. Архивируйте `devbase-foundation` первым, чтобы foundation-спецификации возможностей существовали как базовая линия
   для потребителей.
2. Архивируйте `license-policy` только после того, как foundation-спецификации существуют и его `MODIFIED`
   delta-спецификации валидируются относительно них.
3. Архивируйте `base-source` только после того, как `license-policy` архивирован и его `MODIFIED` delta-спецификации
   валидируются относительно архивных требований foundation.
4. Только после этого принимайте необязательные packs или другие отдельные изменения в порядке зависимостей:
   Go/TypeScript/Python/Rust test tools, CI workflows/composite setup, security, VitePress docs-site, bootstrap, Tauri и
   `npx skills` — отдельные проверенные packs/изменения, не core.

Не коммитьте и не архивируйте изменение без явной команды оператора. Этот репозиторий остаётся тонким core плюс
отдельный license pack `packs/licenses/`; не расширяйте core новыми стеками, bootstrap-шаблонами, генерацией docs-site,
skills или другими необязательными возможностями в рамках изменений license-policy или base-source. Необязательные
возможности принадлежат отдельным проверенным packs или изменениям, запускаемым после существования спецификаций
foundation, license-policy и base-source.

## Собственное управление и гейты DevBase

Каждое изменение поведения в DevBase проходит через OpenSpec-изменение в `openspec/changes/<name>/` (предложение,
delta-спецификации, дизайн, задачи) и архивируется в `openspec/specs/` с прохождением `openspec validate --all` до и
после. Чисто гигиенические изменения записывают `skip_specs: true` с причиной. Изменения общего поведения требуют полных
delta-спецификаций и ревью дизайна; небольшие локальные исправления могут использовать минимальную запись планирования.

Перед архивированием или объявлением изменения готовым запустите рекомендованную `openspec-verify-change`
(`opsx verify`) проверку соответствия реализации артефактам, исправьте находки CRITICAL и запишите результат. Verify
носит только рекомендательный характер: он не заменяет тесты, `task fast`, `task pre-push`, `task full` или
`openspec validate --all`, не становится обязательным гейтом или CI-шагом и никогда не разрешает commit или архив без
явного подтверждения оператора. Если навык отсутствует, включите его через `openspec config profile` и
`openspec update`. DevBase поставляет это руководство по закрытию изменения в копируемых фрагментах
`templates/planning-rules/`, `AGENTS.md` и документации; потребляющие проекты копируют его в собственный `AGENTS.md`
и OpenSpec-процесс, потому что sync не управляет `AGENTS.md`, документацией или `openspec/config.yaml`.

DevBase применяет dogfooding выбора компонентов: собственный `.devbase/config.toml` выбирает `profiles = ["core", "ci"]`,
`components = ["docs.ryl", "docs.tombi", "docs.markdownlint", "docs.mdformat", "python.ruff", "python.ty"]`,
`exclude_components = []` и self-hosted `source = "."`, не выбирая shell-компоненты, потому что в репозитории нет
shell-скриптов. Его манифест использует `schema_version = 3` с `base_source`
(`url = "https://github.com/kisev/devbase.git"` и точным полным commit SHA из локальной копии), `base_fingerprint` на
основе содержимого и диагностическим `base_revision`; движок и хуки никогда не обращаются к сети, а незакоммиченное
локальное содержимое представлено отпечатком, пока `base_source.commit` остаётся точным HEAD. Пресет `core` также
предоставляет необязательные `core.license` и `core.license-policy`, поэтому DevBase материализует собственный MIT
`LICENSE` из конфигурации `[license]` holder/year (без поля `spdx`) и запускает офлайн-проверку политики лицензий через
pack `packs/licenses/`. Его исходные шаблоны и проверки лежат только в `stacks/`, license pack лежит в
`packs/licenses/`, а активные корневые конфигурационные файлы и `LICENSE` — материализованные управляемые файлы,
записанные в `.devbase/manifest.json`, а не исходники шаблонов. Проверки компонентов объявлены в
`stacks/<profile>/checks.toml` с полем `component` и генерируются sync как задачи `dev:check-<profile>-<id>` в
`.devbase/taskfile.yml` только для выбранных компонентов. Принадлежащий DevBase маппинг задач:

| Задача | Уровень(и) | Фактическая команда |
| --- | --- | --- |
| `devbase-check` | `fast`, `pre-push`, `full` | `task dev:check` (сопоставляет `core.sync-check`) |
| `lefthook-validate` | `fast`, `pre-push`, `full` | `lefthook validate` (сопоставляет `core.lefthook-validate`) |
| `dev:check-core-license-policy` | `pre-push`, `full` | `python3 .devbase/packs/licenses/license_policy.py licenses --project .` (сопоставляет `core.license-policy`) |
| `dev:check-ci-actionlint` | `fast`, `pre-push`, `full` | `actionlint -no-color -shellcheck= -pyflakes=` (сопоставляет `ci.actionlint`) |
| `dev:check-ci-zizmor` | `fast`, `pre-push`, `full` | `zizmor --offline --format plain --no-progress --color never .github/workflows` (сопоставляет `ci.zizmor`) |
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

`task fast` — гейт внутреннего цикла и запускает `devbase-check`, `lefthook-validate`, выбранные docs/python-проверки и
обязательные CI-проверки `dev:check-ci-actionlint`/`dev:check-ci-zizmor`; он не запускает проверку политики лицензий.
`task pre-push` добавляет unit-тесты, валидацию OpenSpec и `dev:check-core-license-policy` к быстрым проверкам, а
`task full` — полный гейт перед merge (fast, политика лицензий, тесты и валидация OpenSpec) и остаётся обязательным перед
merge. Таблица `[profile_checks]` сопоставляет `"core.sync-check"` с `devbase-check`, `"core.lefthook-validate"` с
`lefthook-validate`, `"core.license-policy"` с `dev:check-core-license-policy`, `"ci.actionlint"` с
`dev:check-ci-actionlint`, `"ci.zizmor"` с `dev:check-ci-zizmor` и каждую обязательную проверку выбранных
docs/python-компонентов с её сгенерированной задачей `dev:check-<profile>-<id>`; валидация проверяет только проверки
выбранных компонентов, ключи сохраняют вид `<profile>.<check_id>`, а каждая сопоставленная задача должна присутствовать
в `full`.

Англоязычный пакет навыка DevBase лежит в `skills/devbase/SKILL.md` с необязательными справочниками в
`skills/devbase/references/` и обнаруживается через `npx skills` только как явное действие оператора. Это только
руководство: оно не добавляет профиль, компонент, место назначения sync, пин инструмента или обязательный гейт.
Полная проверка `mdformat` для документации и staged-хук исключают `skills/**`, чтобы mdformat 1.0.0 на Python 3.12
сохранял YAML frontmatter; markdownlint по-прежнему проверяет Markdown, а все обязательные гейты остаются неизменными.
См. [Навык](../reference/skill.md) и [английскую версию](../../en/reference/skill.md).

DevBase проверяет себя через:

```bash
task hooks                 # install local lefthook hooks in the DevBase checkout
task fast                  # fast inner-loop gate
task pre-push              # pre-push gate
task full                  # full merge gate
openspec validate --all    # validate all specs and changes
```

Перераспределение уровней может переносить проверки в более тяжёлые, но никогда не должно удалять обязательную проверку;
`full` обязателен перед merge. Никакое LLM/OCR ревью не запускается как блокирующий commit- или push-хук.

## Соглашение о коммитах

Каждый последующий коммит в DevBase и в проектах, сгенерированных или запускаемых через DevBase, следует
Conventional Commits 1.0.0: `<type>[optional scope]: <description>` с типом `feat`, `fix`, `docs`, `style`,
`refactor`, `perf`, `test`, `build`, `ci`, `chore` или `revert`; краткое описание в повелительном наклонении на
английском; необязательные тело/футер; маркер `!` и/или футер `BREAKING CHANGE:` для ломающих изменений; без
секретов. Правило применяется с момента принятия только к последующим коммитам: существующая история никогда не
переписывается, а коммиты по-прежнему выполняются только по явной команде оператора. Это документированное
соглашение, а не новая обязательная задача, хук, CI-проверка или инструмент, и существующие гейты не меняются.

Потребляющие проекты копируют каноническое правило из
[commits.md](../../../templates/planning-rules/commits.md) в собственный `AGENTS.md` или OpenSpec-процесс;
сгенерированные проекты получают то же правило через составленные инструкции агентов. Sync не управляет `AGENTS.md`,
документацией или `openspec/config.yaml`, поэтому этот копируемый фрагмент служит каналом наследования так же, как и
рекомендованное руководство по verify.

## Мультиязычные журналы изменений

Каждый проект в DevBase, потребляющих репозиториях и проектах, сгенерированных или запускаемых через DevBase, ведёт
мультиязычный журнал изменений: файлы `changelog/en.md` и `changelog/ru.md` по локалям со ссылками переключения языка,
а также корневой `CHANGELOG.md` в роли выбора языка со ссылками на оба файла (как `docs/README.md`). Новые локали
добавляются как `changelog/<locale>.md` со ссылками переключения языка и записью в выборе языка. Файлы журнала
используют секции в стиле Keep a Changelog (`Unreleased`, версия/дата при релизе, `Added`, `Changed`, `Fixed`,
`Removed`, `Security`) и требуют краткие написанные вручную записи для видимых пользователю изменений. Сообщения
коммитов следуют Conventional Commits 1.0.0, но записи журнала никогда не генерируются автоматически и не добавляют
автоматический генератор, инструмент, хук, задачу, CI-проверку или новый обязательный гейт; существующая история не
переписывается.

Потребляющие проекты копируют каноническое правило из
[changelog.md](../../../templates/planning-rules/changelog.md) в собственный `AGENTS.md` или OpenSpec-процесс;
сгенерированные проекты получают начальные `CHANGELOG.md`, `changelog/en.md` и `changelog/ru.md` из общего скелета
bootstrap `_common` и наследуют правило через составленные инструкции агентов. Sync не управляет `CHANGELOG.md` и
`changelog/`. Начальный журнал самого DevBase записывает фундамент и текущие необязательные пакеты в `Unreleased` без
выдуманных тегов или версий релизов. См. [Журнал изменений](../reference/changelog.md).

## Базовая линия на основе доказательств

DevBase записывает базовую линию в [Базовую линию](../reference/baseline.md) с точными командами, кодами выхода и
длительностями реальных запусков, которые должны покрывать каждую обязательную команду выбранных компонентов:
`ruff check`, `ruff format --check`, `ty check .`, `markdownlint-cli2`, `mdformat --check`, `ryl check .` и
`ryl format --check .`, `tombi lint`/`tombi format --check`, `actionlint -no-color -shellcheck= -pyflakes=` и
`zizmor --offline --format plain --no-progress --color never .github/workflows` для выбранных CI-проверок,
офлайн-проверку политики лицензий через
`python3 .devbase/packs/licenses/license_policy.py licenses --project .` (в `pre-push`/`full`), набор unit-тестов,
`openspec validate --all`, `lefthook validate` и проверку no-op sync/check (shellcheck/shfmt записываются, когда выбраны
shell-компоненты). Зелёная базовая линия требует успеха каждой обязательной команды; прохождение unit-тестов само по себе
не может скрыть провал lint, format, type или license-policy проверки. `ty = "1.5.0"`, `trivy = "0.77.0"` и выбранные
CI-пины `actionlint` `1.7.12`/`zizmor` `1.33.1` должны быть проверены чистой установкой и запуском бинарника до записи
базовой линии, а доказательства политики лицензий должны
записывать исходы allow/deny/unknown/exception, офлайн-предусловия Python/Rust/Node, fail-closed поведение
неподдерживаемых манифестов (включая `bun.lock`/`bun.lockb`) и лицензию Trivy Apache-2.0.

Выбранный toolchain закреплён явными mise backend-идентификаторами (`"aqua:owenlamont/ryl"`,
`"npm:markdownlint-cli2"` `0.24.2`, `"pipx:mdformat"` `1.0.0`, `"aqua:rhysd/actionlint"` `1.7.12`,
`"aqua:zizmorcore/zizmor"` `1.33.1`, `ty = "1.5.0"`, node `22.24.0`, trivy `0.77.0` Apache-2.0 и node-profile `npm:*`
инструменты) и должен устанавливаться в чистом окружении и запускать каждый выбранный
бинарник. Компонент `docs.markdownlint` управляет `.markdownlint-cli2.jsonc` вместо `.markdownlint.json`, а
сгенерированный `ty.toml` настраивает проверку типов Python 3.12 и исключает `.devbase/`.

## Гейт готовности для отдельного подключения `vibe`

Гейт готовности для отдельного изменения подключения `vibe` требует всего следующего:

1. **Зелёная базовая линия на основе доказательств**: каждая обязательная команда выбранных компонентов имеет
   выполненный результат с кодом выхода и длительностью в [Базовой линии](../reference/baseline.md) — ruff check и
   format, `ty check .`, markdownlint, mdformat, ryl, tombi, проверка license pack в `pre-push`/`full`, тесты
   (включая тесты схемы/загрузчика/CLI/check/sync base-source, CI-профиля/workflow и fixture CI-настройки),
   `openspec validate --all`, `lefthook validate`, выбранные `actionlint`/`zizmor` проверки и проверка sync для текущего
   выбора `core`/`ci`/docs/python, плюс shellcheck/shfmt при выборе
   shell-компонентов — и все проходят. Базовая линия записывает dogfooding MIT `LICENSE`, доказательства Trivy
   `0.77.0` Apache-2.0 и исходы политики лицензий allow/deny/unknown/exception плюс поведение
   отсутствующих/неподдерживаемых манифестов, а также доказательства base-source manifest v3, разрешения тегов,
   fail-closed отпечатка, локального `source = "."` и отсутствия сетевых загрузок в хуках.
2. **Чистый toolchain**: выбранный toolchain (включая `ty = "1.5.0"` для `python.ty`) устанавливается из явных mise
   backend-пинов в чистом окружении, и каждый выбранный бинарник запускается без неразрешённой записи реестра или
   неустановленного shim.
3. **No-op sync/check по отпечатку и base source**: `task dev:check` пересчитывает `base_fingerprint` из переданной
   локальной/CI-копии и чист, а `task dev:sync` — no-op, используя `schema_version = 3`, точные `base_source` URL/полный
   commit, `base_fingerprint` на основе содержимого и диагностический `base_revision`; изменение git-ревизии с
   неизменным содержимым не создаёт `STALE_BASE`, а изменённые базовые входы или несовпадение отпечатка падают
   fail-closed до записи. Офлайн-проверки только по манифесту отклоняются; legacy-манифесты v2 устарели и требуют явного
   sync, а хуки/движок никогда не загружают сеть.
4. **Ни один потребляющий репозиторий не изменён**: ни одно изменение в этой работе не меняет `vibe`, `gitlaw`,
   `skills` или любой другой потребляющий репозиторий.
5. **Отдельное изменение подключения в `vibe`**: `vibe` записывает подключение в собственном OpenSpec-изменении,
   ссылаясь на `base_source` DevBase (`url` и точный полный commit SHA) и `base_fingerprint` плюс выбранные
   `components`, сопоставляет `[profile_checks]` для выбранных компонентов и уровней без удаления какой-либо ранее
   обязательной проверки из `full`, включает проверку license pack в `pre-push`/`full` (не в `fast` и не в
   commit-хук) и включает результаты `task dev:measure` до и после.

Рекомендательное примечание: перед архивированием или объявлением изменения подключения `vibe` готовым рекомендуется
запустить `openspec-verify-change` (`opsx verify`), исправить находки CRITICAL и записать результат. Эта проверка
носит рекомендательный характер, а авторитетными остаются зелёная базовая линия на основе доказательств, `task full`,
тесты и `openspec validate --all`; она не добавляет обязательный гейт или CI-шаг и не заменяет явное одобрение
оператора. Порядок архивирования `devbase-foundation` -> `license-policy` -> `base-source` остаётся неизменным.
