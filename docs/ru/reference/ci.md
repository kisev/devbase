# Профиль CI и workflow

**Язык:** [English](../../en/reference/ci.md) | Русский

Необязательный профиль `ci` добавляет в централизованный каталог компонентов lint GitHub Actions, офлайн-аудит
workflow, управляемые переиспользуемые workflow и контракт настройки с закреплённым base source. Выбор `ci`
эквивалентен выбору `ci.actionlint`, `ci.zizmor` и `ci.github`; каждый компонент отдельно подключается и исключается, а
невыбранные компоненты не материализуют артефакты, сгенерированные задачи или задания хуков. Декларативного
`stacks/ci/profile.toml` или фрагментов компонентов не существует: профиль, компоненты и назначения артефактов живут в
`scripts/devbase.py`, `stacks/ci/checks.toml`, `stacks/ci/files/` и `templates/hooks/ci.*.yml`.

## Тестовые зависимости проектов Python

DevBase и новые проекты на Python объявляют группу зависимостей `devbase-tests` в `pyproject.toml` и включают её
в `dev`. При подготовке к офлайн-проверкам CI запускает `uv sync --locked`. Даже отдельному заданию `fast` нужны
импорты из тестов для `ty`. Только `pre-push` и `full` запускают pytest. Устаревший `uv.lock` прервёт подготовку.
У проектов без этой группы порядок подготовки остаётся прежним.

## Компоненты и обязательные проверки

| Компонент | Артефакты и проверки | Задания хуков |
| --- | --- | --- |
| `ci.actionlint` | `dev:check-ci-actionlint` (`actionlint -no-color -shellcheck= -pyflakes=`, `fast`/`full`) | `actionlint` на индексируемых `.github/workflows/*.{yml,yaml}` |
| `ci.zizmor` | `dev:check-ci-zizmor` (`zizmor --offline --format plain --no-progress --color never .github/workflows`, `fast`/`full`) | `zizmor-workflows` на индексируемых workflow YAML и `zizmor-actions` на индексируемых `.github/actions/*/action.yml` |
| `ci.github` | управляемые workflow `.github/workflows/devbase-fast.yml`, `devbase-pre-push.yml`, `devbase-full.yml`, `devbase-security.yml`, `devbase-docs-site.yml` и composite action `.github/actions/devbase-setup/action.yml` | нет |

Обе проверки выбранных компонентов объявляют уровни `fast` и `full` и обязательны и не обходятся: сопоставьте
`"ci.actionlint" = "dev:check-ci-actionlint"` и `"ci.zizmor" = "dev:check-ci-zizmor"` в `[profile_checks]`;
сопоставленные задачи должны присутствовать в `full`. Общая валидация гейтов падает fail-closed с именем недостающей
CI-проверки, если сопоставление отсутствует или сопоставленная задача удалена из `full`; она отдельно не проверяет
членство в объявленном не-full уровне вроде `fast`. Dogfooding DevBase (`.devbase/gates.toml`) и сгенерированные шаблоны
гейтов bootstrap помещают обе CI-задачи в `fast` и `full`. `actionlint` не принимает аргумент каталога и сам находит
ближайший каталог `.github/workflows`; внешние интеграции `shellcheck` и `pyflakes` явно отключены. Инструменты
`actionlint` и `zizmor` обязательны, пока выбраны их компоненты, и не могут быть исключены через
`overrides.excluded_tools`.

Хук-сниппеты детерминированы, ограничены файлами и офлайн: они передают только индексируемые файлы и не содержат
сетевых команд или генеративного LLM/OCR-ревью. Выбранные задания выполняет локально prek
через `.pre-commit-config.yaml`. `ghalint` — только необязательная рекомендация: он не
основной, не поставляется, не закреплён, не генерируется как задача и не вызывается заданием workflow и никогда не
заменяет и не дополняет `actionlint` или `zizmor`.

## Пины, backend и лицензии

`core/tools.toml` и `mise.toml` закрепляют оба CI-инструмента с явными aqua backend в mise; оба лицензированы MIT и
входят в permissive allow-tier. Ключа `bun`, VitePress или `ghalint` в core-пинах нет.

| Канонический пин | Версия | Backend | Лицензия | Бинарник |
| --- | --- | --- | --- | --- |
| `"aqua:rhysd/actionlint"` | `1.7.12` | aqua (mise) | MIT | `actionlint` |
| `"aqua:zizmorcore/zizmor"` | `1.33.1` | aqua (mise) | MIT | `zizmor` |

