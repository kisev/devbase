# Design

## Context

`reconcile-npm-and-python-evidence` uncovered twelve real MPL-2.0 rows in the Tauri template.
Both Vite 8.4.4 and 8.4.5 require lightningcss. Vitest 5.1.2 accepts Vite 6.4, 7 and 8.

## Goals / Non-Goals

Keep Tauri 2 and the frontend commands. Do not remove platform records, weaken policy or change the runtime.

## Decisions

Use Vite 7.3.8 (MIT), the latest patch on the [supported 7.3 line](https://vite.dev/releases).
It receives important and security fixes. Vite 6.4 receives only security fixes. In 7.3.8 lightningcss
is an optional peer and the template uses no such feature. Let npm resolve the graph without overrides.
Prepare dependencies online in a disposable generated project. Tests and policy verification stay offline.

## Risks / Trade-offs

Recheck upstream support before the next major transition. Validate the frontend and native build separately.
Integrate this delta after the npm inventory delta. Existing generated projects need their own migration.
