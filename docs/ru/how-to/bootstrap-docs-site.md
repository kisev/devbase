# Подготовка сайта документации

**Язык:** [English](../../en/how-to/bootstrap-docs-site.md) | Русский

Шаблон начальной загрузки `docs-site` рендерит статический двуязычный сайт документации VitePress с общим скелетом
DevBase.

Он выбирает профили `core`, `docs` и `ci` и составляет правила `AGENTS.md`. Рендеринг работает офлайн. Сгенерированный
проект использует удалённые include из GitHub, а `task dev:setup` временно получает выбранный ref без локальной копии
DevBase.

Сайт использует Node LTS `26.15.1` с `npm` и VitePress `1.6.4`.

## Рендеринг шаблона

Из локальной копии DevBase отрендерите шаблон в новый каталог проекта. Рендерер подставляет поддерживаемые
плейсхолдеры (`@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` и устаревший вход `@@DEVBASE_SOURCE@@`).
Он удаляет суффиксы `.tmpl` и никогда не перезаписывает существующие файлы без `--force`:

```bash
python3 scripts/bootstrap.py render docs-site \
  --project example-docs \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-docs
```

Отрендеренный проект содержит:

- проектные файлы скелета;
- конфигурацию VitePress;
- двуязычную документацию в `docs/en/` и `docs/ru/`;
- составленный `AGENTS.md` с правилами core и docs-site.

Сгенерированный `taskfile.yml` включает
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` с `flatten: true`. Запускайте `task dev:setup`
без локальной копии DevBase. Первая синхронизация создаёт `.pre-commit-config.yaml` для prek.

`package.json` закрепляет `vitepress` ровно `1.6.4` и фиксирует `package-lock.json` для `npm`.

Bun не используется по умолчанию. Он остаётся необязательным и устанавливается только пользователем. Его метаданные —
`NOASSERTION` со статически слинкованными компонентами LGPL. Аудит предупреждает об отсутствии поддержки
`bun.lock` и `bun.lockb` без блокировки сборки.

## Установка и проверка

Запустите `task dev:setup`, чтобы временно получить выбранный ref DevBase и синхронизировать управляемые файлы. Ему
не нужны локальная копия DevBase, символическая ссылка или путь `source`.

Просмотрите и примените последующие sync, установите закреплённые зависимости через `npm ci` и запустите локальные
проверки. Команды движка и хуки работают офлайн с локальной конфигурацией. `npm ci` ставит пакеты из реестра npm,
после чего `npm run docs:build` работает офлайн:

```bash
cd ../example-docs
task dev:setup -- --target-commit <full-sha>
task dev:sync -- --dry-run
task dev:sync
npm ci
task dev:check
task fast
```

`task dev:sync` материализует управляемые docs-проверки, license pack и GitHub Actions workflows профиля `ci` из
выбранного ref DevBase, полученного временно.

`task dev:check` проверяет управляемые файлы, отпечаток содержимого и гейты.

`task fast` запускает проверку дрейфа DevBase (`task dev:check`), валидацию хуков, lint/format документации и проверки
CI workflow.

Перед merge выполните `task pre-push` и `task full`. `full` включает все выбранные проверки, статическую сборку `test`
и `core.license-policy`.

Пересоберите статический вывод в `docs/.vitepress/dist/` командой `npm run docs:build`.

## Редактирование двуязычных страниц

Сохраняйте структуру Diátaxis в обеих локалях. Используйте `tutorials/`, `how-to/`, `reference/` и `explanation/` в
`docs/en/` и `docs/ru/`.

Каждой странице нужна парная страница в другой локали и относительная ссылка переключения языка. Обновляйте
`docs/index.md` (выбор языка), `docs/en/index.md` и `docs/ru/index.md` при добавлении страниц.

Маршруты VitePress используют `index.md`. Существующие деревья с `README.md` в качестве индекса нужно переименовать в
`index.md` и обновить ссылки, потому что ссылки на `README.md` не переписываются автоматически.

Синхронизируйте локализованные nav, sidebar, подписи outline/footer и переводы локального поиска
(`provider: 'local'`) в `docs/.vitepress/config.ts`. Не добавляйте обход `ignoreDeadLinks` или удалённый поисковый
провайдер.

Base path берётся из `VITEPRESS_BASE`, затем `DOCS_BASE`, по умолчанию `/devbase/`. Начальный и конечный слеши
нормализуются.

## Сборка и предпросмотр

```bash
npm run docs:build
npm run docs:preview
npm run docs:llms
```

`docs:build` пишет статический HTML, ассеты и индексы локального поиска в `docs/.vitepress/dist/` без требования
серверного runtime.

`docs:preview` и `docs:dev` — только локальные серверы разработки. VitePress `1.6.4` разрешает предупреждения
разработки в Vite 5 и esbuild 0.21. Не открывайте их недоверенным сетям.

`npm run docs:llms` — необязательный, офлайн-помощник, который не блокирует проверки. `scripts/generate-llms.mjs`
пишет `llms.txt` и `llms-full.txt` в `docs/.vitepress/dist/` без доступа к сети. Он не входит в `fast`, `pre-push`,
`full` или CI-публикацию.

## Настройка GitHub Pages

В настройках репозитория выберите GitHub Actions источником Pages.

Сохраняйте проектный вызыватель `.github/workflows/docs.yml`. Он запускается при push в `main` и `workflow_dispatch`.
Он вызывает управляемый переиспользуемый workflow `.github/workflows/devbase-docs-site.yml` из выбранного профиля `ci`
(компонент `ci.github`). Не редактируйте управляемые workflow и действия вручную.

Выдавайте минимальные разрешения:

- задача вызывателя: `contents: read`, `pages: write`, `id-token: write`;
- управляемая сборка: `contents: read`, `pages: read`;
- публикация: `pages: write`, `id-token: write` в окружении `github-pages`.

Закрепляйте сторонние действия и ссылки на workflow/действия DevBase на неизменяемых полных commit SHA. Сохраняйте
обязательные проверки.

Для собственного домена или пользовательского сайта задайте base path явно:

```bash
DOCS_BASE=/ npm run docs:build
```

Управляемый workflow задаёт `VITEPRESS_BASE` из `actions/configure-pages`. Он запускает `npm ci` и
`npm run docs:build`, загружает `docs/.vitepress/dist` и возвращает `page_url`.

Справочный аудит `core.license-policy` запускается только в `pre-push` и `full`, вне `fast`. Неполные данные npm
или лицензионные предупреждения не блокируют публикацию. Проверки сборки остаются обязательными.
Не записывайте секреты в документацию, фикстуры, конфигурацию или журналы.
