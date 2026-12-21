---
description: Diseña la arquitectura, contratos y ADRs para un requisito aprobado, sin escribir código de producción.
agent: architect
---

Diseña la solución para: $ARGUMENTS

Si `$ARGUMENTS` está vacío o no existe un requisito/criterio de aceptación relacionado en
`docs/requirements/`, detente y explica exactamente qué falta; no diseñes sobre supuestos.

Actúa como **architect** (solo puedes editar `docs/architecture/**` y `docs/adr/**`; no
tienes shell):

1. Lee `AGENTS.md`, `docs/sdlc/project-context.md`, los requisitos aplicables, los ADR
   existentes (`docs/adr/README.md`) y la arquitectura actual. Carga las skills
   `architecture-decisions` y las de dominio que apliquen (`home-assistant`,
   `energy-domain`, `java-spring-boot`, `secure-coding`, `docker-deployment`).
2. Diseña: componentes y límites, flujos de datos, contratos (entradas/salidas/errores/
   unidades), modelo de datos, configuración, seguridad, observabilidad, rendimiento en
   QNAP 8 GB y estrategia de pruebas/operación.
3. Contrasta con las restricciones reales de Home Assistant (sin `entity_id` en MCP, 20
   herramientas, sin servicios genéricos, dos contabilidades de energía separadas) y con el
   stack Java 25 / Spring Boot 4.x / Gradle 9.7.1 / Spring AI. No inventes versiones.
4. Documenta cada decisión relevante como ADR en `docs/adr/ADR-NNNN-slug.md` usando
   `docs/adr/template.md`. Usa `Propuesta` si requiere aprobación humana; actualiza el
   índice `docs/adr/README.md`.
5. Escribe/actualiza la documentación en `docs/architecture/`, incluyendo alternativas
   descartadas, riesgos, supuestos y trazabilidad a requisitos/criterios de aceptación.
6. Verifica que cada criterio de aceptación afectado tiene respuesta y forma de comprobarse.
7. Devuelve: archivos y ADR creados, decisiones, contratos, riesgos, supuestos, dudas
   abiertas y qué debe autorizarse antes de implementar. No escribas código ni tests.
