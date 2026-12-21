# ADR-0001 — Harness SDLC agéntico sobre OpenCode V2

- **Estado:** Aceptada
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (solicitud del harness) y architect
- **Requisitos relacionados:** ninguno de producto; requisitos del encargo del harness

## Contexto

El repositorio `home-energy-ai` contiene documentación de descubrimiento de Home Assistant
(`docs/ha-entities.md`, `entities.yaml`) y un `opencode.jsonc` con configuración válida de
OpenCode **v2.5.1** (formato V2: lista `permissions` con `action`/`resource`/`effect`,
`mcp.servers`, MCP remoto `homeassistant`). No es todavía un repositorio git ni tiene
build/tests. Se quiere un sistema de desarrollo semiautónomo con agentes especializados,
skills, comandos, permisos, validaciones y registro de decisiones, usando las capacidades
nativas instaladas y sin inventar formatos ni modelos.

## Decisión

Se adopta un **Agentic SDLC Harness nativo de OpenCode V2** con:

- 8 agentes en `.opencode/agents/*.md` (frontmatter YAML V2, sin fijar `model`): un
  `orchestrator` primario y por defecto (`default_agent`) y 7 especialistas
  (`product-owner`, `architect`, `backend-developer`, `test-engineer`, `security-reviewer`,
  `code-reviewer`, `devops-engineer`), con permisos acotados por ámbito y solo el
  orquestador autorizado a lanzar subagentes.
- 7 skills en `.opencode/skills/<id>/SKILL.md` con referencias de apoyo.
- 7 comandos en `.opencode/commands/*.md`: `/analyze`, `/design`, `/feature`, `/test`,
  `/review`, `/security`, `/release`.
- Política de permisos en `opencode.jsonc` (lista ordenada; gana la última coincidencia):
  lectura con secretos denegados; edición acotada por agente; shell `ask` por defecto con
  `./gradlew *` permitido; `git push *` denegado; escrituras MCP de HA en `ask` para el
  orquestador y `deny` para especialistas; despliegue/publicación/borrado en `ask`;
  `external_directory *` en `ask`.
- `docs/sdlc/project-context.md` cargado como instrucción persistente mediante
  `instructions`; gobernanza y puertas de calidad en `docs/sdlc/`.
- Validación reproducible con `scripts/validate-harness.py` contra la API local de OpenCode.

Se conserva la configuración previa de `opencode.jsonc` (reglas existentes, MCP
`homeassistant`, `$schema`) y el contenido previo de `AGENTS.md`.

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes | Motivo de descarte |
|---|---|---|---|
| Configuración V1 (`agent`, `permission` singular, `tools`) | Conocida | Deprecada en V2; no corresponde a v2.5.1 | No es el formato nativo instalado |
| Definir agentes/comandos solo en `opencode.jsonc` | Un solo archivo | Peor mantenibilidad, prompts extensos en JSONC | Se prefieren archivos Markdown nativos, con JSONC para lo global |
| Permitir delegación en cascada | Más autonomía | Riesgo de descontrol, contexto y permisos | Orquestación centralizada y trazable |
| Fijar un modelo en agentes | Reproducibilidad de modelo | Requiere inventar/elegir IDs no solicitados y podría no estar disponible | Se omite `model`; se hereda el de la sesión |

## Consecuencias

- **Positivas:** formato nativo verificado; separación de responsabilidades; puertas humanas
  explícitas; configuración existente preservada; validación automatizada.
- **Negativas:** los revisores no ejecutan shell (no pueden generar diff ni análisis de
  dependencias por sí mismos); el flujo depende del orquestador para contexto y Diff.
- **Riesgos:** que un futuro cambio de versión de OpenCode altere el formato V2 → el script
  de validación y la documentación de versión (v2.5.1) sirven de detección temprana.
- **Pruebas/verificación:** `python scripts/validate-harness.py`; resultados reales en
  `docs/sdlc/validation.md`.

## Revisión futura

Si se actualiza OpenCode a una versión mayor que cambie el formato de configuración,
permisos o descubrimiento de skills/agentes/comandos.
