# Matriz de validación

| Prueba | Estado | Evidencia |
| --- | --- | --- |
| Integridad del repositorio | PASS | `git fsck --full` y HEAD remoto de origen igual al checkpoint. |
| Manifest y reproducibilidad R5 | PASS | Regeneración sin diff; los SHA-256 de las 247 salidas se reprodujeron aplicando el diff a los originales archivados. |
| Pin y versión M159 | PASS | Chromium Dash Android Stable, Gitiles y VERSION coinciden. |
| Aplicabilidad M159 | FAIL | 199 rutas pasan, 48 fallan, 0 bloqueadas. No se intentó aplicar el conjunto completo después del fallo por ruta. |
| Workflow y shell | PASS | Sintaxis YAML y Bash. Workflow nuevo manual y sin compilar. |
| XML de recursos | PASS | 13 XML regulares parsean. Dos AndroidManifest.xml son plantillas Jinja; su generación pertenece a GN. |
| Portal | PASS | 18 slots en fuentes M159, referencias GN y aliases. Ocho pruebas del overlay incluyendo el pin nuevo. |
| Aplicador de parches | PASS | Siete pruebas existentes sobre HEAD de la rama de trabajo. |
| Suite general de baseline | FAIL | 461 tests, 119 fallos y 40 errores en macOS. Incluye falta de Java, diferencias de herramientas de archivo y fixtures. Falta replicar en Linux y clasificar todos los fallos. |
| Probe C++ de compositor | FAIL | La compilación del probe del baseline reportó que falta `base/memory/weak_ptr.h` en su fixture. |
| Java/Robolectric, GN gen y generación JNI para M159 | BLOCKED | El port integrado sigue con conflictos y este host carece de JDK para los tests Java. Se revisaron referencias estáticas, sin verificación de los contratos compilados. |
| Identidad y firma | BLOCKED | El package esperado está verificado en configuración. Pendientes package, versionCode y certificado del APK real de M159. |
| Referencias Desktop y DeX | PASS | Se localizó acoplamiento en manifest y rutas de desktop/split. La retirada queda sujeta a la auditoría de dependencias Android multiwindow. |
| Pruebas APK y actualización de perfil | NOT RUN | No se disparó un build ni se instaló un APK. |

## QA de dispositivo para la siguiente fase

Arm64 en Android 10 mínimo candidato, Android 17, teléfono compacto, equipo de gama media, tablet y plegable. Cubrir rotación, multiwindow, cambios de densidad, teclado, navegación gestual y accesibilidad. Probar instalación limpia y actualización con una copia desechable de perfil que contenga favoritos, historial, tabs, descargas, settings y contraseñas de prueba. Verificar sesión e incógnito, media, PiP, pull-to-refresh, Pull to Reveal y las superficies Frost.
