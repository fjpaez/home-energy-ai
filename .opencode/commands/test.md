---
description: Diseña, escribe y ejecuta pruebas para el alcance indicado, con matriz de trazabilidad y evidencia real.
agent: test-engineer
---

Diseña y ejecuta las pruebas para: $ARGUMENTS

Si `$ARGUMENTS` está vacío, pide el alcance (requisito, US, clase o cambio) y no avances.
Actúa como **test-engineer**: solo editas `src/test/**`, `src/integrationTest/**` (y sus
rutas equivalentes en módulos); no modificas `src/main/**`, build files ni ADRs.

1. Lee `AGENTS.md`, `docs/sdlc/project-context.md`, los criterios de aceptación en
   `docs/requirements/`, los contratos en `docs/architecture/`, ADR aplicables y el código
   de producción (solo lectura). Carga la skill `testing` y, si aplica, `energy-domain` o
   `home-assistant`.
2. Extrae los casos: feliz, límites, errores, datos inválidos, unidades, signos
   import/export, separación de las dos contabilidades, determinismo (reloj inyectado).
   Nunca uses Home Assistant real ni datos reales sin anonimizar.
3. Si no existe proyecto Gradle/wrapper o las pruebas no son ejecutables, decláralo como
   **NO EJECUTADO / BLOQUEADO** con la causa; puedes preparar pruebas solo si el diseño y
   el código existen, sin afirmar que pasan.
4. Implementa las pruebas en tus directorios permitidos.
5. Ejecuta `./gradlew test` y/o `./gradlew integrationTest` cuando existan. Registra el
   comando exacto, código de salida y resumen real de resultados.
6. Si un fallo es de producción, no toques `src/main/**`: devuelve el caso mínimo
   reproducible al orquestador. Corrige solo errores de tus pruebas.
7. Entrega: archivos, comandos/resultados reales, matriz criterio → prueba, huecos de
   cobertura, defectos y cambios necesarios en producción/build.