`[profile_tools]` сопоставляет `ci = ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"]`. Потребляющие проекты
повторяют точные ключи и версии в собственном `mise.toml`; чистая установка и запуск бинарников записываются в
доказательства базовой линии вместе с офлайн-CI-fixtures.

## Прямой вызов на GitHub.com

Проект может вызвать `kisev/devbase/.github/workflows/devbase-full.yml@main` напрямую. Все пять workflow
поддерживают одинаковые способы выбора ref. GitHub принимает ветки и теги, а включённая проверка `ci.zizmor`
требует полный SHA коммита для внешних ссылок `uses:`. Укажите `exclude_components = ["ci.github"]`, чтобы
сохранить проверки CI без копирования workflow и setup в проект.

В офлайн-тестах zizmor 1.33.1 принял 40 шестнадцатеричных цифр, но выдал `unpinned-uses` для полного
64-символьного SHA-256 коммита DevBase и во внешнем действии, и в переиспользуемом workflow.
Это ограничение линтера. Тест не подтверждает поддержку при выполнении в GitHub Actions.
В манифесте по-прежнему нужен полный SHA коммита в исходном формате Git.

Только DevBase задаёт `publish_ci = true` на верхнем уровне. Тогда `@@CI_SETUP@@` превращается в
`$/.github/actions/devbase-setup`. GitHub.com разрешает [ссылку на собственный репозиторий](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idstepsuses)
по коммиту выполняемого workflow. Checkout по-прежнему получает проект вызывающей стороны.
Файл `.github/actionlint.yaml` в DevBase учитывает только ошибку отсутствующего ref в actionlint 1.7.12 для
этого пути в пяти опубликованных workflow. Локальные копии используют action из рабочего каталога, в том числе
на GitHub Enterprise Server.

## Управляемые workflow и граница вызывателя

`ci.github` через `task dev:sync` материализует ровно шесть управляемых назначений ниже, записывает их в
`.devbase/manifest.json` и удаляет управляемые назначения при исключении компонента.

| Управляемый workflow | Сопоставление и контракт |
| --- | --- |
| `devbase-fast.yml` | переиспользуемый `workflow_call`; `contents: read`; отменяющая concurrency; таймаут 15 минут; checkout с `persist-credentials: false`; setup action; `task fast` |
| `devbase-pre-push.yml` | переиспользуемый `workflow_call`; `contents: read`; отменяющая concurrency; таймаут 20 минут; checkout; setup action; `task pre-push` |
| `devbase-full.yml` | переиспользуемый `workflow_call`; `contents: read`; неотменяющая concurrency; таймаут 30 минут; checkout; setup action; `task full`, `task dev:check`, `task --silent dev:measure > devbase-measure.json`; загружает артефакт `devbase-measure` с хранением 7 дней |
| `devbase-security.yml` | переиспользуемый `workflow_call`; `contents: read`; отменяющая concurrency; таймаут 25 минут; проверка предусловия security-профиля, восстановление/подготовка кэша Trivy и офлайн security-задачи |
| `devbase-docs-site.yml` | переиспользуемый `workflow_call` с выходом `page_url`; build job `contents: read`/`pages: read` 20 минут; deploy job `pages: write`/`id-token: write` в `github-pages` 10 минут; неотменяющая concurrency; npm-сборка и деплой Pages |

Все управляемые workflow — только переиспользуемые контракты `workflow_call`; у них нет прямых триггеров `push`,
`pull_request`, `schedule`, release или tag. Полный гейт merge `task full` выполняется в `devbase-full.yml` и никогда не
слабее локального `full`; `task dev:check` проверяет управляемые файлы против записанной базы, а артефакт измерений
сохраняет длительности уровней. Сторонние actions закреплены неизменяемыми полными 40-символьными commit SHA с точными
комментариями `# vX.Y.Z`, минимальными правами, группами concurrency, явными таймаутами и `persist-credentials: false`
на checkout. Локальные ссылки на actions используют `./.github/actions/devbase-setup` с комментарием
`# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support`.

