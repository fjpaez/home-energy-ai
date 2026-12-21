# Contexto vivo — Home Energy AI

> Instrucción persistente cargada por OpenCode (`instructions` en `opencode.jsonc`).
> Mantener conciso. Actualizar al cerrar cada tarea que cambie estado, alcance, stack,
> decisiones o riesgos. Última actualización: 2026-12-21 (G2 verificada; validador reejecutado 460 OK/7 FAIL/0 WARN;
> spike HA MCP solo lectura ejecutado; git inicializado main+development; integración /commit
> documentada en docs/sdlc; mantenimiento autorizado bloqueado por permisos: parche manual en
> docs/sdlc/reports/20261221-harness-maintenance-validator.md).

## Identidad

- **Proyecto**: Home Energy AI.
- **Propósito**: integración con Home Assistant para datos y gestión energética del hogar.
- **Estado**: **solo harness SDLC, documentación de descubrimiento de HEA, requisitos
  **Ready** de `US-001` / HEA-001 y diseño G2 SUPERADO CON CONDICIONES DOCUMENTADAS**. No hay
  funcionalidad energética implementada ni proyecto Gradle/build/tests todavía.
  **G1 SUPERADA** (2026-12-21): Q-4b cerrada con **D-07**; 26/26 CA verificables; ninguna
  pregunta crítica abierta. **ADR-0003** fija la arquitectura obligatoria de tres capas
  (Presentación → Negocio → Datos). Diseño HEA-001 verificado por el orquestador (ADR-0003..0011
  y docs en `docs/architecture/`): **G2 SUPERADA CON CONDICIONES DOCUMENTADAS** (sin código/tests
  ejecutados; CA-20/21/23 requieren evidencia G7; S-9/S-11/S-12/D-5 siguen abiertos).

## Stack y entorno

- Java 25 LTS, Spring Boot 4.x, Gradle 9.7.1, Docker.
- Para **HEA-001** (decisiones aprobadas 2026-12-21): la aplicación usa la **API REST de HA**
  (no MCP), **sin Spring AI**, **sin persistencia** y **solo LAN con HTTPS + `X-API-Key`**;
  OpenCode sigue usando MCP solo para desarrollo/diagnóstico. Concretado en ADR-0004…0011.
- Home Assistant 2026.12.2, MCP oficial (`homeassistant`).
- Desarrollo en Windows 11; workspace `C:\Users\fjpaez\Workspaces\home-energy-ai`.
- Despliegue futuro: QNAP TS-251+ con 8 GB de RAM (Container Station/Docker).
- OpenCode instalado: **v2.5.1** (configuración V2, `permissions`, agentes/skills/comandos
  Markdown bajo `.opencode/`). No hay modelo fijado en el repo: se hereda el de la sesión.

## Fuentes de verdad del repositorio

- `AGENTS.md` — convenciones, reglas del harness, estructura.
- `opencode.jsonc` — configuración OpenCode (permisos, MCP, instrucciones, agente por defecto).
- `.opencode/agents/*.md`, `.opencode/skills/*/SKILL.md`, `.opencode/commands/*.md`.
- `docs/sdlc/` — guía SDLC, permisos, quality gates, este contexto, informes.
- `docs/requirements/` — `US-001-consulta-estado-energetico-actual.md` (alias HEA-001,
  **Lista para diseño**, 2026-12-21, **G1 SUPERADA**): decisiones D-01…D-07 y DT-1…DT-6,
  13 REQ funcionales (REQ-001…013), 13 NFR (REQ-101…113), **26 CA (26 verificables; CA-9
  con escenarios (a)…(h))**, S-12 (resolución en W como hipótesis), R-1…R-15, Q-1…Q-17
  clasificadas (9 resueltas / 8 diferidas / 1 obsoleta); `backlog.md` y `README.md`
  sincronizados.
- `docs/sdlc/reports/20261221-HEA-001-g1.md` — informe previo (delegación, notas de
  `architect`/`security-reviewer`, veredicto G1 NO SUPERADA por Q-4b).
- `docs/sdlc/reports/20261221-HEA-001-q4b-g1.md` — informe de cierre de Q-4b (D-07),
  sincronización de requisitos, nota de `architect` y reevaluación de G1 (SUPERADA).
- `docs/architecture/` — arquitectura: `layered-architecture.md` (tres capas, paquetes
  `com.homeenergyai`, ARCH-01…ARCH-13), `HEA-001-diseno.md`, `HEA-001-dominio-y-fuentes.md`,
  `HEA-001-contrato-api.md`, `system-context.md`, `README.md`.
- `docs/adr/` — ADR-0001 harness; ADR-0002 stack base; **ADR-0003** tres capas; ADR-0004…0011
  diseño de HEA-001 (siguiente libre **ADR-0012**).
