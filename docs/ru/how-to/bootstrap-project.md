# Создание проекта из шаблона

**Язык:** [English](../../en/how-to/bootstrap-project.md) | Русский

Начните в корне чистой проверенной копии DevBase. Выберите коммит, доступный в публичном репозитории.
Генератор на стандартной библиотеке Python 3.12+ работает офлайн и записывает в созданный Taskfile
этот коммит и SHA-256 файла `remote/taskfile.yml`. При отличии загрузчика от HEAD генерация
останавливается. Новому проекту постоянная локальная копия DevBase не нужна.

```bash
python3 scripts/bootstrap.py list
```

Выберите `python`, `typescript`, `rust`, `go`, `tauri-rust-gui` или [docs-site](bootstrap-docs-site.md).
Используйте новый каталог. Существующие файлы защищены. Явный `--force` заменяет только файлы,
предусмотренные шаблоном.

## Стартовый проект Python

```bash
python3 scripts/bootstrap.py render python \
  --project example-python \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-python
```

Проверьте `taskfile.yml`, `mise.toml`, выбранные хуки, вызовы в `.github/workflows/ci.yml`
и собранный `AGENTS.md`. Проекты наследуют Conventional Commits 1.0.0 и двуязычные журналы изменений.
После проверки и подтверждения доверия к настройкам проекта активируйте mise и подготовьте окружение.

```bash
cd ../example-python
git init
mise install
uv sync --locked
task dev:setup
task --offline dev:check
task --offline fast
task --offline test
```

Из файла блокировки устанавливаются pytest и pytest-xdist для проверки типов и тестов офлайн.
Для последовательной отладки запустите `uv run --locked --offline pytest -n 0`.
Каждый из двух длинных уровней запускает тесты один раз. Перед слиянием обязателен `task --offline full`.
Рекомендательный отчёт о лицензиях выполняется только в `pre-push` и `full`.
Последующие [обновления шаблонов](update-base.md) проверяйте через Git.

## Графическое приложение на Tauri 2 и Rust

Выполните следующую команду из проверенной копии DevBase. Стандартный шаблон графического приложения
на Rust выбирает `DEVBASE_PROFILES: [core, ci, rust, typescript]` и объединяет общие правила для агентов
с правилами Rust через `.bootstrap.toml`. Интерфейс использует TypeScript и Vite. Electron отсутствует.
Rune пока рассматривается на будущее.

```bash
python3 scripts/bootstrap.py render tauri-rust-gui \
  --project example-tauri \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-tauri
```

```bash
cd ../example-tauri
git init
mise install
task dev:setup
npm ci
task --offline dev:check
task --offline fast
```

Проект закрепляет Node LTS `26.15.1` и использует npm с `package-lock.json`. Проверьте правообладателя и
год в `DEVBASE_LICENSE`. Подготовьте зависимости платформы, создайте значки командой
`npm run tauri -- icon path/to/app-icon.png` из собственного квадратного PNG и проверьте `Cargo.lock`
до тестов и сборок Rust. В шаблоне нет временных двоичных значков.

```bash
npm run tauri -- dev
npm run tauri -- build
```

Настройки приложения используют `http://127.0.0.1:1420` и `../dist`. Выдавайте главному окну только
нужные разрешения. Ключи подписи храните в переменных окружения или хранилище секретов CI.
Никогда не печатайте и не коммитьте ключи. Выполните обязательные проверки, включая `full`
с обоими линтерами CI, проверками Rust, TypeScript и `cargo deny --offline check bans sources`.
См. [описание стеков](../reference/stacks.md) и [параметры генератора](../reference/bootstrap.md).
