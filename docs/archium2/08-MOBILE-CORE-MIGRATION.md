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

TabbedRootUiCoordinator, compositor, insets, Activity y omnibox usan su implementación M159 en el candidato. Restaurar selectivamente los hooks de `ArcPhoneNavigation` y comprobar que la barra inferior dispone de espacio propio. El corte actual usa navegación Chromium y no incorpora la barra propia de Archium ni las superficies Frost.
