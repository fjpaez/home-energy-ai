# ADR-0003 — Arquitectura obligatoria de tres capas

- **Estado:** Aceptada
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (decisión vinculante del 2026-12-21, registrada por `architect`)
- **Requisitos relacionados:** **REQ-101 … REQ-113** (no funcionales de US-001/HEA-001) y la
  **restricción arquitectónica global** del usuario (2026-12-21). Como motivación de dónde se
  ubica cada regla se citan además REQ-005, REQ-006, REQ-009 y REQ-011 (funcionales de
  HEA-001). Complementa `ADR-0002` sin modificarlo. **No** diseña HEA-001: los ADR de su diseño
  empiezan en **ADR-0004**.

## Contexto

### Por qué se decide ahora

El usuario fijó el 2026-12-21, como **decisión vinculante y global para todo el desarrollo de
Home Energy AI** (no solo para HEA-001), que todo el desarrollo debe seguir obligatoriamente
una **arquitectura de tres capas**: Presentación, Negocio y Acceso a datos. La decisión se
toma **antes de escribir código**: el repositorio todavía no tiene proyecto Gradle, ni
`src/main`, ni `src/test`, ni build (`docs/sdlc/project-context.md`,
`docs/architecture/README.md`); HEA-001 está «Lista para diseño» y sin implementar. Fijar la
restricción y sus reglas de verificación antes de la primera clase evita renombrar paquetes,
rehacer mapeos y reescribir pruebas; fijarla después tendría un coste alto de migración.

### Fuerzas y riesgos que motiva

- **Fuga de capas**: sin una regla formal y verificable, es fácil que un controller llame
  directamente al cliente REST de Home Assistant, que el cliente REST interprete unidades o
  signos, o que un DTO HTTP se use como modelo de dominio. Cualquiera de esos atajos
  propaga convenciones contradictorias de HA (`docs/ha-entities.md` §6, §7) y hace imposible
  razonar sobre las invariantes de REQ-006/REQ-007/REQ-009.
- **Lógica energética en el cliente REST de HA**: la aplicación solo puede emitir `GET` sobre
  una allowlist (REQ-110), sin `/api/services/*` y sin `GET /api/states` completo (REQ-112),
  con un token que puede tener permisos de escritura (R-13, REQ-111). El cliente REST es el
  punto de mayor riesgo de seguridad y debe ser pequeño, auditable y **sin decisiones de
  dominio** (ni normalización de signos, ni conversión kW→W, ni frescura, ni balance). El
  modelado de magnitudes, frescura y política `OK`/`PARTIAL`/`UNAVAILABLE` (D-07) pertenece a
  negocio, donde se puede probar de forma determinista y aislada.
- **DTO HTTP como modelo de dominio**: los requisitos dejan los nombres de campo y el esquema
  JSON al contrato de API (`docs/requirements/US-001-consulta-estado-energetico-actual.md`,
  CA-9 y §5.4). Si el negocio dependiera de esos DTO, cualquier cambio de contrato o de
  presentación arrastraría a las reglas energéticas. Separar dominio y DTO mantiene el
  contrato en la capa de presentación y el dominio en negocio.
- **Testabilidad sin Home Assistant real**: los 26 criterios de aceptación deben verificarse
  con fixtures deterministas y sin tocar HA real. Separar Presentación (HTTP), Negocio
  (reglas) y Acceso a datos (HTTP saliente) permite probar cada capa por separado: negocio sin
  Spring ni HA, presentación con el servicio simulado, datos con un stub HTTP (REQ-104, CA-13,
  CA-25, CA-26; estrategia de pruebas en el ADR de pruebas/esqueleto a partir de ADR-0004).
- **Registro de la decisión**: el harness exige documentar decisiones relevantes como ADR
  (`AGENTS.md`, regla 7) y no inventar capas ni contratos; la restricción del usuario es una
  decisión arquitectónica de primer nivel.

### Requisitos afectados (REQ-101 … REQ-113)

