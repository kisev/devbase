# Создание сайта документации

**Язык:** [English](../../en/how-to/bootstrap-docs-site.md) | Русский

Шаблон `docs-site` выбирает `core`, `docs` и `ci` в корневом Taskfile и создаёт
двуязычный сайт на VitePress 1.6.4. Используйте чистую проверенную копию DevBase на публичном
коммите. Генератор работает офлайн. Проект сохраняет коммит и контрольную сумму include в Git.

```bash
python3 scripts/bootstrap.py render docs-site \
  --project example-docs \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-docs
```

Проверьте проект, хуки, правообладателя и год. Активируйте mise и подготовьте закреплённые версии
Node LTS 26.15.1 и зависимостей npm через поставляемый `package-lock.json`. Первичный запуск
setup добавляет недостающие настройки и устанавливает prek без постоянной локальной копии DevBase.

```bash
cd ../example-docs
git init
mise install
task dev:setup
npm ci
task --offline dev:check
task --offline fast
task --offline full
```

Уровень `fast` проверяет настройки, хуки, документацию и файлы CI.
`pre-push` и `full` добавляют статическую сборку сайта и рекомендательный аудит лицензий.
Перед [обновлением шаблонов](update-base.md) выполните предпросмотр `task dev:sync -- --dry-run`,
а затем проверьте результат через Git.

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
(компонент `ci.github`). Изменения локальных сценариев и действий проверяйте через Git.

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
