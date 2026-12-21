---
name: Testing
description: Estrategia y evidencias de pruebas para Home Energy AI (JUnit/Spring Boot, unitarias, integración y contrato MCP) con datos deterministas y sin tocar Home Assistant real. Usar al diseñar, escribir, ejecutar o revisar pruebas y al reportar resultados.
---

# Testing — Home Energy AI

El objetivo de una prueba es producir **evidencia reproducible** de que un criterio de
aceptación o una invariante se cumple. Una prueba no ejecutada no es evidencia.

## Cuándo usar esta skill

- Diseñar la estrategia de pruebas de una feature.
- Escribir pruebas en `src/test/**` o `src/integrationTest/**`.
- Revisar si los criterios de aceptación están cubiertos (`code-reviewer`).
- Comunicar resultados y limitaciones.

## Pirámide y tipos

- **Unitarias** (mayoría, rápidas, sin Spring si es posible): dominio energético,
  normalización de signos, conversiones, redondeo, reglas de tarifa, validaciones,
  mapeo de nombres de entidad, estados límite y errores.
- **Integración de aplicación**: contexto Spring, propiedades, serialización, clientes
  externos simulados (WireMock/`MockRestServiceServer`/dobles propios según dependencias
  aprobadas), persistencia si existe.
- **Contrato MCP/Home Assistant**: fixtures con respuestas representativas de
  `GetLiveContext` (nombres exactos, `unavailable`, valores firmados) y verificación de que
  el adaptador no rompe con cambios de forma. No requiere HA real.
- **End-to-end**: solo si el entorno lo permite y con dobles; **nunca** contra Home
  Assistant de producción en tests automatizados.

Usa las herramientas y versiones gestionadas por el BOM de Spring Boot (JUnit, AssertJ,
Mockito, Spring Boot Test…). No añadas dependencias de test sin justificarlas; el
`test-engineer` no edita build files: si falta una dependencia, lo pide al orquestador.

## Determinismo y datos

- Sin red, sin reloj real (inyecta `Clock`), sin aleatoriedad sin semilla, sin orden de
  tests dependiente.
- Fixtures versionados y pequeños; anonimiza datos reales del hogar antes de usarlos.
- Usa nombres exactos de `entities.yaml` en los fixtures (incluye casos con acentos,
  comas y fullwidth para probar el matching).
- Para energía: incluye pares import/export con signos mezclados, valores cero, negativos
  donde la convención lo permita, `unavailable`/`unknown`, huecos y cambio de día/mes.

## Estructura y nombres

- `src/test/java/...` para unitarias/integración; `src/integrationTest/java/...` para
  integración si se configura ese source set.
- Nombre descriptivo: `Metodo_Condicion_ResultadoEsperado` o `should_..._when_...`.
- Patrón Arrange-Act-Assert; una razón de fallo por test; sin lógica condicional compleja
  en las aserciones.
- Cada test relevante debe poder rastrearse a un `REQ-xxx`/criterio de aceptación.

## Evidencias

Registra siempre:

```text
Comando: ./gradlew test
Salida: BUILD SUCCESSFUL / FAILED (resumen real, nº de tests, fallos)
Alcance: qué clases/paquetes se ejecutaron
Trazabilidad: criterios cubiertos y huecos
```

Si no existe wrapper o proyecto Gradle, escribe **NO EJECUTADO** con la causa; puedes
dejar las pruebas preparadas solo si el diseño ya está aprobado, pero no afirmes que pasan.

## Al corregir fallos

- Si falla una prueba por un defecto de producción, no edites `src/main/**`: devuelve al
  orquestador el caso mínimo reproducible y la salida.
- Si falla tu prueba, corrige la prueba solo si la expectativa era incorrecta; si no,
  mantén la prueba roja como evidencia del defecto.
- No desactives tests (`@Disabled`) sin justificación y registro de la deuda.

Checklist: `references/test-checklist.md`.