| REQ | Cómo le sirve la arquitectura de tres capas |
|---|---|
| REQ-101 (latencia p95 ≤ 2 s, provisional) | Capas finas, sin llamadas redundantes ni caché; negocio puro y rápido de probar sin levantar contexto Spring |
| REQ-102 (recursos QNAP 8 GB) | Sin capas/procesos extra ni estado en memoria; ArchUnit es dependencia solo de test, no de runtime |
| REQ-103 (seguridad marco, LAN, auth, TLS) | Frontera de confianza explícita: la entrada HTTP y su autenticación viven en presentación; el token y el cliente HTTP de HA viven en datos |
| REQ-104 (privacidad) | Solo la capa de datos habla con HA; la consulta por `entity_id` y la minimización se concentran en un único punto auditable |
| REQ-105 (fallo de HA → 503 `UNAVAILABLE`) | Datos traduce fallos de HA a error tipificado; negocio decide `UNAVAILABLE`; presentación lo mapea a HTTP 503 |
| REQ-106 (observabilidad sin secretos) | Registro por magnitud/entidad/resultado/duración en negocio y datos; presentación no registra secretos ni volcados |
| REQ-107 (zona `Europe/Madrid`) | Negocio calcula con instantes (`Instant`); presentación formatea la salida en `Europe/Madrid` |
| REQ-108 (idempotencia, `Cache-Control: no-store`) | Cabecera y códigos en presentación; negocio y datos sin estado ni caché persistente entre consultas |
| REQ-109 (autenticación entrante antes de consultar HA) | Control en presentación; si la credencial no es válida, no se invoca a negocio ni, por tanto, a datos/HA |
| REQ-110 (cliente REST solo GET con allowlist) | Cliente confinado en la capa de datos, sin lógica que pueda inducir otras llamadas; pruebas de la capa que fallan ante cualquier petición no permitida |
| REQ-111 (token de HA fuera del repo/logs/errores) | Token solo en la configuración de la capa de datos (entorno/gestor de secretos); presentación no lo conoce |
| REQ-112 (minimización, sin `/api/states` completo) | El mapeo `friendly_name` → `entity_id` se resuelve fuera de la ruta y el cliente solo consulta por `entity_id`; el resto de capas no puede emitir peticiones a HA |
| REQ-113 (errores tipados, sin fugas, sin Actuator público) | Mapeo de errores y cabeceras en presentación; prohibido exponer clases internas, entidades del inventario o causa interna |

## Decisión

**Se adopta, como restricción arquitectónica global y obligatoria de Home Energy AI, una
arquitectura de tres capas —Presentación, Negocio y Acceso a datos— con dependencia
unidireccional `Presentación → Negocio → Acceso a datos`, sin dependencias inversas, sin
capas adicionales sin aprobación humana, con inyección de dependencias por constructor y con
pruebas unitarias por capa más pruebas de arquitectura con ArchUnit.**

### Reglas obligatorias del usuario (vinculantes, 2026-12-21)

Se enumeran las **10 reglas obligatorias** tal como las fijó el usuario; cada una tiene
implicación arquitectónica y, cuando es verificable estructuralmente, regla ArchUnit asociada
(catálogo completo en `docs/architecture/layered-architecture.md`).

