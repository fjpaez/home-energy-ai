# Validación del harness — evidencias reales

> Ejecución: **2026-12-21 09:32:22 +01:00** · OpenCode **v2.5.1** · Windows 11 ·
> workspace `C:\Users\fjpaez\Workspaces\home-energy-ai` · Python 3.11 con PyYAML.
> Log completo: [`docs/sdlc/reports/20261221-harness-validation.log`](reports/20261221-harness-validation.log).

## Comando ejecutado

```powershell
python scripts/validate-harness.py
```

- **Resultado real:** `468 OK | 0 FAIL | 0 WARN | total 468`
- **Código de salida:** `0`
- **Duración:** 56,4 s
- **Alcance:** configuración JSONC, agentes, skills, comandos, documentación, ausencia de
  secretos, descubrimiento real vía API local de OpenCode y 118 casos de permisos
  efectivos evaluados contra la API de sesión (más 4 comprobaciones de limpieza).

## Resumen por bloque

| Bloque | Comprobaciones OK | Qué verifica |
|---|---:|---|
| Configuración | 14 | JSONC válido, `$schema`, `default_agent: orchestrator`, `instructions`, 72 reglas con forma correcta, 5 reglas base preservadas, MCP remoto HTTPS sin credenciales embebidas |
| Agentes | 122 | 8 archivos, frontmatter YAML válido, modos (`primary`/`all`), sin `model` fijado, ámbito exacto de edición, `subagent`, `shell` y política HA por rol, prompts sustanciales y descripciones únicas |
| Skills | 43 | 7 skills, frontmatter YAML válido, `name`/`description`, cuerpo sustancial y 7 referencias de apoyo existentes |
| Comandos | 57 | 7 comandos, `description`, `agent` esperado, `$ARGUMENTS`, sin bloques shell `!` y sin modelo fijado |
| Documentación | 32 | Existencia y contenido mínimo de `AGENTS.md`, guía SDLC, contexto, permisos, quality gates, requisitos, arquitectura, ADR-0001/0002, plantilla ADR y coherencia de estado (sin build/tests de producto) |
| Secretos | 3 | Sin archivos sensibles versionados (`.env`, claves, certificados…), sin patrones de credenciales y host MCP privado confinado a `opencode.jsonc` (no se imprime la URL) |
| API OpenCode | 75 | `opencode --version` = `opencode v2.5.1`; `/api/config`, `/api/agent`, `/api/skill`, `/api/command` y `/api/mcp` con la `location` del workspace |
| Permisos efectivos | 122 | Sesión temporal + `POST /api/session/{id}/permission` con `{action, resources, agent}`; 42 allow, 52 deny, 24 ask esperados y obtenidos; rechazo de las 24 solicitudes `ask`; borrado de la sesión temporal |
| **Total** | **468** | **0 FAIL, 0 WARN** |

## Evidencias de descubrimiento real (API local de OpenCode v2.5.1)

Ejemplos literales del log:

```text
[OK] API OpenCode: API agent usa la location del workspace — C:\Users\fjpaez\Workspaces\home-energy-ai
[OK] API OpenCode: GET /api/agent descubre orchestrator
[OK] API OpenCode: API orchestrator: mode — 'primary'
[OK] API OpenCode: GET /api/skill descubre energy-domain
[OK] API OpenCode: GET /api/command descubre /review
[OK] API OpenCode: GET /api/mcp: homeassistant conectado — status='connected'
```

- `/api/agent` devuelve **8 agentes del proyecto** (más los agentes integrados de OpenCode):
  `orchestrator` (`primary`) y los 7 especialistas (`all`).
- `/api/skill` descubre las **7 skills** con path dentro de
  `.opencode\skills\<id>\SKILL.md`.
- `/api/command` descubre los **7 comandos** (`analyze`, `design`, `feature`, `test`,
  `review`, `security`, `release`); `/review` del proyecto reemplaza al integrado.
- `/api/config` sirve `opencode.jsonc` con `default_agent: orchestrator`,
  `instructions: ["docs/sdlc/project-context.md"]` y el servidor MCP `homeassistant`.
- `/api/mcp` confirma `homeassistant` en estado `connected` (solo observación de estado; no
  se invocó ninguna herramienta MCP de HA).

## Evidencias de permisos efectivos

La evaluación usa la API oficial de permisos de OpenCode (no ejecuta la acción): crea una
sesión temporal `validate-harness-tmp`, consulta el efecto efectivo por agente y elimina
la sesión. Las respuestas `ask` crean una solicitud pendiente que el script rechaza
(`decision: "reject"`) para no guardar aprobaciones.

Muestras literales del log:

