# Базовая линия DevBase foundation, необязательных паков и итоговой проверки

**Язык:** [English](../../en/reference/baseline.md) | Русский

Записано 2026-12-21 для текущего дерева DevBase. Изменения foundation
(`openspec/changes/archive/2026-12-19-devbase-foundation`, `openspec/changes/archive/2026-12-19-license-policy` и
`openspec/changes/archive/2026-12-19-base-source`) и девять optional-паков (`stack-expansion`, `ci-pack`,
`security-pack`, `bootstrap`, `docs-site`, `tauri-rust-gui`, `devbase-skill`, `conventional-commits` и
`multilingual-changelog`) заархивированы. Архивы удалённого подключения и переиспользования CI:
`openspec/changes/archive/2026-12-21-remote-includes/` и `openspec/changes/archive/2026-12-21-native-ci-reuse/`.
`openspec/specs/` содержит пятнадцать спек (`bootstrap`, `changelog`, `ci`, `docs-site`, `gates`, `governance`,
`licenses`, `planning-rules`, `profiles`, `remote-includes`, `security`, `skill`, `stacks`, `sync`, `tauri`).
После архивации `openspec validate --all` сообщает `Totals: 15 passed, 0 failed (15 items)`.
`full` остаётся обязательным гейтом merge.

## Совместимость общих хуков 2026-12-28

Проверено рабочее дерево поверх `ea213f4` с изменением `verify-shared-hook-compatibility`. Штатный локальный sync
обновил `.devbase/manifest.json`, повторный sync сообщил `No changes`; `mise exec -- task fast` завершился с кодом 0
до тяжёлых гейтов. Первый `mise exec -- task pre-push` завершился ошибкой (201, 405.777 с) после 514 тестов
(391.687 с), потому что `lefthook dump` объединил ambient `LEFTHOOK_EXCLUDE=shfmt` с итоговым
`pre-commit.exclude_tags`, который отклонила новая защита обязательных и вложенных задач. Теперь инвентарный
`_dump` игнорирует ambient `LEFTHOOK_EXCLUDE`, а `run()` по-прежнему отклоняет исключения `devbase-*`, и tagged
staged-dispatch по-прежнему очищает переменную. Ревью подтвердило правку на реальных хуках; тесты после этого
ревью не менялись. Успешный повтор и полный гейт выполнены последовательно на одном стабильном дереве без правок
между ними:

| Команда | Код | Секунды | Тестов unittest | Секунд unittest | OpenSpec |
| --- | --- | --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 397.764 | 514 | 383.213 | 41 passed, 0 failed |
| `mise exec -- task full` | 0 | 433.231 | 514 | 418.489 | 41 passed, 0 failed |

Оба гейта выполнили все обязательные задачи в компактном порядке: `devbase-check`, `lefthook-validate`, обе
CI-проверки, все проверки docs и Python, `dev:check-core-license-policy`, `test` и `openspec-validate`. Все
завершились с кодом 0. Вывод неудачного pre-push и его сводка сохранены вне репозитория. Временные Git-коммиты,
теги и worktrees создавались только внутри одноразовых тестовых фикстур; в самом DevBase во время этих гейтов не
было коммита, staging, тега, push, установки хуков или архивации.

## Идентичность выбранной проверки и уровни лицензии 2026-12-27

Проверено рабочее дерево поверх `2599849` с изменением `validate-check-identity-and-license-tiers`. Штатный локальный
sync обновил только `.devbase/manifest.json`. Целевые тесты gates, схемы, docs-content, skill и затронутые фикстуры
стеков, security и CI прошли, а `mise exec -- task fast` завершился с кодом 0 после правок ревью и не повторялся.

Оба тяжёлых гейта выполнены последовательно на одном стабильном дереве без правок между ними:

| Команда | Код | Секунды | Тестов unittest | Секунд unittest | OpenSpec |
| --- | --- | --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 332.952 | 495 | 317.824 | 39 passed, 0 failed |
| `mise exec -- task full` | 0 | 320.638 | 495 | 306.207 | 39 passed, 0 failed |

Оба гейта выполнили все обязательные задачи в компактном порядке: `devbase-check`, `lefthook-validate`, обе
CI-проверки, все проверки docs и Python, `dev:check-core-license-policy`, `test` и `openspec-validate`. Все
завершились с кодом 0. Временные Git-коммиты, теги и worktrees создавались только внутри одноразовых тестовых
фикстур; во время этих гейтов в самом DevBase не было коммита, staging, тега, push, установки хуков или архивации.

## Имена задач в явных гейтах 2026-12-27

Проверено рабочее дерево поверх `c1269b5` с изменением `reject-ambiguous-gate-task-names`. Штатный локальный sync
обновил только `.devbase/manifest.json`; целевые тесты gates, skill, docs-content и dogfood прошли, а `task fast`
прошёл ранее на этом же дереве и не повторялся.

Первый `task pre-push` завершился ошибкой (201, 446.597 с) после 488 тестов (429.343 с): восемь фикстур с
изолированным HOME не смогли разрешить shims `tombi` и `ryl` (`not a valid shim` или рекурсия fallback). Как и в
предыдущей базовой линии, `mise exec --` поставил закреплённые бинарники `tombi 1.12.1` и `ryl 0.30.1` в PATH.
Разрешённый повтор и полный гейт выполнены последовательно на одном дереве без правок между ними:

| Команда | Код | Секунды | Тестов unittest | Секунд unittest | OpenSpec |
| --- | --- | --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 426.923 | 488 | 404.458 | 38 passed, 0 failed |
| `mise exec -- task full` | 0 | 431.275 | 488 | 410.112 | 38 passed, 0 failed |

Оба гейта выполнили все обязательные задачи в компактном порядке: `devbase-check`, `lefthook-validate`, обе
CI-проверки, все проверки docs и Python, `dev:check-core-license-policy`, `test` и `openspec-validate`. Все
завершились с кодом 0. Временные Git-коммиты, теги и worktrees создавались только внутри одноразовых тестовых
фикстур; в самом DevBase не было коммита, staging, тега, push, установки хуков или архивации.

## Контрольная точка совместимости лицензий 2026-12-22

Одноразовый проект `RuntimeHooks.setup_consumer` использовал локальный источник Git и отдельные кеши.
Установленный пакет совпал с рабочим исходником, ревизия и хеш рантайма — с манифестом.
`task --offline dev:check-core-license-policy` прошёл в прежнем режиме (0, 0.297 с). После явной миграции
прошли `task -y dev:sync` (0, 0.244 с) и `task --offline dev:check` (0, 0.134 с).
Та же проверка лицензий приняла проверенную копию исходников (0, 0.339 с), отклонила лишний файл
поставки (201, 0.298 с) и остановила подменённый рантайм до запуска (201, 0.048 с).

`python3 -IB packs/licenses/license_policy.py licenses --project "$mixed" --format json --prepare`
ожидаемо вернул 1 за 0.170 с. У трёх вложенных владельцев найдено две записи Cargo, две uv и четыре npm.
Шесть групп показали дальнейшие действия без `src/`, `dist/` и скрипта проверки.
`python3 -IB packs/licenses/license_policy.py licenses --project "$nested" --format json` вернул 1
за 0.146 с. Оба внутренних инструмента сайта проверены. Для двух корневых зависимостей Python
осталось подтвердить состав поставки. Это одноразовые офлайн-проекты с реальными lock-файлами.
Релизы потребителей не оценивались.
`python3 -IB -m unittest discover -s tests -p test_pack_license.py -q` прошёл 69 тестов (0, 11.338 с).

Последовательный прогон поверх `8fe6702`: `task fast` прошёл (0, 6.376 с). `task pre-push` завершился
ошибкой (201, 167.176 с). Два теста из 482 унаследовали прокси `ryl`, который не нашёл исполняемый
файл в изолированном домашнем каталоге. `mise exec` поставил закреплённый бинарник `ryl 0.30.1`
перед прокси в PATH. Бинарник запустился с одним PATH и новым HOME. Оба теста прошли (0, 3.640 с):

```bash
mise exec -- python3 -B -m unittest \
  tests.test_runtime_hooks.RuntimeHooks.test_missing_destinations_and_deletions \
  tests.test_runtime_hooks.RuntimeHooks.test_split_project_and_yaml_on_linked_index
```

`mise exec -- task full` прошёл (0, 154.739 с), включая
482 теста за 147.523 с и все обязательные задачи уровня pre-push. `openspec validate --all --strict`
прошёл 37 проверок (0, 0.711 с).
Повторный `mise exec -- task pre-push` прошёл (0, 165.965 с), включая 482 теста
за 158.997 с и 37 проверок OpenSpec. Успешные fast и full не повторялись.

## Жёсткие ссылки и подробный вывод Lefthook 2026-12-22

На `9953931` setup предлагал миграцию даже при двух жёстких ссылках на соседний `lefthook.yml`.
С обоими исправлениями команда
`unshare -Urn python3 -B -m unittest tests.test_runtime_hooks tests.test_devbase_skill tests.test_docs_examples`
прошла 62 теста за 36,817 с (код 0). До успешной миграции обычных файлов тест проверил 24 отказа:
четыре файла, два дерева запуска и три режима. Подробный вывод заданий сохранился.
Некорректный вывод dump блокировал запуск.

В отдельном одноразовом проекте установленный хук успешно проверил частично добавленный
Python-файл. Ruff записал три файла кеша через ссылку на игнорируемую `.ruff_cache`.
Рабочий файл остался прежним. Наблюдение относится к одному инструменту и примеру.

Последовательный прогон, все коды 0: `task dev:sync -- --dry-run` 0,121 с, `task dev:sync`
0,114 с (только манифест), повторный просмотр 0,108 с (`No changes`), `task fast` 6,618 с,
`task pre-push` 164,235 с, `task full` 167,802 с и `openspec validate --all` 0,643 с
(36 элементов). Тяжёлые гейты прошли по 467 тестов за 156,344 и 160,527 с соответственно.

## Индекс Git и миграция общих хуков 2026-12-22

На `d3c67ea` с обоими изменениями `task dev:sync` обновила только манифест,
а `task dev:sync -- --dry-run` вернула `No changes`. Обе команды завершились с кодом 0.
`unshare -Urn python3 -B -m unittest -v tests.test_runtime_hooks tests.test_tombi_uv tests.test_project_tombi tests.test_devbase_skill`
прошла 38 тестов за 28,457 с (код 0). Расширенный тест `stage_fixed` также прошёл
отдельно за 0,964 с и в обоих гейтах.

