# Подготовка сайта документации

**Язык:** [English](../../en/how-to/bootstrap-docs-site.md) | Русский

Шаблон начальной загрузки `docs-site` рендерит статический двуязычный сайт документации VitePress с общим скелетом
DevBase, выбранными профилями `core`, `docs` и `ci` и составленными правилами `AGENTS.md`. Рендеринг, sync и
проверки работают офлайн; сайт использует Node LTS `22.24.0` с `npm` и VitePress `1.6.4`.

## Рендеринг шаблона

Из локальной копии DevBase отрендерите шаблон в новый каталог проекта. Подставляются только поддерживаемые
плейсхолдеры (`@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` и `@@DEVBASE_SOURCE@@`); суффиксы
`.tmpl` удаляются, а существующие файлы никогда не перезаписываются без `--force`:

```bash
python3 scripts/bootstrap.py render docs-site \
  --project example-docs \
  --holder "Example Organization" \
  --year 2026 \
  --devbase-source ../devbase \
  --output ../example-docs
```

Отрендеренный проект содержит проектные файлы скелета, конфигурацию VitePress и двуязычную документацию в `docs/en/`
и `docs/ru/`, а также составленный `AGENTS.md` с правилами core и docs-site. `package.json` закрепляет `vitepress`
ровно `1.6.4` и фиксирует `package-lock.json` для `npm`. Bun не используется по умолчанию и остаётся
необязательным/устанавливаемым только пользователем: его метаданные — `NOASSERTION` со статически слинкованными
компонентами LGPL, поэтому `bun.lock` и `bun.lockb` остаются неподдерживаемыми и падают fail-closed в политике
лицензий.

## Установка и проверка

Выполните начальную явную локальную синхронизацию один раз CLI из исходной копии DevBase, синхронизируйте
управляемые файлы DevBase, установите закреплённые зависимости через `npm ci` и запустите локальные проверки. DevBase
sync и хуки работают офлайн; `npm ci` ставит пакеты из реестра npm, после чего `npm run docs:build` работает офлайн:

```bash
cd ../example-docs
python3 ../devbase/scripts/devbase.py sync --project .
task dev:sync
npm ci
task dev:check
task fast
```

`task dev:sync` материализует управляемые docs-проверки, license pack и GitHub Actions workflows профиля `ci` из
локального источника DevBase. `task dev:check` проверяет управляемые файлы, отпечаток содержимого и гейты;
`task fast` запускает проверку дрейфа DevBase (`task dev:check`), валидацию хуков, lint/format документации и
проверки CI workflow. Перед merge выполните `task pre-push` и `task full`; `full` включает все выбранные проверки,
статическую сборку `test` и `core.license-policy`. Пересоберите статический вывод в `docs/.vitepress/dist/` командой
`npm run docs:build`.

## Редактирование двуязычных страниц

Сохраняйте структуру Diátaxis в обеих локалях: `tutorials/`, `how-to/`, `reference/` и `explanation/` в `docs/en/` и
`docs/ru/`. Каждой странице нужна парная страница в другой локали и относительная ссылка переключения языка.
Обновляйте `docs/index.md` (выбор языка), `docs/en/index.md` и `docs/ru/index.md` при добавлении страниц. Маршруты
VitePress используют `index.md`; существующие деревья с `README.md` в качестве индекса нужно переименовать в
`index.md` и обновить ссылки, потому что ссылки на `README.md` не переписываются автоматически.

Синхронизируйте локализованные nav, sidebar, подписи outline/footer и переводы локального поиска
(`provider: 'local'`) в `docs/.vitepress/config.ts`. Не добавляйте обход `ignoreDeadLinks` или удалённый поисковый
провайдер. Base path берётся из `VITEPRESS_BASE`, затем `DOCS_BASE`, по умолчанию `/devbase/`, с нормализацией
начального и конечного слешей.

## Сборка и предпросмотр

```bash
npm run docs:build
npm run docs:preview
npm run docs:llms
```

`docs:build` пишет статический HTML, ассеты и индексы локального поиска в `docs/.vitepress/dist/` без требования
серверного runtime. `docs:preview` и `docs:dev` — только локальные серверы разработки; VitePress `1.6.4` разрешает
предупреждения разработки в Vite 5 и esbuild 0.21, поэтому не открывайте их недоверенным сетям. `npm run docs:llms` —
необязательный, офлайновый и неблокирующий помощник: `scripts/generate-llms.mjs` пишет `llms.txt` и
`llms-full.txt` в `docs/.vitepress/dist/` без доступа к сети и не входит в `fast`, `pre-push`, `full` или
CI-публикацию.

## Настройка GitHub Pages

В настройках репозитория выберите GitHub Actions источником Pages. Сохраняйте проектный вызыватель
`.github/workflows/docs.yml`; он запускается при push в `main` и `workflow_dispatch` и вызывает управляемый
переиспользуемый workflow `.github/workflows/devbase-docs-site.yml` из выбранного профиля `ci` (компонент
`ci.github`). Не редактируйте управляемые workflow и действия вручную. Выдавайте минимальные разрешения: задача
вызывателя `contents: read`, `pages: write`, `id-token: write`; управляемая сборка `contents: read`, `pages: read`;
публикация `pages: write`, `id-token: write` в окружении `github-pages`. Закрепляйте сторонние действия и ссылки на
workflow/действия DevBase на неизменяемых полных commit SHA и сохраняйте обязательные проверки. Для собственного
домена или пользовательского сайта задайте base path явно:

```bash
DOCS_BASE=/ npm run docs:build
```

Управляемый workflow задаёт `VITEPRESS_BASE` из `actions/configure-pages`, запускает `npm ci` и
`npm run docs:build`, загружает `docs/.vitepress/dist` и возвращает `page_url`. `core.license-policy` остаётся
авторитетным только в `pre-push`/`full` (не в `fast`) для зафиксированного npm lockfile; никогда не записывайте
секреты в документацию, fixtures, конфигурацию или логи.
