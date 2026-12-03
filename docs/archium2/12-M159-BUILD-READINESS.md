# R1.1 · Preparación de compilación

**NO-GO.** Se preparó un workflow manual, un target ARM64 y verificación de identidad. El gate de readiness falla antes de consumir un runner de compilación. R1.2 añade preflight textual para cinco módulos. La compatibilidad Java/JNI/GN, la instalación, el QA Android y la disponibilidad de un proveedor de captura en la variante pública siguen pendientes.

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

El primer candidato usa un job de build y un recibo con SHAs de código, config y manifest. No restaura binarios R5 ni aplica checkpoints de Chromium 157. La reanudación incremental y la retención de checkpoints M159 se revisarán con mediciones de SSD, duración y tamaño del primer run. El paso exacto de recuperación es corregir el fallo reproducido con el mismo pin y manifest y ejecutar nuevamente solo cuando se autorice. La automatización usa variables de runner y depot_tools todavía pendientes de verificación.

Fuentes: [límites de Actions](https://docs.github.com/en/actions/reference/limits), [runner specs](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), [requisitos de Chromium M159](https://chromium.googlesource.com/chromium/src/+/dddaafb376caed960222ec039fe068737c3bb2db/docs/android_build_instructions.md).
