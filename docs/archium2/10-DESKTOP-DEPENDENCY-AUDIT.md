# R1.1 · Dependencias de escritorio

El corte M159 mantiene navegadores, pestañas, rail, grupos y multiwindow upstream. Las retiradas se refieren a overrides Archium en el conjunto móvil y dejan los componentes y pruebas de R5 en su archivo histórico.

| Sistema histórico | Dependencias que salían de su módulo | Decisión M159 |
| --- | --- | --- |
| Sidebar y filas de pares | TabListMediator, NestedLayoutDelegate, binders, coordinación de acciones y recursos de pares | Omitir proyección y acciones Arc split. Conservar modelos, drag, pin y grupos nativos. |
| Split scene | StaticLayout, StaticTabSceneLayer, compositor, WebContents y WebPreferences | Conservar la escena M159 y quitar de esta integración las políticas Arc split, sus consumidores y los overrides de viewport. |
| Barra y omnibox Desktop | ToolbarTablet, LocationBarTablet, dropdown, Extensiones, GN y pruebas de coordenadas | Conservar jerarquía nativa y menú anclado al botón original. Los hooks de navegación móvil comparten otros componentes y se revisan aparte. |
| Cámara y PiP de escritorio | CameraOrientation Java/JNI/C++, políticas Blink, hooks de ventanas | Quedan fuera del conjunto móvil. Conservar PiP y cámara nativos. Screen sharing Android requiere una decisión independiente debido a las diferencias de consentimiento. |
| Contraseñas y preferencias | Flags de local passwords, import, backend, factory y sidebar.state | Mantener propietario Chromium de importación y almacenamiento. El historial ya deshabilitaba local passwords. Validar perfil ficticio con contraseñas antes de aprobar actualización. |

Los casos históricos de coordenadas de la barra Desktop y proyección de split se consideran retirados con evidencia del alcance M159, pero se mantienen ejecutables sobre R5. Los hooks de tablets, plegables, teclado/mouse y ventanas de Chromium se preservan en el código upstream. Su comportamiento en Archium requiere QA.