- `docs/ha-entities.md` y `entities.yaml` — snapshot 2026-12-18: 361 entidades, 20
  herramientas MCP, nombres exactos, exclusiones y límites.

## Decisiones aprobadas para HEA-001 (usuario, 2026-12-21)

- **D-01** Producción FV = **salida AC del inversor** (`Inversor Potencia activa`, W);
  `Produccion actual placas` (kW, plantilla) e `inverter_pv_power` (DC) pasan a contrastes.
- **D-02** API **privada solo LAN**; mecanismo de auth/TLS a ADR de `/design`.
- **D-03** Frescura máxima **60 s**. **D-04** timestamps reales de HA
  (`last_changed`/`last_updated`), salida en `Europe/Madrid`.
- **D-05** Tolerancia de coherencia **`max(50 W, 2 % del consumo)`** (5 300 W → 106 W).
- **D-06** fuentes = **sensores existentes de HA** (sin cálculo propio primario; cierra Q-11
  con `Autoconsumo actual`).
- **D-07** (cierra **Q-4b**) **política de respuesta parcial**: (1) **HTTP 200 + OK** si todas
  las mediciones disponibles y actualizadas; (2) **HTTP 200 + PARTIAL** si al menos una válida
  y alguna `UNAVAILABLE`/`STALE`; (3) **HTTP 503 + UNAVAILABLE** si HA inaccesible o ninguna
  medición utilizable. `STALE` = antigüedad > 60 s; `UNAVAILABLE` = sensor ausente/`unknown`/
  `unavailable`; valores `STALE`/`UNAVAILABLE` → **`null`**; prohibido el `0` sustitutivo, las
  derivadas con faltantes y los balances con lecturas obsoletas. 401/403 de HA → fallo
  ascendente → 503 (distinto del 401/403 entrante de CA-25).
- **DT**: REST de HA (no MCP), sin Spring AI, sin persistencia, no modificar HA, no
  desplegar/publicar.
- Clasificación: **9 resueltas** Q-1, Q-4a, **Q-4b (D-07)**, Q-5, Q-6, Q-8, Q-11, Q-13,
  Q-17; **8 diferidas** Q-2 (solo mecanismo), Q-3, Q-7, Q-9, Q-10, Q-14, Q-15, Q-16;
  **1 obsoleta** Q-12. **Ninguna pregunta crítica abierta.**

## Hechos de dominio confirmados (snapshot 2026-12-18)

- HA expone 361 entidades vía MCP; `GetLiveContext` **no** devuelve `entity_id` ni área.
- Herramientas MCP: 20. Lectura: `GetLiveContext`, `llm__GetDateTime`, `todo__get_items`.
  El resto escribe (ints on/off, media, timers, broadcast, listas, 2 scripts de aire).
- No hay `climate`, `light`, `cover`, `person` ni consigna de temperatura. El aire se
  controla mediante 18 `switch` y 2 `script`. No hay llamada genérica a servicios.
- Existen **dos contabilidades de energía no comparables**: sistema A (medidor + inversor,
  totales históricos) y sistema B (plantillas `Energia *`, cortos periodos). No mezclarlas;
  el balance instantáneo es coherente usando la capa `Energia *`.
- Los nombres de entidad en `entities.yaml` son exactos (acentos, comas, fullwidth).
- **No verificado**: el snapshot no contiene `entity_id` reales, ni el valor de `Inversor
  Potencia activa`, ni la resolución de los sensores en W (1 W es hipótesis S-12), ni campos
  exactos/resolución de la API REST de HA 2026.12.2, ni si hay batería física (Q-16).

## Reglas permanentes

1. Solo `orchestrator` delega; los especialistas no lanzan subagentes.
2. Cada agente escribe solo en su ámbito; revisores son solo lectura.
3. No desplegar, ni modificar HA, ni publicar, ni eliminar información sin autorización
   humana explícita. No acceder a secretos innecesarios.
4. No declarar terminado sin evidencias reales; distinguir preparado / ejecutado / no
   ejecutado / bloqueado.
5. No inventar modelos, versiones, entidades ni dependencias.
6. Documentar decisiones relevantes en ADR (`architect`); actualizar este archivo al
   cerrar cada tarea (`orchestrator`).
7. No desarrollar funcionalidades energéticas hasta que existan requisitos aprobados y la
   petición lo indique.

## Estado conocido y limitaciones

- Repositorio git local inicializado (main + development, commit base 69e3c26, sin remoto). No existe build/tests de la aplicación.
- **Spike HA MCP (solo lectura, 2026-12-21)**: confirmadas las 5 entidades primarias por nombre,
  unidad y `device_class=power` (`Inversor Potencia activa` 1176 W, `house_consumption_power` 601 W,
  `Energia actual importada` 0.00 kW, `Energia actual exportada` 0.58 kW, `Autoconsumo actual`
  0.60 kW; valores puntuales). **No verificados** vía MCP: `entity_id` reales y
  `last_updated`/`last_changed` (GetLiveContext no los expone). Campos REST/semántica S-11 y
  resolución S-12 siguen pendientes (requiere spike REST autorizado).
