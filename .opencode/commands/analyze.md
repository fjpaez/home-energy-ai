---
description: Analiza una petición o el estado del repositorio, delega requisitos y riesgos, y produce un análisis accionable sin implementar código.
agent: orchestrator
---

Analiza el siguiente tema o petición para Home Energy AI: $ARGUMENTS

Si `$ARGUMENTS` está vacío, pide al usuario que concrete qué quiere analizar y no avances.

Trabaja como **orchestrator**:

1. Lee `AGENTS.md`, `docs/sdlc/project-context.md`, `docs/sdlc/README.md`,
   `docs/sdlc/quality-gates.md` y el estado real de `docs/requirements/`,
   `docs/architecture/`, `docs/adr/` y (si afecta) `docs/ha-entities.md` + `entities.yaml`.
2. Delimita el objetivo, alcance, fuera de alcance y supuestos. No desarrolles
   funcionalidades energéticas ni escribas código.
3. Delega en `product-owner` la redacción de un análisis/borrador de requisitos en
   `docs/requirements/` (objetivo, usuarios, necesidades, preguntas abiertas y riesgos).
   Si el tema toca arquitectura, Home Assistant o seguridad, delega en paralelo una nota
   breve a `architect` y/o `security-reviewer` (solo lectura; no editan en este comando).
   Recuerda a cada subagente que no puede delegar ni salir de su ámbito.
4. Verifica las evidencias devueltas leyendo los archivos creados. No aceptes afirmaciones
   sin respaldo.
5. Si el análisis cambia el estado/alcance/riesgos, actualiza
   `docs/sdlc/project-context.md` (tu único ámbito de edición directo).
6. Responde con este formato:
   - **Resumen ejecutivo**
   - **Hallazgos verificados** (con rutas)
   - **Requisitos preliminares y preguntas abiertas**
   - **Riesgos y restricciones de dominio** (HA, dos contabilidades, QNAP)
   - **Decisiones que requerirán ADR**
   - **Siguiente comando recomendado** (`/design`, `/feature`, etc.) y evidencias.

No modifiques Home Assistant, no publiques, no despliegues ni borres información.