```text
[OK] Permisos efectivos: [orchestrator] shell './gradlew test' → allow
[OK] Permisos efectivos: [orchestrator] shell 'git status' → ask
[OK] Permisos efectivos: [orchestrator] shell 'git push origin main' → deny
[OK] Permisos efectivos: [orchestrator] edit 'docs/sdlc/project-context.md' → allow
[OK] Permisos efectivos: [orchestrator] edit 'src/main/App.java' → deny
[OK] Permisos efectivos: [orchestrator] read '.env' → deny
[OK] Permisos efectivos: [orchestrator] read '.env.example' → allow
[OK] Permisos efectivos: [orchestrator] homeassistant_intent__HassTurnOn '*' → ask
[OK] Permisos efectivos: [backend-developer] homeassistant_intent__HassTurnOn '*' → deny
[OK] Permisos efectivos: [backend-developer] homeassistant_homeassistant__GetLiveContext '*' → allow
[OK] Permisos efectivos: [orchestrator] subagent 'general' → deny
[OK] Permisos efectivos: [orchestrator] subagent 'backend-developer' → allow
[OK] Permisos efectivos: sesión temporal eliminada
[OK] Permisos efectivos: sin solicitudes pendientes de la sesión temporal
[OK] Permisos efectivos: solicitudes ask rechazadas (no guardadas) — 24 solicitudes
```

| Caso verificado | Efectivo |
|---|---|
| `./gradlew test` (orquestador, backend, test, devops) | allow |
| `git push origin main` en cualquier agente | deny |
| Shell arbitrario no permitido (`git status`) | ask (orchestador/backend/test/devops); deny en `product-owner`, `architect`, revisores |
| `rm -rf build`, `Remove-Item build`, `git clean -fd` | ask |
| `docker compose up -d`, `docker push`, `kubectl apply`, `helm upgrade`, `gh pr create`, `npm publish`, `./gradlew publish` | ask |
| Comandos shell con `.env`, `secrets/`, `:8123`, `myqnapcloud`, `api/mcp/assist` | deny si es secreto; ask si es HA por red |
| `edit` en ámbito de cada agente (`docs/sdlc/**`, `docs/requirements/**`, `docs/architecture/**`+`docs/adr/**`, `src/main/**`+build, `src/test/**`+`src/integrationTest/**`, Docker/CI/runbooks) | allow solo en su ámbito |
| `edit` de `code-reviewer` y `security-reviewer` | deny |
| `subagent`: orquestador → 7 especialistas | allow |
| `subagent`: orquestador → `general`/`explore`; especialista → cualquier subagente | deny |
| MCP HA lecturas (`GetLiveContext`, `llm__GetDateTime`, `todo__get_items`) | allow en todos los agentes |
| MCP HA escrituras (intents, listas, scripts, broadcast) | ask solo en orquestador; deny en los 7 especialistas |
| `read` `.env`, `.env.local`, `secrets/token.txt`, `config/app.key`, `certs/server.pem` | deny |
| `read` `.env.example` y documentación | allow |
| `external_directory` fuera del workspace | ask |

## Limpieza posterior

Comprobado tras la ejecución: la lista de solicitudes pendientes de la ubicación está
vacía y no queda ninguna sesión temporal `validate-harness-*`. Las únicas sesiones que
permanecen son las preexistentes del usuario.

## Qué NO se ha ejecutado (limitaciones de esta validación)

- **Build y pruebas de la aplicación:** `NO EJECUTADO` — no existe proyecto Gradle ni
  `src/main`/`src/test`; no hay nada que compilar ni testear.
- **Git:** no hay repositorio git, por lo que no hay `git diff`, `git status` ni commit;
  la validación revisa los archivos actuales del workspace directamente.
- **Despliegue, publicación, borrado o mutación de Home Assistant:** `NO EJECUTADO` por
  diseño (reglas 10–13); no se llamó a ninguna herramienta MCP de escritura ni de lectura.
  El efecto `ask` de las escrituras HA se verificó en la evaluación de permisos, no
  aprobando ni ejecutando la herramienta.
- **Flujos interactivos de aprobación:** no se probó la UI de aprobación; se evaluó el
  efecto efectivo (allow/ask/deny) con la API y se rechazaron las solicitudes `ask`.
- **Validación con JSON Schema (`jsonschema`):** no instalado; se validó sintaxis JSONC,
  forma de reglas y descubrimiento real por la API de OpenCode.
- **Escaneo de vulnerabilidades de dependencias / Docker:** no aplica aún; no hay
  dependencias, Dockerfile ni CI en el repositorio.

## Reproducción

Requisitos: CLI `opencode` en el PATH con el servicio local en ejecución (probado con
v2.5.1) y PyYAML. El script crea una sesión temporal, evalúa permisos, rechaza las
solicitudes `ask` y elimina la sesión; no modifica archivos del repositorio ni accede a
secretos.

```powershell
python scripts/validate-harness.py
```
