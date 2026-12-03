# R1.1 · Núcleo móvil

El candidato aplica dos módulos sobre `dddaafb376caed960222ec039fe068737c3bb2db`. El primero fija la marca pública **Archium**. El segundo porta Pull to Reveal a la ruta de overscroll nativa de M159. Se mantuvo Chromium como owner de offsets, superficie web, foco, fullscreen y refresh. Los mecanismos históricos de pestañas, perfiles y preferencias siguen disponibles en el baseline protegido.

```mermaid
flowchart LR
  GN --> ToolbarManager
  GN --> SwipeRefreshHandler
  GN --> PullReveal[ArcPhonePullReveal]
  TabModel --> ToolbarManager
  Omnibox --> ToolbarManager
  JNI[Overscroll JNI de Chromium] --> SwipeRefreshHandler
  SwipeRefreshHandler --> PullReveal
  SwipeRefreshHandler --> Refresh[SwipeRefreshLayout]
  PullReveal --> Controls[Visibilidad nativa de browser controls]
  ToolbarManager --> Controls
  Insets[IME e insets nativos] --> Compositor
  Controls --> Compositor[C++ y compositor Chromium]
  Recursos[Recursos Portal y app_name] --> APK
  GN --> APK
```

La adaptación conserva el primer umbral de 24 dp y una zona reservada de 64 dp de R5. El sobrante pasa a SwipeRefreshLayout, que conserva su propia distancia de activación, accesibilidad, háptica y recarga. M159 muestra controles con el delegado nativo. El candidato prescinde de traslación de ContentView, gap decorativo, favicon adicional y escalado artificial del gesto de refresh. El exceso requerido para refrescar desde una barra oculta aumenta respecto de R5. Esta diferencia requiere QA.

ToolbarManager vincula el handler al tab visible y lo desvincula para tab no interactivo, foco de la omnibar, destrucción y fullscreen. La ruta actúa únicamente con controles superiores ocultos en la presentación de teléfono. Chromium mantiene manejo de gestos laterales y de borde inferior. La prueba de escritorio ejercita deriva de distancia, una sola notificación, cancelación y reset. Quedan pendientes multitouch, TalkBack, teclado, rotación, cambios de tab y fullscreen en un dispositivo.

## R1.2 · Navegación inferior

`TabbedRootUiCoordinator` entrega a `ToolbarManager` un host de `ChromeTabbedActivity` para la vista de teléfono. `ArcPhoneNavigation` aporta el contenido y las acciones R5 a `BottomControlsCoordinator`. La fila reservada de 76 dp se registra como `BOTTOM_APP_BAR`. El stack nativo calcula sus alturas y offsets junto a las demás capas. El mediador recibe IME, fullscreen y eventos de edge-to-edge. El compositor, `ToolbarControlContainer` e `InsetObserver` conservan sus contratos M159. Los botones respetan los márgenes laterales de gestos y recortes que llegan con los insets de ventana.

La barra usa el acabado opaco de R5 y su menú se presenta con el `BottomSheetController` de Chromium. El toolbar desvincula Pull to Reveal si el teclado oscurece la ventana. El motor aislado y el reparto de distancia hacia `SwipeRefreshHandler` siguen en el módulo R1.1. Queda pendiente medir en Android la geometría y el reparto de gestos con la barra presente, incluidos el modo compacto, la barra de direcciones inferior, Hub, la navegación por gestos y por tres botones, teclado, rotación, fullscreen y cambios de pestaña.

## R1.3 · Contratos y cobertura

M159 usa la omnibox superior por defecto. `ToolbarManager` observa la posición efectiva y retira la fila Archium al mover la omnibox abajo. Conserva la elección del usuario y libera los observadores de posición, IME y contador al destruir el toolbar. El delegado toma el estado inicial del teclado al registrarse. El host descarta pestañas en proceso de cierre. La altura de 76 dp sigue siendo provisional.

| Estado en el candidato | Funcionalidad |
| --- | --- |
| Nativa Chromium M159 | Favoritos y carpetas, historial, descargas, gestión de pestañas e incógnito, gestor de contraseñas Chromium, preferencias, reproducción y captura de cámara y micrófono |
| Archium recuperada | Identidad Portal, acciones y menú de navegación R5, modo compacto, Pull to Reveal y acceso a favoritos desde el menú |
| Archium pendiente | Superficies R5 de favoritos y espacios, atajos y preferencias de apariencia propios, restauración o migración de datos R5 comprobada |
| Desktop fuera de alcance | Superficie lateral y flujo de escritorio, split view y puentes históricos DeX |
| Frost aplazado | Cristal, readback de compositor, contraste de barras y progreso perimetral |
| Opcional aislada | Captura de pantalla de la variante pública. El proveedor de picker requiere registro y QA antes de reactivar |

La ejecución Android debe medir la reserva del viewport y el desplazamiento en rotación, teclado, pantalla completa, Hub, tabs, tablets y plegables. Las comprobaciones de fuente y AAPT2 cubren el contrato de recursos y el camino de control. La aprobación visual y funcional requiere un candidato Android.
