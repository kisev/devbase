# Профиль безопасности и проверки

**Язык:** [English](../../en/reference/security.md) | Русский

Необязательный профиль `security` — аддитивный пресет с явным подключением над двумя компонентами только с
проверками, `security.secrets` и `security.vulnerabilities`, в централизованном каталоге компонентов. Он не входит в
`core` и никогда не выбирается проектом только с `core`: dogfooding DevBase хранит `profiles = ["core", "ci"]` без
security-компонентов и не получает security-задач в `fast`, `pre-push` или `full`. Выберите профиль через
`profiles = ["core", "security"]` или отдельные компоненты через `components = ["security.secrets"]`; пресет
`security` эквивалентен явному выбору обоих компонентов. Метаданные профиля/компонентов живут в `scripts/devbase.py`,
`stacks/security/checks.toml` и `core/tools.toml`; декларативного `profile.toml` или фрагмента компонента нет.

Security-компоненты только с проверками: они не материализуют управляемый шаблон или другой артефакт, декларативный
манифест или фрагмент хука и не добавляют дублирующий хук секретов. `profiles` перечисляет `core`, `docs`, `shell`,
`python`, `rust`, `node`, `typescript`, `go`, `ci` и необязательный профиль `security`.

## Явное подключение

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = []
```

`profiles = ["core", "security"]` выбирает `security.secrets` и `security.vulnerabilities`; `profiles = ["core"]`
плюс `components = ["security.secrets"]` выбирает только сканирование секретов. Все остальные выбранные компоненты,
включая `core.license`, `core.license-policy` и любые компоненты `ci.*`, остаются без изменений.

## Проверки, задачи и уровни

| Компонент | ID проверки / ключ | Сгенерированная задача | Пин инструмента | Команда | Уровни | Хук |
| --- | --- | --- | --- | --- | --- | --- |
| `security.secrets` | `secrets` / `security.secrets` | `dev:check-security-secrets` | `gitleaks = "8.30.1"` (MIT) | `gitleaks dir . --redact --no-banner --exit-code 1` | только `full` | нет |
| `security.vulnerabilities` | `vulnerabilities` / `security.vulnerabilities` | `dev:check-security-vulnerabilities` | `trivy = "0.77.0"` (Apache-2.0) | `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .` | только `full` | нет |

Обе проверки только для `full`: они отсутствуют в `fast` и `pre-push` и не имеют хука `pre-commit`. `sync` рендерит
только проверки выбранных компонентов как задачи `dev:check-<profile>-<id>` в `.devbase/taskfile.yml`; при выборе
security-компонентов создаются точные задачи `dev:check-security-secrets` и
`dev:check-security-vulnerabilities`, а `[profile_checks]` должен сопоставить ключ проверки каждого выбранного
компонента с его задачей в `full`:

```toml
full = [
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-security-secrets",
  "dev:check-security-vulnerabilities",
]

