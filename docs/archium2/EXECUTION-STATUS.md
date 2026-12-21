# Archium 2 · 2026-12-20 · feat/archium-2-mobile

Chromium Android ARM64 159.0.8154.58, dddaafb376caed960222ec039fe068737c3bb2db.
La ejecución 47609360375 de ad1eed1a5af7c3b47991d6329e96f10ac6f5deac
superó preparación, GN, chrome_jni_headers y chrome_java. Tres timeouts de libchrome,
última línea 3324/33700, sin native-complete. Packaging y firma NOT TESTED.
4 CPU, 15701 MiB, 63051722752 bytes libres al final. 39437/47730 llamadas no
cacheables. Sin artefactos activos ni caché recuperable al revisar. R5 41069796298
corresponde a otra base y sus checkpoints no son compatibles.

## Continuidad

El SHA de cada ejecución se registra en ARCHIUM2-INPUTS.json y checkpoint.json.
runner-probe.yml llama al builder M159. Mantener el mismo SHA hasta cerrar la cadena.
Se conserva el formato histórico PAX con partes de 1 GiB y manifiesto publicado
al final. Los artefactos archium-m159-java-checkpoint-* pueden contener el estado
native completo. Revisar stage, native.objects, linked, parent, hashes y BUILD-STAGES.tsv.
Una interrupción recuperable deja STAGE_ONLY y el workflow en failure con el
siguiente dispatch solicitado tras verificar el manifiesto. Si no hay progreso,
error real o cambio de rama, detener la cadena e inspeccionar los logs.
Si falla el dispatch, comprobar primero que no haya otra ejecución activa y
usar gh workflow run runner-probe.yml --ref feat/archium-2-mobile -f source_sha=SHA
-f checkpoint_run=RUN -f checkpoint_sha256=HASH (SHA-256 del checkpoint.json).
La restauración comprueba imagen, toolchain, DEPS, commit, partes y estado de Ninja.
Un hit de ccache no califica un checkpoint. No mezclar con objetos de M157.

PASS local en cadena de 6 módulos (15 archivos), 17 pruebas de parches,
workflow y tramos incluyendo una quinta invocación, actionlint y hashes de ambos PNG.
Referencias Frost inspeccionadas. Pendientes restauración real entre runners, enlace,
APK, Frost, QA y seguridad. ADB sin dispositivo. No apto para distribución.
