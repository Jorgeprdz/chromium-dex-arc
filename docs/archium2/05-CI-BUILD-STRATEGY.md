# GitHub Actions · Low Quota

El workflow `archium2-m159-preflight.yml` es manual y se limita a la rama nueva. Valida el pin y los diffs, publica un JSON breve y no compila. Los workflows R5 de build o stage siguen vinculados a Chromium 157. El único push automático del checkout histórico exige la rama `feat/arc-desktop` y el marcador `.archium-preflight`.

El workflow de compilación M159 queda pendiente del port. Debe usar un solo job inicial arm64 tras preflight y autorización, con checkout de pin completo, verificación de APK mediante apksigner, versionCode, package esperado, artefacto y manifiesto SHA-256. Reusar la lógica de stage receipts y publicación cuando sus contratos sean correctos para M159.

| Material | Clave de compatibilidad |
| --- | --- |
| Herramientas | Host, arquitectura, depot_tools, GN, Ninja y DEPS |
| Dependencias | DEPS, CIPD y hashes |
| Fuentes | SHA upstream y manifest Archium |
| Checkpoint nativo | Versión, target, GN args, toolchain, diff y receipt exactos |
| APK distribuible | SHA-256, package, versionCode, certificado y SHA de fuente |

Histórico [41069796298](https://github.com/Jorgeprdz/chromium-dex-arc/actions/runs/41069796298): preflight 8 min 52 s, build 93 min 31 s, aproximadamente 102.4 minutos de job para ambos. Es una observación de R5 con etapas omitidas. Una estimación de M159 frío requiere evidencia adicional. No se reutilizan objetos de R5 por similitud de rama.
