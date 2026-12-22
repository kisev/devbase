# Proposal

## Why

Per-lock verification exposes twelve MPL-2.0 denials in the Tauri starter. Vite 8 requires lightningcss
even for the minimal frontend.

## What Changes

- Pin supported Vite 7.3.8, regenerate the npm lock and verify every platform dependency.
- Keep Tauri 2, Vitest 5, strict TypeScript and existing development, preview and build commands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tauri`: exact frontend pin and complete npm license coverage.

## Impact

New projects receive a different frontend dependency graph. Existing projects, the policy, gates and
other templates stay unchanged. No overrides, lock removal or package exceptions are in scope.
