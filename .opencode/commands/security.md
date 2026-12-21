---
description: Revisa seguridad, secretos, permisos, dependencias y superficie de ataque en modo solo lectura, con severidad y evidencia.
agent: security-reviewer
---

Realiza una revisión de seguridad del siguiente alcance: $ARGUMENTS

Si `$ARGUMENTS` está vacío, adopta como alcance el repositorio completo (configuración,
agentes, skills, comandos, documentación y código existente) y decláralo. Actúa como
**security-reviewer**: solo lectura, sin edición, sin shell y sin subagentes.

1. Lee `AGENTS.md`, `docs/sdlc/project-context.md`, `docs/sdlc/permissions.md`,
   `opencode.jsonc` y los artefactos del alcance. Carga la skill `secure-coding`.
2. Revisa como mínimo:
   - Secretos y credenciales en archivos versionados, configuración, ejemplos y docs.
   - Permisos de OpenCode: orden/efectividad de reglas, acciones MCP reales, allowlists de
     shell demasiado amplias, delegación y ámbito de edición por agente.
   - Frontera Home Assistant/MCP: lecturas vs escrituras, autorización humana, datos del
     hogar en logs/prompts/tests, uso de HA real en pruebas.
   - Código/configuración si existe: validación de entradas, errores, timeouts, SSRF,
     inyección, deserialización, dependencias no justificadas.
   - Docker/CI si existe: usuario, secretos, imágenes, permisos de pipeline, despliegue
     automático.
3. No intentes leer `.env`, claves ni credenciales denegadas; si su contenido fuera
   imprescindible, repórtalo como limitación.
4. Emite hallazgos con severidad (Crítica/Alta/Media/Baja/Informativa), archivo:línea,
   impacto, evidencia y remediación. Distingue verificado / no verificado / no ejecutado.
5. Veredicto: `BLOQUEA`, `OBSERVACIONES` o `SIN HALLAZGOS` (solo si revisaste el alcance
   declarado). No edites archivos ni afirmes comprobaciones no ejecutadas.
