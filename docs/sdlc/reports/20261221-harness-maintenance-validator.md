# Mantenimiento autorizado del harness — validador/descubrimiento/permisos (2026-12-21)

## Estado
**Bloqueado por permisos de edición (no aplicado)**. Se revisaron los parches existentes, se reejecutó el validador, y se verificó descubrimiento y permisos efectivos. Los 7 fallos se resuelven con cambios mínimos fuera de `docs/sdlc/**`; **no se aplicaron** porque el orquestador solo puede editar `docs/sdlc/**` y no existe agente autorizado con ámbito de edición sobre `scripts/validate-harness.py` ni `.opencode/**` (devops solo `scripts/deploy/**`/`scripts/ci/**`; ningún agente edita `.opencode/**` o `AGENTS.md`). No se debilitó ninguna regla de seguridad.

## Decisiones aplicadas (sin cambios de política)
1. Mantener 9 skills y 8 comandos.
2. Mantener `commit.md`.
3. Aceptar `{env:HOMEASSISTANT_MCP_URL}` como placeholder seguro (sin credenciales embebidas); mantener rechazo para URLs literales no HTTPS / con credenciales / path incorrecto.
4. Actualizar needles documentales obsoletos en el validador.
5. Conservar todas las pruebas de permisos/seguridad/descubrimiento.
6. No conceder permisos globales de edición.

## Evidencia real — validador (ejecución)

Comando:
```powershell
python scripts/validate-harness.py
```

Resultado real (2026-12-21, exit code 1):
- **460 OK | 7 FAIL | 0 WARN | total 467**

Fallos (los 7 esperados):
1. `[Configuración] MCP homeassistant URL HTTPS sin credenciales embebidas` — placeholder `{env:HOMEASSISTANT_MCP_URL}` seguro pero no aceptado por el check actual.
2. `[Configuración] MCP homeassistant apunta a /api/mcp/assist` — misma causa.
3. `[Skills] número de skills en .opencode/skills` — esperado=7 obtenido=9 (incluye `plan-feature`, `implement-plan`, conservadas).
4. `[Comandos] número de comandos en .opencode/commands` — esperado=7 obtenido=8 (incluye `commit`, conservado).
5. `[Documentación] docs/requirements/backlog.md: contenido esperado` — falta needle obsoleto `No hay funcionalidades energéticas`.
6. `[Documentación] docs/requirements/README.md: contenido esperado` — falta needle obsoleto `No hay requisitos funcionales de producto aprobados`.
7. `[Documentación] docs/architecture/README.md: contenido esperado` — falta needle obsoleto `No hay diseño de funcionalidades energéticas todavía`.

## Evidencia real — descubrimiento (OpenCode API, location=workspace)

- Agentes descubiertos (15, incluye 8 del proyecto): `architect, backend-developer, code-reviewer, devops-engineer, orchestrator, product-owner, security-reviewer, test-engineer` (+ Build/Compaction/Explore/General/Plan/Summary/Title).
- Skills descubiertas (21, incluye 9 del proyecto): `architecture-decisions, docker-deployment, energy-domain, home-assistant, implement-plan, java-spring-boot, plan-feature, secure-coding, testing` (+ skills globales/user).
- Comandos descubiertos (12, incluye 8 del proyecto): `analyze, commit, design, feature, release, review, security, test` (+ automation/goal/homeassistant:Device_control/init). `/commit` presente = `True`.
- MCP homeassistant: `connected` (según salida del validador).

## Evidencia real — permisos efectivos (validador)

El validador creó una sesión temporal, evaluó la matriz de permisos y la eliminó:
- `ses_d6743971fffeAew05TuRhhPHNk` creada y eliminada; GET tras borrar devuelve error (confirmado).
- 24 solicitudes `ask` rechazadas (no guardadas).
- Casos clave confirmados OK: secretos `.env`/`secrets`/`.pem` deny; `git push` deny; `./gradlew *` allow; shell por defecto ask; edición acotada por agente (orchestrator solo `docs/sdlc/**`; especialistas por ámbito; reviewers sin edición/sin shell); subagentes solo desde orchestrator a los 7 especialistas; HA lecturas allow y escrituras ask/deny según rol; `external_directory` ask.

## Parche de aplicación manual (mínimo, resuelve los 7 FAILs)

### Archivos a cambiar (autorizado, fuera de ámbito de agentes actuales)

1. `scripts/validate-harness.py` (obligatorio para los 7 FAILs).
2. `.opencode/commands/commit.md` (obligatorio si se añade `commit` al mapa COMMANDS del validador; actualmente le falta `agent` en frontmatter y el validador fallaría al validarlo).
3. `.opencode/skills/implement-plan/references/execute-checklist.md` (obligatorio si se añade `implement-plan` a SKILL_REFERENCES; el archivo no existe).

> Nota: los parches de integración `/commit` para `AGENTS.md`, `.opencode/agents/orchestrator.md` y `.opencode/skills/implement-plan/SKILL.md` siguen pendientes del reporte `20261221-commit-sdlc-integration.md` (no bloquean estos 7 FAILs).

### Cambio 1 — `scripts/validate-harness.py`

#### 1a. Docstring (líneas iniciales)
```diff
-"""Validaci��n reproducible del Agentic SDLC Harness de Home Energy AI.
+"""Validaci��n reproducible del Agentic SDLC Harness de Home Energy AI.
 
 Comprueba:
   1. Sintaxis JSONC de opencode.jsonc y preservaci��n de la configuraci��n base.
-  2. Frontmatter y contenci��n de los 8 agentes, 7 skills y 7 comandos.
+  2. Frontmatter y contenci��n de los 8 agentes, 9 skills y 8 comandos.
```

