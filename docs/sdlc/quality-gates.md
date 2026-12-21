# Quality Gates y evidencias

Cada puerta (G0–G7) debe superarse antes de avanzar a la siguiente. Si una comprobación no
se puede ejecutar (por ejemplo, no existe aún proyecto Gradle), se registra como
**NO EJECUTADO / BLOQUEADO**; nunca como superado. El orquestador es responsable de
verificar las evidencias, no de confiar en la afirmación del subagente.

## Definición de Ready (DoR) para una feature

- [ ] Objetivo y alcance delimitados; fuera de alcance explícito.
- [ ] Requisitos e historias con criterios de aceptación Given/When/Then verificables.
- [ ] Restricciones de dominio revisadas (entidades HA, dos contabilidades de energía,
      unidades, zonas horarias).
- [ ] Preguntas críticas resueltas o marcadas como bloqueo.
- [ ] Diseño/ADR aprobado para decisiones arquitectónicas relevantes.
- [ ] Impacto de seguridad y despliegue identificado.

## Definición de Done (DoD) para una feature

- [ ] Criterios de aceptación verificados uno a uno con evidencia.
- [ ] Código implementado en el ámbito correcto y revisado por `code-reviewer`.
- [ ] Estructura en tres capas (Presentación → Negocio → Datos) verificada: sin dependencias
      inversas, sin acceso a datos desde controllers, sin lógica de negocio en controllers,
      sin lógica energética en clientes REST y sin DTO HTTP como modelo de dominio.
- [ ] Pruebas escritas y ejecutadas; salida real registrada (o bloqueo justificado).
- [ ] Pruebas de arquitectura ArchUnit escritas y ejecutadas, con la salida real registrada
      (o bloqueo declarado si aún no existe proyecto Gradle).
- [ ] Revisión de seguridad realizada y hallazgos críticos/altos resueltos.
- [ ] ADRs actualizados para decisiones relevantes.
- [ ] `docs/sdlc/project-context.md` actualizado.
- [ ] Sin secretos ni credenciales en archivos versionados.
- [ ] Pasos de despliegue/publicación/HA claramente separados y pendientes de autorización.

## Puertas

### G0 — Intake y análisis (`/analyze`)

- Evidencia: análisis con alcance, supuestos, riesgos y preguntas; estado del repo.
- Pasa si: el objetivo es comprensible y existe plan de especialistas.

### G1 — Requisitos (`product-owner`)

- Evidencia: `docs/requirements/**` con `REQ-xxx`, `US-xxx`, criterios Given/When/Then,
  prioridad, supuestos y preguntas abiertas.
- Pasa si: cada criterio es observable y verificable; no hay preguntas críticas abiertas.

### G2 — Diseño y decisiones (`architect`)

- Evidencia: `docs/architecture/**` y ADRs en `docs/adr/**` con estado y consecuencias.
- Pasa si: hay contratos explícitos, invariantes de dominio, NFRs y riesgos; cada decisión
  relevante tiene ADR; no se inventan versiones/dependencias; el diseño declara la
  estructura en tres capas (paquetes, dependencias permitidas y reglas ArchUnit) según
  ADR-0003.

### G3 — Implementación (`backend-developer`, `devops-engineer`)

- Evidencia: archivos en `src/main/**`/build o infraestructura; comandos `./gradlew ...`
  ejecutados y su salida; lista de dependencias añadidas; para cada tarea `Tnnn` completada,
  checkpoint con evidencia de pruebas + commit local Conventional Commit (hash registrado) que
  incluya solo código/pruebas/estado del plan de esa tarea.
- Pasa si: compila (cuando exista build), respeta ADRs, no contiene secretos, no implementa
  fuera de alcance, no muta HA y respeta la arquitectura de tres capas (comprobaciones A1–A7
  y A9 de la sección «Arquitectura obligatoria de tres capas»).

### G4 — Pruebas (`test-engineer`)

- Evidencia: pruebas en `src/test/**`/`src/integrationTest/**`; comandos y resultado real;
  matriz criterio de aceptación → prueba; huecos y limitaciones.
- Pasa si: todos los criterios tienen prueba o justificación; pruebas deterministas; sin HA
  real; no hay fallos abiertos; las pruebas unitarias están separadas por capa y la suite de
  arquitectura ArchUnit se ejecuta y pasa (A7, A8); el historial de commits es trazable a tareas Tnnn (un commit por tarea completada, con hash registrado en checkpoint).

### G5 — Revisión de código y seguridad (`code-reviewer`, `security-reviewer`)