[profile_checks]
"core.sync-check" = "devbase-check"
"core.lefthook-validate" = "lefthook-validate"
"core.license-policy" = "dev:check-core-license-policy"
"security.secrets" = "dev:check-security-secrets"
"security.vulnerabilities" = "dev:check-security-vulnerabilities"
```

Валидация гейтов проверяет только проверки выбранных компонентов и падает ненулевым кодом, называя недостающий ключ
`security.secrets` или `security.vulnerabilities` либо сопоставленную задачу, отсутствующую в `full`. Сопоставленные
задачи должны присутствовать в гейте merge `full` и не должны помещаться в `fast` или `pre-push`.

## Исключения

```toml
[devbase]
profiles = ["core", "security"]
exclude_components = ["security.secrets"]
```

Исключение security-компонента через `exclude_components` удаляет только его сгенерированную задачу, компонент
манифеста и требование гейта. Другой security-компонент остаётся выбранным и обязательным, а выбранные проверки core и
политики лицензий остаются сопоставленными и обязательными. Выбор, исключение или сбой security-компонента никогда не
удаляет и не обходит `core.license-policy`, когда он выбран.

## Сканирование секретов и редактирование

`security.secrets` запускает `gitleaks dir . --redact --no-banner --exit-code 1`. `--redact` обязателен:
совпавшие значения секретов никогда не должны печататься в вывод команд, логи, fixtures, примеры, документацию или
коммиты. `--no-banner` сохраняет детерминированный вывод, а `--exit-code 1` делает любую находку провалом проверки.
Не отключайте редактирование и не публикуйте сырые находки; файлы fixtures и тесты используют только не-секретные
синтетические маркеры или переменные окружения, никогда не литералы, похожие на секреты, или учётные данные.
Существующий staged-хук `secret-scan` в `core.lefthook` (`gitleaks protect --staged --redact --no-banner`)
остаётся единственным хуком секретов; `security.secrets` и `security.vulnerabilities` не добавляют фрагмент хука или
дублирующий хук безопасности. `gitleaks = "8.30.1"` — существующий канонический пин; новые пины не добавляются и не
меняются.

## Офлайн-сканирование уязвимостей

`security.vulnerabilities` запускает
`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`.
`--scanners vuln` ограничивает сканирование уязвимостями зависимостей, а `--offline-scan`, `--skip-db-update`,
`--skip-check-update` и `--skip-version-check` предотвращают любую сетевую загрузку; `--exit-code 1` падает при
находках. Ни хук, ни задача, ни unit-fixture не загружают базу.

Заполненный кэш базы уязвимостей Trivy — явное офлайн-предусловие, подготавливаемое на отдельном онлайн-шаге
настройки, пока окружение имеет доступ к сети. Например, с явным каталогом кэша:

```bash
export TRIVY_CACHE_DIR="$PWD/.cache/trivy"
trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .
```

Проверка во время выполнения переиспользует этот заполненный кэш через `TRIVY_CACHE_DIR`, путь кэша Trivy по
умолчанию или CI cache mount и никогда не загружает его внутри проверки. С `--skip-db-update` при отсутствующем или
недоступном кэше Trivy завершается ненулевым кодом с ошибкой базы/кэша; проверка падает fail-closed и никогда не
должна оборачиваться или ослабляться до сообщения о чистом сканировании. Отсутствующая база никогда не является
успехом.

## Граница политики лицензий

`packs/licenses/` и `core.license-policy` остаются авторитетными и не меняются этим профилем. Security-компоненты не
запускают сканирование лицензий (`--scanners license` запрещён), не вызывают license pack, не добавляют правила,
уровни, переопределения или исключения лицензий и не заменяют и не ослабляют `core.license-policy`. Выбор,
исключение или сбой security-компонента никогда не удаляет и не обходит `core.license-policy`, когда он выбран; его
сопоставление в `pre-push`/`full` и правило без хука остаются обязательными.

Trivy `0.77.0` — единственный пин сканера, переиспользуемый для двух раздельных целей: license pack сохраняет свою
семантику, включая инвентарь Node `package-lock.json`, а `security.vulnerabilities` использует Trivy только с
`--scanners vuln` для сканирования уязвимостей. Grant/Syft, экосистемные сканеры или дополнительный пин инструмента не
добавляются; `gitleaks = "8.30.1"` и `trivy = "0.77.0"`, а также пины `mise.toml` не меняются, а `core/tools.toml`
лишь сопоставляет `profile_tools.security = ["gitleaks", "trivy"]`.

## Границы интеграции с CI и стеками

Файлы CI workflow, composite setup actions, линтеры workflow и оркестрация подготовки кэша принадлежат `ci-pack`, а
не этому профилю. Сам профиль security не материализует CI workflow и не содержит core-workflow; никакой security
workflow не является частью `core` или профиля security. Security-этап `ci-pack` — граница интеграции, которая
использует те же необязательные security-задачи (`dev:check-security-secrets` с gitleaks `8.30.1` и
`dev:check-security-vulnerabilities` с Trivy `0.77.0`), команды и пины, подготавливает кэш Trivy на отдельном
онлайн-шаге настройки перед офлайн-сканированием, сохраняет редактирование вывода секретов и никогда не заменяет и не
дублирует `core.license-policy`. При выборе CI-интеграции через `ci.github` управляемый workflow
`devbase-security.yml` реализует эту границу и падает fail-closed, когда необязательные задачи профиля security
отсутствуют. См. [Справочник CI](ci.md) и [Настройку CI](../how-to/configure-ci.md).

Стековые проверки и рекомендации безопасности, например стековое сканирование уязвимостей, принадлежат
`stack-expansion`; этот профиль не добавляет стековых компонентов безопасности, пинов сканеров, проверок, хуков,
шаблонов или рекомендаций.

## Инструменты и dogfooding

`core/tools.toml` сопоставляет `profile_tools.security = ["gitleaks", "trivy"]`, используя существующие пины
`gitleaks = "8.30.1"` и `trivy = "0.77.0"`. Сам DevBase не выбирает профиль security и хранит
`profiles = ["core", "ci"]`; проекты только с core не видят security-проверок, артефактов, хуков или требований
гейтов. См. [Компоненты](components.md), [Конфигурацию](config.md), [Гейты](gates.md), [Инструменты](toolchain.md),
[Политику лицензий](license-policy.md) и [Справочник CI](ci.md).
