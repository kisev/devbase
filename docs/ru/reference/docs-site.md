# Справочник по шаблону docs-site

**Язык:** [English](../../en/reference/docs-site.md) | Русский

Шаблон начальной загрузки `docs-site` предоставляет статический двуязычный сайт документации VitePress `1.6.4`,
рендеримый через `scripts/bootstrap.py` с общим скелетом DevBase. Отрендеренный проект хранит собственные контент,
конфигурацию и файлы пакета, а DevBase sync управляет артефактами выбранных профилей.

## Структура шаблона

Исходники шаблона находятся в `templates/bootstrap/docs-site/` и используют только плейсхолдеры `@@PROJECT_NAME@@`,
`@@COPYRIGHT_HOLDER@@` и `@@COPYRIGHT_YEAR@@` (рендерер также принимает устаревшую подстановку `@@DEVBASE_SOURCE@@`, но
сгенерированные проекты подключают DevBase через удалённые include и не хранят локальный источник):

- `.gitignore`, `README.md.tmpl`, `package.json.tmpl`, `package-lock.json.tmpl`, `mise.toml.tmpl`, `taskfile.yml.tmpl`
- `.devbase/config.toml.tmpl` и `.devbase/gates.toml.tmpl`
- `.github/workflows/docs.yml.tmpl` (проектный вызыватель Pages)
- `docs/index.md.tmpl`, `docs/.vitepress/config.ts.tmpl` и `docs/en/**`, `docs/ru/**`
- `scripts/generate-llms.mjs.tmpl` (необязательный помощник)

Шаблон не содержит `AGENTS.md`; рендерер составляет `AGENTS.md` из `templates/agents/core.md` и
`templates/agents/docs-site.md` после удаления суффиксов `.tmpl` и подстановки плейсхолдеров. Неизвестные плейсхолдеры
и неразрешённые токены падают fail-closed без записи вывода.

## Runtime и пины

- Node LTS `26.15.1` с `npm` и зафиксированным `package-lock.json` (`lockfileVersion` 3) — runtime и менеджер пакетов
  по умолчанию.
- `package.json` закрепляет `vitepress` ровно `1.6.4`; `mise.toml` зеркалирует `node = "26.15.1"` и
  `"npm:vitepress" = "1.6.4"` как проектные пины toolchain.
- Bun необязателен и устанавливается только пользователем, не являясь значением по умолчанию: GitHub сообщает
  `NOASSERTION` и статически слинкованные компоненты LGPL вне permissive-only правила. Не добавляйте пин или lockfile
  Bun; `bun.lock` и `bun.lockb` остаются неподдерживаемыми и падают fail-closed в `core.license-policy`. Ядро DevBase
  не закрепляет ни VitePress, ни Bun.
- Fumadocs, Docusaurus и Electron отклонены и не поставляются; VitePress — статический Markdown-фреймворк без
  требования серверного runtime.
- VitePress `1.6.4` разрешает Vite 5 и esbuild 0.21 с предупреждениями по dev/preview-серверу, о которых сообщает
  `npm audit` (число уровней зависит от снимка базы advisories). Считайте вывод `docs:build` production-артефактом и
  держите `docs:dev`/`docs:preview` локально.

## Конфигурация VitePress

`docs/.vitepress/config.ts` определяет:

- локали `en` (`label: 'English'`, `lang: 'en-US'`, `link: '/en/'`) и `ru` (`label: 'Русский'`, `lang: 'ru-RU'`,
  `link: '/ru/'`);
- локализованные nav, sidebar, `outline`, `docFooter` и подписи footer для `tutorials`, `how-to`, `reference` и
  `explanation`;
- локальный поиск с `provider: 'local'` и переводами на английский/русский, без удалённого поискового сервиса;
- приоритет base path: `VITEPRESS_BASE` (GitHub Pages `actions/configure-pages`), затем `DOCS_BASE`, по умолчанию
  `/devbase/`, с нормализацией начального и конечного слешей;
- строки copyright в футере используют строковые литералы TypeScript в двойных кавычках во всех трёх местах футера,
  поэтому держатели с апострофами рендерятся безопасно;
- без обхода `ignoreDeadLinks`, поэтому битые ссылки ломают сборку.

## Двуязычный контент и переход с index

`docs/index.md` — выбор языка. В каждой локали есть `index.md` и страницы Diátaxis в `tutorials/`, `how-to/`,
`reference/` и `explanation/`: `tutorials/getting-started.md`, `how-to/publish-docs.md`,
`reference/site-config.md` и `explanation/architecture.md`. У каждой страницы есть парная страница в другой локали и
явная относительная ссылка переключения языка в заголовке.

VitePress сопоставляет `index.md` с маршрутом каталога (`/en/`, `/ru/`). Существующие деревья, использующие
`README.md` как индекс локали, нужно переименовать в `index.md` и обновить ссылки либо ссылаться на переписанный
маршрут; ссылки на `README.md` не переписываются автоматически. Общие `README.md` скелета остаются обычной
документацией проекта.

## Команды и проектный скелет