| # | Regla obligatoria (usuario) | Implicación arquitectónica | Verificación |
|---|---|---|---|
| **R-01** | **PRESENTACIÓN:** controllers REST, DTO y tratamiento HTTP. | Capa 1: endpoints REST, DTO de entrada/salida, mapeo dominio↔DTO, códigos HTTP, cabeceras y errores tipados | ArchUnit ARCH-02, ARCH-05, ARCH-06, ARCH-13; pruebas unitarias de presentación |
| **R-02** | **NEGOCIO:** servicios, modelos de dominio, reglas energéticas, validaciones y cálculos. | Capa 2: servicios de caso de uso, modelo de dominio, normalización de signos/unidades/resolución, frescura, tolerancia y política `OK`/`PARTIAL`/`UNAVAILABLE` | ArchUnit ARCH-08, ARCH-09; pruebas unitarias de negocio |
| **R-03** | **ACCESO A DATOS:** clientes REST de Home Assistant, adaptadores, mapeadores y acceso a persistencia futura. | Capa 3: interfaz de lectura, cliente REST de HA (solo GET, allowlist), adaptadores, mapeo JSON→lectura cruda y, en el futuro, repositorios | ArchUnit ARCH-04, ARCH-09, ARCH-10; pruebas unitarias de datos con stub HTTP |
| **R-04** | **Flujo único Presentación → Negocio → Datos.** Prohibidas las dependencias inversas. | Dirección única entre capas: presentación puede usar negocio; negocio puede usar datos; nunca al revés ni saltando capas | ArchUnit ARCH-01, ARCH-02, ARCH-03, ARCH-04, ARCH-10 |
| **R-05** | **Prohibido acceder a datos desde controllers.** Prohibida la lógica de negocio en controllers. | Los controllers solo delegan en servicios de negocio; no conocen `data.*` ni contienen cálculos, validaciones de dominio ni reglas energéticas | ArchUnit ARCH-02, ARCH-05, ARCH-06; revisión de código |
| **R-06** | **Prohibida la lógica energética en clientes REST.** Prohibido usar DTO HTTP como modelo de dominio. | El cliente REST devuelve lecturas crudas (valor tal cual, unidad reportada, marcas temporales); la interpretación vive en negocio. El modelo de dominio es de negocio y no depende de DTO de presentación ni de tipos de datos | ArchUnit ARCH-03, ARCH-04, ARCH-06, ARCH-07, ARCH-08, ARCH-09; revisión de código |
| **R-07** | **Inyección de dependencias por constructor.** | Sin `@Autowired`/`@Inject`/`@Resource` en campos ni métodos; dependencias como campos `private final` inicializados en constructor | ArchUnit ARCH-11 |
| **R-08** | **Pruebas unitarias separadas por capa.** | Una prueba unitaria de una capa no depende de clases de otra capa más allá de lo que simula; presentación simula negocio; negocio simula la interfaz de datos; datos usa stub HTTP | ArchUnit ARCH-12; organización de `src/test` por capa |
| **R-09** | **Pruebas de arquitectura con ArchUnit.** | Las reglas ARCH-01…ARCH-13 se ejecutan como pruebas de arquitectura sobre el bytecode compilado | Pruebas en `src/test/java/<base>/architecture/...`; `./gradlew test` |
| **R-10** | **No introducir capas adicionales sin aprobación humana.** | Solo existen las tres capas; la configuración de Spring se ubica en el subpaquete de la capa a la que sirve; la clase de arranque vive en el paquete base y no es una capa | Revisión de arquitectura y de ADR; cualquier capa nueva exige aprobación humana y ADR nuevo |

### Dirección de dependencia y prohibiciones

```text
Presentación  ──►  Negocio  ──►  Acceso a datos  ──►  Home Assistant (API REST, GET)
```

- **Permitido**: `presentation → business`; `business → data`; dependencias dentro de la misma
  capa.
- **Prohibido**: `data → business`; `data → presentation`; `business → presentation`;
  `presentation → data` (salto de capa).
- Las interfaces que negocio consume (p. ej. la lectura del estado) se **declaran en la capa
  de datos** y negocio depende de ellas; no se invierte la dirección de dependencia (no se
  adopta inversión de dependencias tipo puertos/adaptadores en esta decisión; ver alternativas
  y revisión futura).

### Criterios de pertenencia de clases

