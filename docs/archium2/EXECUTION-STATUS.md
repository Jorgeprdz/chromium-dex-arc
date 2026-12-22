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

## Cadena f79867ed9ca6864f003c50c19eb45cbab15442b1

[50708476155](https://github.com/Jorgeprdz/chromium-dex-arc/actions/runs/50708476155)
pasó capacidad e inició sincronización. PASS del probe Java del gesto con OpenJDK 21.
El Galaxy S25 SM-S931B respondió mediante ADB Wi-Fi, API 37 y arm64-v8a.
app.archium.android instalado, 157.0.8086.0, code 808600074. apksigner verify
confirmó el digest SHA-256 32a2fc74d731105859e5a85df16d95f102d85b22099b8064c5d8915c61dad1e0.
No se instaló ni se alteró el perfil. Comparar firma, ABI, package y código superior antes de actualizar.

[Android Stable del 17 de diciembre](https://chromereleases.googleblog.com/2026/12/chrome-for-android-update_01616861603.html?hl=en_US)
ya publicó 159.0.8154.112. El [tag Chromium](https://chromium.googlesource.com/chromium/src/+/refs/tags/159.0.8154.112)
apunta a 320e043c27115e490236803d38a3bac84239eff5. Al comparar las 15 preimágenes
del port, 14 coinciden y content/public/common/features.gni cambia por la importación
de compatible_versions.gni y la configuración de renderer separado en Windows.
Para actualizar después de reproducir la base, verificar nuevamente DEPS y herramientas,
regenerar 50-optional-screen-capture con sus hashes para la revisión nueva, comprobar
GN y consentimientos WebRTC y reconstruir con una identidad nueva. No distribuir .58.

## Monitor local · 20 dic 2026

50708476155 superó sincronización, preparación de fuentes y GN. Java/JNI en curso
al transferir supervisión a Terminal. Terminal independiente ttys001, PID inicial
2033, 80x24, 256 colores. El monitor escribe .git/linux-monitor/<SHA>/state.json,
ui.ready, bloqueo, recibos .event y registro .resume.log. Consulta cada 30 s.
Reabrir desde este repositorio con bash scripts/monitoring/open-linux-m159.sh 50708476155.
Usa ARCHIUM_RUN_EXPECTED_SHA y ARCHIUM_SESSION o CODEX_THREAD_ID. Nunca usar --last.
Al reactivar comprobar el estado y el ZIP ~/Downloads/ARCHIUM-M159-RUN-<ID>.zip.
Se solicita codex exec resume con la sesión exacta únicamente en evento terminal.
CLI, login y archivo de sesión confirmados. Reactivación real aún NOT TESTED.
El script .command local permite reabrir con el ID original. Q cierra solo el monitor.
No avanzar el SHA remoto durante la cadena. Integrar los cambios locales del monitor
en el próximo commit compatible tras terminar la cadena o diagnosticar fallo real.

PASS de 15 pruebas focalizadas M159 incluido monitor (80x24, 100x30, 120x40,
160x50 y 218x64) y ZIP histórico 47609360375 comprobado. La segunda ejecución
histórica aislada terminó con 547 pruebas y 4 fallos, consultar .git/qa/regression2.log.
Dos eran de entorno AAPT2. Con binario 36.0.0 explícito se comprobó un fixture
de 18 recursos y persistió un error en la pareja de pruebas Portal. Investigar
test_portal_optimized_alias, test_host_gate_coverage y la ruta SDK de test_build_routing.
No se certificó todavía el APK ni la restauración real entre runners.

Alerta Wi-Fi ADB del run 50708476155 y continuaciones en launchctl
local.archium.wifi.50708476155. scripts/monitoring/wifi-alert.py lee state.json
cada 30 s y confirma modelo e identidad local del teléfono antes de notificar.
Prueba recibida por Android. Sin telemetría durante cinco minutos se avisa por
separado. Consultar wifi.status y wifi.err en la carpeta local del monitor.

## 2026-12-21 · Recuperación WebRTC

50830722819 restauró correctamente 50782024131 (68,964 objetos) y falló en
media_capture_devices_dispatcher.cc con -Wunreachable-code en 84, 85 y 142.
Sin enlace ni APK. El monitor confirmó envío ADB, codex exec resume devolvió
thread-store conflict por sesión ocupada. No intentar forzar la sesión.

Se condiciona la compilación del selector Android y del handler de display.
La petición DISPLAY_VIDEO_CAPTURE sigue devolviendo NOT_SUPPORTED al desactivar
captura. No cambian las rutas de cámara/micrófono. El salto de checkpoint sólo
admite el padre f79867e y el manifiesto b8ba8bb538429bce54f3300272b34e72887fc0a740d4b3bba319d332e4988292
del run 50782024131. Tras verificar la identidad y Ninja, sustituye exclusivamente
dos .cc y conserva la ruta GN original. Revalidar con el runner. PASS local de
15 postimágenes en transición, 21 pruebas, probe Java y actionlint. El lanzador
del monitor inicia ADB si hay una identidad local registrada.

Run 50861961535 · 10eb637d257ab906856a4bebdaff0eb74b189272 · parent 50782024131.
Monitor de Terminal iniciado. Carrera en el primer estado sin workflow_id corregida
localmente en wifi-alert.py. Incluir el ajuste en el siguiente commit, sin mover
la rama durante la recuperación.

## 2026-12-21 · Android Lint y Portal

50861961535, commit 10eb637, completó libchrome a las 19:33:36 UTC. PASS
de Java, JNI y enlace nativo. FAIL en chrome_public_apk__lint, 12 avisos.
Firma y entrega NOT TESTED. Se guardó un checkpoint linked=true con 72,205
objetos, manifiesto ef3ebd02b471f69b857f6d4d4cac5b3ad734e6e644b3f5c483ba620b71bff185.
La alerta ADB se envió. La CLI volvió a rechazar la sesión ocupada.

El hijo directo de 10eb637 acepta únicamente ese checkpoint para la migración
de Lint. Conserva el directorio de salida nativo de f79867e, valida las imágenes
anteriores y actualiza Portal a 48/108 dp. MenuButton delega taps al sistema,
cancela el clic al arrastrar y mantiene el menú accesible. Zoom usa formato local.
PASS en transición local (15 archivos y 18 recursos), 30 pruebas focalizadas,
fragmento Java con SDK Android, probe Pull to Reveal y fixtures reales AAPT2
con PNG y WebP sin pérdida. Falta ejecutar Lint integrado en Actions.
Próximo paso: validar chrome_public_apk y certificado, conservar el APK base
antes de Frost. No confundir las pruebas de recursos aisladas con el APK.

## 2026-12-21 · Recuperar APK y actualizar el S25

50888325996 (eaa7fb9): chrome_public_apk PASS, 77/77, verificación FAIL
tras application-label Archium y antes de Portal. No se publicó APK. El log
no identifica la orden exacta. La APK histórica usa activity-alias sin línea
launchable-activity en badging. Validar MAIN y LAUNCHER en el mismo intent-filter,
destino, enabled, exported y etiqueta compilada. Guardar xmltree, firma, badging
y línea de error. Recibo 7d8ac4ad209a6cb2b3cad4ba1396143fd99828499d0fd686071af2b07bd92b7a.
El hijo directo sólo cambia la validación y el monitor, sin cambiar inputs del APK.
Comprobar presencia y hash del APK de origen antes de volver a ejecutar Ninja.

Autorizada la actualización ADB Wi-Fi del S25 en cuanto esté verificado el APK.
Arranque con ARCHIUM_INSTALL_S25=RUN_ID y ARCHIUM_PARENT_RUN=50888325996.
El monitor muestra estado en inicio y F4. Usa el instalador R5 una sola vez,
con hardware registrado, validaciones previas, install -r y comprobación de
bytes, versión y firma instalados. Ver .git/linux-monitor/<SHA>/adb-<RUN_ID>/
adb-install-receipt.json. Sin desinstalación ni borrado. Si Android exige confirmar,
no repetir automáticamente. PASS 21 pruebas M159 y 8 del instalador con fixtures.
No confundirlas con una instalación real.

## 2026-12-21 · Nombre del recurso monocromático

50905066368, 55d24c2. PASS de MAIN/LAUNCHER mediante alias Main a
ChromeTabbedActivity, paquete app.archium.android 159.0.8154.58 (815405804),
arm64-v8a. FAIL de Portal por drawable/themed_app_icon ausente de la tabla
nominal. Firma y actualización pendientes. El checkpoint linked=true conserva
72,205 objetos. SHA-256 del manifiesto de recuperación
0ffa9559d232d54ca105153a4fafdfb5fe9d4d06adbe93c92e359f1764e2d42a.

Módulo 60 recupera la regla no_collapse de R5 en chrome/android/aapt2.config.
PASS de la transición aislada, siete módulos en 16 archivos, probe Java,
21 pruebas M159, seis de parches, ocho de ADB y tres de alias. AAPT2 real
reproduce el fallo sin la regla y verifica 18 recursos con PNG y WebP al
aplicarla. Falta comprobar el paquete completo en Actions. Mantener activo
ARCHIUM_INSTALL_S25 para el run autorizado y comprobar adb-install-receipt.json.

## 2026-12-21 · Verificación del certificado

50916290899, a28f842. PASS de Portal, alias de launcher y apksigner v2.
La comparación textual del certificado falló en la línea 123 del builder.
El SDK del runner informa "V2 Signer:" y el SDK local "Signer #1". La huella
SHA-256 coincide exactamente con la de la instalación anterior en el S25.
Sin publicación ni instalación en ese run. El manifiesto del checkpoint enlazado
tiene SHA-256 b240974400bc570fd8f8cfedef125f8e591c6c674b790bbd7f0fe23eacc55e0a.

Actions y Linux Monitor comparten archium2_signature.py. Requiere verificación v2,
un firmante y un único digest del certificado aprobado. PASS sobre ambos informes
reales y 31 pruebas locales. Reanudar con los mismos recursos, parches y GN.
Comprobar publicación, hash del archivo descargado y adb-install-receipt.json.
La sesión CLI sigue sin poder reanudar si el chat mantiene el bloqueo de escritura.

## APK base instalado · 2026-12-21

Run 50928274056, 6bf9dde199adb1b1c100132bd6833f5ea9a3c6d6. PASS de publicación,
descarga, firma y actualización ADB en SM-S931B. app.archium.android 159.0.8154.58
(815405804), arm64-v8a. INSTALL_SUCCESS. SHA-256 en dispositivo y recibo:
ec170b12cf5c5e399cf3593ca4e3e025348fd0442fbadf7d8c897e779752b51a.
Checkpoint final en curso al comprobar la instalación. Verificar su manifiesto
antes de cambiar la rama. Pendientes QA del motor, Frost y pruebas de dispositivo.

## Inspección visual real del S25 · base 6bf9dde

FAIL de paridad visual. M159 159.0.8154.58, pantalla 1080 × 2340,
densidad 450, interfaz oscura. Capturas privadas locales en .git/qa/s25/
(actual.png, newtab.png, menu.png y restored.png). No subir contenido de navegación.
La omnibar conserva una banda opaca superior y carece del tratamiento flotante de
la referencia. La barra inferior tiene cuatro acciones con texto (Inicio, Nueva,
Pestañas, Menú), halos y un fondo separado. En el render hay atrás, adelante,
nueva, pestañas y menú, sin etiquetas visibles. La nueva pestaña muestra Google
y accesos frecuentes estándar. El menú inferior se abre, sin cristal visible.
La prueba creó una pestaña y la cerró. Se recuperó la página inicial con cinco pestañas.

Los módulos activos M159 no incluyen ArcPhoneGlass, ArcPhoneStatusFade ni las
integraciones históricas en ToolbarPhone y sugerencias. R5 sigue en chromium/
y .source-modified/. El documento 08 registra Frost aplazado. No atribuir la
página de inicio Portal a R5 sin evidencia. Tras guardar el checkpoint base,
portar primero la geometría de controles a M159, mantener el omnibox nativo,
sus indicadores y el espacio reservado inferior. Verificar en claro y oscuro.
DeX, tablet y selector de pestañas no evaluados en esta inspección.

## Frost móvil · primera iteración de geometría · 2026-12-21

Checkpoint base terminado en el run 50928274056. El módulo 70 modifica dos
archivos Java. En la barra inferior sube la cápsula de 56 a 64 dp dentro de
la misma reserva de 76 dp. El material translúcido tiene borde y sombreado
local en claro y oscuro. La omnibar amplía su fondo hasta 3 dp por lado en
vertical al perder el foco en una página. Se mantiene el desplazamiento
nativo. PASS de aplicación secuencial y prueba Java de umbrales del gesto.
Pendiente validar en el S25 altura, desplazamiento e IME. La identidad de
sitio desplazable de R5, el blur del contenido y la refracción siguen pendientes.

## Comparación por ADB · S25 · 31a7385

APK instalado 159.0.8154.58, versionCode 815405804. Referencia local
Archium-Frost-V3-Barras-Altas.png. Prueba en la página pública RFC 9110.
FAIL en navegación: la franja superior permanece opaca; la barra inferior
tiene cuatro controles rotulados y halos individuales. El render pide dos
cápsulas flotantes y cinco controles inferiores sin etiquetas visibles.
FAIL en desplazamiento: un swipe vertical de 1850 a 650 px movió el documento
hasta “Status of This Memo”; ambas barras siguieron visibles tras estabilizarse.
Capturas locales en .git/qa/s25/v3-web.png y v3-scroll.png. No se evaluó la
animación de Pull to Reveal en esta prueba. Se regresó desde la página de prueba.

## Corrección de cápsulas tras comparación ADB · módulo 80

La barra superior dibuja la superficie esmerilada alrededor de los controles
reales del teléfono, con margen, radio, sombra y fondo de omnibox transparente
en navegación. La barra inferior agrupa atrás, adelante, nueva, pestañas y
menú en una cápsula sin halos individuales. Se conservan descripciones para
accesibilidad. El gesto solicita mostrar u ocultar los controles al compositor
según la dirección y respeta las restricciones de Chromium. Material
translúcido local en claro y oscuro; no muestrea ni desenfoca la página.
Checkpoint padre 50938658977, 72 205 objetos. PASS de cadena de parches,
prueba Java del gesto y 29 pruebas locales. Pendientes compilación, instalación
y nuevas capturas del S25 de navegación, desplazamiento, foco y retorno.

## Bloqueo de subrecursos y limpieza de Actions · 2026-12-22

El módulo 95 filtra subrecursos HTTP(S) de 26 dominios dedicados a anuncios
o medición y sus subdominios en las dos rutas de comprobación de Blink.
Excluye navegación y recursos del mismo sitio. Lista local inicial, sin
filtrado cosmético. PASS de 11 casos del comparador de dominios en C++20,
30 pruebas locales de CI/parches y prueba Java del gesto. Prueba en Android
pendiente. El run 51077983057 se canceló para sustituirlo por el combinado.
Restaurar 50980826526, validar los dos módulos 90 y 95 y reenlazar libchrome.
La limpieza retiró siete payloads sustituidos (173698564423 bytes).
Se conservan los APK, evidencias y payloads 50928274056, 50938658977 y
50980826526. Los manifiestos de los siete payloads retirados son históricos.

## Revisión visual en Galaxy S25 · build 561569c

FAIL frente a Archium-Frost-V3-Barras-Altas.png. Prueba por ADB Wi-Fi en
RFC 9110 con capturas de 1080 × 2340 al abrir, al avanzar 1240 px y al
invertir el gesto. El documento avanzó a «Status of This Memo». Las regiones
de pantalla de la omnibar (x=0..1079, y=100..244) y de la barra inferior
(x=80..999, y=2150..2279) permanecieron idénticas píxel a píxel tras avanzar.
La cápsula superior muestra relleno gris degradado, contorno y sombra sobre
una franja opaca. La inferior presenta márgenes laterales mayores que el render.
El módulo 80 dibuja estos materiales localmente, sin entrada del fondo web.
Capturas: .git/qa/s25/561569c/{before,scroll,reverse}.png. Se salió de la
página de prueba. La causa de la persistencia de los controles en ejecución
requiere instrumentación; la comparación confirma el síntoma.

## Corrección del overlay móvil · módulo 96 · 2026-12-22

Las cápsulas comparten el viewport web en navegación móvil. Se portó la
coordinación del compositor de R5, se retiró la copia de los controles en
la escena durante el overlay y el gesto dirige las vistas Android. El acabado
sustituye el bisel por un tinte plano sobre dos franjas reducidas y suavizadas
del compositor. Las muestras son por evento y se descartan al cambiar de estado;
en incógnito se utiliza únicamente el tinte. Se excluye exploración táctil
del overlay. PASS en 30 pruebas locales existentes, aplicación de 12 módulos,
probe Java de Pull to Reveal y compilación de las llamadas de dibujo y PixelCopy
contra el SDK Android local. Pendiente repetir la comparación real de navegación,
scroll y retorno del S25, además de verificar foco, insets y fullscreen.
Checkpoint padre 51078653677 con manifest 92e23a1b6070df98844bf34a2b6d2f3f289795b18fa2b3edd566329e36bf7282.

## Recuperación de Java · ejecución 51104578145

PASS de restauración, GN y encabezados JNI. FAIL en chrome_java__errorprone
por MultiVariableDeclaration en ToolbarManager.java:3256. El módulo 96
ahora declara por separado los tres acumuladores RGB. No se produjo un APK ni
un checkpoint nuevo. Se retoma 51078653677, verificando manifiesto y los dos
commits de ascendencia. PASS de 30 pruebas locales, 12 módulos y prueba Java
del gesto. Pendiente confirmación en Error Prone de M159 y prueba visual en S25.

## Pull to Reveal y transición del visor · módulo 97

La captura del S25 con 22ecfa5 muestra bajo contraste del dominio y texto web
legible a través del material. El test externo muestra 28 de 130 elementos
bloqueados. Se registra como línea base específica de ese sitio.
El módulo 97 cambia el origen del blur a una región de la superficie web en
el compositor Chromium. Desactiva la muestra en incógnito. El gesto transmite
su fracción a la traslación del visor y expone favicon, dominio y título; la
fila abre la dirección. La página ocupa el área de estado y los controles
emplean el inset superior más 6 dp. Animación nativa de entrada 260 ms,
salida 180 ms y asentamiento del visor 220 ms, sujeta a la preferencia de
animación del sistema. PASS de prueba Java de fracción y umbrales del gesto,
aplicación de 13 módulos y 30 pruebas locales. Pendientes compilación JNI,
prueba con teclado, scroll, foco, regreso e inspección del cristal en S25.
El run 51132106817 aún estaba persistiendo su checkpoint; la siguiente
compilación reutiliza el checkpoint confirmado 51078653677 con los módulos
96 y 97 aplicados en orden y verificados.

## Ampliación de anuncios y rastreadores · módulo 98

Se integran 6538 hosts exactos de AdAway, revisión
40757f166b5d1534e67400b5b93f5c822ae84319, atribución CC BY 3.0 a
Kicelo, Dominik Schuermann y colaboradores. Se conservan las 26 reglas
de dominio anteriores y las exclusiones de navegación y mismo sitio.
La lista va dentro del motor. PASS en 19618 casos del comparador C++ real.
La medición en el S25 con la lista anterior fue 28/130; la cobertura de
la nueva versión queda pendiente de repetir con el APK instalado.