В небольших одноразовых проектах без сети выполнили шесть чередующихся пар
`git hook run pre-commit` с одним вложенным `pyproject.toml` в индексе. Медианы для
совпадающих и частично добавленных файлов составили 370,5 и 379,5 мс по умолчанию,
407,5 и 414 мс с `tombi_uv` (все коды 0). Время установки исключено. При частичном
добавлении файлы проекта копируются, поэтому замеры не прогнозируют затраты на больших проектах.

Один последовательный прогон, все коды 0: `task fast` 6,078 с, `task pre-push` 155,717 с,
`task full` 158,487 с и `openspec validate --all` 0,553 с (34 элемента).
Оба запуска тестов прошли по 465 тестов за 148,501 и 150,578 с.

## Опциональная схема uv для Tombi 2026-12-22

Поверх `66ad231` с изменением команда `task dev:sync` обновила манифест,
`task dev:sync -- --dry-run` вернула `No changes`. Обе завершились с кодом 0.
`unshare -Urn python3 -B -m unittest -v tests.test_tombi_uv tests.test_project_tombi`
выполнила 12 тестов за 32.672 с (код 0). Схема uv 0.14.0 и лицензия MIT побайтово
совпали с оригиналами. Все 168 ссылок разрешились локально.

Медианы шести парных запусков с чередованием порядка в одноразовых Git-проектах
с отдельными кешами без сети (все коды 0). Указаны три пути, для одного линт отключён.
В индексе корневой и вложенный файлы. Подготовка проекта во время замера не входит.

| Команда | По умолчанию (мс) | С `tombi_uv` (мс) |
| --- | --- | --- |
| `task --offline dev:check-docs-tombi-lint` | 516 | 691 |
| `git hook run pre-commit` | 1183 | 1383 |

Последовательная проверка, по одному запуску каждой команды. В pre-push и full
прошли по 460 тестов (373.819 и 348.329 с в unittest). OpenSpec проверил 32 элемента.

| Команда | Код выхода | Секунды |
| --- | --- | --- |
| `task fast` | 0 | 19.698 |
| `task pre-push` | 0 | 395.555 |
| `task full` | 0 | 364.121 |
| `openspec validate --all` | 0 | 0.788 |

## Компактные уровни самого DevBase 2026-12-22

В последовательных прогонах поверх `ca2df7d` сохранены все 14 сопоставлений проверок и порядок
публичных задач (13/16/16). В pre-push и full прошли по 453 теста за 322,434 и 329,879 с соответственно.

| Команда | Код выхода | Секунды |
| --- | --- | --- |
| `task fast` | 0 | 14.373 |
| `task pre-push` | 0 | 337.925 |
| `task full` | 0 | 347.934 |
| `openspec validate --all` | 0 | 0.870 |
| `openspec validate --all --strict` | 0 | 0.825 |

В фикстуре с Task 3.55.0 заглушки записали 45 вызовов для прежних массивов и 16 для компактного
списка. Задача тестов вызывалась дважды и один раз соответственно. У двух последних компактных
уровней совпали результаты и длительность. Время реального `dev:measure` не измеряли.

## Измерение компактных уровней 2026-12-22

Сравнили экспорты `0407fe2` до и после патча с Task 3.55.0.
`CompactGates.write_tasks` создал один одноразовый проект 6/10/16. Задачи записывают свои
имена в очищенный журнал. В сценарии ошибки седьмая задача возвращает 9. Обе версии
использовали один проект и источник:
`python3 -I -B scripts/devbase.py measure --project "$fixture" --devbase "$source"`.
После прогрева каждой версии в каждом сценарии в паре A первой шла старая версия, в B — новая.

| Сценарий | Код CLI | Запусков до | Запусков после | До, мс A/B | После, мс A/B |
| --- | --- | --- | --- | --- | --- |
| Успех | 0 | 32 | 16 | 1746/1770 | 953/961 |
| Ошибка на позиции 7 | 1 | 32 | 16 | 1722/1776 | 941/986 |

В успешных проходах время на границах составило 303/501/802 и 322/522/823 мс. При ошибке
Task вернул 201 через 339 и 364 мс. Измерена фикстура без нагрузки проектов-потребителей.

При интеграции поверх `8b3f5cf` сохранены изменения лицензирования и хуков. 25 целевых тестов
прошли за 8.247 с. Синхронизация обновила только манифест, предпросмотр вернул `No changes`.
В последовательных прогонах pre-push и full прошли по 450 тестов (321.297 и 314.341 с в unittest).

| Команда | Код выхода | Секунды |
| --- | --- | --- |
| `task dev:sync` | 0 | 0.301 |
| `task dev:sync -- --dry-run` | 0 | 0.298 |
| `task --offline dev:hook-check` | 0 | 0.369 |
| `task fast` | 0 | 15.520 |
| `task pre-push` | 0 | 338.733 |
| `task full` | 0 | 332.796 |
| `openspec validate --all` | 0 | 0.839 |

## Обязательные зависимости и архивы pnpm 2026-12-22

Последовательные прогоны использовали объединённые изменения поверх `0407fe2`. В pre-push и full
прошли по 448 тестов, включая 55 тестов лицензий. Синхронизация обновила только манифест.
Повторная проверка вернула `No changes`.

| Команда | Код выхода | Секунды |
| --- | --- | --- |
| `task dev:sync` | 0 | 0.336 |
| `task dev:sync -- --dry-run` | 0 | 0.331 |
| `task dev:check` | 0 | 0.327 |
| `task --offline dev:hook-check` | 0 | 0.352 |
| `task fast` | 0 | 13.401 |
| `task pre-push` | 0 | 297.427 |
| `task full` | 0 | 321.680 |
| `openspec validate --all` | 0 | 0.920 |
| `openspec validate --all --strict` | 0 | 0.825 |

Исходный RECORD из кеша colorama 0.4.6 подтвердил BSD-3-Clause. Офлайн-тесты охватили четыре проекта
с установленными метаданными и тестовыми wheel, пустой обязательный npm-файл рядом с заполненным,
uv-файл с одними локальными пакетами, отсутствие и ошибки в записях wheel и нехватку файлов в кеше.

Тот же пакет в изолированном экспорте проверил копии четырёх pnpm-файлов без установленных зависимостей.
Все 1 307 записей сверены по владельцу и области. Использованы 188 разных архивов проекта из местного
кеша и 17 архивов менеджера с отдельной проверкой по данным публичного npm и SHA-512 из lock-файлов.
Все 14 записей `@types` с другим именем корневого каталога и 68 записей менеджера содержали MIT.
CLI завершился с кодом 1: 319 разрешений, 6 запретов, 982 неизвестных. Неполного кеша недостаточно
для вывода по проекту-потребителю. Пакет не обращался к реестру и не исполнял код зависимостей.

## Установленные хуки Git 2026-12-22

Два одноразовых клона использовали один локальный источник `9c92f2c2ebb222fd209ff1960f3714b7fc4ea34f`
через подстановку URL в Git и отдельные пустые кеши. Время в секундах за один запуск в каждом столбце.
Первые два столбца после компонента показывают `task -y dev:setup`, последний —
`task --offline dev:hook-check`. Все шесть команд завершились с кодом 0.

| Компонент | Первая установка | Повторная установка | Проверка с прогретым кешем |
| --- | --- | --- | --- |
| `shell.shfmt` | 0.504 | 0.531 | 0.309 |
| `docs.tombi` | 0.499 | 0.522 | 0.283 |

Оба клона запустили проектное задание pre-commit, отклонили неверное сообщение, выполнили проверку
push один раз и обнаружили отсутствие удалённого `pre-push` при офлайн-проверке. После установки
сетевые протоколы Git были отключены. Замеры сделаны на локальных тестовых проектах без отправки
изменений и без запуска настоящих проектов-потребителей.

Первый запуск pre-push выявил четыре автономных теста staged без установленных хуков и двусмысленную
формулировку соглашения о коммитах. После исправления все пять тестов прошли. В итоговой серии ниже
pre-push и full выполнили по 442 теста. Предпросмотр синхронизации вернул `No changes`.

| Команда | Код | Секунды |
| --- | --- | --- |
| `task dev:sync -- --dry-run` | 0 | 0.298 |
| `task fast` | 0 | 14.552 |
| `task pre-push` | 0 | 323.191 |
| `task full` | 0 | 323.231 |
| `openspec validate --all` | 0 | 0.821 |

## Компактные уровни проверок и лицензии Cargo 2026-12-22

В тестовом проекте 48 записей задач заменили на 16. Порядок и длина уровней сохранились: 6, 10 и 16 задач.
Во временном Taskfile с пустыми операциями обёртка Task за 2.515 с зарегистрировала 64 разных процесса:
32 при запуске уровней и 32 при измерении. Каждый вызов получил `--offline` и имя одной задачи.
В `task pre-push` и `task full` прошли по 440 тестов, проверка 158 пакетов npm и 26 объектов OpenSpec.
Повторная проверка синхронизации показала `No changes`. Время указано в секундах.

| Команда | Код | Секунды |
| --- | --- | --- |
| `python3 -B -m unittest discover -s tests -p test_compact_gates.py` | 0 | 0.284 |
| `python3 -B -m unittest discover -s tests -p test_pack_license.py -k unicode -k cargo -k overrides` | 0 | 0.553 |
| `task dev:sync` | 0 | 0.235 |
| `task dev:sync -- --dry-run` | 0 | 0.219 |
| `task dev:check` | 0 | 0.219 |
| `openspec validate --all` | 0 | 0.735 |
| `task fast` | 0 | 12.459 |
| `task pre-push` | 0 | 248.265 |
| `task full` | 0 | 248.619 |
| `python3 -I -B packs/licenses/license_policy.py licenses --project "$generated" --format json` | 1 | 0.879 |

Последняя команда повторно проверила описанный ниже проект Tauri с прежней суммой SHA-256 `Cargo.lock`:
`9fb664b89da8358497221e02c06fad8af60b54a25058056663bd743a6d76617d`.
Совпали все 377 внешних пакетов Cargo. Только 23 решения изменились с `UNKNOWN` на `ALLOWED`:
18 лицензий Unicode, одно выражение с `AND` и четыре старые записи с косой чертой. Разрешены 372 крейта,
неопределённых лицензий нет. Пять отказов по MPL-2.0 по-прежнему блокируют проект: `cssparser`,
`cssparser-macros`, `dtoa-short`, `option-ext` и `selectors`. Все 158 пакетов npm остались разрешены.

### Рекомендательная проверка двух изменений

