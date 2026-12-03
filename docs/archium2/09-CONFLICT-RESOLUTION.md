# R1.1 · Resolución de conflictos

El [inventario por ruta](m159-conflict-resolution.json) conserva los hashes junto a las 48 decisiones. A es núcleo móvil, B es dependencia compartida, C es personalización Desktop, D es sustitución equivalente por upstream, E es seguridad y datos y F es pruebas e infraestructura. Para componentes de seguridad primó E como categoría primaria aunque su decisión sea UPSTREAM.

| Resultado | Rutas de los 48 conflictos |
| --- | ---: |
| PORT aplicado y verificado textualmente | 1 |
| REMOVE justificado en el candidato M159 | 14 |
| UPSTREAM conservado en el candidato M159 | 12 |
| REFINE pendiente de integración o QA | 18 |
| BLOCKED por equivalencia o permisos sin verificar | 3 |

El candidato tiene cinco rutas modificadas en total incluyendo marca, GN, código de gesto nuevo, SwipeRefreshHandler y ToolbarManager. El preflight verificó cinco preimágenes y postimágenes, con cero conflictos de aplicabilidad en ese subconjunto. Quedan 21 decisiones abiertas para el conjunto definitivo. Las 199 coincidencias de R0 son información de migración, sin adopción automática.

Los módulos tienen orden determinista en `patches/archium2/manifest.json`. Cada uno tiene SHA-256 de diff y de archivos antes/después, con entradas nulas para archivos nuevos. Se validan aplicando el conjunto completo a un árbol disperso. Para regenerar proporcionar dos árboles dispersos, uno con los archivos M159 originales y otro con los archivos revisados, a `python3 scripts/archium2-mobile-patches.py ORIGINAL --regenerate-from MODIFICADO`. Repetir con snapshots oficiales y comparar los archivos generados con Git. Se requiere un checkout en el commit fijado para `--apply`.

El delta R5 sigue en `patches/archium-desktop.patch` y permanece disponible para auditoría y recuperación.
