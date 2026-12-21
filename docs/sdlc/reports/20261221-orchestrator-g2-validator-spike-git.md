# Informe orquestador — G2, validador, spike HA, Git (2026-12-21)

## Estado
**Parcial / bloqueado en aplicación de parches fuera de `docs/sdlc/**`** (permisos efectivos del harness). Las verificaciones y evidencias solicitadas se ejecutaron; los cambios de archivos fuera de `docs/sdlc/` se entregan como parche propuesto para mantenimiento autorizado.

## Resumen ejecutivo
- **G2 (HEA-001)**: verificada la documentación de diseño (ADR-0003..0011 + arquitectura + contrato). Veredicto: **G2 SUPERADA CON CONDICIONES DOCUMENTADAS** (no bloqueantes de diseño; sí bloqueantes antes de implementación/cierre operativo). No existe código/build/tests: no se declara implementación ni ejecución.
- **Validador**: ejecutado tal cual (`python scripts/validate-harness.py`). Resultado real: **460 OK / 7 FAIL / 0 WARN** (exit code 1). Los 7 fallos se explican abajo; se entrega parche propuesto para el validador y para 2 archivos de skill/command que el validador requiere ajustar.
- **Spike HA (solo lectura)**: ejecutado vía MCP `homeassistant__GetLiveContext` (filtrado por nombre+dominio sensor, sin volcado completo). Se obtuvieron estado/unidad/atributos de las 5 entidades primarias. **`entity_id`, `last_updated` y `last_changed` NO expuestos por la herramienta MCP usada** (limitación ya conocida).
- **Git**: repositorio local ya inicializado; ramas `main` y `development` existen; rama actual `development`; commit base `69e3c26 chore: initialize repository`; sin remoto configurado. No se ejecutó `git push`. `.gitignore` ya existe y cubre Java/Gradle/OpenCode/secretos/temporales.

## 1) Validador (evidencia real)

Comando ejecutado:
```powershell
python scripts/validate-harness.py
```
Resultado real (2026-12-21, sesión local): **460 OK | 7 FAIL | 0 WARN | total 467 | exit code 1**.

Fallos observados:
1. `[Configuración] MCP homeassistant URL HTTPS sin credenciales embebidas` — `opencode.jsonc` usa `"{env:HOMEASSISTANT_MCP_URL}"` (placeholder env, sin credenciales embebidas) pero el validador actual exige URL HTTPS parseable.
2. `[Configuración] MCP homeassistant apunta a /api/mcp/assist` — misma causa (placeholder).
3. `[Skills] número de skills en .opencode/skills` — esperado=7 obtenido=9 (existen `plan-feature` e `implement-plan`, conservadas por decisión del usuario).
4. `[Comandos] número de comandos en .opencode/commands` — esperado=7 obtenido=8 (existe `commit.md`, conservado).
5. `[Documentación] docs/requirements/backlog.md: contenido esperado` — falta needle obsoleto `No hay funcionalidades energéticas` (el backlog ya contiene HEA-001/US-001).
6. `[Documentación] docs/requirements/README.md: contenido esperado` — falta needle obsoleto `No hay requisitos funcionales de producto aprobados`.
7. `[Documentación] docs/architecture/README.md: contenido esperado` — falta needle obsoleto `No hay diseño de funcionalidades energéticas todavía`.

No se inventan resultados. No se eliminaron comprobaciones.

### Parche propuesto (mantenimiento autorizado requerido)

No pude aplicar estos cambios porque el orquestador solo puede editar `docs/sdlc/**` y ningún agente tiene permiso de edición sobre `scripts/validate-harness.py`, `.opencode/commands/commit.md` ni `.opencode/skills/implement-plan/**`.

#### A. `scripts/validate-harness.py` (cambios mínimos)
- Actualizar conteos/expectativas: `8 agentes, 9 skills y 8 comandos`.
- `SKILLS` = lista actual de 9: `architecture-decisions`, `docker-deployment`, `energy-domain`, `home-assistant`, `implement-plan`, `java-spring-boot`, `plan-feature`, `secure-coding`, `testing` (orden alfabético para estabilidad).
- `SKILL_REFERENCES` añadir: `"plan-feature": "assets/template.md"` (existe) y `"implement-plan": "references/execute-checklist.md"` (falta archivo; ver B).
- `COMMANDS` añadir: `"commit": "orchestrator"`.
- Ajustar needles documentales obsoletos a estado real actual:
  - `docs/requirements/backlog.md`: `["US-001", "HEA-001"]`
  - `docs/requirements/README.md`: `["Lista para diseño", "G1 SUPERADA"]`
  - `docs/architecture/README.md`: `["Diseño de HEA-001 completo, pendiente de evaluación G2", "ADR-0011"]`
