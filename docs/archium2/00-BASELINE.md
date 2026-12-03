# Baseline reproducible

- Repositorio: Jorgeprdz/chromium-dex-arc. Rama de origen: `assistant/archium-r5-desktop-native-mobile`.
- HEAD remoto inicial y checkpoint del producto: `8148b1962dd99a5a86b46212e21d50d3ed03e6b0`, sin commits posteriores en la rama de origen. Las ramas divergentes observadas terminaban en `6d1f8f1`, `d0bd485`, `95e33b6`, `ad55bbe` y `1c03bfc`.
- Archium 2 se desarrolla en `feat/archium-2-mobile`, hija directa del checkpoint.
- Chromium 157.0.8086.0, commit `cfd94726b7b5fb48aedcc32662f2f3fbdbadec35`, verificado con chrome/VERSION y el manifest del parche.
- GitHub Actions [41069796298](https://github.com/Jorgeprdz/chromium-dex-arc/actions/runs/41069796298) registró éxito para el mismo HEAD. Su API de artifacts devuelve 0. No se recuperó un APK de ese run.
- El [release R4](https://github.com/Jorgeprdz/chromium-dex-arc/releases/tag/archium-r4-157.0.8086.0-preview) conserva un APK arm64, BUILD_REPORT.json y SHA256SUMS. La API registra SHA-256 `05a097adb97802d81bb97e65b46dbca2c60e559adcc53990d492d92c831eede6` para el APK.
- `config/checkpoint-receipts/` conserva seis recibos históricos. Los recibos documentan procedencia y SHA-256. La disponibilidad y compatibilidad de los binarios requieren validación antes de una restauración.

Para reproducir la base, seleccionar el SHA inicial y regenerar con `python3 scripts/generate-arc-patch.py`. Comparar ambos archivos de `patches/` con Git y verificar los hashes del manifest. Conservar 157 como referencia de auditoría y recuperación de fuentes.
