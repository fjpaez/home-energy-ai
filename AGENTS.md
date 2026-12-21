# AGENTS.md

Repositorio de documentación/configuración para el proyecto `home-energy-ai` (integración
con Home Assistant). No es todavía un repo git ni tiene build/tests.

## Contenido

- `docs/ha-entities.md` — inventario y revisión de las 361 entidades expuestas por Home
  Assistant vía MCP (`homeassistant.homeassistant__GetLiveContext`, snapshot 2026-12-18).
- `entities.yaml` — mapa canónico: `primary` / `alternates` / unidades por grupo, más
  exclusiones y límites conocidos de la exposición MCP. Validado como YAML.

## Convenciones

- Mantener `docs/ha-entities.md` y `entities.yaml` sincronizados.
- Los nombres de entidad en `entities.yaml` deben ser **exactos** (acentos, comas,
  caracteres fullwidth incluidos): se resuelven contra el `friendly_name` que devuelve HA.
- No mezclar las dos contabilidades de energía descritas en §2 del informe.
- Si se vuelve a consultar HA, actualizar la fecha del snapshot y revalidar recuentos.
- No hay comandos de build/test/lint.

## Harness SDLC (OpenCode v2.5.1, formato V2)

Este repositorio incorpora un **Agentic SDLC Harness** semiautónomo construido con
capacidades nativas de OpenCode V2. La guía operativa completa está en
`docs/sdlc/README.md`; el contexto vivo se inyecta desde `docs/sdlc/project-context.md`.

### Agentes (`.opencode/agents/`)

| Agente | Modo | Responsabilidad |
|---|---|---|
| `orchestrator` | primary (por defecto) | Coordina el SDLC, delega y verifica evidencias; solo edita `docs/sdlc/**` |
| `product-owner` | all | Requisitos, historias y criterios de aceptación; edita `docs/requirements/**` |
| `architect` | all | Arquitectura, contratos y ADR; edita `docs/architecture/**` y `docs/adr/**` |
| `backend-developer` | all | Implementación Java/Spring Boot/Spring AI; edita `src/main/**` y build Gradle |
| `test-engineer` | all | Pruebas unitarias/integración; edita `src/test/**` y `src/integrationTest/**` |
| `security-reviewer` | all | Revisión de seguridad en solo lectura |
| `code-reviewer` | all | Revisión de calidad/regresiones en solo lectura |
| `devops-engineer` | all | Docker, CI y runbooks; nunca despliega ni publica sin autorización |

Solo `orchestrator` puede lanzar subagentes (los siete especialistas); los especialistas
tienen denegado `subagent` para mantener la delegación centralizada.

### Comandos (`.opencode/commands/`)

`/analyze`, `/design`, `/feature`, `/test`, `/review`, `/security`, `/release`.

### Skills (`.opencode/skills/`)

`java-spring-boot`, `home-assistant`, `energy-domain`, `testing`, `secure-coding`,
`docker-deployment`, `architecture-decisions`.

### Reglas normativas del harness

1. El orquestador coordina las tareas y es el único que delega.
2. Cada agente tiene responsabilidades y ámbito de escritura definidos por sus permisos.
3. Los agentes pueden delegar tareas especializadas (solo el orquestador).
4. Los agentes autorizados pueden modificar código del repositorio dentro de su ámbito.
5. Pueden ejecutar compilaciones y pruebas (`./gradlew *` está permitido globalmente).
6. Deben corregir los errores detectados o documentar el bloqueo; no ignorarlos.
7. Deben documentar decisiones relevantes como ADR en `docs/adr/` (vía `architect`).
8. Deben mantener actualizado el contexto en `docs/sdlc/project-context.md` (vía `orchestrator`).
9. Deben verificar los criterios de aceptación antes de dar una tarea por buena.
10. No pueden desplegar sin autorización humana explícita.
11. No pueden modificar Home Assistant sin autorización humana explícita.
12. No pueden publicar cambios (`git push`, PR, release, `docker push`, publish) sin
    autorización humana explícita.
13. No pueden eliminar información sin autorización humana explícita.
14. No pueden acceder a secretos innecesarios: `.env`, claves, credenciales y directorios
    sensibles están denegados por la política de permisos.
15. No pueden declarar una tarea terminada sin evidencias reproducibles (comandos
    ejecutados y su salida real, o declaración explícita de lo no ejecutado).

### Política de permisos

La configuración está en `opencode.jsonc` y se detalla en `docs/sdlc/permissions.md`.
Resumen: lectura global permitida salvo secretos; escritura acotada por agente; shell
`ask` por defecto con `./gradlew *` permitido; `git push *` denegado; escrituras MCP de
Home Assistant, despliegues, publicación, borrado y acceso fuera del workspace requieren
aprobación (`ask`) o están denegados. Gana la última regla que coincide; las reglas de
agente se añaden después de las globales.

### Validación del harness

```powershell
python scripts/validate-harness.py
```

Comprueba la configuración, el descubrimiento real de agentes/skills/comandos vía API local
de OpenCode, la política de permisos efectiva y la ausencia de credenciales versionadas.
No sustituye a las pruebas de la aplicación, que aún no existen.

### Estado actual

Este repositorio es, de momento, el harness y la documentación de descubrimiento de Home
Assistant. **No se ha desarrollado todavía funcionalidad energética.** Cualquier propuesta
debe pasar por requisitos y ADR antes de implementarse.