| Изменение | Задачи | Требования | Сценарии | Проектирование и реализация |
| --- | --- | --- | --- | --- |
| `compact-gate-tiers` | 1/1 | 2/2 | 6/6 | Согласованы |
| `recognize-reviewed-cargo-licenses` | 1/1 | 2/2 | 4/4 | Согласованы |

`scripts/devbase.py:1474` разворачивает уровни перед обоими путями валидации. `tests/test_compact_gates.py:52`
проверяет эквивалентность явным массивам. `packs/licenses/license-policy.toml:23` задаёт точную версию Unicode.
`packs/licenses/license_policy.py:1615` обрабатывает пары с косой чертой только для Cargo.
Тесты `tests/test_pack_license.py:234` и `:1207` проверяют границы разрешения и другие экосистемы.
Замечаний и пропущенных проверок нет.

## Лицензии, обязательные lock-файлы, инструменты потребителей и Tauri 2026-12-22

Проверенная сумма SHA-256 `remote/taskfile.yml`:
`d6132a598b01226fa5a4aa2a5988138691027e0e55a92f0e79616d76911d044a`.
Тесты изоляции и манифеста проверяют общую среду выполнения и границу Oxfmt в 100 столбцов.
Оба итоговых гейта выполнили 431 тест, проверили 158 пакетов npm и 24 объекта OpenSpec.
Повторная проверка синхронизации показала `No changes`. Время указано в секундах.

| Команда | Код | Секунды |
| --- | --- | --- |
| `python3 -B -m unittest discover -s tests -p test_pack_license.py` (45 тестов до обязательных lock-файлов) | 0 | 15.020 |
| `python3 -B -m unittest discover -s tests -p test_pack_license.py -k required_locks` | 0 | 3.455 |
| `task dev:sync` | 0 | 0.235 |
| `task dev:sync -- --dry-run` | 0 | 0.243 |
| `task dev:check` | 0 | 0.215 |
| `task dev:check-core-license-policy` | 0 | 0.506 |
| `task fast` | 0 | 11.680 |
| `task pre-push` | 0 | 241.268 |
| `task full` | 0 | 233.962 |
| `openspec validate --all` | 0 | 0.707 |

Первые прогоны выявили ошибки Markdown (`task fast`, 201, 6.463 с), шаблонное имя корня
(`task pre-push`, 201, 11.311 с) и 12 пакетов lightningcss под MPL-2.0 (`task full`, 201, 12.040 с).
Отдельный прогон `python3 -m unittest discover -s tests -p 'test_*.py' -v` (1, 223.050 с) обнаружил,
что тест изменения ревизии затрагивал формат JSON. После исправления тест прошёл в обоих итоговых гейтах.

### Сгенерированный проект Tauri 2

Linux, Node 26.15.1, npm 11.21.3, Vite 7.3.8 (MIT), Rust 1.100.1. Из `tauri-rust-gui` создан чистый
проект `tauri-proof`. Сервер разработки и предпросмотр Vite вернули HTTP 200 на портах 1420 и 4173.
Vitest и Rust выполнили по два теста. Для нативной сборки заданы `CARGO_PROFILE_DEV_DEBUG=0`,
`CARGO_PROFILE_TEST_DEBUG=0` и `CARGO_INCREMENTAL=0`. До генерации иконок тесты Rust завершились
ошибкой (101, 66.447 с) из-за отсутствия `32x32.png`. Для сборки использован временный PNG 1024×1024.

| Команда в созданном проекте | Код | Секунды |
| --- | --- | --- |
| `npm ci --no-fund --no-audit` | 0 | 16.225 |
| `npm exec --offline -- vite --version` | 0 | 0.382 |
| `npm test` | 0 | 0.708 |
| `npm run build` | 0 | 0.590 |
| `cargo generate-lockfile` | 0 | 3.440 |
| `cargo fetch --locked` | 0 | 1.711 |
| `npm run tauri -- icon ../app-icon.png` | 0 | 2.852 |
| `cargo test --locked --offline -j 4` | 0 | 4.619 |
| `npm run tauri -- build --debug --no-bundle -- --locked --offline -j 4` | 0 | 11.607 |

Из DevBase команда `python3 -I -B packs/licenses/license_policy.py licenses --project "$generated" --format json`
(1, 0.844 с) разрешила все 158 записей npm. В отдельно созданном `Cargo.lock` разрешены 349 пакетов,
пять отклонены по MPL-2.0, у 23 лицензии не определены. `tauri-build` требует `tauri-utils`, откуда
через `dom_query` приходит `cssparser`. Проверка созданного проекта заблокирована. Исключения не применялись.

### Рекомендательная проверка OpenSpec

Все десять задач четырёх изменений соответствуют реализации. Критических замечаний нет.

- `reconcile-npm-and-python-evidence`: тесты отдельных целей npm, подтверждённых лицензий и точной версии
  Blue Oak сохраняют запреты. 32 прежних отказа проверены на выражениях без пилота у потребителя.
- `require-license-locks`: три теста охватывают отсутствие обязательных файлов, некорректные пути,
  пустой результат, дополнительные lock-файлы и противоречивые источники uv.
- `stabilize-consumer-tooling`: тесты изоляции и манифеста проверяют отказ при повреждении среды и
  границу в 100/101 столбец.
- `use-supported-tauri-vite`: тесты генератора и сборка подтверждают контракт фронтенда. Результаты Cargo
  остаются предупреждением для внедрения. Графический сеанс и установщик не проверялись.

## Внешняя среда выполнения DevBase 2026-12-22

Синхронизация удалила пять управляемых копий и обновила действие настройки и четыре workflow.
Повторная синхронизация сообщила `No changes`. В каждом из прогонов discovery, `pre-push` и `full`
прошло 417 тестов. OpenSpec проверил 20 элементов. Первый прогон обнаружил два устаревших пути
в тестах и потерю альтернативного индекса Git при проверке shfmt.

| Команда | Код | Секунды |
| --- | --- | --- |
| `task dev:sync` | 0 | 0.201 |
| `task dev:check` | 0 | 0.191 |
| `python3 -m unittest discover -s tests -p 'test_*.py' -v` | 0 | 204.443 |
| `openspec validate --all` | 0 | 0.905 |
| `task fast` | 0 | 10.884 |
| `task pre-push` | 0 | 216.043 |
| `task full` | 0 | 215.873 |

Установку проверили в отдельном клоне DevBase, сохранив существующий хук Git в основном репозитории.
`task dev:setup` установил предварительную проверку (код 0, 0.233 с). `git hook run pre-commit` выполнил
13 проверок подготовленных файлов (код 0, 2.356 с). С пустым индексом после удаления `remote/lefthook.yml`
та же команда завершилась ошибкой (код 201, 0.202 с). После восстановления файла проверка прошла
(код 0, 0.239 с). Git разрешали работать только с локальными файлами.

## Исключения Tombi 2026-12-22

`python3 -m unittest discover -s tests -p test_project_tombi.py -v` прошёл пять тестов за 8.480 с (код 0).
Tombi 1.12.1, Task 3.55.0 и Lefthook 2.3.3 применили разные правила линта и форматирования к корневым
и вложенным путям, включая пробелы, с обоими источниками хуков и режимами сопоставления. Прежняя маска
`*.toml` пропускала вложенные файлы в режиме `doublestar`. Движок совпадает с версией из `05d23b6`.

`task dev:sync` сообщил `No changes` за 0.151 с. `task fast` занял 9.007 с, `task pre-push` — 174.129 с,
`task full` — 173.172 с. Все четыре команды завершились с кодом 0. Каждый из двух последних гейтов выполнил
399 тестов и проверил 19 элементов OpenSpec через `openspec validate --all`.

## Конфигурация Tombi проекта 2026-12-22

`python3 -m unittest discover -s tests -p test_project_tombi.py -v` прошёл четыре теста за 4.768 с (код 0).
С Tombi 1.12.1, Task 3.55.0 и Lefthook 2.3.3 один и тот же пример проходил и проваливал обе офлайн-проверки
и хуки в зависимости от правил проекта. При передаче файла проекту синхронизация сохранила его содержимое
как с локальными правками, так и без них.

`task dev:sync` сообщил `No changes` за 0.150 с. `task fast` занял 8.904 с, `task pre-push` — 171.846 с,
`task full` — 171.494 с. Все четыре команды завершились с кодом 0. Каждый из двух последних гейтов выполнил
398 тестов и проверил 18 элементов OpenSpec через `openspec validate --all`.

## Форматирование shell-скриптов 2026-12-22

`python3 -m unittest discover -s tests -p test_shell_shfmt.py -v` прошёл пять тестов за 9,007 с (код 0).
Фикстура запускает `task --offline dev:check-shell-shfmt` и
`lefthook run pre-commit --job shfmt --no-auto-install --no-tty`
с Task 3.55.0, Lefthook 2.3.3 и shfmt 3.15.0. Проверены оба режима сопоставления
путей, частичное добавление в отдельный индекс, исключения, отступы проекта и повторная синхронизация.
До исправления Task падал на неотслеживаемых скриптах зависимостей и исключённых файлах (код команды 123).
Отдельно проверена совместимость нового remote с реальным движком из
`050f18096b29ba0fb629de01c06def12da96635b0759f2abad8395070755b6f1`: каждый неверно оформленный скрипт
дал одну ошибку, а после исправления прошёл проверку в корне и на глубине трёх каталогов.

`task dev:sync` вернул `No changes` за 0,146 с. `task fast` занял 8,534 с, `task pre-push` — 161,434 с,
`task full` — 164,672 с. Все четыре команды завершились с кодом 0. Два последних гейта выполнили
по 394 теста и проверили 17 элементов OpenSpec через `openspec validate --all`.

## Проверка инвентаризации лицензий 2026-12-22

Выполнено 39 тестов пакета: разрешения, запреты, неизвестные лицензии, исключения и условия запуска.
Trivy 0.77.0 учёл зависимость разработки при `TRIVY_INCLUDE_DEV_DEPS=false`. Повторный sync вернул
`No changes`. Первый запуск fast обнаружил отсутствие заголовка первого уровня в дельте спецификации (MD041).
После исправления fast прошёл без проверки лицензий. В pre-push и full выполнились проверка лицензий
синхронизированным пакетом и по 389 тестов. OpenSpec подтвердил все 16 элементов.

| Команда | Код | Секунды |
| --- | --- | --- |
| `python3 -m unittest discover -s tests -p test_pack_license.py` | 0 | 11.656 |
| `task dev:sync` (1) | 0 | 0.178 |
| `task dev:sync` (2) | 0 | 0.187 |
| `task dev:check` | 0 | 0.170 |
| `task fast` (MD041) | 201 | 4.335 |
| `task fast` | 0 | 8.791 |
| `task pre-push` | 0 | 160.332 |
| `task full` | 0 | 173.967 |
| `openspec validate --all` | 0 | 0.734 |

