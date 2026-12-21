---
description: "Coordina el ciclo completo de una feature: requisitos, diseño, implementación, pruebas, revisión y seguridad, con evidencias."
agent: orchestrator
---

Coordina el ciclo de vida completo de esta feature o cambio: $ARGUMENTS

Si `$ARGUMENTS` está vacío, pide una descripción concreta del resultado esperado y no
avances. No implementes código ni tests directamente: delega.

Trabaja como **orchestrator** y sigue las puertas de `docs/sdlc/quality-gates.md`:

1. **Preparar**: lee `AGENTS.md`, `docs/sdlc/project-context.md`, requisitos (`docs/requirements/`),
   arquitectura (`docs/architecture/`) y ADR aplicables. Comprueba si el requisito y el
   diseño existen y están aprobados. Si faltan, delega primero en `product-owner` y/o
   `architect` (y usa `/analyze` o `/design` si necesita intervención del usuario).
2. **Planificar**: escribe un plan breve por pasos con criterios de aceptación y agentes
   responsables. Si hay decisiones abiertas que requieran autorización humana, pregunta
   antes de continuar.
3. **Implementar**: delega en `backend-developer` los cambios de `src/main/**` y build;
   en `devops-engineer` solo si hay Docker/CI/runbook afectado. Pasa contexto, contratos,
   restricciones y evidencia esperada. No toques tú esos archivos.
4. **Probar**: delega en `test-engineer` la escritura/ejecución de pruebas y la matriz de
   trazabilidad. Si no existe build/wrapper, exige que lo declare como bloqueo, no como
   éxito.
5. **Revisar**: delega en `code-reviewer` y `security-reviewer` (solo lectura). Pídeles
   severidad, archivo:línea, impacto y remediación. Si hay hallazgos críticos/altos o
   errores, reabre a `backend-developer`/`test-engineer` y repite hasta corregir o
   documentar el bloqueo.
6. **Verificar aceptación**: contrasta cada criterio con evidencia real (archivos, comandos y
   salida). Verifica personalmente lo verificable; no confíes solo en el informe.
7. **Registrar**: actualiza `docs/sdlc/project-context.md` y crea un informe breve en
   `docs/sdlc/reports/` si procede. Asegúrate de que las decisiones nuevas tienen ADR.
8. **Cerrar o bloquear**: entrega estado, cambios por autor, evidencias, decisiones, riesgos
   y autorizaciones pendientes. No despliegues, no publiques, no modifiques Home Assistant
   ni borres información sin autorización humana explícita; si hace falta, deja el paso
   preparado y pídelo. No declares terminado nada sin evidencias.
