# R1.1 · Preparación de compilación

**NO-GO.** Se preparó un workflow manual, un target ARM64 y verificación de identidad. El gate de readiness falla antes de consumir un runner de compilación. R1.3 verifica seis módulos y los recursos aislados. El gate sigue en FAIL hasta generar el grafo M159, compilar el target Java real y validar la ruta Android. La captura de pantalla se aisló como función opcional.

## Identidad comercial

| Campo | Valor |
| --- | --- |
| Nombre de aplicación y launcher | Archium |
| APK | `Archium.apk` |
| Identificador | `app.archium.android` |
| Logotipo | Portal original con los mismos 18 slots |
| Versión Chromium y versionName de esta entrega | `159.0.8154.58` |
| versionCode histórico | `808600074`. El nuevo APK debe superarlo. |
| Certificado SHA-256 | `32a2fc74d731105859e5a85df16d95f102d85b22099b8064c5d8915c61dad1e0` |

El APK R4 se descargó sin instalar. Coincidieron el SHA-256 publicado, package y certificado verificado por apksigner. También se exportó el certificado del keystore público que Chromium M159 trae por defecto y su SHA-256 coincidió. El pipeline comprueba el certificado del APK final. Esta identidad histórica utiliza la clave de desarrollo pública de Chromium y no constituye exclusividad criptográfica del distribuidor. La fase conserva esa identidad para intentar actualización in situ y requiere verificación con un perfil desechable. Los nombres Archium 2, Frost y R1 se reservan para desarrollo y documentación.

## Capacidad y recuperación

El runner estándar público documenta 4 CPU, 16 GB RAM y 14 GB SSD. Las instrucciones de Chromium M159 requieren Linux x86_64 y 100 GB libres e indican más de 16 GB RAM recomendados. El workflow exige un runner x64 de capacidad medida y 110 GiB libres antes del sync como margen de provisión. La huella final y el pico de enlace aún no se han medido. El job limita duración a 360 minutos y retiene artifacts siete días. El histórico R5 de 102.4 minutos de trabajo incluyó preflight y un build con etapas omitidas. No sustenta una estimación de M159 frío.

El primer candidato usa un job de build y un recibo con SHAs de código, config y manifest. No restaura binarios R5 ni aplica checkpoints de Chromium 157. La reanudación incremental y la retención de checkpoints M159 se revisarán con mediciones de SSD, duración y tamaño del primer run. El paso exacto de recuperación es corregir el fallo reproducido con el mismo pin y manifest y ejecutar nuevamente solo cuando se autorice. La automatización usa una etiqueta de runner existente y fija depot_tools a la revisión que trae DEPS.