## Обновление инструментов 2026-12-22

Для установки использованы пустые `MISE_DATA_DIR`, `CARGO_HOME` и `RUSTUP_HOME`. Первый `mise exec` также
установил другие настроенные инструменты во временный каталог. Повторный sync вернул `No changes`.

```bash
mise install python@3.15.3 node@26.15.1 rust@1.100.1 tombi@1.12.1 \
  npm:markdownlint-cli2@0.25.0 npm:oxlint@1.99.0 npm:oxfmt@0.84.0
```

Python 3.15.3 (PSF-2.0), Node v26.15.1 (MIT), rustc 1.100.1 (Apache-2.0 OR MIT), tombi 1.12.1 (MIT),
markdownlint-cli2 0.25.0 (MIT), oxlint 1.99.0 (MIT), oxfmt 0.84.0 (MIT).

| Команда | Код | Секунды |
| --- | --- | --- |
| `mise install` (7/7) | 0 | 36.037 |
| `mise exec -- python3 --version` | 0 | 33.903 |
| `mise exec -- node --version` | 0 | 0.079 |
| `mise exec -- rustc --version` | 0 | 0.111 |
| `mise exec -- tombi --version` | 0 | 0.073 |
| `mise exec -- markdownlint-cli2 --version` | 0 | 0.364 |
| `mise exec -- oxlint --version` | 0 | 0.126 |
| `mise exec -- oxfmt --version` | 0 | 0.132 |
| `task dev:sync` (1) | 0 | 0.143 |
| `task dev:sync` (2) | 0 | 0.139 |
| `task dev:check` | 0 | 0.134 |
| `task fast` | 0 | 8.501 |
| `task pre-push` | 0 | 157.290 |
| `task full` (383 теста) | 0 | 158.714 |
| `openspec validate --all` (16/16) | 0 | 1.541 |

## Метаданные wheel и отдельные кэши Task 2026-12-22

`offline-wheel-metadata` и `parallel-task-cache` проверены вместе с обоими предыдущими изменениями пилота.
Офлайн-тесты пакета охватили разрешения, запреты, неизвестные лицензии, исключения, предусловия, независимые
проекты, платформенные wheel, повреждённые и противоречивые метаданные. Примеры обеих локалей скопировали
по два локальных wheel по хешу. Тесты скрипта использовали локальное Git-зеркало и 12 параллельных вызовов.

| Команда | Код | Секунды |
| --- | --- | --- |
| `python3 -m unittest discover -s tests -p test_pack_license.py` | 0 | 8.843 |
| `mise exec -- python3 -m unittest discover -s tests -p test_task_isolated.py` | 0 | 1.122 |
| `mise exec -- task dev:sync` | 0 | 0.352 |
| `mise exec -- task dev:check` | 0 | 0.241 |
| `mise exec -- python3 .devbase/devbase.py gates --project .` | 0 | 0.184 |
| `mise exec -- task fast` | 0 | 8.322 |
| `mise exec -- task pre-push` (первая попытка) | 201 | 142.541 |
| `mise exec -- task pre-push` | 0 | 138.680 |
| `mise exec -- task full` | 0 | 137.793 |
| `mise exec -- openspec validate --all` | 0 | 0.769 |

Два теста хука сначала выбрали пример запуска скрипта по позиции. Выбор функции `project_task()` по имени
исправил проверку для обоих форматов Git. Повторный запуск
`mise exec -- python3 -m unittest discover -s tests -p test_remote_includes.py -k test_project_hook_isolates_native_include`
завершился с кодом 0 за 2.809 с. Затем оба верхних гейта прошли 383 теста. OpenSpec проверил 19 элементов.

## Интеграция по итогам пилота 2026-12-22

`multi-project-licenses` и `pilot-remote-compatibility` проверены вместе до архивации. Офлайн-тесты лицензий
покрывают разрешённые, запрещённые и неизвестные лицензии, исключения и предусловия. На отдельном локальном примере
Trivy 0.77.0 показал `httpx@0.29.0` в корне и `httpx@0.28.1` в двух отдельных lock-файлах скриптов.

| Команда | Код | Секунды |
| --- | --- | --- |
| `python3 -m unittest discover -s tests -p test_pack_license.py` | 0 | 6.369 |
| `mise exec -- task dev:sync` | 0 | 0.239 |
| `mise exec -- task dev:check` | 0 | 0.245 |
| `mise exec -- task dev:gates` (удалённая задача недоступна локально) | 200 | 0.162 |
| `mise exec -- python3 .devbase/devbase.py gates --project .` | 0 | 0.221 |
| `mise exec -- task fast` | 0 | 8.566 |
| `mise exec -- task pre-push` | 0 | 142.337 |
| `mise exec -- task full` | 0 | 138.348 |
| `mise exec -- openspec validate --all` | 0 | 0.782 |

На обоих старших уровнях прошли 376 тестов, включая удалённые подключения для обоих форматов объектов Git.
OpenSpec проверил 17 элементов. Конкуренция за кеш Task 3.55.0 и диагностика SHA-256 в zizmor 1.33.1 остаются
известными ограничениями. Тесты подключений используют локальные зеркала. Запусков в проектах-потребителях и
GitHub Actions в этой проверке не было.

## Проверка форматов Git

Для `git-checkout-format` команда `mise exec -- task fast` завершилась с кодом 0 за 13623 мс.
Первый запуск `mise exec -- task pre-push` вернул код 201 за 164293 мс: README превысил 60 строк.
После сокращения README `mise exec -- task pre-push` завершилась с кодом 0 за 176442 мс, а `mise exec -- task full`
с кодом 0 за 201329 мс (367 тестов за 185.891 с, 16 элементов OpenSpec до архивации).
С настройками Git 2.53.0 по умолчанию локальная версия Taskfile загрузила публичную базу SHA-256 для проекта SHA-1.
Прошли setup, check, gates, sync без изменений и full. Локальный запуск шагов CI подтвердил ту же ревизию.

## Окружение, происхождение и выбор компонентов

- Ревизия git репозитория (только диагностика): `c1ff141db0b1b85c344494b6ce10e01e3d6cd85e3c6a3388181d2689e9b3b317`.
  `.devbase/manifest.json` использует `schema_version = 3` с `base_source`
  `url = "https://github.com/kisev/devbase.git"`
  и полным `commit = "c1ff141db0b1b85c344494b6ce10e01e3d6cd85e3c6a3388181d2689e9b3b317"`, контентным
  `base_fingerprint` `ecceac0021279b402ec5e343b9c926e95d858188f7ec9cdecee38465e1589493` и диагностическим
  `base_revision` `c1ff141db0b1b85c344494b6ce10e01e3d6cd85e3c6a3388181d2689e9b3b317`. Коммит `base_source` в
  манифесте совпадает с `base_revision`; `task dev:sync` и `task dev:sync -- --dry-run` сообщают `No changes`.
- SHA-256 файла `.devbase/devbase.py` — `dcd9c14a74c00f28357f4dafe38c3231361b3dddea493554072d12b609522455`, совпадает
  с `scripts/devbase.py`; `task dev:check` печатает `OK`, а `python3 .devbase/devbase.py gates --project .` печатает
  `ok`.
- DevBase догфудит `profiles = ["core", "ci"]` с явными компонентами `docs.ryl`, `docs.tombi`,
  `docs.markdownlint`, `docs.mdformat`, `python.ruff` и `python.ty` и локальным `source = "."`. Эффективно выбраны
  `core.sync`, `core.taskfile`, `core.lefthook`, `core.editorconfig`, `core.license`, `core.license-policy`,
  `docs.ryl`, `docs.tombi`, `docs.markdownlint`, `docs.mdformat`, `python.ruff`, `python.ty`, `ci.actionlint`,
  `ci.zizmor` и `ci.github`. Shell-скриптов в DevBase нет, поэтому компоненты shell не выбираются; безопасностные
  компоненты также не выбираются: в догфуд-гейтах нет задач security. Компонент `ci.github` материализует пять
  управляемых workflow `.github/workflows/devbase-fast.yml`, `devbase-pre-push.yml`, `devbase-full.yml`,
  `devbase-security.yml`, `devbase-docs-site.yml` и `.github/actions/devbase-setup/action.yml`; проектный
  `.github/workflows/ci.yml` не управляется и не записывается.
- Необязательные паки и общие соглашения присутствуют без изменения границ foundation: расширение стеков
  (`python.uv`, `python.pytest`, `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc`, `typescript.vitest`,
  `rust.nextest`, `rust.deny`, `go.fmt`, `go.vet`, `go.staticcheck`, `go.govulncheck`), CI-пак (`ci.actionlint`,
  `ci.zizmor`, `ci.github`), opt-in профиль `security` (`security.secrets`, `security.vulnerabilities`), офлайн
  bootstrap-рендерер, шаблон docs-site на VitePress, шаблон Tauri 2 Rust GUI, английский skill DevBase и общее
  правило Conventional Commits 1.0.0. Автономный пак `packs/licenses/` остаётся владельцем лицензионной доменной
  логики; `core.license` рендерит MIT с holder/year без `spdx`, а `core.license-policy`
  (`dev:check-core-license-policy`) запускается только в `pre-push` и `full` без commit-хука и никогда в `fast`.
  `full` остаётся обязательным, хуки детерминированными, офлайн и файлово-ограниченными без генеративного
  LLM/OCR-ревью, а централизованный каталог — каноническим без декларативных манифестов профилей. Node LTS
  `22.24.0` с npm закреплён по умолчанию только для шаблонов на Node (`typescript`, `docs-site`,
  `tauri-rust-gui`); пина `bun` не существует, Bun необязателен и устанавливается пользователем с оговоркой
  `NOASSERTION` и статически слинкованных LGPL-компонентов, а `bun.lock`, `bun.lockb` и `package.json` без
  lockfile остаются fail-closed. Полная проверка `mdformat` и staged-хук исключают `skills/**`, чтобы mdformat
  1.0.0 на Python 3.12 сохранял YAML frontmatter, при этом markdownlint и все гейты остаются нетронутыми.
- Conventional Commits 1.0.0 применяется к последующим коммитам в DevBase и в сгенерированных или запускаемых
  через DevBase проектах: `<type>[optional scope]: <description>` с типом `feat`, `fix`, `docs`, `style`,
  `refactor`, `perf`, `test`, `build`, `ci`, `chore` или `revert`, кратким английским описанием в повелительном
  наклонении, необязательными body/footer, маркерами ломающих изменений `!` и/или `BREAKING CHANGE:`, без секретов
  и без переписывания истории. Это документированное соглашение в `templates/planning-rules/commits.md` и
  руководящей документации, а не новый обязательный гейт, хук, инструмент или CI-шаг; коммиты по-прежнему
  создаются только по явной команде оператора.
