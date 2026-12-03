# Archium 2 · Frost Design System

[Render aprobado](reference/archium2-frost-approved.png) y [referencia complementaria de barra inferior](reference/archium2-frost-bottom-bar.png). Se conservaron los PNG originales. [SHA-256](reference/SHA256SUMS).

## Superficies y estados

- En estado expandido, la omnibar flota arriba con cristal blanco neutro, blur del contenido situado detrás, bordes suaves, sombra discreta y controles monocromáticos. El indicador superior de Pull to Reveal y la barra de estado se integran con la zona superior.
- Durante la navegación, los controles pueden retraerse. El gesto descendente recupera la omnibar de manera fluida. Mantener continuidad en la zona superior, conservar la semántica de pull-to-refresh y respetar los gestos del sistema, TalkBack y foco de teclado.
- La barra inferior forma parte del producto y su geometría está pendiente de validación. Debe ser compacta, blanca y esmerilada. Respetar IME, navegación por gestos y límites de interacción. Los controles web cercanos al borde deben poder verse y activarse.
- Usar el logo oficial Portal del repositorio. El símbolo del render es ilustrativo. La página Samsung es contenido de muestra y se debe renderizar como cualquier sitio.
- Medir en dp y sp. Derivar layout de insets, constraints, orientación y tamaño de ventana. Adaptar tonos y contraste al tema del sistema. Excluir degradados multicolor, fotos de fondo, neón, bordes luminosos, cápsulas desproporcionadas e iconos gruesos.

## Integración y verificación

| Superficie | Puntos de integración que se deben portar o revisar |
| --- | --- |
| Omnibar y gesto | ToolbarManager, ToolbarControlContainer, ArcPhonePullReveal, SwipeRefreshHandler |
| Compositor y zona superior | CompositorView, BrowserControlsManager, StatusBarColorController, InsetObserver |
| Barra inferior y teclado | ArcPhoneNavigation, TabbedRootUiCoordinator y owner nativo de controles/insets |
| Tema, home y marca | ArcPhoneGlass, ArcPhoneStatusFade, ArcPhonePalette, recursos Portal, settings y coordinadores de favoritos |

Validar con capturas reales de omnibar expandida y retraída, Pull to Reveal, scroll, home, barra inferior, selector de pestañas, menú, tema oscuro e IME. Cubrir teléfono compacto y grande, tablet, plegable, rotación y dos fabricantes o más. Comparar con la referencia aprobada y verificar que el navegador conserva el render y los eventos del sitio. Prohibir capturas continuas y copias completas del frame para producir blur.
