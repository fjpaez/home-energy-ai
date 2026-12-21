# Arquitectura obligatoria de tres capas — registro y parches pendientes

- **Fecha:** 2026-12-21
- **Origen:** decisión arquitectónica del usuario (vinculante, global).
- **Coordinación:** `orchestrator`.
- **Estado global:** parcial — aplicado lo permitido por la política de permisos; tareas 1, 3
  y 4 bloqueadas por `deny` de edición y pendientes de autorización humana.

## Decisión registrada

Tres capas obligatorias y dirección única de dependencia:

```text
Presentación (controllers REST, DTO, HTTP)
      │
      ▼
Negocio (servicios, dominio, reglas energéticas, validaciones, cálculos)
      │
      ▼
Datos (clientes REST de HA, adaptadores, mapeadores, persistencia futura)
```

Reglas: sin dependencias inversas; sin acceso a datos desde controllers; sin lógica de
negocio en controllers; sin lógica energética en clientes REST; DTO HTTP nunca como modelo
de dominio; inyección por constructor; pruebas unitarias separadas por capa; pruebas de
arquitectura con ArchUnit; ninguna capa adicional sin aprobación humana y nuevo ADR.

## Estado por tarea

| # | Tarea | Responsable | Estado | Evidencia |
|---|---|---|---|---|
| 1 | Restricción global en `AGENTS.md` | `orchestrator` (sin permiso) | **BLOQUEADA** — parche listo en este informe | Política `edit deny *` + `allow docs/sdlc/**` |
| 2 | Actualizar `docs/sdlc/project-context.md` | `orchestrator` | HECHO | `docs/sdlc/project-context.md` |
| 3 | Actualizar skill `java-spring-boot` | sin agente con permiso | **BLOQUEADA** — parche listo | `.opencode/**` fuera de todo ámbito de edición |
| 4 | Reglas en architect, backend-developer, test-engineer, code-reviewer | sin agente con permiso | **BLOQUEADA** — parches listos | `.opencode/agents/**` fuera de todo ámbito |
| 5 | ADR de arquitectura de tres capas | `architect` | HECHO | `docs/adr/ADR-0003-arquitectura-tres-capas.md` |
| 6 | Comprobaciones en el Quality Gate | `orchestrator` | HECHO | `docs/sdlc/quality-gates.md` (A1–A9) |
| 7 | Aplicar la arquitectura en `/design HEA-001` | `architect` | EN CURSO | Fase 2a verificada: ADR-0004, 0005, 0006 + `HEA-001-dominio-y-fuentes.md`; fase 2b (ADR-0007…0011) en curso |

## Evidencias de la fase 2a del diseño (verificada por `orchestrator`)

| Archivo | Verificación |
|---|---|
| `docs/adr/ADR-0004-acceso-rest-ha-y-resolucion-entity-id.md` | Aceptada; `GET /api/states/<entity_id>` único, allowlist cerrada a 5 primarias, sin `/api/states` completo, sin redirects/reintentos, mapeo `friendly_name`→`entity_id` externo; 404→`NOT_FOUND`→`UNAVAILABLE`; 401/403/5xx/timeout→fallo ascendente→503; campos REST marcados como hipótesis S-11 |
| `docs/adr/ADR-0005-fuentes-unidades-signos-y-tolerancias.md` | Aceptada; 5 fuentes primarias D-01/D-06 con nombres exactos; tabla sistema A/B; tolerancia `max(50 W, 2 %)` exacta; prohibiciones de mezcla A/B, kWh, `0` sustitutivo y derivadas con faltantes; reglas en `business.rule`/`business.model`/`business.mapper`; `data.*` sin lógica energética |
| `docs/adr/ADR-0006-frescura-timestamps-y-estados.md` | Aceptada; **R-15 resuelto**: frescura con `last_updated` (se conserva `last_changed`); `Clock` inyectado; frontera 60/61 s; *fail-closed* si marca ausente/ilegible; `Europe/Madrid` solo en presentación; semántica de `last_updated` marcada como hipótesis S-11 |
| `docs/architecture/HEA-001-dominio-y-fuentes.md` | Modelo de dominio, lectura cruda (`data.model`), interfaz (`data.client`), flujo por capas, trazabilidad REQ-001…013 / CA-1…19, huecos §8 declarados |

No se ha modificado ningún archivo fuera de `docs/adr/**` y `docs/architecture/**`, ni las decisiones D-01…D-07 / DT-1…DT-6. No hay build ni pruebas (NO EJECUTADO).