- Ajustar validación MCP URL para aceptar **o** URL https real sin credenciales **o** placeholder de entorno `{env:HOMEASSISTANT_MCP_URL}` (sigue rechazando credenciales embebidas y esquemas no https cuando es URL literal). Sugerencia:
  - si `url == "{env:HOMEASSISTANT_MCP_URL}"`: OK con detalle "placeholder env, sin credenciales embebidas"; marcar el check de path `/api/mcp/assist` como WARN/OK condicionado ("no verificable por placeholder") o aceptar placeholder como excepción explícita segura.
  - si URL literal: mantener checks actuales (https, sin user/pass, path `/api/mcp/assist`).

#### B. `.opencode/commands/commit.md` (bloqueador de validador)
- Añadir frontmatter `agent: orchestrator` (el validador exige `agent` asignado). Cambio de 1 línea; requiere mantenimiento autorizado (`.opencode/**`).

#### C. `.opencode/skills/implement-plan/references/execute-checklist.md` (bloqueador de validador)
- Crear referencia mínima (>100 chars) coherente con la skill. Contenido propuesto (para que un humano lo coloque):

```md
# Checklist de ejecución de plan (HEA-001 / Home Energy AI)

- Confirmar plan aprobado, ruta única y sin dudas críticas abiertas.
- Verificar G1/G2 según aplique; no implementar si G2 no está aprobada.
- Respetar arquitectura de 3 capas: presentation -> business -> data.
- TDD: rojo (falla esperada) -> verde (mínimo) -> refactor -> suite relevante.
- Ejecutar ArchUnit cuando cambien dependencias/capas.
- No modificar HA, no desplegar, no publicar, no exponer secretos.
- Registrar evidencia real (comando + salida); marcar tarea [x] solo con evidencia.
- Ante deny/ask no autorizado o fallo fuera de alcance: parar y escalar.
```

### Riesgo del parche
Aplicar A+B+C debería resolver los 5 fallos estructurales/documentales; el fallo MCP-placeholder queda resuelto solo si se acepta el placeholder env como forma segura (recomendado). Tras aplicar, reejecutar `python scripts/validate-harness.py` y registrar evidencia.

## 2) Spike Home Assistant (solo lectura)

Fecha/hora HA (MCP `llm__GetDateTime`): 2026-12-21 13:51:20 CET (Europe/Madrid).

Herramienta usada (única, lectura): `homeassistant__GetLiveContext` con filtros `name` + `domain:"sensor"` por entidad (5 llamadas, sin volcado completo). No se usaron herramientas de escritura.

| Nombre exacto (entities.yaml) | entity_id real | state (observado) | unit_of_measurement | device_class | last_updated | last_changed | Observación |
|---|---|---:|---|---|---|---|---|
| `Inversor Potencia activa` | **NO EXPUESTO por MCP** | `1176` | `W` | `power` | **NO EXPUESTO por MCP** | **NO EXPUESTO por MCP** | Valor observado en lectura puntual; confirma unidad W y device_class power. |
| `house_consumption_power` | **NO EXPUESTO por MCP** | `601` | `W` | `power` | **NO EXPUESTO por MCP** | **NO EXPUESTO por MCP** | Unidad W coherente con catálogo. |
| `Energia actual importada` | **NO EXPUESTO por MCP** | `0.00` | `kW` | `power` | **NO EXPUESTO por MCP** | **NO EXPUESTO por MCP** | Unidad kW coherente; resolución visual 2 decimales (hipótesis S-12 sigue pendiente de confirmar en REST). |
| `Energia actual exportada` | **NO EXPUESTO por MCP** | `0.58` | `kW` | `power` | **NO EXPUESTO por MCP** | **NO EXPUESTO por MCP** | Unidad kW coherente. |
| `Autoconsumo actual` | **NO EXPUESTO por MCP** | `0.60` | `kW` | `power` | **NO EXPUESTO por MCP** | **NO EXPUESTO por MCP** | Unidad kW coherente. |

Hallazgos:
- Confirmadas las 5 entidades primarias por nombre exacto y dominio sensor.
- Confirmadas unidades/atributos observables: W para producción/consumo casa; kW para import/export/autoconsumo; `device_class: power` en las 5.
- **No se pudieron identificar `entity_id` reales**: `GetLiveContext` no devuelve `entity_id` (limitación ya documentada en el proyecto).
- **No se pudieron verificar `last_updated`/`last_changed`**: `GetLiveContext` no expone marcas temporales. La semántica REST (S-11) sigue sin verificar.
- No se consultó inventario completo, no se modificó HA, no se registraron tokens ni datos personales.

## 3) Git (estado)

Evidencia:
```text
git status --short
?? .gitignore
?? .opencode/
?? AGENTS.md
?? docs/
?? scripts/

git branch --list
* development
  main

git remote -v
(vacío)

git log --oneline -5
69e3c26 chore: initialize repository
```

Conclusión: repositorio local **ya inicializado**; ramas `main` y `development` **ya existen**; rama actual `development`. No se configuró remoto. No se ejecutó `git push`. La petición de "inicializar/crear ramas" queda satisfecha por estado existente (idempotente), sin acciones destructivas.