| Tipo de clase | Capa (paquete) | Regla de pertenencia |
|---|---|---|
| Controller REST (`@RestController`) | Presentación (`presentation.controller`) | Solo traduce HTTP ↔ llamada a servicio; sin cálculos ni acceso a datos |
| DTO HTTP (records de petición/respuesta) | Presentación (`presentation.dto`) | No se usa en negocio ni en datos |
| Mapeador dominio ↔ DTO | Presentación (`presentation.mapper`) | Solo conoce `business.model` y `presentation.dto` |
| Tratamiento HTTP (códigos, `Cache-Control`, errores tipados, autenticación entrante) | Presentación (`presentation.http`) | No conoce `data.*`; no incluye secretos ni datos internos en respuestas |
| Servicio de caso de uso (`@Service`) | Negocio (`business.service`) | Orquesta: pide lecturas crudas a datos y aplica reglas; sin HTTP ni SQL |
| Modelo de dominio (magnitudes, valores, estados, frescura, balance) | Negocio (`business.model`) | Sin dependencias de Spring Web, Jackson ni HTTP |
| Reglas energéticas (signos, unidades, resolución, frescura 60 s, tolerancia `max(50 W, 2 %)`, política `OK`/`PARTIAL`/`UNAVAILABLE`, prohibición del `0` sustitutivo) | Negocio (`business.rule`) | Única ubicación permitida para lógica energética |
| Mapeo lectura cruda → modelo de dominio | Negocio (`business.mapper`) | Aplica reglas de negocio; no hace HTTP |
| Interfaz de lectura y cliente REST de HA (solo GET, allowlist, sin redirects) | Datos (`data.client`) | Sin lógica energética; no interpreta unidades ni signos |
| Adaptador de lectura | Datos (`data.adapter`) | Orquesta las llamadas permitidas y traduce fallos a error tipificado |
| Mapeo JSON de HA → lectura cruda | Datos (`data.mapper`) | Traduce formato, no decide dominio |
| Configuración del cliente HTTP, token, timeouts | Datos (`data.config`) | Secretos desde entorno/gestor de secretos |
| Lectura cruda (valor, unidad reportada, marcas temporales) | Datos (`data.model`) | No es modelo de dominio ni DTO HTTP |
| Persistencia futura (repositorios) | Datos (`data.repository`) | Reservado; vacío en HEA-001 (DT-4) |
| Clase de arranque Spring Boot | Paquete base | No es una capa |

La propuesta concreta de paquetes y el catálogo de reglas ArchUnit están en
`docs/architecture/layered-architecture.md`.

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes / coste | Motivo de descarte |
|---|---|---|---|
| **A. Arquitectura hexagonal / ports & adapters** (puertos de negocio implementados por adaptadores) | Inversión de dependencias explícita; adaptadores intercambiables; testabilidad de puertos | Añade puertos y adaptadores como artefactos propios; la implementación de un puerto de negocio depende de negocio (dirección `data → business`), lo que **contradice la regla R-04** de flujo único y dependencias no inversas; más mapeos y clases para un único endpoint de lectura | El usuario exige tres capas con flujo único y prohíbe capas adicionales sin aprobación; se descarta para esta decisión y queda como opción de revisión futura con aprobación humana |
| **B. Clean Architecture (entidades + casos de uso + adaptadores de interfaz + frameworks)** | Casos de uso explícitos; independencia de frameworks; alta separación de responsabilidades | Cuatro o más anillos, ceremonias (interactors, gateways, presenters) desproporcionadas para cinco magnitudes de solo lectura; introduce capas no aprobadas (R-10) | Excede las tres capas obligatorias y añade capas sin aprobación humana |
| **C. Capas por feature (vertical slice)** | Cohesión por funcionalidad; menos saltos entre paquetes; fácil de localizar un cambio | La separación en capas deja de ser una regla transversal verificable; el riesgo de fuga (controller→datos, lógica en cliente REST) aumenta; ArchUnit tendría que verificar reglas repetidas por feature | Contradice la obligatoriedad de tres capas transversales y la verificación uniforme con ArchUnit (R-09) |
| **D. Sin restricción formal** (solo convención de nombres de paquetes) | Coste inicial cero; máxima libertad | Fugas de capas difíciles de detectar en revisión; DTO HTTP como dominio, lógica energética en el cliente REST y acceso a datos desde controllers quedan a criterio de cada cambio; se pierde la trazabilidad de R-04…R-07 | El usuario exige la restricción como obligatoria y con pruebas de arquitectura; una convención no verificable no cumple R-09 |
| **E. Tres capas separadas en módulos Gradle** (`presentation`, `business`, `data` como módulos) | El compilador impide dependencias inversas; aislamiento fuerte | Multi-módulo Gradle añade complejidad de build, publicación y configuración para una aplicación pequeña en QNAP 8 GB; el usuario no lo pidió | Se mantiene un único proyecto Gradle con tres paquetes raíz verificados por ArchUnit; los módulos podrían reevaluarse (ver revisión futura) |