- Канонические пины находятся в `core/tools.toml` и зеркалированы в `mise.toml`: 29 инструментов, все с
  permissive/allow-tier лицензиями. Текущие пины необязательных паков: `uv = "0.14.0"` (Apache-2.0 OR MIT),
  `"pipx:pytest" = "9.2.0"` (MIT), `"npm:typescript" = "7.1.2"` (Apache-2.0), `"npm:vitest" = "5.1.2"` (MIT),
  `cargo-nextest = "0.9.154"` (MIT OR Apache-2.0), `cargo-deny = "0.22.3"` (MIT OR Apache-2.0), `go = "1.27.5"`
  (BSD-3-Clause), `staticcheck = "2026.2.2"` (MIT), `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`
  (BSD-3-Clause), `"aqua:rhysd/actionlint" = "1.7.12"` (MIT), `"aqua:zizmorcore/zizmor" = "1.33.1"` (MIT) и
  `"npm:@tauri-apps/cli" = "2.13.1"` (Apache-2.0 OR MIT). Существующие пины включают `node = "22.24.0"`,
  `gitleaks = "8.30.1"` и `trivy = "0.77.0"` (единственный сканер-пин для инвентаря лицензий и сканирования
  уязвимостей); VitePress `1.6.4` — зависимость проектного шаблона docs-site, а не core-пин DevBase. Core-пинов
  `bun`, VitePress или `ghalint` не существует.

### Пилот миграции YAML

Компонент `docs.ryl` переносит линтинг и форматирование YAML с `.yamllint.yml` на `.ryl.toml`. `ryl check .`
завершился с кодом `0` с нефатальными предупреждениями о длине строки в `remote/lefthook.yml` (`79:121`,
`122 > 120 characters`), `remote/taskfile.yml` (`29:121`, `48:121`, `67:121`, `86:121`, `105:121`, `171:121`,
`273:121`, `279:121`, `285:121`) и `.devbase/taskfile.yml` (`78:121`, `192 > 120 characters`), а
`ryl format --check .` сообщил `40 files already formatted` с кодом выхода `0`.

## Чистая установка инструментов и запуск бинарников

Полный закреплённый набор инструментов заново установлен в чистый временный каталог с копией `mise.toml` этого
репозитория и изолированными `MISE_DATA_DIR`, `MISE_CACHE_DIR` и `MISE_CONFIG_DIR`:

```bash
env MISE_DATA_DIR="$PWD/data" MISE_CACHE_DIR="$PWD/cache" \
  MISE_CONFIG_DIR="$PWD/config" MISE_TRUSTED_CONFIG_PATHS="$PWD" mise install
```

- Результат: код выхода `0`, установлено `29/29` инструментов за 110.5 s (110454 ms).
- `mise install --dry-run` в этом окружении: код выхода `0`, 57 ms (`mise all tools are installed`).
- Каждый закреплённый бинарник запущен с кодом выхода `0` через `mise exec -- <binary> <version-flag>` в чистом
  окружении:

| Инструмент / идентификатор mise | Команда | Наблюдаемая версия | Выход | Длительность |
| --- | --- | --- | --- | --- |
| `task` | `mise exec -- task --version` | `3.55.0` | 0 | 91 ms |
| `lefthook` | `mise exec -- lefthook version` | `2.3.3` | 0 | 62 ms |
| `python` | `mise exec -- python --version` | `Python 3.12.16` | 0 | 59 ms |
| `node` | `mise exec -- node --version` | `v22.24.0` | 0 | 64 ms |
| `gitleaks` | `mise exec -- gitleaks version` | `8.30.1` | 0 | 381 ms |
| `trivy` | `mise exec -- trivy --version` | `Version: 0.77.0` | 0 | 129 ms |
| `aqua:owenlamont/ryl` | `mise exec -- ryl --version` | `ryl 0.30.1` | 0 | 61 ms |
| `tombi` | `mise exec -- tombi --version` | `tombi 1.12.0` | 0 | 59 ms |
| `npm:markdownlint-cli2` | `mise exec -- markdownlint-cli2 --version` | `v0.24.2` (markdownlint `v0.42.2`) | 0 | 315 ms |
| `pipx:mdformat` | `mise exec -- mdformat --version` | `mdformat 1.0.0` | 0 | 450 ms |
| `shellcheck` | `mise exec -- shellcheck --version` | `0.12.0` | 0 | 59 ms |
| `shfmt` | `mise exec -- shfmt --version` | `v3.15.0` | 0 | 61 ms |
| `ruff` | `mise exec -- ruff --version` | `ruff 0.17.8` | 0 | 65 ms |
| `ty` | `mise exec -- ty --version` | `ty 1.5.0` | 0 | 76 ms |
| `uv` | `mise exec -- uv --version` | `uv 0.14.0` | 0 | 65 ms |
| `pipx:pytest` | `mise exec -- pytest --version` | `pytest 9.2.0` | 0 | 334 ms |
| `rust` | `mise exec -- rustc --version` | `rustc 1.88.0` | 0 | 726 ms |
| `cargo-nextest` | `mise exec -- cargo-nextest --version` | `cargo-nextest 0.9.154` | 0 | 59 ms |
| `cargo-deny` | `mise exec -- cargo-deny --version` | `cargo-deny 0.22.3` | 0 | 59 ms |
| `npm:oxlint` | `mise exec -- oxlint --version` | `1.95.0` | 0 | 118 ms |
| `npm:oxfmt` | `mise exec -- oxfmt --version` | `0.80.0` | 0 | 173 ms |
| `npm:typescript` | `mise exec -- tsc --version` | `Version 7.1.2` | 0 | 105 ms |
| `npm:vitest` | `mise exec -- vitest --version` | `vitest/5.1.2` (node `v22.24.0`) | 0 | 117 ms |
| `npm:@tauri-apps/cli` | `mise exec -- tauri --version` | `tauri-cli 2.13.1` | 0 | 683 ms |
| `go` | `mise exec -- go version` | `go1.27.5 linux/amd64` | 0 | 57 ms |
| `staticcheck` | `mise exec -- staticcheck -version` | `staticcheck 2026.2.2 (0.8.2)` | 0 | 73 ms |
| `go:golang.org/x/vuln/cmd/govulncheck` | `mise exec -- govulncheck -version` | `govulncheck@v1.11.0` (Go `1.27.5`) | 0 | 288 ms |
| `aqua:rhysd/actionlint` | `mise exec -- actionlint --version` | `1.7.12` | 0 | 61 ms |
| `aqua:zizmorcore/zizmor` | `mise exec -- zizmor --version` | `zizmor 1.33.1` | 0 | 60 ms |

Пины, бэкенды и permissive-метаданные лицензий находятся в `mise.toml` и `core/tools.toml`; `tests/test_toolchain.py`
поддерживает их согласованность и проверяет запуск выбранных бинарников.

## Сопоставление гейтов (`.devbase/gates.toml`)

- `required` содержит 16 задач: `test`, `openspec-validate`, `devbase-check`, `lefthook-validate`,
  `dev:check-core-license-policy`, `dev:check-ci-actionlint`, `dev:check-ci-zizmor`, шесть docs-проверок
  `dev:check-docs-ryl-check`, `dev:check-docs-ryl-format`, `dev:check-docs-tombi-lint`,
  `dev:check-docs-tombi-format`, `dev:check-docs-markdownlint`, `dev:check-docs-mdformat` и три Python-проверки
  `dev:check-python-ruff-check`, `dev:check-python-ruff-format`, `dev:check-python-ty`.
- `fast` содержит 13 задач: `devbase-check`, `dev:check-ci-actionlint`, `dev:check-ci-zizmor`, `lefthook-validate`,
  шесть docs-проверок и три Python-проверки. Он явно исключает `dev:check-core-license-policy` и любые задачи
  security.
- `pre-push` и `full` содержат по 16 задач: `test`, `openspec-validate` и все проверки `fast` плюс
  `dev:check-core-license-policy`. `full` — обязательный гейт merge, его нельзя ослабить или обойти.
- `[profile_checks]` сопоставляет каждую проверку выбранного компонента с её сгенерированной задачей, включая
  `"core.license-policy" = "dev:check-core-license-policy"`, `"ci.actionlint" = "dev:check-ci-actionlint"` и
  `"ci.zizmor" = "dev:check-ci-zizmor"`. В `.devbase/lefthook.yml` нет задач-хуков `license-policy` или security.

## Интеграция после ревью

`mise exec -- python3 scripts/devbase.py sync --project .` обновил движок для `@@CI_SETUP@@`.
`mise exec -- task dev:sync` затем вывел `No changes`. Обе команды завершились с кодом `0`. Python 3.12.14
под mise обнаружил 360 тестов после исправления динамических импортов. `python3 -m unittest tests.test_remote_includes -v`
прошёл 7 тестов за 18,437 с с локальным Git и HTTP через loopback. На GitHub Actions запусков не было.

| Команда | Код | Длительность | Результат |
| --- | --- | --- | --- |
| `mise exec -- task fast` | 0 | 13392 ms | Включает actionlint и zizmor |
| `mise exec -- task pre-push` | 0 | 176283 ms | `Ran 360 tests in 161.701s`, `OK` |
| `mise exec -- task full` | 0 | 177132 ms | `Ran 360 tests in 162.293s`, `OK` |

Оба старших гейта выполнили `python3 -m unittest discover -s tests -p 'test_*.py' -v` и `openspec validate --all`.
Первый запуск pre-push выявил отсутствие `@@CI_SETUP@@` в тестовом рендерере. Таблица отражает успешный запуск
после исправления. При включённом `ci.zizmor` внешние вызовы workflow GitHub.com требуют полного SHA.

## Команды проверки до ревью

Запускались последовательно из корня репозитория до ревью. Все команды ниже завершились с кодом `0`, если
не указано иное. Длительности — миллисекунды реального времени на этом хосте для сравнения.

