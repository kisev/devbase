# Установка инструментов

**Язык:** [English](../../en/how-to/install-toolchain.md) | Русский

Сначала установите Git и mise. В стартовых проектах есть `mise.toml`. Для существующего проекта
проверьте выбранные инструменты в `core/tools.toml` закреплённой версии и добавьте их версии в
`[tools]` своего проекта. Этот пример подходит для [Ruff со стандартными хуками и аудитом](../tutorials/getting-started.md).

```toml
[tools]
task = "3.55.0"
python = "3.15.3"
"aqua:j178/prek" = "0.6.2"
gitleaks = "8.30.1"
ruff = "0.17.8"
trivy = "0.77.0"
"aqua:jqlang/jq" = "1.8.2"
```

Проверьте локальную конфигурацию mise и подтвердите доверие к ней перед установкой.
Проверьте запуск инструментов в чистом окружении.

```bash
mise install
mise exec -- task --version
mise exec -- python3 --version
mise exec -- prek --version
mise exec -- gitleaks version
mise exec -- ruff --version
mise exec -- trivy --version
mise exec -- jq --version
```

Активируйте mise, чтобы Task и хуки Git использовали установленные программы. Для каждой новой
или сохранённой версии подтвердите разрешительную лицензию, точный источник и успешную чистую
установку. Запишите команды, коды возврата и время в [результаты проверок](../reference/baseline.md).
`dev:check` сообщает о расхождении версий без изменения настроек. Отсутствие инструментов аудита
приводит к предупреждениям о неполном охвате.

В DevBase и стартовом проекте Python подготовьте uv и запустите `uv sync --locked` до ty и pytest.
Файл блокировки определяет версии pytest и pytest-xdist. Для других проектов доступна отдельная
версия pytest. См. [инструменты](../reference/toolchain.md) и [требования стеков](../reference/stacks.md).