## Consecuencias

- **Positivas:**
  - Las invariantes energéticas (signos, unidades, frescura 60 s, tolerancia `max(50 W, 2 %)`,
    política `OK`/`PARTIAL`/`UNAVAILABLE`, prohibición del `0` sustitutivo, no mezcla A/B) se
    concentran en negocio y se pueden probar sin Spring ni HA (CA-1…CA-19, CA-24).
  - El cliente REST de HA queda pequeño y auditable en `data.client`: solo GET, allowlist,
    sin redirects, sin interpretación de dominio (REQ-110, REQ-112, CA-13, CA-26).
  - Los DTO y el esquema JSON (a fijar en el ADR del contrato de API a partir de ADR-0004)
    quedan en presentación, aislados de las reglas de negocio (REQ-113).
  - Las violaciones de R-04…R-07 se detectan automáticamente con ArchUnit en cada build (R-09).
  - Facilita el trabajo paralelo y las revisiones de `code-reviewer`/`security-reviewer`.
- **Negativas / costes:**
  - **Más mapeos y más clases**: lectura cruda → modelo de dominio → DTO, con mapeadores en
    negocio y presentación. Para cinco magnitudes es un sobrecoste de código y de pruebas
    asumido deliberadamente.
  - **Disciplina de equipo**: la capa de datos debe resistir la tentación de «arreglar» el
    valor recibido (signo, unidad) y negocio debe recibir datos crudos.
  - **Frontera de interfaz en datos**: negocio dependerá de una interfaz declarada en la capa
    de datos; si en el futuro se necesita más aislamiento, se reabrirá con un ADR (ver
    revisión futura).
- **Riesgos y mitigaciones:**
  - *ArchUnit solo detecta estructura, no semántica*: una regla de negocio escondida en un
    controller puede no violar un patrón de paquetes → mitigación: reglas ARCH-05/ARCH-06
    (acceso y firmas) + revisión de código + pruebas unitarias de negocio que cubren cada
    regla; la revisión humana comprueba que los controllers solo delegan.
  - *Reglas ArchUnit demasiado estrictas* (falsos positivos por proxies de Spring o clases de
    configuración) → mitigación: acotar las reglas a las tres capas, excluir
    `@Configuration`/clase de arranque y ajustar con evidencia en el ADR del esqueleto Gradle.
  - *Modelo de dominio contaminado por anotaciones de framework* → mitigación: ARCH-08 (modelo
    de dominio sin dependencias de Spring Web/Jackson) y uso de `record`/tipos de valor.
  - *Paquete base y nombres de subpaquetes provisionales* → mitigación: confirmarlos en la
    fase 2 (ADR del esqueleto Gradle) antes de crear código; renombrar después tiene coste.
  - *Duplicación de validaciones entre DTO y dominio* → mitigación: presentación valida solo
    la forma HTTP; las reglas de dominio y disponibilidad se validan en negocio.