| Проверка | Команда | Выход | Длительность |
| --- | --- | --- | --- |
| sync dry-run | `task dev:sync -- --dry-run` | 0 | 201 ms |
| DevBase check | `task dev:check` | 0 | 240 ms |
| Валидация гейтов | `python3 .devbase/devbase.py gates --project .` | 0 | 242 ms |
| License policy | `task dev:check-core-license-policy` | 0 | 256 ms |
| lefthook | `lefthook validate` | 0 | 17 ms |
| CI actionlint task | `task dev:check-ci-actionlint` | 0 | 94 ms |
| CI zizmor task | `task dev:check-ci-zizmor` | 0 | 386 ms |
| actionlint напрямую | `actionlint -no-color -shellcheck= -pyflakes=` | 0 | 43 ms |
| zizmor напрямую | `zizmor --offline --format plain --no-progress --color never .github/workflows` | 0 | 337 ms |
| YAML lint | `ryl check .` | 0 | 59 ms |
| YAML format | `ryl format --check .` | 0 | 60 ms |
| TOML lint | `tombi lint --offline .` | 0 | 307 ms |
| TOML format | `tombi format --check --offline .` | 0 | 316 ms |
| Markdown lint | `markdownlint-cli2 "**/*.md" "#.agents/**" "#.git/**" "#.devbase/**"` | 0 | 2970 ms |
| Markdown format | `find . -type d \( -name .git -o -name .agents -o -name .devbase -o -name node_modules \) -prune -o -type f -name '*.md' -print0 \| xargs -0 -r mdformat --check --exclude 'skills/**'` | 0 | 4351 ms |
| Docs mdformat task | `task dev:check-docs-mdformat` | 0 | 4482 ms |
| Python lint | `ruff check .` | 0 | 34 ms |
| Python format | `ruff format --check .` | 0 | 34 ms |
| Python types | `ty check .` | 0 | 360 ms |
| OpenSpec | `openspec validate --all` | 0 | 446 ms |
| Unit tests | `python3 -m unittest discover -s tests -p 'test_*.py' -v` | 0 | 108777 ms |
| Fast tier | `task fast` | 0 | 7934 ms |
| Pre-push tier | `task pre-push` | 0 | 111412 ms |
| Full tier | `task full` | 0 | 110796 ms |
| Measure | `task dev:measure` | 0 | 231613 ms |

Ключевые выводы: `task dev:sync -- --dry-run` напечатал `No changes`; `task dev:check` и прямой check напечатали
`OK`; `gates --project .` напечатал `ok`; `task dev:check-core-license-policy` напечатал
`OK no dependency manifests found`; `lefthook validate` напечатал `all good`; `actionlint` и `zizmor` не сообщили
замечаний (`zizmor` `No findings to report. Good job! (5 ignored, 2 suppressed)`); `markdownlint-cli2` сообщил
`0 issues in 0 files`;
`mdformat --check` завершился с кодом `0` без замечаний; `ryl format` сообщил `40 files already formatted`; `tombi`
сообщил `28 files linted successfully` / `28 files did not need formatting`; `ruff format --check` сообщил
`216 files already formatted`; `ty check .` сообщил `All checks passed!`; полный unit-набор сообщил
`Ran 353 tests in 108.538s` и `OK`; `openspec validate --all` сообщил
`Totals: 15 passed, 0 failed (15 items)` для четырнадцати спек
и активного изменения `remote-includes` с 0 предупреждений.

`task dev:measure` сообщил машиночитаемые итоги уровней для проходящего запуска: `fast` 8298 ms (13 задач,
все exit `0`), `pre-push` 113056 ms (16 задач, все exit `0`) и `full` 110876 ms (16 задач, все exit
`0`).

## Свидетельства проверки необязательных паков

### Расширение стеков

- Централизованный каталог предоставляет расширенный Python (`python.ruff`, `python.ty`, `python.uv`,
  `python.pytest`), необязательный TypeScript (`typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc`,
  `typescript.vitest`) на Node LTS `22.24.0` с npm и `package-lock.json`, расширенный Rust (`rust.rustfmt`,
  `rust.clippy`, `rust.nextest`, `rust.deny`) и необязательный Go (`go.fmt`, `go.vet`, `go.staticcheck`,
  `go.govulncheck`). `deny.toml` ограничен `[bans]` и `[sources]`; `core.license-policy` остаётся авторитетным.
  `python.pytest`, `typescript.vitest`, `rust.nextest`, `rust.deny` и `go.govulncheck` не имеют хуков;
  `go.govulncheck` работает только в `full` с документированной оговоркой о базе уязвимостей/сети, а unit-фикстуры
  никогда его не вызывают и не используют сеть. Выбор `node` вместе с `typescript` (или конфликтующих отдельных
  компонентов) падает fail-closed до записи с указанием назначения и компонентов; поведение legacy `node`, пины
  `uv`/`pytest`/`oxlint`/`oxfmt`/`tsc`/`vitest`/`cargo-nextest`/`cargo-deny`/`go`/`staticcheck`/`govulncheck`,
  явные бэкенды, permissive-метаданные и отсутствие пина `bun` проверяются стековыми тестами. Офлайн стековые
  фикстуры выполняют sync/check без сети и секретов; поддержка Bun lockfile не заявляется.
- Целевой набор:
  `python3 -m unittest tests.test_devbase_core tests.test_toolchain tests.test_stack_python`
  `tests.test_stack_typescript tests.test_stack_rust tests.test_stack_go -v`
  завершился с кодом `0`,
  92 теста OK, 47557 ms.
- Чистая установка и запуск бинарников новых пинов записаны в таблице чистой установки выше (`uv` `0.14.0`,
  `pipx:pytest` `9.2.0`, `npm:typescript` `7.1.2`, `npm:vitest` `5.1.2`, `cargo-nextest` `0.9.154`, `cargo-deny`
  `0.22.3`, `go` `1.27.5`, `staticcheck` `2026.2.2`, `govulncheck` `1.11.0`).

### CI-пак

- Необязательный профиль `ci` над `ci.actionlint`, `ci.zizmor` и `ci.github`. Обе проверки `actionlint` и `zizmor`
  — обязательные проверки выбранных компонентов, сопоставленные в `[profile_checks]` с `fast`/`full` без обхода;
  хуки детерминированные, файлово-ограниченные и офлайн; `ghalint` — необязательная рекомендация, он не
  закреплён, не поставляется и не требуется. Пять управляемых переиспользуемых `workflow_call` workflow и
  композитный `devbase-setup` action материализуются sync; вызывающий `.github/workflows/ci.yml` остаётся
  проектным и неуправляемым. Setup action проверяет публичный HTTPS `base_source.url` без токена, делает checkout
  точного полного коммита в кэш/временный каталог с ключом из URL и коммита, передаёт `--devbase <checkout>` в
  `dev:check`/закреплённый `dev:sync`; закреплённый CI sync падает fail-closed при несовпадении
  fingerprint/коммита или drift, а чистый no-op печатает `No changes`. Граница security workflow потребляет
  необязательные задачи security и подготавливает офлайн-кэш Trivy отдельным онлайн-шагом; docs-site workflow
  использует Node `22.24.0`/npm и least-privilege разрешения Pages без core-пина Bun/VitePress и серверного
  runtime. Политика релизов: неизменяемые полные теги `major.minor.patch` только после зелёного `full`,
  перемещаемый `major.minor` на патчах, `main` как последний, без префикса `v`, SHA-пиннинг потребителем без
  ослабления гейтов и ручной чек-лист релиза без автоматического workflow тега/релиза/публикации. Догфуд
  сопоставляет обе CI-проверки в `fast` и `full`.
- `python3 -m unittest tests.test_ci_contracts tests.test_ci_workflows -v` завершился с кодом `0`, `44 tests in 8.749s`,
  `OK` (8867 ms). Прямые и задачные проверки `actionlint`/`zizmor` на `.github/workflows`
  завершились с кодом `0` без замечаний.

### Пак security

- Необязательный opt-in профиль `security` над check-only компонентами `security.secrets` и
  `security.vulnerabilities`; один `core` никогда его не выбирает, и догфуд DevBase не содержит задач security.
  `security.secrets` генерирует `dev:check-security-secrets` и запускает
  `gitleaks dir . --redact --no-banner --exit-code 1` (`gitleaks = "8.30.1"`, только `full`, обязательное
  редактирование); `security.vulnerabilities` генерирует `dev:check-security-vulnerabilities` и запускает
  `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`
  (`trivy = "0.77.0"`, только `full`) с отдельно подготовленным офлайн-кэшем через `TRIVY_CACHE_DIR`; отсутствующая
  база падает fail-closed с ненулевым кодом и никогда не даёт чистый скан. Оба используют существующие пины (новых
  пинов нет), сопоставляются в `[profile_checks]` только в `full`, не добавляют хуков (существующий staged-хук
  `secret-scan` остаётся единственным secret-хуком), сохраняют `packs/licenses/`/`core.license-policy`
  авторитетными и неизменными и не дублируют и не заменяют лицензионный гейт.
- Офлайн-фикстуры `tests/test_security.py` используют fake-бинарники gitleaks/Trivy для проверки точных
  argv/редактирования, отсутствия утечки маркеров секретов, ненулевого отказа при отсутствующей БД, прохождения с
  кэшированной БД, выбора/исключения, sync/check/gates фикстуры и отсутствия секретного материала в файлах
  security. Никакой реальный скан уязвимостей Trivy с БД не заявляется зелёным.
  `python3 -m unittest tests.test_security -v` завершился с кодом `0`, `Ran 9 tests in 3.330s`, `OK`
  (4314 ms).
  Запуск существующих `gitleaks 8.30.1` и `trivy 0.77.0` после чистой установки записан в таблице выше.

### Bootstrap

- `scripts/bootstrap.py` — стандартнобиблиотечный офлайн-рендерер с `list` и `render`, динамическим
  отсортированным обнаружением шаблонов (пропуская `_common` и скрытые каталоги), детерминированной заменой только
  `@@PROJECT_NAME@@`/`@@COPYRIGHT_HOLDER@@`/`@@COPYRIGHT_YEAR@@`/`@@DEVBASE_SOURCE@@`, fail-closed валидацией и
  отсутствием перезаписи без явного `--force`. `templates/bootstrap/_common/` предоставляет общий скелет,
  выбирающий `core`+`ci` плюс профиль оверлея, сохраняющий license policy только в `pre-push`/`full`, CI-проверки
  в `fast`/`full`, проектный вызывающий `.github/workflows/ci.yml` и собранный `AGENTS.md` из правил core и стека
  ровно с одним H1. Четыре базовых шаблона (`python`, `typescript`, `rust`, `go`) детерминированно рендерятся
  офлайн и наследуют правило Conventional Commits 1.0.0 в `AGENTS.md`, README и двуязычных документах; smoke
  Python-шаблона на стандартнобиблиотечных `unittest`/CLI проходит офлайн; изолированные фикстуры
  render/sync/check/gates проходят, секретов и неразрешённых плейсхолдеров нет. Docs-site, Tauri, DevBase skill и
  корневые общие файлы `conventional-commits` — отдельные изменения; Bun не закреплён и не является умолчанием,
  Bun lockfiles остаются fail-closed, license policy неизменна, `full` остаётся гейтом merge.