`.github/workflows/ci.yml` принадлежит проекту и никогда не является шаблоном или управляемым назначением: sync никогда
не создаёт, не перезаписывает и не удаляет его, а исключение `ci.github` оставляет вызывателя нетронутым. Вызыватель
задаёт триггеры проекта, например `pull_request`, `push` в `main` и `workflow_dispatch`, и может вызывать удалённые
или локальные workflow. Управляемые workflow `devbase-*.yml` и composite action `devbase-setup`
материализованы и никогда не редактируются вручную; вместо этого меняйте шаблон DevBase и запускайте явный процесс
обновления `task dev:sync`. Потребители могут закреплять переиспользуемые workflow DevBase и composite action полным
commit SHA; SHA-пиннинг поддерживается и не должен ослаблять обязательные гейты.

## Контракт настройки base source

Composite action `.github/actions/devbase-setup/action.yml` устанавливает mise и выбранный toolchain через
закреплённый `jdx/mise-action`, а затем делает checkout закреплённого публичного commit базы DevBase. В CI это
единственный шаг, загружающий base source; локально удалённый include Taskfile
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`) и `task dev:setup` временно
получают выбранный ref (по умолчанию `main`; теги релиза становятся обычной формой после релиза, а полный commit SHA
необязателен). Движок на стандартной библиотеке работает с переданной копией и сам не загружает `base_source`, а хуки
работают офлайн с локальной конфигурацией.

1. Он читает `.devbase/manifest.json` стандартной библиотекой Python, требует манифест `schema_version = 3` и объект
   `base_source`, проверяет, что `base_source.url` в точности равен каноническому публичному HTTPS URL
   `https://github.com/kisev/devbase.git` без токена, учётных данных, userinfo или секрета в query, и проверяет, что
   `base_source.commit` — полный 40- или 64-символьный шестнадцатеричный commit SHA в нижнем регистре. Отсутствующее,
   legacy v1/v2, некорректное или неканоническое происхождение падает fail-closed до загрузки или записи проектных
   файлов с понятным сообщением выполнить явный локальный sync/update.
2. Он выводит детерминированный каталог `cache/temp` под временным путём runner с ключом из URL и
   commit (SHA-256 канонического URL и полного commit). Существующий каталог переиспользуется только если его
   checked-out `HEAD` равен полному записанному commit; иначе он очищается и создаётся заново.
   Для новой копии выбирается SHA-1 при длине коммита 40 символов и SHA-256 при 64, независимо от настроек раннера.
3. Он делает checkout ровно `base_source.commit` из публичного HTTPS URL через git с `GIT_TERMINAL_PROMPT=0`, без
   токена и без credential helper, загружает точный commit, отсоединяет `HEAD` на этом commit, проверяет, что
   `git rev-parse HEAD` равен записанному полному commit, и падает fail-closed при ошибке загрузки, checkout или
   проверки. Он никогда не переключается на `main`, ветку или движущийся тег и не откатывается к другому ref.
4. Он передаёт проверенную копию как `--devbase <checkout>` в `check` и `sync`.
   `dev:check` пересчитывает `base_fingerprint` из
   этой копии и сообщает `STALE_BASE`/несовпадение ненулевым кодом без записи. Закреплённый CI sync должен напечатать
   ровно `No changes`; несовпадение commit/отпечатка, любое запланированное изменение файла или манифеста, конфликт или
   дрейф падают fail-closed до записи и направляют оператора к явному проверенному локальному процессу обновления.
   Настройка никогда не запускает auto-sync и не обновляет происхождение сама и не печатает значения секретов; только
   установка инструментов mise может использовать автоматический локальный GitHub-токен.

Setup требует `runtime_sha256` и чистую проверенную копию. Задайте её абсолютный путь в `src`.
Перед запуском Task укажите оба источника:

```bash
export DEVBASE_SOURCE="$src"
export DEVBASE_TASKFILE="$src/remote/taskfile.yml"
python3 -I -B "$src/scripts/devbase.py" check --project . --devbase "$src"
python3 -I -B "$src/scripts/devbase.py" sync --project . --devbase "$src"
```

