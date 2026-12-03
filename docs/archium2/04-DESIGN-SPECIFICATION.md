# Archium 2 · White Frosted Glass

El [contrato Frost](design/DESIGN-CONTRACT.md) traduce los renders aprobados a estados, componentes y criterios de prueba. El rediseño queda para una fase posterior a la estabilización del motor.

- La omnibar superior usa el flujo Chromium de seguridad, navegación y foco. Reutilizar los puntos de unión de ToolbarManager y ArcPhonePullReveal.
- La barra de estado pertenece al flujo edge-to-edge de Chromium. La barra inferior usa insets y límites de toque propios, con contenido desplazable hasta el último control de la web.
- Integrar blur con composición nativa donde la separación de superficies y el costo lo permitan. Medir GPU, memoria, batería y estabilidad térmica. Mantener una superficie neutra semitranslúcida con la misma geometría cuando el efecto sea costoso.
- La home usa favoritos en cuadrícula, lectura en tarjetas y accesos compactos a favoritos, historial e incógnito. Mantiene la omnibar arriba. Usar tema oscuro neutro con contraste accesible.
- Mantener Aura discreta y subordinada a la legibilidad. Auditar la ruta de readback regional existente y validar el costo antes de retenerla.

**Nombre comercial:** Archium. Archium 2 y Frost son nombres de desarrollo. El launcher usa el logo Portal y el texto Archium. El APK se identifica como Archium.apk.