- `python3 -m unittest tests.test_bootstrap_contract tests.test_bootstrap_python tests.test_bootstrap_go`
  `tests.test_bootstrap_rust tests.test_bootstrap_typescript tests.test_bootstrap_docs_site`
  `tests.test_bootstrap_tauri -v`
  завершился с кодом `0`, 78 тестов OK,
  11142 ms (включая 17 contract, 9 Python, 5 Go, 7 Rust, 15 TypeScript, 12 docs-site и 13 Tauri
  тестов).

### Docs-site

- Временная фикстура `/tmp/opencode/devbase-docs-site-evidence/docs-evidence` отрендерена командой
  `python3 scripts/bootstrap.py render docs-site --project docs-evidence --holder "Example Organization"`
  `--year 2026 --devbase-source /home/kisev/Projects/Github/kisev/devbase --output <temp>`
  с кодом `0` за 56 ms, отрендерено 27
  файлов. Команды фикстуры завершились с кодом `0`:
  - `python3 /home/kisev/Projects/Github/kisev/devbase/scripts/devbase.py sync --project .`
    напечатала `No changes` за 94 ms;
  - `python3 /home/kisev/Projects/Github/kisev/devbase/scripts/devbase.py check --project .`
    напечатала `OK` за 99 ms;
  - `python3 /home/kisev/Projects/Github/kisev/devbase/scripts/devbase.py gates --project .`
    напечатала `ok` за 90 ms;
  - повторный dry-run — `No changes`.
- `mise exec -- node --version` завершился с кодом `0` (`v22.24.0`, 71 ms); `mise exec -- npm --version` завершился
  с кодом `0` (`10.9.9`, 230 ms). `CI=true npm ci --no-audit --no-fund` в фикстуре завершился с кодом `0` за
  2022 ms (`added 126 packages in 2s`; для установки использовался доступ к npm registry, что указано честно, без
  секретов); проверка установленной версии VitePress `node -p "require('./node_modules/vitepress/package.json').version"`
  завершилась с кодом `0` и напечатала `1.6.4` за 44 ms. `VITEPRESS_BASE=/docs-evidence/ npm run docs:build`
  завершился с кодом `0` за 3137 ms (`vitepress v1.6.4`, сборка завершена за 2.68s), и `docs/.vitepress/dist/index.html`
  существует (вместе с `en/`, `ru/`, `assets/`, `404.html`, `hashmap.json`, `vp-icons.css`).
  `VITEPRESS_BASE=/docs-evidence/ npm run docs:llms` завершился с кодом `0` за 176 ms (`llms.txt` 2631 байт/12
  страниц, `llms-full.txt` 31878 байт); второй запуск дал идентичные SHA-256 хеши
  `a9d010453664f13505f9105dda2f40815aa2a666a951db0dd1e7ea15a8f766ca` (`llms.txt`) и
  `5fe0ae6b5039fc31e5f9a595b1457178cbe5624ba4a13a470da91501d6ac8fa9` (`llms-full.txt`). Отрендеренный конфиг
  выбирает `core`, `docs`, `ci`, материализует управляемые workflow и оставляет проектный
  `.github/workflows/docs.yml` неизменным.
- `python3 -m unittest tests.test_bootstrap_docs_site -v` покрывает рендер шаблона, двуязычные деревья Diátaxis,
  переключение языков, конфиг VitePress/приоритет base, вызывающий Pages, детерминированный вывод llms, гейты
  скелета и sync/check/gates отрендеренной фикстуры (входит в целевой набор bootstrap выше, 12 тестов); тесты
  документации входят в целевой docs-набор.

### Шаблон Tauri 2 Rust GUI

- Временная фикстура `/tmp/opencode/devbase-tauri-evidence/tauri-evidence` отрендерена командой
  `python3 scripts/bootstrap.py render tauri-rust-gui --project tauri-evidence --holder "Example Organization"`
  `--year 2026 --devbase-source /home/kisev/Projects/Github/kisev/devbase --output <temp>`
  с кодом `0` за 57 ms,
  отрендерено 28 файлов. `devbase.py sync|check|gates` завершились с кодом `0` (`check` `OK`, `gates` `ok`,
  повторный dry-run `No changes`; sync материализовал управляемые workflow/setup action и оставил проектный
  `.github/workflows/ci.yml` неизменным; манифест `schema_version = 3` с выбранными компонентами `core.*`, `ci.*`,
  `rust.*`, `typescript.*` и MIT `LICENSE`).
- `mise exec -- tauri --version` завершился с кодом `0` (`tauri-cli 2.13.1`, 122 ms); `mise exec -- rustc --version`
  завершился с кодом `0` (`rustc 1.88.0`, 358 ms).
  `cargo metadata --manifest-path <fixture>/Cargo.toml --no-deps --format-version 1` завершился с кодом `0` за 459 ms, и
  `--no-deps --offline` завершился с кодом `0` за 23 ms;
  оба сообщили требование `tauri` `^2.13.1`, требование `tauri-build` `^2.8.1`, edition `2021`, `rust_version`
  `1.88`, библиотечную цель cdylib/rlib/staticlib, бинарную цель и custom build script. Полная сборка `cargo build` не
  запускалась, так как потребовала бы загрузки/сборки большого графа зависимостей Tauri; это ограничение
  окружения, а не скрытый успех. Шаблон использует Tauri 2 как GUI Rust по умолчанию, минимальный TypeScript +
  Vite на Node LTS `22.24.0`/npm, capabilities `core:default` с deny-by-default, рекомендации по переменным
  окружения подписи/ключей, только инструкции генерации иконок (без бинарных заглушек), без Electron, без пина Bun
  и Rune документирован только как будущий стек без реализации. `tests.test_bootstrap_tauri` (13 тестов) офлайн
  покрывает статические контракты/рендер/фикстуру и входит в целевой набор bootstrap выше.

### DevBase skill

- `skills/devbase/SKILL.md` плюс `skills/devbase/references/foundation.md` и `optional-packs.md` — английские,
  с валидным frontmatter `npx skills` (`name: devbase`, одно непустое описание), связанные, без секретов и
  плейсхолдеров, покрывают текущий foundation, согласованные необязательные паки, Conventional Commits 1.0.0,
  границы разрешений оператора и запрет изменения потребляющих репозиториев. `npx skills` выполняется только
  оператором и не вызывался тестами или хуками. Проверка и хук `docs.mdformat` исключают `skills/**`, при этом
  markdownlint по-прежнему покрывает Markdown и все гейты сохранены. `python3 -m unittest tests.test_devbase_skill -v`
  завершился с кодом `0`, `Ran 12 tests`, `OK` (114 ms). Новых пинов инструментов,
  профилей, компонентов, sync-назначений или commit-хуков не добавлено.

### Мультиязычный журнал изменений

- DevBase ведёт корневой `CHANGELOG.md` как переключатель языка со ссылками на `changelog/en.md` и `changelog/ru.md`;
  локализованные файлы содержат ссылки переключения языка, секции в стиле Keep a Changelog (`[Unreleased]`,
  версия/дата при релизе, `Added`, `Changed`, `Fixed`, `Removed`, `Security`) и человекочитаемые записи о
  пользовательских изменениях. Соглашение задокументировано в `templates/planning-rules/changelog.md` и двуязычных
  `docs/en/reference/changelog.md` / `docs/ru/reference/changelog.md`, отражено в `AGENTS.md`, `openspec/config.yaml`,
  governance/planning-rules, общих файлах bootstrap-скелета `CHANGELOG.md` + `changelog/en.md`/`changelog/ru.md` и
  наследовании в `templates/agents/core.md`, а также согласовано в справочниках skill DevBase. Новые локали
  добавляют `changelog/<locale>.md` со ссылками переключения языка и записью в chooser. Сообщения коммитов следуют
  Conventional Commits 1.0.0, но записи changelog никогда не генерируются автоматически; генератор, автоматизация
  релизов, пин инструмента, хук, задача, CI-проверка или новый обязательный гейт не добавляются. Sync не управляет
  `CHANGELOG.md` или `changelog/`. Начальные записи `Unreleased` описывают foundation и согласованные необязательные
  паки без придуманных тегов или версий релиза.
- Проверка: `tests/test_planning_rules.py` (14 тестов), `tests/test_devbase_skill.py` (12 тестов),
  `tests/test_docs_examples.py` (34 теста) и контрактные/шаблонные тесты bootstrap покрывают фрагмент, chooser и
  ссылки языков, секции, паритет документации, guidance skill, отрендеренные общие файлы и наследование агентом, а
  также отсутствие нового генератора changelog или обязательного гейта. Целевые свидетельства работника
  multilingual-changelog сообщили 138 тестов OK по 10 изменённым/связанным модулям и 75 тестов OK для
  core/offline/templates; итоговый полный набор и обязательные гейты записаны в таблице итоговой проверки выше.

### Conventional Commits 1.0.0

- Задокументировано в `templates/planning-rules/commits.md`, `templates/planning-rules/README.md`, `AGENTS.md`,
  `openspec/config.yaml`, EN/RU страницах governance и planning-rules и ссылках skill; сгенерированные bootstrap-
  проекты наследуют то же правило через собранный `AGENTS.md` и тесты README/docs. `tests/test_planning_rules.py`
  покрывает формат, все типы, английский императив, маркеры ломающих изменений `!`/`BREAKING CHANGE:`, отсутствие
  секретов, отсутствие переписывания истории, область DevBase/потребляющих/сгенерированных проектов и отсутствие
  новых гейтов commitlint/хуков/проверок/инструментов.
  `python3 -m unittest tests.test_docs_examples tests.test_planning_rules`
  `tests.test_templates_hooks tests.test_offline_project -v`
  завершился с кодом `0`,
  72 теста OK, 17380 ms (34 docs examples, 14 planning rules, 19
  templates/hooks и 5 offline-project тестов). Архивация выполнена 2026-12-20; коммит, push или переписывание
  истории не выполнялись.

### Регрессионные наборы foundation