- **Impacto en seguridad:**
  - El token de HA y el cliente HTTP quedan confinados en `data.config`/`data.client`
    (REQ-111, REQ-110); ninguna otra capa puede emitir peticiones a HA.
  - La autenticación entrante y el rechazo 401/403 sin datos se resuelven en
    `presentation.http` antes de invocar negocio (REQ-109, CA-25).
  - Los errores tipados y la ausencia de Actuator público se resuelven en presentación
    (REQ-113, CA-22, CA-23); el cuerpo de error no expone clases internas ni inventario.
  - Menor superficie de fuga de datos del hogar: solo `data.client`/`data.mapper` ven el JSON
    de HA y no se registran valores (REQ-104, REQ-112).
- **Impacto en operación (QNAP 8 GB):**
  - Sin procesos, sidecars ni artefactos adicionales en runtime; la separación es de paquetes
    dentro del mismo jar. ArchUnit es dependencia **solo de test**, no se empaqueta en runtime.
  - El mapeo adicional tiene coste de CPU/asignación despreciable frente al presupuesto
    p95 ≤ 2 s (REQ-101) y no introduce estado en memoria (REQ-102).
- **Impacto en pruebas:**
  - Pruebas unitarias separadas por capa (R-08): presentación con negocio simulado; negocio
    sin Spring con la interfaz de datos simulada y reloj inyectado; datos con stub HTTP local.
  - Pruebas de arquitectura ArchUnit en `src/test/java/<base>/architecture/...` (R-09).
  - Pruebas de integración (cableado Spring + stubs de HA y de autenticación) fuera de las
    unitarias; su ubicación y herramientas se fijan en el ADR de pruebas/esqueleto.

## Implementación y verificación

- **Áreas implicadas**: estructura de paquetes del futuro proyecto Gradle (propuesta en
  `docs/architecture/layered-architecture.md`), reglas ArchUnit en `src/test/java/...`,
  organización de `src/test` por capa y el ADR del esqueleto Gradle (a partir de ADR-0004)
  que fijará paquete base, dependencias (incluida la versión de ArchUnit) y tarea de test.
- **Estado hoy**: **NO EJECUTADO**. No existe proyecto Gradle, ni `build.gradle`, ni
  dependencias, ni código, ni pruebas. Este ADR no afirma que ninguna regla ArchUnit se haya
  ejecutado.
- **Verificación exigida cuando exista build**:
  1. `./gradlew test` en verde, incluyendo las pruebas de arquitectura ARCH-01…ARCH-13.
  2. Pruebas unitarias por capa organizadas por paquete (R-08) y sin contexto Spring en
     negocio.
  3. Evidencia en el informe de tarea: salida real de `./gradlew test` y lista de reglas
     ArchUnit ejecutadas.
  4. Revisión de `code-reviewer` y `security-reviewer` sobre conformidad con R-01…R-10.
- **Versión de ArchUnit**: **no se fija aquí**; se decidirá y justificará en el ADR del
  esqueleto Gradle, verificando compatibilidad con Java 25 LTS y el framework de pruebas del
  proyecto. Tampoco se fijan versiones de JUnit, Spring Boot ni otras dependencias.
- **Evidencias esperadas**: `docs/architecture/layered-architecture.md` (modelo y catálogo de
  reglas), ADR del esqueleto Gradle, pruebas ArchUnit y salida de `./gradlew test`.

## Revisión futura

Se reabrirá esta decisión, con **aprobación humana explícita y nuevo ADR**, si:

- aparece un caso de uso que exija un puerto propio con inversión de dependencias
  (hexagonal/ports & adapters) o separación CQRS lectura/escritura;
- se incorpora persistencia (DT-4 hoy la excluye) y se decide si los repositorios encajan en
  `data.repository` o requieren otra estructura;
- se introduce Spring AI u orquestación de IA y se necesita un componente o capa nuevos;
- se añade más de un consumidor/UI o se necesita compartir lógica con otra aplicación
  (posible multi-módulo Gradle);
- ArchUnit no puede expresar una prohibición relevante o se demuestra que las reglas producen
  falsos positivos sistemáticos;
- el usuario aprueba una capa adicional (R-10) o cambia la restricción de tres capas.
