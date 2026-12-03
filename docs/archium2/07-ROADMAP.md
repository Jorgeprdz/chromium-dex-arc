# Roadmap

1. Resolver primero el conjunto de controles móviles M159 y la coordinación de viewport/insets. Actualizar los contratos de Java, JNI y GN antes de rebajar cualquier dependencia de escritorio.
2. Auditar media, navegación, preferencias, contraseñas y Blink. Sustituir desviaciones por upstream cuando se demuestre equivalencia. Verificar comportamiento en tablet y multiwindow.
3. Regenerar el diff y manifest de Chromium 159. Aprobar verificación estática, GN, JNI y pruebas representativas sin build completo.
4. Preparar el workflow de build único arm64. Solicitar autorización cuando el preflight apruebe y emitir la decisión GO/NO-GO.
5. Con APK firmado y verificado, ensayar actualización con datos de prueba y una instalación limpia. Después implementar Frost según el contrato visual.

Recuperación de desarrollo: partir del SHA histórico y abrir un commit correctivo en la rama nueva. La recuperación de perfil requiere comprobar compatibilidad de versión y firma con datos de prueba.

R1.1 migró el control base del gesto sobre el owner de visibilidad Chromium. El siguiente corte integra y prueba el ciclo de tab/foco/fullscreen junto con root, viewport e insets. Después se reincorpora la barra móvil en espacio propio y se valida el flujo de permisos de pantalla. No autorizar build mientras el gate de readiness siga en FAIL.
