# Tauri application icons

Binary icon files are intentionally not committed by this text-only bootstrap template. Tauri 2 bundling expects
icons matching the paths declared in `src-tauri/tauri.conf.json`:

- `icons/32x32.png`
- `icons/128x128.png`
- `icons/128x128@2x.png`
- `icons/icon.icns`
- `icons/icon.ico`

Generate them from a project-owned square source PNG (at least 1024×1024, permissively licensed) with:

```bash
npm run tauri -- icon path/to/app-icon.png
```

Review the generated `icons/` files before committing; never place secrets, tokens or private keys in icon assets or
configuration. Platform code-signing credentials belong in environment variables such as
`TAURI_SIGNING_PRIVATE_KEY` and `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` or CI secrets, never in this directory.