## Por qué 1, 3 y 4 requieren autorización

La política efectiva es `deny` para cualquier edición fuera del ámbito de cada agente:

- `orchestrator`: `deny *` → `allow docs/sdlc/**` (no `AGENTS.md`, no `.opencode/**`).
- `architect`: solo `docs/architecture/**` y `docs/adr/**`.
- `backend-developer`: `src/main/**` y build files.
- `test-engineer`: `src/test/**` e `src/integrationTest/**`.
- `devops-engineer`: Docker/CI/`docs/sdlc/**`.

Ningún agente tiene `allow` sobre `AGENTS.md` ni `.opencode/**`. Un `deny` no se puede
aprobar en caliente: solo cambia mediante una modificación deliberada de la política
(`opencode.jsonc` o `.opencode/agents/*.md`) aprobada por el usuario.

Dos rutas posibles:

1. **Cambio de política permanente y documentado**: añadir al `orchestrator` `allow` de
   `edit` sobre `AGENTS.md` y `.opencode/**` (o crear un rol de mantenimiento del harness),
   actualizar `docs/sdlc/permissions.md` y revalidar con
   `python scripts/validate-harness.py`.
2. **Aplicación manual**: el usuario aplica los parches de abajo y se revalida.

## Parche 1 — `AGENTS.md`

Insertar una sección nueva después de `## Convenciones` y antes de
`## Harness SDLC (OpenCode v2.5.1, formato V2)`:

```markdown
## Arquitectura obligatoria de tres capas

Restricción global del proyecto (decisión del usuario, 2026-12-21; ADR-0003). Aplica a todo
el código de Home Energy AI, presente y futuro:

1. **Presentación** — controllers REST, DTO y tratamiento HTTP.
2. **Negocio** — servicios, modelos de dominio, reglas energéticas, validaciones y cálculos.
3. **Datos** — clientes REST de Home Assistant, adaptadores, mapeadores y acceso a
   persistencia futura.

Reglas obligatorias:

- El flujo es siempre Presentación → Negocio → Datos; **prohibidas las dependencias inversas**
  y saltarse capas.
- Prohibido acceder a datos desde controllers y prohibida la lógica de negocio en controllers.
- Prohibida la lógica energética en los clientes REST: solo transportan, validan forma y
  mapean datos crudos.
- Prohibido usar DTO HTTP como modelos de dominio.
- Inyección de dependencias por constructor (sin campos `@Autowired`).
- Pruebas unitarias separadas por capa y pruebas de arquitectura con **ArchUnit**.
- No se introducen capas adicionales sin aprobación humana explícita y nuevo ADR.
- El cumplimiento se verifica con ArchUnit en `./gradlew test`; sin ejecución real no se
  declara cumplido (ver `docs/sdlc/quality-gates.md`, comprobaciones A1–A9).

Estructura de paquetes, dependencias permitidas y catálogo de reglas ArchUnit:
`docs/architecture/layered-architecture.md`.
```

## Parche 2 — `.opencode/skills/java-spring-boot/SKILL.md`

Sustituir el primer bullet de `## Convenciones de código`:

```markdown
- Paquete base y estructura: los fija `docs/architecture/layered-architecture.md` (ADR-0003)
  con tres capas obligatorias: Presentación, Negocio y Datos. No propongas ni crees capas
  adicionales sin aprobación humana y nuevo ADR.
```

Añadir después de `## Reglas del stack`:

```markdown
## Arquitectura obligatoria de tres capas

Decisión global del usuario (ADR-0003). Dirección única de dependencia:
Presentación → Negocio → Datos.

- **Presentación** (`...presentation`): controllers REST, DTO (`record`), validación de
  formato, mapeo DTO ↔ dominio y traducción de errores a HTTP. Un controller no conoce
  clientes REST, repositorios, cálculos ni reglas energéticas.
- **Negocio** (`...business`): servicios de aplicación, modelos de dominio, reglas
  energéticas, validaciones de dominio y cálculos. No conoce HTTP ni detalles de HA; depende
  de las interfaces de acceso a datos declaradas en la capa de Datos.
- **Datos** (`...data`): clientes REST de HA, adaptadores, mapeadores y acceso a persistencia
  futura. Solo transportan y mapean: prohibida cualquier regla o cálculo energético. No
  dependen de Negocio ni de Presentación.

Reglas de implementación:

- Dependencias siempre hacia abajo; `data` no importa `business` ni `presentation`, y
  `presentation` no importa `data`. Si un caso de uso necesita un puerto propio, se declara
  en `data` como interfaz y lo consume `business`; no se invierte la dirección.
- Los DTO HTTP viven solo en `presentation`; el dominio no los usa ni los expone.
- Inyección por constructor con campos `final`; nada de `@Autowired` en campos.
- Los errores de la capa de Datos se traducen a errores de Negocio y de ahí a HTTP; nunca se
  filtran excepciones de cliente ni secretos.
- Pruebas unitarias por capa (Negocio puro; Datos con servidor HTTP simulado; Presentación
  con el servicio de Negocio simulado) y suite de arquitectura con ArchUnit.
- ArchUnit se añade como dependencia de test con versión justificada en el ADR del esqueleto
  Gradle (no inventar versiones); sus reglas se ejecutan en `./gradlew test`.
```