Fuentes: [límites de Actions](https://docs.github.com/en/actions/reference/limits), [runner specs](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), [requisitos de Chromium M159](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/docs/android_build_instructions.md).

## Validación R1.3 y primer runner

DEPS fija depot_tools en `c4cdaeebba9b9ed92d041997317ffdbd042158ac`, JDK 25.0.5+8, GN `4df39f484f1f49f5c7f6264adc88d27811cb7b00`, Siso `59d84e3b054313652b74928f5a9c550f4a951723`, AAPT2 `2@9.6.0-alpha01-16666295`, SDK público 37.2 con build-tools 37.0.0 y NDK `2@30.0.16248370`. Se ejecutaron JDK, GN, Siso y AAPT2 descargados puntualmente de CIPD y se usó el jar oficial de plataforma. El sync completo, los hooks, el NDK y la compilación de Chromium quedan pendientes.

El runner general de GitHub queda por debajo de 110 GiB. La sesión Cloud también queda por debajo y tiene un límite efectivo de 8 GiB de RAM. La opción es una máquina Linux x86-64 existente, con Ubuntu y dependencias Android de Chromium preinstaladas, al menos 110 GiB libres en el volumen de trabajo y más de 16 GiB efectivos de RAM recomendados por upstream. Verificar espacio y RAM antes del sync y medir el pico de disco en el primer candidato. La etiqueta no certifica recursos.

El workflow manual comprueba SHA, gate, espacio y RAM, usa sync sin historial ni hooks en un primer paso y registra sync y hooks por separado. El script genera GN con detección de argumentos inutilizados y análisis estático Android activado, pasa por `chrome_java` y sólo entonces invoca el target ARM64 autorizado. El APK queda sujeto a identidad, Portal, certificado, versionCode mayor que 808600074 y SHA-256.

En una máquina apta y con el checkout M159 sincronizado ejecutar `bash scripts/build-archium2-m159.sh --java-only /ruta/chromium/src /ruta/evidencia`. Esta ruta ejecuta GN y Java sin enlazar el APK. Los reintentos usan el mismo checkout, commit, argumentos, manifest y DEPS, con recibo de entrada y logs por etapa. El estado incremental local permanece en el mismo volumen. Para esta primera fase, conservar la salida de Siso local después de un fallo, sin transportar binarios M157 ni crear un checkpoint remoto sin medir su tamaño y restauración.

Para distribución futura, asignar una clave privada específica del producto bajo control del distribuidor y planificar la transición con Android antes de publicar. Una línea de rotación desde una clave de desarrollo pública no acredita exclusividad del titular original. Una instalación comercial con identidad privada puede requerir un package distinto y una migración de datos mediante mecanismos verificados de exportación e importación. Mantener los ensayos de actualización con la firma histórica en un canal privado.

## R1.4/R1.5 · Primer run Java de GitHub Actions

`archium2-m159-java.yml` es manual y usa un único job `ubuntu-24.04`. La entrada registrada `runner-probe.yml` delega al mismo workflow desde `feat/archium-2-mobile` cuando GitHub sólo reconoce workflows de la rama por defecto. En otras ramas conserva la función de inventario. Ambos caminos registran SHA exacto y pasan por el mismo grupo de concurrencia.

El job mide disco, inodes, volumen, CPU, RAM y toolchains. Ante espacio insuficiente, puede recuperar .NET, GHC y Swift del mismo volumen. En el primer run se conservaron Android y la caché de herramientas del runner. El requisito de 110 GiB sigue antes de cualquier descarga pesada. Si resulta elegible, el workflow usa el bootstrap fijado de depot_tools y la preparación por etapas de R5 con DEPS, hooks y el checkout exacto M159. Ejecuta `--java-only`, que aplica los módulos y Portal, verifica el grafo GN y ejecuta `chrome_jni_headers` y `chrome_java`. La generación de headers y la compilación Java requieren sus recibos reales. La compilación y publicación del APK están fuera de este workflow.

Se reutiliza el formato histórico de gzip en partes con un manifiesto y SHA-256. El checkpoint M159 agrega DEPS, depot_tools, parámetros GN, ABI, toolchains, rutas absolutas, imagen del runner, módulos y etapa. Se restaura sólo con SHA de manifiesto explícito, mismo commit e imagen, capacidad local y verificación antes de extraer. El primer run parte sin checkpoint certificado. El empaquetado es manual y sólo después de una validación satisfactoria y si existe capacidad de staging. Un timeout deja el recibo disponible, sin sobrescribir un checkpoint anterior. La reanudación entre commits requerirá acreditar la compatibilidad del grafo y los objetos.

`scripts/monitor-archium-run.sh` sigue un Run ID autenticado desde macOS. Las consultas son de lectura, cada 30 segundos, con espera mayor ante errores temporales. Al concluir genera `~/Downloads/ARCHIUM-M159-RUN-<id>.zip` con identidad, jobs, inventario de artifacts, logs de fallo filtrados y hashes. Los APK y checkpoints quedan fuera de ese ZIP.

### Medición del runner en el run 47147058874

| Métrica | Valor |
| --- | --- |
| Imagen y CPU | Ubuntu 24.04, imagen 20261129.29.1, 4 CPU lógicas |
| Libre antes de limpieza | 90 944 958 464 bytes (84.70 GiB) |
| Libre después de limpieza | 97 687 666 688 bytes (90.98 GiB) |
| Gate | 118 111 600 640 bytes (110 GiB) |
| RAM efectiva | 16 760 320 000 bytes (15.61 GiB) |

El gate falló por disco antes del sync. GN, Java, JNI y APK quedaron en NOT RUN. El déficit medido fue de 20 423 933 952 bytes (19.02 GiB). En esa imagen, el SDK Android preinstalado y la caché de herramientas sumaban aproximadamente 16.47 GiB. Aun recuperando el total contabilizado, el runner habría quedado por debajo del gate. [Run y diagnóstico](https://github.com/Jorgeprdz/chromium-dex-arc/actions/runs/47147058874)

### Censo de almacenamiento, run 47154235311

El runner tenía 87.90 GiB libres y 16 MiB de bloques reservados o no disponibles para el usuario. Faltaban 22.10 GiB para el gate. El censo ubicó GHC en `/usr/local/.ghcup` y Swift en `/usr/share/swift`.

La lista de limpieza del runner desechable incluye el SDK Android de la imagen, de 11.03 GiB. M159 instala el SDK que necesita en `third_party/android_sdk/public` según DEPS. La preparación y la validación señalan explícitamente ese SDK después del sync. Se conservan la caché de herramientas del runner, Java, Node, los artefactos y los checkpoints. Las rutas medidas de .NET, GHC, Swift, SDK preinstalado, PowerShell y Julia suman 26.77 GiB sin incluir sus directorios padre. Recuperar todo lo contabilizado habría dejado 114.68 GiB libres en la imagen medida. El gate se decide con el espacio efectivamente disponible después de la limpieza. [Censo del runner](https://github.com/Jorgeprdz/chromium-dex-arc/actions/runs/47154235311)

### Validación del runner, run 47179435382

La limpieza dejó 112.33 GiB libres y el gate de 110 GiB aprobó. El sync de Chromium y DEPS, la instalación de dependencias y los hooks terminaron. La comprobación `siso version` consultó Gitiles para obtener metadatos del binario CIPD y recibió HTTP 429. GN generation, Java, JNI y APK quedaron en NOT RUN.

La preparación ahora registra el SHA-256 del binario Siso instalado por el sync fijado en DEPS mediante una comprobación local. También agrega depot_tools al PATH antes del bootstrap para que gsutil encuentre luci-auth. [Resultado del run](https://github.com/Jorgeprdz/chromium-dex-arc/actions/runs/47179435382)

### Validación del toolchain, run 47182616419

El runner pasó el gate de disco. Terminó el sync y los hooks y registró el SHA-256 local de Siso. El chequeo posterior esperaba un ejecutable Clang dentro del NDK. El índice ZIP del paquete CIPD fijado por DEPS confirmó el sysroot y la ausencia de ese ejecutable y de `source.properties`. Chromium obtiene Clang por separado en `third_party/llvm-build/Release+Asserts`. La verificación y el recibo de checkpoint usan ahora el compilador propio y un header del sysroot del NDK. GN generation, Java, JNI y APK quedaron en NOT RUN. [Resultado del run](https://github.com/Jorgeprdz/chromium-dex-arc/actions/runs/47182616419)

### Primera compilación Java, run 47236263543

Se completaron capacidad, sync, parches y Portal, generación GN, ambos chequeos GN y el target de headers JNI. `chrome_java` falló al resolver `TabSharingToolbarUiCoordinator`: R1.3 había deshabilitado el flag general que incluye esa clase, aunque `RootUiCoordinator` la referencia de forma incondicional. La corrección conserva las dependencias generales de Chromium y aplica el opt-out del candidato en el dispatcher nativo y el selector. Java y la compilación con el nuevo grafo requieren otro run. [Ver ejecución](https://github.com/Jorgeprdz/chromium-dex-arc/actions/runs/47236263543)
