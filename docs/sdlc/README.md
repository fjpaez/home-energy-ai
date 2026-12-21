# Agentic SDLC Harness — Home Energy AI

Este directorio describe cómo trabaja el equipo de agentes de IA sobre el repositorio:
roles, flujo, puertas de calidad, evidencias, permisos y gestión de contexto. Es la guía
operativa que acompaña a `AGENTS.md` y a la configuración `opencode.jsonc`.

## Principios

1. **Orquestación centralizada**: `orchestrator` planifica, delega y verifica; los
   especialistas ejecutan su especialidad y no lanzan subagentes.
2. **Semiautonomía con puertas humanas**: el trabajo rutinario (leer, analizar, escribir
   en el ámbito permitido, compilar y probar con `./gradlew`) avanza con autonomía; las
   acciones irreversibles o externas requieren autorización humana explícita.
3. **Evidencia antes que afirmaciones**: no se declara nada terminado sin comandos
   ejecutados y salida observada, o declarando explícitamente lo que no se pudo ejecutar.
4. **Especialización y mínimo privilegio**: cada agente escribe solo en su ámbito; los
   revisores son de solo lectura.
5. **Contexto vivo y decisiones trazables**: `docs/sdlc/project-context.md` se actualiza al
   cerrar cada tarea y las decisiones relevantes quedan como ADR en `docs/adr/`.
6. **Sin funcionalidades energéticas todavía**: este harness no implementa el producto; el
   producto se construirá a partir de requisitos aprobados.

## Equipo de agentes

| Agente | Modo | Puede escribir en | Debe usar skills |
|---|---|---|---|
| `orchestrator` | primary (por defecto) | `docs/sdlc/**` | todas las relevantes para delegar |
| `product-owner` | all | `docs/requirements/**` | `energy-domain`, `home-assistant` |
| `architect` | all | `docs/architecture/**`, `docs/adr/**` | `architecture-decisions`, `java-spring-boot`, `home-assistant`, `energy-domain`, `secure-coding`, `docker-deployment` |
| `backend-developer` | all | `src/main/**`, `**/src/main/**`, `build.gradle*`, `settings.gradle*`, `gradle.properties`, `gradle/**` | `java-spring-boot`, `home-assistant`, `energy-domain`, `secure-coding` |
| `test-engineer` | all | `src/test/**`, `**/src/test/**`, `src/integrationTest/**`, `**/src/integrationTest/**` | `testing`, `energy-domain`, `home-assistant` |
| `security-reviewer` | all | nada (solo lectura) | `secure-coding` |
| `code-reviewer` | all | nada (solo lectura) | `java-spring-boot`, `testing`, `energy-domain`, `secure-coding` |
| `devops-engineer` | all | `Dockerfile*`, `.dockerignore`, `docker/**`, `compose*.y*ml`, `.github/**`, `deploy/**`, `scripts/deploy/**`, `scripts/ci/**`, `docs/sdlc/**` | `docker-deployment`, `secure-coding` |

Los especialistas tienen `mode: all` para poder ejecutar los comandos slash en la sesión
actual y, a la vez, ser lanzados como subagentes por `orchestrator`. Tienen prohibido
`subagent` para evitar delegación en cascada.

## Comandos

| Comando | Agente | Propósito | No hace |
|---|---|---|---|
| `/analyze <tema>` | `orchestrator` | Analiza petición/estado, delega requisitos/riesgos, produce análisis y preguntas | No implementa ni decide arquitectura definitiva |
| `/design <tema>` | `architect` | Diseña solución, contratos y ADRs | No escribe código ni tests |
| `/feature <descripción>` | `orchestrator` | Coordina el ciclo requisitos → diseño → implementación → pruebas → revisión → seguridad | No despliega, publica ni muta HA |
| `/test <alcance>` | `test-engineer` | Escribe/ejecuta pruebas y reporta evidencias | No modifica producción |
| `/review <alcance>` | `code-reviewer` | Revisa calidad, regresiones y mantenibilidad | No edita archivos |
| `/security <alcance>` | `security-reviewer` | Revisa seguridad, secretos, dependencias y permisos | No edita archivos |
| `/release <versión/alcance>` | `orchestrator` | Prepara release, recopila evidencias y deja pasos pendientes de autorización | No publica ni despliega por sí solo |
| `/commit` | `orchestrator` | Crea un commit local Conventional Commit como checkpoint de una tarea `Tnnn` completada y verificada; registra hash en el checkpoint | No hace push, merge, rebase, PR ni agrupa tareas independientes |

## Flujo de vida (SDLC)

```text
Petición
  │
  ▼
[1] Analyze ──► product-owner (requisitos, criterios, preguntas)
  │             architect/security-reviewer (viabilidad y riesgos, solo lectura)
  ▼
[2] Requirements ──► docs/requirements/** (DoR)
  ▼
[3] Design ──► architect: docs/architecture/** + ADR en docs/adr/**
  ▼
[4] Feature implementation ──► backend-developer (src/main, build)
  │                             devops-engineer (Docker/CI si aplica)
  ▼
[5] Test ──► test-engineer (src/test, src/integrationTest), ejecución ./gradlew
  ▼
[5b] Commit checkpoint (por tarea Tnnn completada) ──→ /commit (Conventional Commit local;
  │   incluye código+tests+estado del plan; sin push/merge/PR; hash registrado en checkpoint)
  ↓
[6] Review ──► code-reviewer + security-reviewer (solo lectura)
  │              └─ si hay hallazgos: vuelta a [4]/[5]
  ▼
[7] Release readiness ──► orchestrator + devops-engineer (preparación)
  ▼
[8] Autorización humana explícita ──► despliegue / publicación / mutación HA (fuera del bucle autónomo)
```