## Parche 3 — `.opencode/agents/architect.md`

Añadir a `## Responsabilidades`:

```markdown
- Diseñar siempre con la arquitectura obligatoria de tres capas (Presentación → Negocio →
  Datos, ADR-0003): paquete base, paquetes por capa, dependencias permitidas y catálogo de
  reglas ArchUnit. Rechazar o escalar cualquier diseño que requiera una capa adicional, una
  dependencia inversa o un DTO HTTP como modelo de dominio.
```

Añadir a `## Límites y evidencias`:

```markdown
- No apruebes un diseño que no declare la estructura en tres capas y cómo se verifica con
  ArchUnit; la verificación ejecutada corresponde a `test-engineer` (G4).
```

## Parche 4 — `.opencode/agents/backend-developer.md`

Añadir después de `## Responsabilidades` (o como sección propia antes de `## Flujo de trabajo`):

```markdown
## Arquitectura obligatoria (ADR-0003)

- Implementa solo en tres capas: Presentación (controllers/DTO/HTTP), Negocio (servicios,
  dominio, reglas energéticas, validaciones, cálculos) y Datos (clientes REST de HA,
  adaptadores, mapeadores, persistencia futura). Dirección única Presentación → Negocio →
  Datos.
- No importes `data` desde `presentation`, ni `business`/`presentation` desde `data`.
  Prohibidas las dependencias inversas y saltarse Negocio.
- Los controllers no acceden a datos ni contienen lógica de negocio: reciben DTO, delegan en
  Negocio y mapean el resultado.
- Los clientes REST no contienen reglas ni cálculos energéticos: transportan, validan forma y
  mapean; la lógica vive en Negocio.
- No uses DTO HTTP como modelo de dominio; mapea explícitamente en Presentación.
- Inyección por constructor con campos `final`; sin `@Autowired` en campos.
- Deja el build preparado para ejecutar la suite ArchUnit (`testImplementation` + tarea
  `test`); no escribes las pruebas (`test-engineer`).
- No declares cumplimiento arquitectónico sin la ejecución real de ArchUnit.
```

## Parche 5 — `.opencode/agents/test-engineer.md`

Añadir a `## Responsabilidades`:

```markdown
- Separar las pruebas unitarias por capa (Negocio puro; Datos con servidor HTTP simulado;
  Presentación con Negocio simulado) y mantener la suite de arquitectura ArchUnit que
  verifica ADR-0003: dependencias inversas, controller→datos, lógica en controllers, lógica
  energética en clientes REST, DTO HTTP como dominio e inyección por constructor.
- Ejecutar la suite ArchUnit con `./gradlew test` y registrar la salida real; si el proyecto
  Gradle no existe, declararlo como bloqueo verificable.
```

Añadir a `## Límites duros`:

```markdown
- No debilites ni elimines reglas ArchUnit para que pase un cambio de producción: un fallo de
  arquitectura se reporta al orquestador como defecto (severidad alta), no se silencia.
```

## Parche 6 — `.opencode/agents/code-reviewer.md`

Añadir a `## Responsabilidades`:

```markdown
- Comprobar las comprobaciones A1–A9 de `docs/sdlc/quality-gates.md`: dirección de capas,
  acceso a datos desde controllers, lógica de negocio en controllers, lógica energética en
  clientes REST, DTO HTTP como dominio, inyección por constructor y existencia de pruebas
  por capa y ArchUnit. Toda violación se clasifica como **Alto** como mínimo.
```

## Verificación pendiente

- `python scripts/validate-harness.py` tras aplicar cualquier parche de configuración
  (**NO EJECUTADO**; requiere aprobación de shell).
- Las comprobaciones A1–A8 son **NO EJECUTADAS**: no existe proyecto Gradle ni suite
  ArchUnit todavía.