При `CI=true` задачи DevBase Taskfile и прямые вызовы движка требуют обе переменные как локальные пути к
`<DEVBASE_SOURCE>/remote/taskfile.yml` (и к исполняемому include для задач Task). Отсутствующая, неполная или
несовпадающая пара отклоняется до получения источника, чтения кеша runtime, запуска движка или записи проекта,
включая отказ `dev:sync`, который иначе переписал бы манифест. Прямые операции движка также должны передавать
`--devbase`, совпадающий с `DEVBASE_SOURCE`, отклонять `--remote` и отказывать `setup` до записи; sync с проверенной
парой остаётся pinned: `No changes` либо fail-closed отказ без записи. Загрузка include самой Task происходит до
защищаемой команды, а проектные задачи без вызова DevBase не затрагиваются. Проверенные self-hosted пары и прямые
вызовы composite action для `check`/`sync` сохраняют pinned-поведение.

## Граница security workflow

`devbase-security.yml` использует сгенерированные задачи необязательного профиля security `dev:check-security-secrets`
(gitleaks `8.30.1`) и `dev:check-security-vulnerabilities` (Trivy `0.77.0`) из отдельного security pack. Сначала он
сверяет `components` и доступные `check_keys` до загрузки базы. Отсутствие проверки блокирует задание.
При выборе `security.vulnerabilities` подготовьте `TRIVY_CACHE_DIR` до запуска полного гейта.

Workflow восстанавливает `.cache/trivy` через `actions/cache`, подготавливает базу уязвимостей онлайн отдельным явным
шагом `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`, где `TRIVY_CACHE_DIR` равен
`${{ github.workspace }}/.cache/trivy`, проверяет, что кэш заполнен, и затем запускает задачи секретов и офлайн-проверки
уязвимостей. Холодный кэш, сбой подготовки, находка сканера или ошибка инструмента падают fail-closed; сканирование
секретов скрывает значения. Этот workflow независим от `core.license-policy`
(`dev:check-core-license-policy` из `packs/licenses/`) и не дублирует справочный отчёт в `pre-push` и `full`.
Предупреждения о лицензиях и неполном охвате не блокируют тесты и публикацию. Сохраняйте их в журнале.
Ошибки проверок безопасности, целостности среды исполнения и тестов по-прежнему останавливают свои задания.
Workflow безопасности не требует бинарников actionlint/zizmor, поскольку эти проверки остаются в собственных
задачах выбранных компонентов `fast`/`full`. Локальные хуки и unit-тесты работают офлайн и не загружают базу.

## Граница docs-site workflow

`devbase-docs-site.yml` собирает и публикует статический сайт через Node LTS `26.15.1` и npm с корневыми
`package.json`/`package-lock.json`: `npm ci --no-audit --no-fund`, `npm run docs:build` с
`VITEPRESS_BASE: ${{ steps.pages.outputs.base_path }}`, загрузку `docs/.vitepress/dist` и деплой GitHub Pages. Build job
использует `contents: read` и `pages: read`; deploy job использует `pages: write` и `id-token: write` в окружении
`github-pages` и выставляет выход `page_url`. Actions Pages закреплены SHA, concurrency не отменяет запуск, а таймауты
build/deploy объявлены.

Отсутствующие package-файлы, скрипт или статический вывод падают fail-closed. Workflow не содержит серверного runtime,
зависимости или пина Bun и core-пина VitePress: шаблон и пин зависимости VitePress принадлежат отдельному изменению
docs-site, а проектные вызыватели триггеров, например `.github/workflows/docs.yml`, никогда не управляются и не
записываются sync.

## Политика релизов и тегов

- Публикуйте неизменяемые полные теги `major.minor.patch` только после зелёного прогона гейта `full` на точном commit.
- Перемещайте тег `major.minor` при каждом patch-релизе. `main` — последнее состояние разработки. Теги релизов
  идут без префикса `v`.
- Ref удалённого include по умолчанию — `main`. Теги релиза становятся обычной формой после релиза. Полный commit SHA
  необязателен.
- Потребители могут закреплять переиспользуемые workflow DevBase и composite action полным commit SHA. SHA-пиннинг
  поддерживается и не должен ослаблять обязательные CI-гейты.
- Релизы по умолчанию идут по ручному чек-листу. Автоматический workflow тегов, релизов или публикации не
  поставляется, если явное более позднее изменение не одобрит его. Управляемые workflow не содержат
  release/tag-триггеров или команд создания/публикации тегов.

См. [Настройку CI](../how-to/configure-ci.md), [Компоненты](components.md), [Гейты](gates.md),
[Инструменты](toolchain.md) и [Манифест](manifest.md).
