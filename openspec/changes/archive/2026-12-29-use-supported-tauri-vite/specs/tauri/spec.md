# Spec Delta

## MODIFIED Requirements

### Requirement: Minimal TypeScript and Vite frontend uses pinned Node LTS and npm

The minimal Vite frontend MUST pin exact development dependencies, Node/npm engines and scripts without
runtime, Bun, Electron or VitePress dependencies. It MUST provide strict TypeScript, Vite on `127.0.0.1:1420`
with `strictPort` and `dist`, and a Vitest greeting test. The complete npm graph MUST pass the synced
license policy without exceptions.

#### Scenario: Template files

- **WHEN** the Tauri template is inspected
- **THEN** it includes `package.json.tmpl`, `package-lock.json`, `tsconfig.json.tmpl`, `vite.config.ts.tmpl`,
  `index.html.tmpl`, `src/main.ts.tmpl` and `src/main.test.ts.tmpl`

#### Scenario: Package pins and lockfile are exact, Node/npm default and Bun-free

- **WHEN** rendered `package.json` and `package-lock.json` are parsed
- **THEN** devDependencies and lockfile root/package versions match the exact pins, `engines.node` is `26.15.1`, `npm`
  is declared, `type` is `module`, `private` is true, scripts match the expected commands, and no `bun` or `electron`
  key, dependency, script or lockfile exists

#### Scenario: Package scripts and lockfile pins are complete

- **WHEN** rendered `package.json` and `package-lock.json` are inspected
- **THEN** `lockfileVersion` is 3; devDependencies pin `@tauri-apps/cli` `2.13.1`, `oxfmt` `0.84.0`, `oxlint` `1.99.0`,
  `typescript` `7.1.2`, `vite` `7.3.8` and `vitest` `5.1.2`; scripts expose
  `dev`/`build`/`preview`/`lint`/`format`/`format:check`/`typecheck`/`test`/`check`/`tauri`; runtime dependencies are
  absent; and `engines.node` is `26.15.1` with an npm engine declaration

#### Scenario: TypeScript/Vite skeleton is strict and testable offline

- **WHEN** rendered `tsconfig.json`, `vite.config.ts`, `index.html`, `src/main.ts` and `src/main.test.ts` are inspected
- **THEN** strict/noEmit/noUncheckedIndexedAccess/isolatedModules/verbatimModuleSyntax/DOM compiler settings, Vite
  host/port/strictPort/outDir settings, rendered project title and module entry, exported `greeting` with DOM guard and
  Vitest import/expect assertions are present, without requiring `npm install` or network access in unit tests

#### Scenario: Fresh frontend passes

- **WHEN** the generated frontend is installed with `npm ci`
- **THEN** `npm test` and `npm run build` succeed and the offline pack accepts all locked npm platforms