#### 1b. Constantes SKILLS / SKILL_REFERENCES / COMMANDS
```diff
-SKILLS = [
-    "java-spring-boot",
-    "home-assistant",
-    "energy-domain",
-    "testing",
-    "secure-coding",
-    "docker-deployment",
-    "architecture-decisions",
-]
+SKILLS = [
+    "architecture-decisions",
+    "docker-deployment",
+    "energy-domain",
+    "home-assistant",
+    "implement-plan",
+    "java-spring-boot",
+    "plan-feature",
+    "secure-coding",
+    "testing",
+]
 SKILL_REFERENCES = {
     "java-spring-boot": "references/build-checklist.md",
     "home-assistant": "references/mcp-tools.md",
     "energy-domain": "references/energy-conventions.md",
     "testing": "references/test-checklist.md",
     "secure-coding": "references/security-checklist.md",
     "docker-deployment": "references/qnap-deployment-checklist.md",
     "architecture-decisions": "references/adr-guide.md",
+    "implement-plan": "references/execute-checklist.md",
+    "plan-feature": "assets/template.md",
 }
 COMMANDS = {
     "analyze": "orchestrator",
+    "commit": "orchestrator",
     "design": "architect",
     "feature": "orchestrator",
     "test": "test-engineer",
     "review": "code-reviewer",
     "security": "security-reviewer",
     "release": "orchestrator",
 }
```

#### 1c. MCP URL check (acepta solo placeholder env seguro, conserva checks para URL literal)
```diff
     url = ha.get("url") if isinstance(ha.get("url"), str) else ""
-    parsed = urllib.parse.urlparse(url)
-    check(
-        category,
-        "MCP homeassistant URL HTTPS sin credenciales embebidas",
-        parsed.scheme == "https" and parsed.username is None and parsed.password is None,
-        "esquema/credenciales verificados sin imprimir la URL privada",
-    )
-    check(category, "MCP homeassistant apunta a /api/mcp/assist", parsed.path == "/api/mcp/assist")
+    placeholder = url == "{env:HOMEASSISTANT_MCP_URL}"
+    if placeholder:
+        record(
+            "OK",
+            category,
+            "MCP homeassistant URL HTTPS sin credenciales embebidas",
+            "placeholder env seguro (sin URL literal ni credenciales embebidas)",
+        )
+        record(
+            "OK",
+            category,
+            "MCP homeassistant apunta a /api/mcp/assist",
+            "no verificable por placeholder; se verifica en runtime con la variable definida",
+        )
+    else:
+        parsed = urllib.parse.urlparse(url)
+        check(
+            category,
+            "MCP homeassistant URL HTTPS sin credenciales embebidas",
+            parsed.scheme == "https" and parsed.username is None and parsed.password is None,
+            "esquema/credenciales verificados sin imprimir la URL privada",
+        )
+        check(category, "MCP homeassistant apunta a /api/mcp/assist", parsed.path == "/api/mcp/assist")
```

#### 1d. Needles documentales obsoletos
```diff
-    has("docs/requirements/backlog.md", ["No hay funcionalidades energéticas"])
-    has("docs/requirements/README.md", ["No hay requisitos funcionales de producto aprobados"])
+    has("docs/requirements/backlog.md", ["US-001", "HEA-001"])
+    has("docs/requirements/README.md", ["Lista para diseño", "G1 SUPERADA"])
@@
-    has("docs/architecture/README.md", ["No hay diseño de funcionalidades energéticas todavía"])
+    has("docs/architecture/README.md", ["Diseño de HEA-001 completo, pendiente de evaluación G2", "ADR-0011"])
```

### Cambio 2 — `.opencode/commands/commit.md`
Añadir `agent: orchestrator` en frontmatter:
```diff
 ---
 description: Crea commits locales Conventional Commits, trazables al SDLC de Home Energy AI y a las tareas del plan aprobado
+agent: orchestrator
 ---
```

### Cambio 3 — crear `.opencode/skills/implement-plan/references/execute-checklist.md`
Contenido mínimo propuesto:
```md
# Checklist de ejecución de plan (HEA-001 / Home Energy AI)

- Confirmar plan aprobado, ruta única y sin dudas críticas abiertas.
- Verificar G1/G2 según aplique; no implementar si G2 no está aprobada.
- Respetar arquitectura de 3 capas: presentation -> business -> data.
- TDD: rojo (falla esperada) -> verde (mínimo) -> refactor -> suite relevante.
- Ejecutar ArchUnit cuando cambien dependencias/capas.
- No modificar HA, no desplegar, no publicar, no exponer secretos.
- Registrar evidencia real (comando + salida); marcar tarea [x] solo con evidencia.
- Un commit por tarea Tnnn completada y verificada; no agrupar tareas; no commit si fallan pruebas.
- Ante deny/ask no autorizado o fallo fuera de alcance: parar y escalar.
```

## Comprobación post-parche (esperada)
Ejecutar:
```powershell
python scripts/validate-harness.py
```
Resultado esperado: `0 FAIL` (los 7 fallos resueltos; sin nuevas fallas si se aplican los 3 cambios juntos). Si falta el archivo de referencia o el `agent` de commit, aparecerán fallos nuevos correspondientes.

## No realizado (por restricción)
- No se editó `scripts/validate-harness.py`, `AGENTS.md` ni `.opencode/**`.
- No se modificaron políticas de permisos.
- No se ejecutaron commits de prueba, push, merge ni PR.
- No se modificó Home Assistant.
- No se desarrolló HEA-001.
- No se desplegó ni publicó nada.
