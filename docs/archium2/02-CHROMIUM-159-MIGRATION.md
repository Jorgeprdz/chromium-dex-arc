# Chromium 159

El candidato Android Stable verificado es **159.0.8154.58**, commit **dddaafb376caed960222ec039fe068737c3bb2db**. El tag Gitiles, chrome/VERSION y Chromium Dash coinciden. Chrome Releases documentó un rollout limitado de 159.0.8154.33 en noviembre. El canal refleja la publicación oficial y no certifica Archium.

- [Tag Gitiles](https://chromium.googlesource.com/chromium/src/+/refs/tags/159.0.8154.58)
- [Chromium Dash Android Stable](https://chromiumdash.appspot.com/fetch_releases?channel=Stable&platform=Android&num=4)
- [DEPS fijado](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/DEPS)
- [Configuración Android fijada](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/build/config/android/config.gni)
- [Instrucciones Android upstream](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/docs/android_build_instructions.md)

GN establece minSdk público por defecto en API 29, target SDK 37 y plataforma pública 37.2. DEPS fija NDK `30.0.16248370` y JDK CIPD `jdk-25.0.5+8.f32c55fd1a.cr0`. Upstream documenta arm64, arm, x86 y x64. La primera validación Archium es arm64. Confirmar minSdk y targetSdk en el manifiesto del APK final.

El lock de M159 y el preflight sparse ya están implementados. También se adaptó el selector de revisión del overlay Portal después de confirmar que el manifiesto, GN y los 18 slots existen en 159. El pin 157 del build actual sigue identificando su parche y checkpoint históricos.

La sonda reproduce 199 diffs aplicables y 48 fallos. Revisar cambios de API en TabModel, omnibox, compositor, insets, media y password store. Las rutas de Blink y preferencias requieren confirmar política, aislamiento y contratos. Los resultados no verifican compilación, generación JNI ni comportamiento. El siguiente incremento debe adaptar juntos SwipeRefreshHandler, ToolbarManager, coordinador raíz y BrowserControlsManager sobre snapshots M159. Cotejar C++ y Java, luego regenerar el diff completo contra originales M159 con hashes de entrada y salida. Activar el build M159 después de verificar todo el preflight y recibir autorización explícita.

R1.1 agrega un conjunto modular de [marca y controles](08-MOBILE-CORE-MIGRATION.md) y un [inventario de las decisiones](09-CONFLICT-RESOLUTION.md). La aplicabilidad de este subconjunto no cambia el estado de preparación global.