Проектный `package.json` предоставляет `docs:dev`, `docs:build`, `docs:preview` и необязательный `docs:llms`. После
`npm ci` команда `npm run docs:build` пишет статический вывод в `docs/.vitepress/dist/` без доступа к сети и
серверного runtime; необязательный `docs:llms` также работает офлайн:

```bash
npm ci
npm run docs:build
npm run docs:llms
```

`.devbase/config.toml` выбирает `profiles = ["core", "docs", "ci"]`, опускает `source` для удалённого подключения,
записывает лицензионные `copyright_holder`/`copyright_year` без требования дополнительного идентификатора лицензии,
списки allow/deny `[license.policy]` и `[overrides]`. `taskfile.yml` включает
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` с `flatten: true`, а `lefthook.yml` использует
удалённую конфигурацию `remotes` `remote/lefthook.yml`; taskfile определяет `hooks`, `test` (`npm run docs:build`),
`devbase-check`, `lefthook-validate`, `fast`, `pre-push` и `full`. `.devbase/gates.toml` сопоставляет каждую выбранную
проверку компонентов core, docs и ci в `[profile_checks]` с задачей в `full`; `fast` исключает статическую сборку
`test` и `core.license-policy`, а `pre-push` и `full` включают обе. `full` остаётся обязательным merge gate. Шаблонный
`README.md` описывает настройку после первого рендера через `task dev:setup` без локальной копии и описывает
`task fast` как проверку дрейфа DevBase (`task dev:check`), а не как sync.

## Контракт workflow GitHub Pages

- Проектный вызыватель `.github/workflows/docs.yml` запускается при push в `main` и `workflow_dispatch`,
  сериализует concurrency без отмены и вызывает `./.github/workflows/devbase-docs-site.yml` из задачи `docs-site` с
  локальным комментарием игнорирования `zizmor` для ссылок `./`. В нём нет прямых сторонних `uses:` действий и
  закреплений только по тегу.
- Управляемый переиспользуемый workflow `.github/workflows/devbase-docs-site.yml` и
  `.github/actions/devbase-setup/action.yml` принадлежат профилю `ci` (компонент `ci.github`) и материализуются
  локально через `task dev:sync`; не копируйте и не редактируйте их вручную. Задания хуков работают офлайн с локальной
  конфигурацией и не загружают содержимое workflow.
- Разрешения задачи вызывателя минимальны:

```yaml
permissions:
  contents: read
  pages: write
  id-token: write
```

- Верхний уровень управляемого workflow сохраняет `contents: read`.
- Задача сборки использует `contents: read` и `pages: read`.
- Задача публикации работает в окружении `github-pages` с `pages: write` и `id-token: write`.
- Задача сборки запускает `actions/configure-pages` (экспортирует `VITEPRESS_BASE`), `npm ci --no-audit --no-fund` и
  `npm run docs:build`. Она загружает `docs/.vitepress/dist`.
- Задача публикации возвращает output `page_url`.
- В настройках репозитория выберите источником Pages GitHub Actions. Закрепляйте сторонние действия в управляемых
  workflow на неизменяемых полных commit SHA (локальные ссылки `./` на workflow и действия остаются локальными
  путями); потребители могут закреплять переиспользуемые workflow DevBase и composite action по полному commit SHA.
  Не ослабляйте обязательные проверки и не заменяйте управляемые закрепления вручную.

## Необязательный вывод llms

`npm run docs:llms` вызывает `scripts/generate-llms.mjs`, Node ESM помощник только с `node:fs`, `node:path` и
`node:url`. Он детерминированно обходит отсортированные Markdown-файлы `docs/en` и `docs/ru` (пропуская dot-записи),
берёт заголовки из H1 и описания из локального текста, вычисляет маршруты (`/en/`, `/en/<path>.html`) и соединяет
`DOCS_ORIGIN` (по умолчанию `https://example.invalid`) с нормализованным base (`VITEPRESS_BASE`, затем `DOCS_BASE`, по
умолчанию `/devbase/`). Он пишет `docs/.vitepress/dist/llms.txt` и `llms-full.txt` с заголовками локалей,
комментариями source/url и без сетевых запросов. Помощник необязателен, включается по желанию и не блокирует работу:
он не вызывается в `fast`, `pre-push`, `full` или CI-публикации и не заменяет проверки.

## Лицензии и офлайн-границы

VitePress `1.6.4` и зафиксированный `package-lock.json` остаются permissively licensed и проверяются
`core.license-policy` — авторитетным офлайн-гейтом лицензий зависимостей. Он запускается только в `pre-push` и
`full`, никогда в `fast`, без хука `pre-commit`; дублирующий помощник инвентаризации лицензий не поставляется. Хуки
работают офлайн с локальной конфигурацией; команды движка работают с переданной копией и сами не загружают
`base_source`, а удалённые задачи настройки получают выбранный ref явно с управляемыми инструментами кэшами. `npm ci`
ставит пакеты из реестра npm; после него `npm run docs:build`, `npm run docs:preview` и `npm run docs:llms` работают
офлайн. Держите `docs:dev` и `docs:preview` локально из-за предупреждений dev-сервера Vite/esbuild и никогда не
записывайте секреты в документацию, fixtures, конфигурацию или логи. `full` остаётся обязательным merge gate.