- `python3 -m unittest tests.test_pack_license tests.test_base_source -v` завершился с кодом `0`, `42 tests in 12.428s`,
  `OK` (12552 ms): 25 тестов license-пака и 17 тестов base-source покрывают офлайн
  уровни политики, SPDX/исключения/неподдерживаемые манифесты fail-closed, происхождение схемы v3, устаревшую v2 и
  обновление, fail-closed закреплённый sync при fingerprint/коммите/drift, явный локальный sync, self-hosted
  `source = "."`, отклонение офлайн manifest-only, checkout CI setup и хуки без fetch. `tests/test_docs_examples.py`
  остаётся зелёным, включая baseline, локализованные ссылки, переключение языков, идентичные fenced-блоки и
  проверки отсутствия секретов.

## Свидетельства изменения remote includes

- Архивное изменение `openspec/changes/archive/2026-12-21-remote-includes/` реализует подключение через GitHub:
  `remote/taskfile.yml` и `remote/lefthook.yml`; корневой `taskfile.yml` потребителя подключает
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` с `flatten: true`, а корневой
  `lefthook.yml` использует `remotes` (`git_url: https://github.com/kisev/devbase.git`, `ref: main`,
  `configs: [remote/lefthook.yml]`). `task dev:setup`, `dev:sync`, `dev:check`, `dev:gates` и `dev:measure`
  разрешают выбранный ref (`main` по умолчанию, теги релизов или полный commit SHA), загружают его во временный
  каталог, если не задан необязательный `DEVBASE_SOURCE`, передают `--devbase <checkout>` с `--remote` и не
  оставляют принадлежащую проекту копию DevBase. Удалённые задачи lefthook проверяют выбранные эффективные
  компоненты через `python3 .devbase/devbase.py component-enabled ...` и пропускают невыбранные компоненты,
  включая `core.lefthook`; хуки остаются офлайн с управляемыми инструментом кэшами удалённых include. Проверки
  плавающего `main` по-прежнему сообщают об изменённых или отсутствующих управляемых файлах и не падают только
  из-за продвижения upstream; явный `task dev:sync` обновляет управляемое содержимое и происхождение. Локальная
  копия DevBase, symlink или путь `source` не требуются; новые пины инструментов и изменения потребляющих
  репозиториев не добавлены.
- До ревью целевой набор `python3 -m unittest tests.test_remote_includes -v` завершился с кодом `0`,
  `Ran 4 tests in 0.858s`, `OK` (1005 ms). Он покрывает задачи удалённого taskfile, ref `main` по умолчанию,
  `DEVBASE_SOURCE`, `--remote` и `USER_WORKING_DIR`, проверки компонентов в удалённом lefthook,
  setup/config/sync/check/component-enabled без локальной копии и поведение проверки плавающего `main` с
  обнаружением изменённых файлов.
- Покрытие фрагментов документации и skill для удалённого подключения остаётся в `tests/test_docs_examples.py`
  (34 теста) и `tests/test_devbase_skill.py` (12 тестов); полный набор и обязательные гейты записаны в таблице
  итоговой проверки выше.

## Закрытие рекомендательной проверки OpenSpec verify

Рекомендательная `openspec-verify-change` (`opsx verify`) выполнена для всех девяти optional-паков до архивации
(сейчас они находятся в `openspec/changes/archive/2026-12-20-*`) после отметки всех задач выполненными. Находки
устранены (включая очистку long-requirement предупреждений OpenSpec, утверждение docs-теста Conventional Commits и
остаточные исправления обратных кавычек в EN/RU документации стеков и длинных строк markdownlint в docs-site),
CRITICAL-находок не осталось; каждое архивное изменение фиксирует закрытие verify в своих материалах. Verify носит
рекомендательный характер и никогда не заменяет тесты, `task fast`, `task pre-push`, `task full`,
`openspec validate --all` или явное разрешение оператора. Коммит, push, тег или переписывание истории не
выполнялись; коммит или push требуют явной команды оператора.

## Безусловные команды pre-push 2026-12-27

Измерено на изменениях рабочего дерева поверх `4c7eee2` (не в коммите), один строго последовательный
прогон: `mise exec -- task pre-push`, затем `mise exec -- task full`. Оба завершились с кодом 0. Каждый
прошёл 499 unittest-тестов (`315.100 s` и `314.887 s` времени unittest) и `openspec validate --all` с 40
элементами. Изолированная локальная Git-проба и регрессии записаны в
`openspec/changes/unconditional-push-commands/verification.md`.

| Команда | Код | Секунды | Тесты |
| --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 329.684 | 499 passed (unittest 315.100 s), 40 OpenSpec items |
| `mise exec -- task full` | 0 | 328.611 | 499 passed (unittest 314.887 s), 40 OpenSpec items |

## Миграция действующих stock-хуков 2026-12-28

Измерено на изменениях рабочего дерева поверх `4d02e47` (не в коммите), один строго последовательный
прогон: `mise exec -- task pre-push`, затем `mise exec -- task full`. Оба завершились с кодом 0. Каждый
прошёл 523 unittest-теста без пропусков (`394.851 s` и `400.787 s` времени unittest) и
`openspec validate --all` с 42 элементами. Точечные изолированные репозиторные пробы, реальные измерения
tmpfs/ext4 и рекомендательная проверка записаны в
`openspec/changes/preserve-active-hook-migration/verification.md`.

| Команда | Код | Секунды | Тесты |
| --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 410 | 523 passed, 0 skipped (unittest 394.851 s), 42 OpenSpec items |
| `mise exec -- task full` | 0 | 416 | 523 passed, 0 skipped (unittest 400.787 s), 42 OpenSpec items |

## Проверка источника обновления 2026-12-28

Измерено на стабильном рабочем дереве поверх `130e52f` (не в коммите), одним строго последовательным прогоном
pre-push, затем full после одобренных адаптаций тестовых фикстур. Первая попытка `mise exec -- task pre-push`
завершилась кодом 201 после 541 unittest-теста (380.429 s): 74 failures и 1 error, потому что непосредственно
затронутые тесты ещё вызывали движок с `sync --remote` или `setup --remote` без проверенных аргументов цели, а
несколько docs/template-проверок ожидали прежние примеры. Причина ограничивалась этими тестовыми и документационными
входами; `remote/taskfile.yml` не менялся. После адаптации дерево прошло оба гейта. Успешный pre-push завершился с
кодом 0 за 456.719 s: 541 тест прошёл (440.171 s unittest), 0 пропусков; `openspec validate --all` прошёл 43
элемента. Последующий full завершился с кодом 0 за 473.004 s: 541 тест прошёл (456.342 s unittest), 0 пропусков,
43 элемента OpenSpec. Проверенная SHA-256 `remote/taskfile.yml` —
`c4648e45fad86457df38d04c22c207519fe1ecd5b414cb307b2541f3fb7ef111`; локальный sync сообщил `No changes`.
Рекомендательная проверка и запись синтетических проб/симуляций находятся в
`openspec/changes/verify-update-source/verification.md`.

| Команда | Код | Секунды | Тесты |
| --- | --- | --- | --- |
| `mise exec -- task pre-push` (первая попытка) | 201 | 395.361 | 541 тест, 74 failures, 1 error (unittest 380.429 s) |
| `mise exec -- task pre-push` | 0 | 456.719 | 541 passed, 0 skipped (unittest 440.171 s), 43 OpenSpec items |
| `mise exec -- task full` | 0 | 473.004 | 541 passed, 0 skipped (unittest 456.342 s), 43 OpenSpec items |

## Проверки лицензий, gofmt и дрейфа mise 2026-12-28

Проверено рабочее дерево поверх `1c92e55` (не коммит) с объединёнными изменениями
`reject-unknown-license-allow`, `propagate-gofmt-failures` и `report-table-mise-drift`. Стандартный локальный sync
обновил только `.devbase/manifest.json`, повторный sync сообщил `No changes`. Первый `mise exec -- task fast`
завершился кодом 201, потому что markdownlint нашёл длинные строки в новых OpenSpec-изменениях, а ruff — литеральную
полноширинную цифру в тесте #8. Строки перенесены, цифра в тесте экранирована без изменения значения, тест #8
перезапущен, после чего `mise exec -- task fast` завершился кодом 0 за 12 s. `mise exec -- openspec validate --all`
завершился кодом 0 с 46 элементами.

Два тяжёлых гейта выполнялись последовательно на одном стабильном дереве без правок между ними:

| Команда | Код | Секунды | Unittest-тесты | Секунды unittest | OpenSpec |
| --- | --- | --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 469 | 547 passed, 0 skipped | 452.783 | 46 passed, 0 failed |
| `mise exec -- task full` | 0 | 466 | 547 passed, 0 skipped | 450.950 | 46 passed, 0 failed |

Оба гейта выполнили все обязательные задачи в компактном порядке: `devbase-check`, `lefthook-validate`, обе
CI-проверки, все docs- и Python-проверки, `dev:check-core-license-policy`, `test` и `openspec-validate`. Все
завершились с кодом 0. Целевые тесты #6 прошли 9 тестов за 4.260 s; связанные тесты документации, шаблонов и skill
прошли 14 тестов за 2.126 s; тест неоднозначных пинов #8 прошёл 1 тест за 0.275 s после исправления экранирования.
Временные Git-коммиты, теги и worktrees возникали только внутри одноразовых тестовых фикстур; во время этих гейтов
в DevBase не было коммита, тега, push, установки хуков или архивации.

## Пакет защиты CI и кеша ссылок Lefthook 2026-12-28

Измерено на рабочем дереве поверх `f45359b` (не коммит), один строго последовательный прогон:
`mise exec -- task pre-push`, затем `mise exec -- task full`. Оба завершились с кодом 0. Каждый прошёл 557
unittest-тестов без пропусков (`426.770 s` и `469.388 s` времени unittest) и `openspec validate --all` с 48
элементами. Проверенная SHA-256 `remote/taskfile.yml` —
`81d805e653629dca47af239ddf7f9608e7150d318d7ad168bef42f70f3a807cd`; стандартный локальный sync сообщил
`No changes`. Целевые проверки CLI, remote includes, composite, изоляции от наследуемого CI, хуков и документации
записаны в `openspec/changes/guard-ci-pair-before-engine/verification.md` и
`openspec/changes/encode-lefthook-ref-cache/verification.md`.

| Команда | Код | Секунды | Тесты |
| --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 451.791 | 557 passed, 0 skipped (unittest 426.770 s), 48 OpenSpec items |
| `mise exec -- task full` | 0 | 485.233 | 557 passed, 0 skipped (unittest 469.388 s), 48 OpenSpec items |

## Следующий шаг

Пилот подключения `vibe` остаётся отдельным OpenSpec-изменением в `vibe`, допускаемым readiness gate во
[Управлении](../explanation/governance.md) и ссылающимся на `base_source`-коммит и `base_fingerprint` DevBase из
синхронизированного манифеста.
