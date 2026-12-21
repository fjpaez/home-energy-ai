---
description: Prepara un release y verifica puertas de calidad; nunca despliega, publica ni modifica HA sin autorización explícita.
agent: orchestrator
---

Prepara la evaluación de release para: $ARGUMENTS

Si `$ARGUMENTS` está vacío, pide la versión/alcance del release o usa el estado actual del
repositorio declarándolo. Actúa como **orchestrator**: coordinas, verificas y presentas;
no implementas ni publicas.

1. **Requisitos y alcance**: lee `AGENTS.md`, `docs/sdlc/project-context.md`,
   `docs/sdlc/quality-gates.md` (G6/G7), requisitos y ADR aplicables. Lista qué entra y qué
   no entra en el release.
2. **Evidencias de calidad**: reúne y verifica evidencia real de compilación, pruebas
   (`./gradlew ...`), revisión de código y revisión de seguridad. Si falta alguna, el
   release queda **BLOQUEADO** hasta corregirla o justificarla explícitamente. No inventes
   resultados; si el repo aún no tiene build/tests, decláralo como bloqueo.
3. **Decisiones**: comprueba que las decisiones relevantes están en ADR y que
   `docs/sdlc/project-context.md` está actualizado.
4. **Artefactos**: si hay Docker/CI que preparar, delega en `devops-engineer` la
   preparación de Dockerfile/Compose/versionado/runbook y revisa su evidencia. Recuerda:
   preparar no es desplegar.
5. **Puertas humanas**: presenta la checklist de lo que requeriría autorización explícita
   (despliegue en QNAP, `docker push`, publicación, `git push`, mutaciones HA). No ejecutes
   ninguna de esas acciones sin autorización humana explícita; `git push` está denegado por
   política. Si el usuario ya autorizó una acción concreta, indícalo y deja que la
   aprobación de herramienta correspondiente se produzca; no la eludas.
6. **Informe final**:
   - Versión/alcance propuesto
   - Puertas G0–G6: evidencia real por puerta (o bloqueo)
   - Riesgos residuales y hallazgos aceptados
   - Acciones preparadas y comandos exactos que quedan **pendientes de autorización**
   - Paso siguiente y responsable humano.
