# Inventario de parches

`patches/archium-desktop.patch` es un diff monolítico generado desde `.source-reference`, `.source-modified` y `chromium/`. `patches/upstream-files.json` vincula 247 rutas e identifica archivos nuevos con un hash de entrada nulo. El overlay Portal es independiente del diff UTF-8.

| Conjunto | Estado |
| --- | --- |
| Histórico 157 | KEEP. 247 salidas reconstruidas con SHA-256 coincidente. |
| Overlay Portal | PORT. La CLI acepta el pin Archium 2 y preserva la revisión por defecto de R5. |
| 199 rutas con git apply --check correcto | KEEP, PORT o REVIEW según su función. Aplicabilidad textual verificada. Pendiente validar build y runtime. |
| 48 rutas con fallo | PORT o REVIEW. Incluyen tab UI, coordinadores Chrome, compositor, omnibox, insets, prefs, password store y Blink. |
| Parches eliminados | Ninguno. Cualquier retirada requiere evidencia de sustitución upstream o de uso exclusivo de escritorio. |

[Resultados por ruta y SHA-256](patch-applicability.json). Ejecutar `python3 scripts/archium2-preflight.py --report /tmp/archium2-patch-check.json` para repetir el diagnóstico. El script valida el lock, el inventario y el hash del diff y retorna fallo si el conjunto no aplica.
