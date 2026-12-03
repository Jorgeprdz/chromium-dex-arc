# Auditoría de arquitectura

| Componente y evidencia en código | Clase | Decisión |
| --- | --- | --- |
| Portal, assets y overlay de 18 recursos de launcher | KEEP | Mantener las imágenes aprobadas, aliases nativos y package `app.archium.android`. |
| ArcPhonePullReveal y SwipeRefreshHandler; hooks en ToolbarManager y pruebas específicas | PORT | Conservar transferencia de gesto a refresh y restauración de controles. Validar cancelación, teclado y accesibilidad. |
| ArcPhoneNavigation, ArcPhoneGlass, ArcPhoneStatusFade y ArcPhonePalette | REFINE | Preservar controles e insets útiles. Revisar Aura y readback regional bajo el contrato Frost. |
| ToolbarManager, BrowserControlsManager, coordinador raíz, InsetObserver, StatusBarColorController y EdgeToEdgeSystemBarColorHelper | PORT | Mantener ownership Chromium de viewport, teclado e insets. Revisar tablet y foldable antes de retirar hooks. |
| Vertical tabs, escritorio integrado, sidebar, edición de grupos y split scene | REVIEW | Rastrear dependencias Java, C++, JNI, GN y rutas de pantalla ancha. Retirar solo variantes exclusivas de escritorio con evidencia. |
| TabModel, historial, descargas, sesiones, incógnito y configuración | KEEP | Mantener los owners y formato de perfil Chromium. Revisar los hooks de tabs y settings que atraviesan el parche. Prueba runtime pendiente. |
| Favoritos, colección y launcher | PORT | Revisar semántica de proveedores BookmarkModel, carpetas y geometría. Mantener los datos existentes y distinguir la home nativa del layout Arc. |
| PiP, cámara, media y preferences en Java/C++/JNI | REVIEW | Priorizar funciones Chromium nativas. Verificar permisos, alcance, contratos JNI y cobertura, incluir fullscreen y cambios de modo de ventana. |
| Branches de código específicos de proveedor o escritorio | REVIEW | El manifest incluye comentarios Samsung. Comparar con el manifest upstream y preservar comportamiento nativo de Android para multiwindow. |
| Almacén local histórico de contraseñas | REVIEW | `enable_archium_local_passwords = false` en la base. Preservar gestión nativa y datos existentes. Identificar migración de datos legados antes de cualquier retirada. |
| Firma, versión y distribución | KEEP | El build verifica firma con apksigner y publica SIGNATURE.txt. La comparación de certificado y versionCode con el APK distribuido queda pendiente. |
| Harness Python, Robolectric, fixtures Android, probes C++ y GN, workflows y receipts | KEEP | Mantener pruebas relevantes. Documentar prerrequisitos Linux/Android y actualizar pins antes de la siguiente validación. |

Las 247 rutas del diff y sus hashes están en [la evidencia de aplicabilidad](patch-applicability.json). El diff mezcla módulos de producto con puntos de enlace genéricos. Una coincidencia textual en 159 solo demuestra aplicabilidad, y el inventario funcional no acredita ejecución de las rutas en Android.