`.gitignore`: ya existe y cubre Java/Gradle, IDE/Windows, secretos/credenciales (`.env`, `*.pem/key/p12/...`, secrets/), configuración local Spring, inventario HA (`/entities.yaml`, `/docs/ha-entities.md`), estado OpenCode, logs/reportes temporales, Docker overrides/datos, temporales y Python venv/cache. También ignora `/opencode.jsonc` (nota de saneamiento pendiente). **No modificado** (está fuera de `docs/sdlc/**`; no requiere cambio para los requisitos pedidos).

## 4) Bloqueos pendientes

1. **Aplicación de parche del validador**: requiere mantenimiento autorizado fuera de `docs/sdlc/**` (`scripts/validate-harness.py`). Orquestador no puede editarlo.
2. **Ajustes de descubrimiento para nuevas skills/command**: `commit.md` sin `agent` en frontmatter; `implement-plan` sin archivo de referencia; requieren edición en `.opencode/**` (no autorizada a ningún agente por permisos). Además el usuario pidió conservarlos.
3. **MCP URL placeholder vs validador**: `opencode.jsonc` (ignorado) usa `{env:HOMEASSISTANT_MCP_URL}`; seguro pero incompatible con el check actual del validador. Resolver en parche del validador.
4. **Spike HA incompleto para S-11/D-5**: no hay `entity_id` ni `last_updated/last_changed` vía MCP GetLiveContext. Se requiere spike REST/solo lectura autorizado (o herramienta MCP adicional si existiera) para confirmar S-9/S-11/S-12 y `entity_id` reales.
5. **PII/inventario sensible versionable**: `entities.yaml` y `docs/ha-entities.md` están en el working tree pero ignorados por `.gitignore`; aún contienen PII/serial (conocido). No eliminar sin autorización.
6. **G2 condiciones (no bloquean diseño, sí antes de implementar)**: ver sección 5 y reporte G2.

## 5) Recomendación para iniciar /plan-feature HEA-001

**Recomiendo iniciar `/plan-feature HEA-001` SOLO después de aplicar el parche de mantenimiento (A+B+C) y reejecutar el validador con 0 FAIL**, para que el plan no nazca sobre un harness con checks rotos conocidos.

Si el usuario decide proceder igual: usar como base de planificación obligatoria `docs/architecture/HEA-001-diseno.md`, `docs/architecture/HEA-001-contrato-api.md`, `docs/architecture/HEA-001-dominio-y-fuentes.md`, `docs/adr/ADR-0003`..`ADR-0011`, y los CA 1-26 de US-001. El plan debe:
- separar tareas por capas (`presentation`, `business`, `data`) + tests + ArchUnit + config;
- tratar S-9/S-11/S-12 y `entity_id` reales como supuestos/spikes previos o fixtures etiquetados (no inventar);
- incluir tareas de no-regresión de seguridad (GET-only allowlist, 401 antes de HA, sin secretos en logs, sin Actuator);
- no incluir despliegue/publicación/modificación HA;
- marcar dependencias explícitas de las decisiones diferidas Q-2/Q-3/Q-7/Q-14/Q-16 (valores por defecto ya fijados en ADRs).

## Evidencias (comandos -> resultado real)
- `python scripts/validate-harness.py` -> 460 OK / 7 FAIL / 0 WARN / exit 1 (fallos listados).
- `git status --short` -> `?? .gitignore`, `?? .opencode/`, `?? AGENTS.md`, `?? docs/`, `?? scripts/`.
- `git branch --list` -> `* development`, `main`.
- `git remote -v` -> vacío.
- `git log --oneline -5` -> `69e3c26 chore: initialize repository`.
- MCP `llm__GetDateTime` -> 2026-12-21 13:51:20 CET.
- MCP `homeassistant__GetLiveContext` (5 consultas filtradas por nombre+dominio sensor) -> estados/unidades/atributos mostrados arriba; sin entity_id/timestamps.

## Cambios realizados por esta ejecución
- Creado: `docs/sdlc/reports/20261221-orchestrator-g2-validator-spike-git.md` (este informe).
- Creado: `docs/sdlc/reports/20261221-g2-veredicto.md` (veredicto G2).
- Actualizado: `docs/sdlc/project-context.md` (estado tras verificación).

## Autorizaciones requeridas (humanas)
- Aplicar parche de mantenimiento (scripts/validate-harness.py, .opencode/commands/commit.md, .opencode/skills/implement-plan/references/execute-checklist.md) y reejecutar validador.
- Decidir si se corrige `opencode.jsonc` placeholder en validador (recomendado) o se restaura URL literal (no recomendado por exposición).
- Autorizar spike REST/solo lectura para obtener `entity_id` y `last_updated/last_changed` reales (sin volcado completo, sin escritura).
- Cualquier push/publicación/eliminación/modificación de HA/despliegue.