- Evidencia: informes con severidad, archivo:línea, impacto, remediación y veredicto.
- Pasa si: no quedan hallazgos críticos/altos sin resolver; hallazgos medios/bajos
  aceptados explícitamente o convertidos en tareas; toda violación de las reglas de capa
  (A1–A7, A9) se clasifica como hallazgo **alto** y debe corregirse antes de G6.

### G6 — Release readiness (`orchestrator`, `devops-engineer`)

- Evidencia: checklist de release, artefactos preparados, comandos de verificación
  ejecutados, riesgos residuales, cambios pendientes de autorización.
- Pasa si: todo lo anterior está evidenciado y lo no ejecutado está declarado.

### G7 — Despliegue / publicación / mutación HA

- **Puerta humana obligatoria.** El agente no ejecuta hasta recibir autorización explícita
  del usuario para la acción concreta.
- Evidencia posterior (si el usuario autoriza): comando ejecutado, salida, verificación
  (healthcheck, estado HA, URL de release, etc.).

## Arquitectura obligatoria de tres capas

Decisión del usuario (2026-12-21), registrada en
`docs/adr/ADR-0003-arquitectura-tres-capas.md` y detallada en
`docs/architecture/layered-architecture.md`. Es una restricción global: cualquier
funcionalidad futura debe cumplirla y no se pueden introducir capas adicionales sin
aprobación humana explícita y nuevo ADR.

Capas y dirección de dependencia:

```text
Presentación (controllers REST, DTO, HTTP)
      │  permite
      ▼
Negocio (servicios, dominio, reglas energéticas, validaciones, cálculos)
      │  permite
      ▼
Datos (clientes REST de HA, adaptadores, mapeadores, persistencia futura)
```

Prohibido: dependencias inversas, acceso a datos desde controllers, lógica de negocio en
controllers, lógica energética en clientes REST, DTO HTTP como modelo de dominio y
dependencias entre capas saltándose Negocio.

| # | Regla | Verificación automática (ArchUnit) | Verificación manual |
|---|---|---|---|
| A1 | Flujo Presentación → Negocio → Datos; sin dependencias inversas | Regla de dependencias entre paquetes de capa | Imports del diff (`code-reviewer`) |
| A2 | Controllers no acceden a la capa de datos | `presentation` no depende de `data` | `code-reviewer` |
| A3 | Sin lógica de negocio en controllers | Controllers sin dependencias de clientes/adaptadores ni de cálculo; solo delegan en Negocio | `code-reviewer` |
| A4 | Sin lógica energética en clientes REST | `data` no depende de modelos de dominio ni de reglas de Negocio | `code-reviewer`, `security-reviewer` |
| A5 | DTO HTTP no usados como modelo de dominio | Los DTO de `presentation` no aparecen en `business` ni `data` | `code-reviewer` |
| A6 | Inyección de dependencias por constructor | Sin campos `@Autowired`; un único constructor por bean | `code-reviewer` |
| A7 | Pruebas unitarias separadas por capa | Estructura de `src/test/java/**` por capa | `test-engineer` |
| A8 | Pruebas de arquitectura con ArchUnit | La suite de arquitectura se ejecuta con `./gradlew test` | Evidencia de salida real |
| A9 | Sin capas adicionales sin aprobación | — | `architect`/`orchestrator` contrastan paquetes con ADR-0003 |

Reglas de aplicación:

- **A8 no se puede sustituir por revisión manual**: sin ejecución real de la suite ArchUnit
  no se declara cumplimiento; mientras no exista proyecto Gradle se registra
  **NO EJECUTADO / BLOQUEADO**.
- El diseño (G2) debe fijar paquete base, paquetes por capa y catálogo de reglas ArchUnit
  antes de escribir código (G3).
- Una violación de A1–A7 o A9 es hallazgo **alto** en G5 y bloquea G6.
- Los tests de arquitectura pertenecen a `test-engineer` (`src/test/**`); `backend-developer`
  no los edita, pero debe dejar el build capaz de ejecutarlos.

## Formato de evidencia

Toda afirmación de ejecución debe incluir:

```text
Comando: <comando exacto>
Resultado: <código de salida> — <resumen literal de la salida o extracto>
Alcance: <qué cubre y qué no>
```

Reglas:

- No se afirma «pasa» sin salida real; si no se ejecutó, escribir **NO EJECUTADO** y por qué.
- No se usa el resultado de un subagente como evidencia sin verificarlo cuando sea
  verificable (leer archivos, repetir el comando si es seguro y está permitido).
- Los informes se guardan, si son relevantes, en `docs/sdlc/reports/AAAAMMDD-<tema>.md`
  (los escribe `orchestrator`).