El detalle de criterios de paso está en `docs/sdlc/quality-gates.md`.

## Handoffs y artefactos

| De → A | Artefacto | Ubicación |
|---|---|---|
| Usuario/orchestrator → product-owner | Petición y alcance | Prompt de delegación |
| product-owner → architect/backend/test | Requisitos, US, criterios de aceptación | `docs/requirements/` |
| architect → backend/test/devops | Arquitectura, contratos, ADR | `docs/architecture/`, `docs/adr/` |
| backend → test/orchestrator | Cambios `src/main`, build, comandos ejecutados | `src/main/**`, `build.gradle*` |
| test → orchestrator | Pruebas, comandos, resultados, trazabilidad | `src/test/**`, `src/integrationTest/**` |
| revisores → orchestrator | Hallazgos priorizados con archivo:línea | Informe en la respuesta; el orquestador lo registra en `docs/sdlc/reports/` |
| devops → orchestrator | Docker/CI/runbook y pasos pendientes | `Dockerfile*`, `docker/**`, `compose*.yml`, `.github/**`, `docs/sdlc/` |
| orchestrator → usuario | Estado, evidencias, riesgos, autorizaciones | Respuesta + `docs/sdlc/project-context.md` |

Los subagentes no ven la conversación previa del orquestador: cada delegación debe incluir
contexto suficiente (objetivo, rutas, restricciones, entregable esperado).

## Gestión de contexto

- `AGENTS.md`: convenciones persistentes del repositorio.
- `docs/sdlc/project-context.md`: contexto vivo y conciso, cargado como instrucción de
  OpenCode (`instructions` en `opencode.jsonc`) y actualizado por `orchestrator` al cerrar
  cada tarea.
- `docs/sdlc/permissions.md`, `quality-gates.md`, `README.md`: consulta bajo demanda; no
  se cargan automáticamente para no inflar el contexto.
- `docs/adr/`: memoria de decisiones; se consulta el índice `docs/adr/README.md`.
- `docs/sdlc/reports/`: informes fechados de tareas y validaciones relevantes.
- Cada skill (`.opencode/skills/<id>/SKILL.md`) se carga solo cuando es relevante.

Regla: si una tarea cambia el estado, el alcance, el stack, una decisión o un riesgo
relevante, el orquestador actualiza `docs/sdlc/project-context.md` antes de cerrar. Si el
cambio es una decisión arquitectónica, el architect crea/actualiza un ADR.

## Autorizaciones humanas (puertas no negociables)

Deben detenerse y pedir autorización explícita del usuario, aunque la herramienta esté
disponible:

- **Desplegar** (QNAP, Docker Compose, Kubernetes, cualquier entorno).
- **Modificar Home Assistant** (encender/apagar, scripts, listas, timers, broadcast).
- **Publicar cambios** (`git push`, PR, release, `docker push`, `./gradlew publish*`, etc.).
- **Eliminar información** (archivos, ramas, volúmenes, recursos).
- **Acceder a secretos** más allá de lo estrictamente necesario (la política los deniega).

El detalle técnico está en `docs/sdlc/permissions.md`.

## Trazabilidad de las 15 reglas del harness

| # | Regla | Mecanismo principal |
|---|---|---|
| 1 | Orquestador coordina | `default_agent: orchestrator`, prompts y permisos `subagent` |
| 2 | Responsabilidades definidas | 8 agentes con descripción, prompt y ámbito de edición |
| 3 | Delegación especializada | `subagent` permitido solo en orchestrator para los 7 especialistas |
| 4 | Modificación de código | permisos `edit` acotados por agente |
| 5 | Compilación y pruebas | `shell ./gradlew *` permitido; wrapper Gradle |
| 6 | Corregir errores | prompts + bucles de revisión + quality gates |
| 7 | Documentar decisiones | skill `architecture-decisions` + ADRs en `docs/adr/` |
| 8 | Mantener contexto | `docs/sdlc/project-context.md` + comando `validate-harness` |
| 9 | Verificar aceptación | trazabilidad requisitos → pruebas → evidencia (quality gates) |
| 10 | No desplegar sin autorización | `shell` ask para docker/kubectl/helm/compose; prompts + `/release` |
| 11 | No modificar HA sin autorización | permisos MCP `ask` global y `deny` de escritura para especialistas |
| 12 | No publicar sin autorización | `git push` deny; `gh pr create/merge`, release, publish y `docker push` ask |
| 13 | No eliminar sin autorización | `shell` ask para `rm`, `del`, `Remove-Item`, `git clean`, `*rmi`, `prune`… |
| 14 | No acceder a secretos innecesarios | `read`/`shell` deny para `.env`, claves, credenciales y dirs sensibles |
| 15 | No declarar terminado sin evidencias | prompts, comandos y `docs/sdlc/quality-gates.md` |

## Validación reproducible

```powershell
python scripts/validate-harness.py
```

Comprueba configuración, agentes, skills, comandos, documentación, ausencia de secretos,
descubrimiento real vía API local de OpenCode y permisos efectivos por agente (crea y
elimina una sesión temporal; rechaza las solicitudes `ask`). Último resultado y log
completo: `docs/sdlc/validation.md` y `docs/sdlc/reports/20261221-harness-validation.log`.
