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

## R1.2 · Cadena de módulos

El manifiesto conserva marca y Pull to Reveal, seguidos por navegación inferior, browser controls y coordinación raíz. Los módulos dependientes fijan preimágenes desde la salida del módulo anterior cuando comparten un archivo. El preflight descarga cada original una vez por ruta y verifica el SHA-256 del diff, las rutas y las preimágenes y postimágenes por módulo.

Ejecutar `python3 scripts/archium2-mobile-patches.py --fetch --java-probe` con un JDK. Para reproducir un módulo nuevo desde los dos árboles dispersos, ejecutar `python3 scripts/archium2-mobile-patches.py ORIGINAL --regenerate-from MODIFICADO --module NOMBRE.patch`. Regenerar en orden de manifiesto. `--apply` verifica el checkout exacto antes de aplicar el conjunto.

El inventario registra las decisiones de portabilidad de R1.2 y marca el QA Android pendiente. `MediaCapturePickerDelegate` existe en M159 bajo `enable_screen_capture`. El invocador solicita un proveedor con `ServiceLoaderUtil.maybeCreate` y cancela al faltar el proveedor. La distribución pública requiere verificar un proveedor, su registro y el prompt de consentimiento en la variante de Archium. El fragmento y el bridge conservan la cancelación y el descarte de resultados tardíos.

El delta R5 sigue en `patches/archium-desktop.patch` y permanece disponible para auditoría y recuperación.

## R1.3 · Captura opcional y reanudación

`50-optional-screen-capture.patch` agrega un opt-out Android que el candidato público activa con `enable_android_screen_capture = false`. El flag general de Chromium mantiene las dependencias de Java y JNI, incluido el toolbar de compartir pestaña. La buildflag del candidato bloquea el registro del handler y la selección de pantalla en el navegador aunque se active la feature de runtime. Las rutas de cámara y micrófono y las tres protecciones upstream del picker se preservan. La reactivación requiere demostrar un proveedor público `@ServiceImpl`, registro ServiceLoader y QA de consentimiento, rechazo, callbacks tardíos y recreación.

`--apply` acepta una cadena completa ya aplicada tras verificar sus postimágenes y revalidar los módulos contra los objetos Git del pin. Un árbol intermedio o editado falla antes de aplicar cambios.
