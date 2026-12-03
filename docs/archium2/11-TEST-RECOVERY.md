# R1.1 · Recuperación de pruebas

El baseline original en macOS reportó 461 pruebas, 119 fallos y 40 errores. La repetición con JDK local 25 y SDK existente alcanzó 499 pruebas, con 67 fallos y 21 errores. La diferencia de cantidad incluye fixtures de clase que vuelven a ejecutar sus tests. [Diagnóstico por caso](r11-test-diagnostics.json). Las firmas repetidas permiten agrupar causas observadas; los resultados restantes de contratos o classpath requieren aislamiento.

| Validación | Resultado |
| --- | --- |
| Pull to Reveal, probe Java con JDK 25 | PASS. Inicio, umbral, exceso, inversión, cancelación y reset. |
| Probe C++ del compositor R5 | PASS. Se recuperaron los contratos fixture de WeakPtr y WebContents user data. Los asserts cubren entrada, intercambio y salida de split, y restauración de preferencias. |
| Aplicador histórico y Portal | PASS. 15 pruebas focalizadas. |
| GN 2616 fijado en DEPS M159 | PASS. Sintaxis/formato de args GN y registro GNI del nuevo Java. El grafo completo GN queda pendiente. |
| Suite histórica reproducida en macOS | FAIL. Principalmente GNU Bash/tar, dependencias Python y GN/Ninja/Siso. Hay fallos de contrato y fixtures por aislar. |
| Generación JNI, compilación Android, Robolectric M159 | BLOCKED. Requieren checkout con dependencias y ambiente Android/Linux compatible. |
| Interacción, ABI, actualización y QA de perfil | NOT RUN. Sin APK nuevo. |

La reparación del compositor se limita al fixture de prueba y deja intacto el código Chromium histórico. El probe C++ prueba contratos host, no GPU. Para el siguiente pase reproducir fallos remanentes con Bash moderno, GNU tar, requests, Pillow, SDK y GN/Ninja/Siso requeridos. Mantener las aserciones y aislar los errores que subsistan antes de asignar causa ambiental.