- Riesgo abierto (arquitectura): posible brecha AC/DC entre `Inversor Potencia activa` y
  `Autoconsumo actual` con producción alta y consumo bajo (puede superar la tolerancia);
  posible término de batería si Q-16 resulta afirmativa.
- **R-15 resuelto en diseño** (ADR-0006): la frescura se calcula con `last_updated` y se
  conserva `last_changed` en la lectura cruda; semántica real de los campos sin verificar (S-11).
- Seguridad: token REST de HA puede tener permisos de escritura (mitigado por cliente
  GET-only/allowlist REQ-110/111/112); «solo LAN» con HTTPS en servidor embebido y
  `X-API-Key` estática (ADR-0008); prohibido volcar `/api/states` completo (REQ-112). PII ya
  versionada en `entities.yaml`/`docs/ha-entities.md` (correo, nombre, serial de cámara):
  **no eliminada** sin autorización.
- ADRs de HEA-001 creados (siguiente libre **ADR-0012**): 0004 REST/`entity_id`; 0005
  fuentes/signos/tolerancias; 0006 frescura/timestamps/estados; 0007 contrato API
  (`GET /api/v1/energy/state`); 0008 LAN/auth/TLS; 0009 sin Spring AI/MCP/persistencia;
  0010 pruebas sin HA real + ArchUnit; 0011 esqueleto Gradle/QNAP. **Fase 2b pendiente de
  verificación del orquestador** y G2 sin evaluar formalmente.
- La policy `git push *` está denegada (más estricta que «pedir autorización»); para
  publicar, una persona debe hacerlo o cambiar la política de forma explícita.
- El MCP de Home Assistant está configurado como remoto con OAuth; las credenciales viven
  fuera del repo (no en `opencode.jsonc`).
- **Skills/command conservados por decisión del usuario (2026-12-21)**: `.opencode/skills/plan-feature`,
  `.opencode/skills/implement-plan` y `.opencode/commands/commit.md` se conservan. Requieren
  mantenimiento autorizado para que el validador los reconozca (conteos 9 skills / 8 comandos) y
  para resolver desajustes: `commit.md` sin `agent` en frontmatter; `implement-plan` sin
  `references/` (propuesta en reporte 20261221-orchestrator-g2-validator-spike-git.md).
- Validación del harness: **460 OK / 7 FAIL / 0 WARN** (2026-12-21, ejecución real por
  orquestador, exit code 1). Fallos: 2 por MCP URL placeholder env en `opencode.jsonc` (seguro,
  pero no aceptado por el validador actual), 2 por conteos (9 skills/8 comandos), 3 por needles
  documentales obsoletos (`docs/requirements/backlog.md`, `docs/requirements/README.md`,
  `docs/architecture/README.md`). Ejecución previa 468/468 sigue en `docs/sdlc/validation.md`.
- Git: repo local inicializado, ramas `main` y `development` existen, rama actual `development`,
  commit base `69e3c26 chore: initialize repository`, sin remoto. `.gitignore` ya preparado.

## Próximo paso recomendado

1. **Aplicar parche de mantenimiento autorizado** (fuera de `docs/sdlc/**`): actualizar
   `scripts/validate-harness.py` (9 skills, 8 comandos, needles reales, aceptar placeholder env
   MCP sin credenciales), añadir `agent: orchestrator` a `.opencode/commands/commit.md` y crear
   `.opencode/skills/implement-plan/references/execute-checklist.md`. Reejecutar
   `python scripts/validate-harness.py` (objetivo: 0 FAIL) y registrar evidencia.
2. **Iniciar `/plan-feature HEA-001`** (recomendado tras el paso 1): plan basado en
   ADR-0003..0011, `HEA-001-diseno.md`, contrato y dominio; tareas por capa + tests + ArchUnit;
   sin despliegue/publicación/modificación HA.
3. **Spike REST de solo lectura autorizado** (para cerrar D-5/S-9/S-11/S-12): obtener
   `entity_id` reales y confirmar `last_updated`/`last_changed`/atributos/unidad/resolución de
   `Inversor Potencia activa` vía REST HA (`GET /api/states/<entity_id>`) o mecanismo
   equivalente autorizado, sin volcar inventario completo. Pendientes no bloqueantes: Q-2
   (mecanismo auth, default ADR-0008), Q-3, Q-7, Q-9, Q-10, Q-14, Q-15, Q-16 (batería/R-11).
