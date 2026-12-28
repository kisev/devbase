# Справочник диагностики

**Язык:** [English](../../en/reference/diagnostics.md) | Русский

`scripts/diagnose.py` реализует зафиксированный контракт JSON v1 `diagnostics` для формата DevBase `0.2.0`. Это
автономная точка входа `python3 -I -B`, использующая только стандартную библиотеку. Она читает только известные файлы
проекта и статический каталог возможностей, без Task, mise, Lefthook, Git, импорта runtime, проектных бинарников,
сети и записи.

## Вызов и контракт кодов выхода

```text
python3 -I -B scripts/diagnose.py --project PATH --request-id ID [--verbose]
```

`--project PATH` должен указывать на существующий каталог. `--request-id ID` обязателен, это непустая строка UTF-8
длиной 1..128 символов без управляющих символов C0 и DEL, возвращаемая без изменений; недопустимый ID даёт `null`.
`--verbose` добавляет только очищенные детали. Неизвестные, отсутствующие, повторяющиеся или не-UTF-8 аргументы дают
`invalid_request` с кодом выхода `2`. Некорректные, отсутствующие или нечитаемые файлы проекта являются доказанными
диагностиками проекта и дают `issues` с кодом `1`; непроверяемые свидетельства дают `unknown` с кодом `1`.
Неожиданные внутренние сбои дают `internal_error` с кодом `2`.

| Код | Статус | Значение |
| --- | --- | --- |
| `0` | `ok` | Нет диагностик, все проверки определены; `complete` должен быть `true`. |
| `1` | `issues` | Есть хотя бы одна доказанная не-unknown диагностика; `complete` равен `false` при unknown-проверке. |
| `1` | `unknown` | Доказанных причин нет, но есть неизвестный/непроверенный факт; `complete` равен `false`. |
| `2` | `invalid_request` | Одна диагностика `INVALID_REQUEST`; все проверки skipped или unknown. |
| `2` | `internal_error` | Одна диагностика `INTERNAL_ERROR`; без частичных деталей с секретами. |

`complete` равен `true` только когда каждая известная проверка имеет определённый результат pass/fail без unknown,
unsafe, unreadable или skipped. Код выхода `0` допустим только для `status = "ok"` и `complete = true`.

## Поля конверта

- `schema_version`: целое число `1`; читатель отклоняет неизвестные major-версии, пропущенные поля и неверные типы.
- `operation`: строка `diagnose`.
- `producer`: строка `devbase-diagnose`.
- `capabilities`: фиксированный массив `["diagnose.known-files", "diagnose.neighbor-compatibility"]`.
- `request_id`: эхо строки ID запроса или `null` при недопустимом ID.
- `scope`: объект с `project` (разрешённый абсолютный путь, сырое значение или `null`), `format` (`0.2.0`) и `verbose`.
- `status`: одно из `ok`, `issues`, `unknown`, `invalid_request`, `internal_error`.
- `complete`: булево значение; см. контракт кодов выхода.
- `data.required`: отсортированные массивы `files`, `components`, `tools`, `checks`; `tools` называет бинарники,
  которые реально вызывают выбранные компоненты (`go.fmt` требует `gofmt`, а не только `go`; присутствие `go` без
  `gofmt` остаётся `TOOL_MISSING`). `checks` может быть пуст, если выбранные компоненты не объявляют профильных
  проверок; не отклоняйте пустой массив только за пустоту.
- `data.requested`: входные `project` и флаг `verbose`, возвращённые из вызова.
- `data.available.files`: `{"path": relative_path, "state": "regular|missing|unreadable|unsafe|invalid|unknown"}`.
- `data.available.tools`: `{"name": tool, "state": "found|missing|unknown"}` только по PATH/метаданным, не запуском.
- `data.checked`: упорядоченные проверки `taskfile`, `config`, `manifest`, `gates`, `tools`, `neighbor`, каждая с
  состоянием `passed|failed|unknown|skipped`; других имён проверок в v1 нет.
- `diagnostics`: массив, отсортированный по порядку phase, затем `code`, затем `fact`. Каждый объект содержит `code`,
  `phase`, `class`, `fact`, `action`, `retryable`, `safe_to_continue` (`allowed`, `scope: none|diagnose`),
  `requires_user` и необязательный очищенный `detail` только с `--verbose`. Фазы: `request`, `project`, `files`,
  `config`, `manifest`, `gates`, `tools`, `neighbor`, `internal`. Классы: `project`, `environment`, `tool`,
  `evidence`, `unknown`.
- Читатель принимает дополнительные неизвестные поля объектов в v1, но отклоняет отсутствующие обязательные поля,
  неверные типы, лишний текст stdout, второй документ, другого производителя, чужой ID или версию. Стабильные коды
  включают основные `TASKFILE_MISSING`, `MANIFEST_INVALID`, `MANIFEST_UNSUPPORTED`, `TOOL_MISSING`,
  `NEIGHBOR_INCOMPATIBLE` и поддерживающие `CONFIG_INVALID`, `MANIFEST_MISSING`, `GATES_INVALID`, `LEFTHOOK_MISSING`,
  `CONFIG_MISSING`, `GATES_MISSING`, `UNSAFE_PATH`, `FILE_UNREADABLE`, `FILE_TOO_LARGE`, `NEIGHBOR_UNKNOWN`,
  `UNKNOWN_FACT`, `INVALID_REQUEST` и `INTERNAL_ERROR`.

## Принятые JSON-примеры

Следующий ответ `ok` принимается с кодом выхода `0` и без диагностик:

```json
{
  "schema_version": 1,
  "operation": "diagnose",
  "producer": "devbase-diagnose",
  "capabilities": ["diagnose.known-files", "diagnose.neighbor-compatibility"],
  "request_id": "req-accept-001",
  "scope": {"project": "/workspace/example-project", "format": "0.2.0", "verbose": false},
  "status": "ok",
  "complete": true,
  "data": {
    "required": {
      "files": [".devbase/config.toml", ".devbase/gates.toml", ".devbase/manifest.json", "lefthook.yml", "taskfile.yml"],
      "components": ["core.editorconfig", "core.license", "core.sync", "core.taskfile", "go.fmt"],
      "tools": ["gofmt", "task"],
      "checks": ["core.sync-check", "go.gofmt"]
    },
    "requested": {"project": "/workspace/example-project", "verbose": false},
    "available": {
      "files": [
        {"path": ".devbase/config.toml", "state": "regular"},
        {"path": ".devbase/gates.toml", "state": "regular"},
        {"path": ".devbase/manifest.json", "state": "regular"},
        {"path": "lefthook.yml", "state": "regular"},
        {"path": "taskfile.yml", "state": "regular"}
      ],
      "tools": [
        {"name": "gofmt", "state": "found"},
        {"name": "task", "state": "found"}
      ]
    },
    "checked": [
      {"name": "taskfile", "state": "passed"},
      {"name": "config", "state": "passed"},
      {"name": "manifest", "state": "passed"},
      {"name": "gates", "state": "passed"},
      {"name": "tools", "state": "passed"},
      {"name": "neighbor", "state": "passed"}
    ]
  },
  "diagnostics": []
}
```

Следующий подробный ответ `issues` принимается с кодом выхода `1`; в нём один доказанный отсутствующий `gofmt`
при наличии `go` и все проверки определены:

```json
{
  "schema_version": 1,
  "operation": "diagnose",
  "producer": "devbase-diagnose",
  "capabilities": ["diagnose.known-files", "diagnose.neighbor-compatibility"],
  "request_id": "req-accept-002",
  "scope": {"project": "/workspace/example-project", "format": "0.2.0", "verbose": true},
  "status": "issues",
  "complete": true,
  "data": {
    "required": {
      "files": [".devbase/config.toml", ".devbase/gates.toml", ".devbase/manifest.json", "lefthook.yml", "taskfile.yml"],
      "components": ["core.editorconfig", "core.license", "core.sync", "core.taskfile", "go.fmt"],
      "tools": ["gofmt", "task"],
      "checks": ["core.sync-check", "go.gofmt"]
    },
    "requested": {"project": "/workspace/example-project", "verbose": true},
    "available": {
      "files": [
        {"path": ".devbase/config.toml", "state": "regular"},
        {"path": ".devbase/gates.toml", "state": "regular"},
        {"path": ".devbase/manifest.json", "state": "regular"},
        {"path": "lefthook.yml", "state": "regular"},
        {"path": "taskfile.yml", "state": "regular"}
      ],
      "tools": [
        {"name": "gofmt", "state": "missing"},
        {"name": "task", "state": "found"}
      ]
    },
    "checked": [
      {"name": "taskfile", "state": "passed"},
      {"name": "config", "state": "passed"},
      {"name": "manifest", "state": "passed"},
      {"name": "gates", "state": "passed"},
      {"name": "tools", "state": "failed"},
      {"name": "neighbor", "state": "passed"}
    ]
  },
  "diagnostics": [
    {
      "code": "TOOL_MISSING",
      "phase": "tools",
      "class": "tool",
      "fact": "tool:gofmt:missing",
      "action": "make gofmt available on PATH without executing it during diagnosis",
      "retryable": false,
      "safe_to_continue": {"allowed": true, "scope": "diagnose"},
      "requires_user": true,
      "detail": "sanitized fact tool:gofmt:missing; no execution or write attempted"
    }
  ]
}
```

## Границы unknown и совместимость соседей

`NEIGHBOR_INCOMPATIBLE` требует реального зарегистрированного связанного рабочего дерева внутри доверенного корня
проекта, проверенной взаимной связи `.git`/gitdir и простых прямых Git-конфигов (без include, includeIf и
неподдерживаемого синтаксиса/значений), доказывающих действующий `core.hooksPath` хотя бы одного зарегистрированного
дерева, отличный от ожидаемого общего пути `<common>/hooks`, включая относительный путь с разным разрешением в
деревьях. Различие байтов в `taskfile.yml`, `lefthook.yml`, `.devbase/manifest.json` и `.devbase/config.toml`,
личная конфигурация, невыполненные группы Lefthook, лишние обёртки, общий индекс, внешние пути, символические ссылки,
неподдерживаемые конструкции конфига или непрозрачные метаданные не доказывают конфликт и дают `NEIGHBOR_UNKNOWN`
или `UNKNOWN_FACT`. Корректный набор метаданных одного дерева без соседа и доказанного конфликта может пройти
проверку соседей; зарегистрированный сосед без доказанного конфликта остаётся unknown. Безопасные метаданные
читаются только внутри разрешённого корня проекта; любой путь `.git` наружу или с неподдерживаемыми конструкциями
непрозрачен и не читается за пределами корня. Сырое содержимое файлов, значения окружения, фрагменты парсера, секреты
и repr исключений никогда не появляются в JSON, подробных деталях или stderr. `action` и `safe_to_continue` носят
только рекомендательный характер и никогда не разрешают запуск Task или инструментов.
