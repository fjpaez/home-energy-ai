# HEA-001 — Dominio, fuentes y flujo de la consulta del estado energético actual

> Estado: **diseño (G2) completo — pendiente de evaluación G2 (2026-12-21)**. Fase 2a
> (dominio y fuentes) completada y **coherente con la fase 2b** (contrato HTTP en
> [`ADR-0007`](../adr/ADR-0007-contrato-de-la-api-de-estado-energetico.md) y
> [`HEA-001-contrato-api.md`](HEA-001-contrato-api.md); exposición/auth/TLS en
> [`ADR-0008`](../adr/ADR-0008-exposicion-lan-autenticacion-y-tls.md); alcance en
> [`ADR-0009`](../adr/ADR-0009-alcance-tecnico-sin-spring-ai-persistencia-ni-mcp.md);
> pruebas en [`ADR-0010`](../adr/ADR-0010-estrategia-de-pruebas-sin-ha-real.md); esqueleto en
> [`ADR-0011`](../adr/ADR-0011-esqueleto-gradle-y-despliegue-qnap.md); visión de conjunto en
> [`HEA-001-diseno.md`](HEA-001-diseno.md)). Aplica obligatoriamente la arquitectura de tres
> capas de [`ADR-0003`](../adr/ADR-0003-arquitectura-tres-capas.md) y desarrolla
> [`ADR-0004`](../adr/ADR-0004-acceso-rest-ha-y-resolucion-entity-id.md),
> [`ADR-0005`](../adr/ADR-0005-fuentes-unidades-signos-y-tolerancias.md) y
> [`ADR-0006`](../adr/ADR-0006-frescura-timestamps-y-estados.md).
> **No hay código ni proyecto Gradle todavía.** Los nombres de tipos, paquetes y métodos son
> **propuestas** a confirmar en implementación; los campos exactos del contrato HTTP están
> fijados en ADR-0007. No se ha consultado Home Assistant ni ejecutado ninguna prueba.

## 1. Alcance y principios

- Historia **US-001 / HEA-001**: consulta del estado energético instantáneo (5 magnitudes de
  potencia en W) desde sensores existentes de HA, solo lectura por API REST, sin Spring AI y
  sin persistencia (D-01…D-07, DT-1…DT-6).
- **Capas** (ADR-0003): `presentation → business → data`. Negocio contiene **todas** las
  reglas energéticas; datos solo entrega lecturas crudas; presentación solo traduce HTTP ↔
  dominio.
- **Fuentes y reglas**: ADR-0005. **Frescura y estados**: ADR-0006. **Acceso REST y mapeo
  `entity_id`**: ADR-0004.
- **No verificado (se declara, no se inventa):** campos exactos de la API REST de HA y
  semántica de `last_changed`/`last_updated` (S-11); resolución en W (S-12); valor de
  `Inversor Potencia activa` (S-9); `entity_id` reales (D-5); batería física (Q-16/R-11).

## 2. Capa de Negocio (`business`)

### 2.1 Modelo de dominio (`business.model`)

Tipos propuestos (inmutables, sin dependencias de Spring Web/Jackson/HTTP; nombres a
confirmar en implementación):

| Tipo | Contenido / semántica |
|---|---|
| `Magnitude` (enumerado) | Las cinco magnitudes: producción FV, consumo vivienda, importación red, exportación red, autoconsumo. Siempre presentes las cinco en el resultado (aunque sean `UNAVAILABLE`) |
| `Power` (valor) | Potencia en **vatios enteros** (`long`), sin `double`; resolución declarada en la declaración de la magnitud |
| `SourceSystem` (enumerado) | `SYSTEM_A`, `SYSTEM_B`, `DEVICE_MEASURE` — solo para declarar y comprobar que no se mezclan (ADR-0005) |
| `MagnitudeDeclaration` (valor) | Por magnitud: `friendlyName` **literal exacto** de `entities.yaml`, `sourceKey` lógica, unidad nativa (`W`/`kW`), unidad canónica (`W`), resolución en W (hipótesis S-12), sistema de contabilidad y papel (`PRIMARY`). Catálogo de las 5 primarias; los contrastes se declaran aparte como referencia no leída en HEA-001 |
| `MeasurementStatus` (enumerado) | `OK`, `STALE`, `UNAVAILABLE` (estado por magnitud) |
| `UnavailabilityReason` (enumerado) | `NOT_CONFIGURED`, `NOT_FOUND`, `STATE_UNKNOWN`, `STATE_UNAVAILABLE`, `ILLEGIBLE_STATE`, `UNEXPECTED_UNIT`, `MISSING_TIMESTAMP`, `ILLEGIBLE_TIMESTAMP`; ADR-0007 añade para el contrato `UPSTREAM_FAILURE` (fallo ascendente de HA que invalida la consulta) y `NO_USABLE_MEASUREMENTS` (503 sin fallo ascendente) |
| `AnomalyType` (enumerado) | `NEGATIVE_SOURCE_VALUE`, `INCOHERENT_IMPORT_BALANCE`, `INCOHERENT_PRODUCTION_BALANCE` |
| `Measurement` (valor) | Magnitud, `MeasurementStatus`, `value` (potencia en W; **`null` salvo `OK`**), `sourceTimestamp` (marca de frescura `last_updated`, o `null`), `sourceChangedAt` (`last_changed`, o `null`), `unavailabilityReason` (si aplica), anomalías declaradas (vacío si no hay). Un `0` con anomalía `NEGATIVE_SOURCE_VALUE` es distinto de un `0` medido y de `null` |
| `BalanceKind` (enumerado) | `IMPORT_BALANCE` (`import + autoconsumo ≈ consumo`), `PRODUCTION_BALANCE` (`producción − exportación ≈ autoconsumo`) |
| `Balance` (valor) | Tipo, `evaluable` (bool), `coherent` (bool o `null` si no evaluable), `deviationWatts` (desviación en W, o `null`), `toleranceWatts` (tolerancia decimal exacta, o `null`), motivo de no evaluable. La incoherencia se marca con `coherent = false` sin ocultar valores (Q-9 diferida) |
| `GlobalStatus` (enumerado) | `OK`, `PARTIAL`, `UNAVAILABLE` (política D-07) |
| `UpstreamFailureReason` (enumerado) | `AUTH_REJECTED`, `HTTP_5XX`, `TIMEOUT`, `UNREACHABLE`, `REDIRECT`, `UNREADABLE`; ADR-0007 añade `HTTP_ERROR` (otro estado HTTP inesperado distinto de 200/404/401/403) para la categoría gruesa `error.reason` del contrato (fallo de HA ascendente) |
| `EnergyState` (resultado de la consulta) | `status` (`GlobalStatus`), `measurements` (las 5 `Measurement`), `balances` (los 2 `Balance`), `net` (potencia, o `null`; solo si importación y exportación están `OK`; exposición opcional según Q-7), `generatedAt` (`Instant` del reloj inyectado), `sourceTimestampSpread` (dispersión observada entre marcas de origen, o `null`), `upstreamFailure` (`UpstreamFailureReason` o `null`). Si `status = UNAVAILABLE` por fallo ascendente, todas las magnitudes van `UNAVAILABLE` con valor `null` y sin derivadas |

Notas del modelo:

- `EnergyState` es el **único resultado** que consume la capa de presentación; no se exponen
  tipos de `data.*` en la frontera de presentación (los mapea negocio).
- Las unidades viven en el nombre/tipo (`Power` en W); no se mezclan con kWh (REQ-008).
- El estado global **no** depende de anomalías negativas ni de la coherencia de balances
  (REQ-009, ADR-0006).

### 2.2 Reglas (`business.rule`)

Componentes propuestos (nombres a confirmar; todos con inyección por constructor y sin estado
mutable compartido):

| Componente | Regla | ADR / REQ / CA |
|---|---|---|
| Catálogo de magnitudes | Declaración de las 5 primarias: nombre exacto, unidad nativa, resolución, sistema, papel | ADR-0005; REQ-001, REQ-005, REQ-012; CA-1, CA-2, CA-15 |
| Validador de unidad | Unidad reportada por HA debe coincidir con la nativa esperada; si no → `UNAVAILABLE` (`UNEXPECTED_UNIT`) | ADR-0005; REQ-002 |
| Conversor de unidades | kW→W explícito y exacto (decimal), solo para orígenes en kW; sin conversión para orígenes en W | ADR-0005; REQ-002; CA-3 |
| Normalizador de signos | `import ≥ 0`, `export ≥ 0`, `net = import − export`; regla de contraste con medidor firmado `max(0, −x)` / `max(0, +x)` (solo verificada con fixtures) | ADR-0005; REQ-003; CA-4, CA-5 |
| Regla de anomalía negativa | Producción/autoconsumo (e import/export) negativos → nunca negativos; `0` recortado + anomalía declarada (opción por defecto mientras Q-10 siga diferida) | ADR-0005; REQ-004; CA-19 |
| Política de frescura | Antigüedad con `Clock` inyectado; `last_updated`; `≤ 60 s` actualizado, `> 60 s` `STALE`; marca ausente/ilegible → `UNAVAILABLE` (*fail-closed*) | ADR-0006; REQ-010; CA-9(d)(h), CA-10 |
| Política de estado global | `OK` (las 5 `OK`), `PARTIAL` (≥1 `OK` y alguna `STALE`/`UNAVAILABLE`), `UNAVAILABLE` (fallo ascendente o ninguna utilizable) | ADR-0006; REQ-009, REQ-105; CA-8, CA-9(a)…(g), CA-22 |
| Calculadora de `net` | `net = import − export` solo si ambas `OK`; si no, no se calcula | ADR-0005; REQ-003, D-07; CA-5, CA-9(g2) |
| Evaluador de balances | `import + autoconsumo ≈ consumo` y `producción − exportación ≈ autoconsumo`; precondición de las tres entradas `OK`; tolerancia `max(50 W, 2 % del consumo)` exacta; anomalía de coherencia sin ocultar valores | ADR-0005; REQ-006, D-05, D-07; CA-6, CA-7, CA-9(g3) |
| Dispersión temporal | Diferencia entre la marca de origen más antigua y la más reciente de las magnitudes `OK`; no declara simultaneidad | ADR-0006; REQ-010; CA-11 |

### 2.3 Mapeo lectura cruda → dominio (`business.mapper`)

Transforma cada `RawReading` de `data.model` en una `Measurement` (o en un candidato previo a
la frescura):

- `NOT_CONFIGURED` → `UNAVAILABLE` (`NOT_CONFIGURED`), sin valor.
- `NOT_FOUND` (404) → `UNAVAILABLE` (`NOT_FOUND`).
- `FOUND` con estado `unknown`/`unavailable` → `UNAVAILABLE` (`STATE_UNKNOWN` /
  `STATE_UNAVAILABLE`).
- `FOUND` con texto no numérico → `UNAVAILABLE` (`ILLEGIBLE_STATE`).
- `FOUND` numérico → validar unidad, convertir a W, normalizar signo/anomalía; aplicar
  frescura con `last_updated`; clasificar `OK`/`STALE`/`UNAVAILABLE` (`MISSING_TIMESTAMP` /
  `ILLEGIBLE_TIMESTAMP` si procede).

### 2.4 Servicio de caso de uso (`business.service`)

Un servicio (nombre propuesto `CurrentEnergyStateService`) que:

1. obtiene del catálogo las 5 declaraciones y sus claves lógicas de fuente;
2. invoca la interfaz de lectura de `data.client` con esas claves;
3. si recibe fallo ascendente → construye `EnergyState` con `status = UNAVAILABLE` y motivo;
4. si recibe lecturas → mapea con `business.mapper` y aplica `business.rule` (frescura,
   estados, derivadas, balances, dispersión);
5. construye y devuelve `EnergyState`.

Sin Spring Web, sin HTTP, sin acceso a `data.adapter`/`data.config` (solo a la interfaz y a
`data.model`).

## 3. Capa de Acceso a Datos (`data`)

### 3.1 Lectura cruda (`data.model`)

| Tipo | Contenido / semántica |
|---|---|
| `RawReading` (valor) | `sourceKey` (clave lógica pedida), `entityId` (el configurado, o `null` si no hay), `outcome` (`FOUND` / `NOT_FOUND` / `NOT_CONFIGURED`), `rawState` (texto tal cual de HA, o `null`), `reportedUnit` (texto de unidad reportada, o `null`), `lastChanged` y `lastUpdated` (cada uno como instante o como ausente/ilegible) |
| `TimestampReading` (valor) | Instante parseado, o estado ausente/ilegible; **no** decide frescura |
| `ReadFailureReason` (enumerado) | `AUTH_REJECTED`, `HTTP_5XX`, `TIMEOUT`, `UNREACHABLE`, `REDIRECT`, `UNREADABLE` (fallo ascendente de HA) |
| `ReadResult` (resultado) | Lecturas por clave, o fallo ascendente con `ReadFailureReason` |

`data.model` **no** contiene unidades canónicas, signos normalizados, estados `OK`/`STALE`,
tolerancias ni magnitudes de dominio.

### 3.2 Interfaz de lectura (`data.client`)

Propuesta (nombres y firma a confirmar en implementación, sin tipos de framework):

- **Interfaz** `EnergySourceReader` (o equivalente) con una operación que recibe la
  colección de **claves lógicas de fuente** (`String`, p. ej. `pv_production`,
  `house_consumption`, `grid_import`, `grid_export`, `self_consumption`) y devuelve un
  `ReadResult` con una `RawReading` por clave.
- La interfaz **no conoce** `Magnitude` ni ningún tipo de `business` (evita dependencias
  inversas, ARCH-04).
- Es la **única** puerta de negocio a datos; negocio la recibe por constructor (R-07).

### 3.3 Adaptador, mapeador y configuración (`data.adapter`, `data.mapper`, `data.config`)

| Elemento | Responsabilidad | Límites |
|---|---|---|
| Adaptador (nombre propuesto `HomeAssistantEnergySourceReader`) | Resuelve `entity_id` por clave en la configuración; si no hay `entity_id` devuelve `NOT_CONFIGURED` sin llamar a HA; emite **solo** `GET /api/states/<entity_id>` para las claves configuradas; aplica allowlist, timeouts, sin redirects, sin reintentos; clasifica respuestas y errores (ADR-0004 §4) | Sin lógica energética: no convierte, no normaliza signos, no evalúa frescura |
| Mapeador JSON (nombre propuesto `HomeAssistantJsonMapper`) | Extrae `state`, unidad reportada y `last_changed`/`last_updated`; parsea marcas a `Instant` o las marca ausente/ilegible; marca `NOT_FOUND`/`UNREADABLE` | No interpreta el valor ni la unidad |
| Configuración (`data.config`) | URL base de HA, token (desde entorno/gestor de secretos), timeouts y mapeo `sourceKey → entity_id` (externo al repositorio) | Sin secretos versionados; valida formato al arrancar; un mapeo incompleto no impide arrancar (→ `NOT_CONFIGURED`) |

`data.repository` queda **vacío** en HEA-001 (sin persistencia, DT-4).

## 4. Capa de Presentación (`presentation`) — resumen

El contrato HTTP está fijado en [`ADR-0007`](../adr/ADR-0007-contrato-de-la-api-de-estado-energetico.md)
y detallado en [`HEA-001-contrato-api.md`](HEA-001-contrato-api.md) (endpoint
`GET /api/v1/energy/state`, esquema JSON, formato numérico entero W, `net` como objeto
nullable, códigos HTTP/errores tipados, `Cache-Control: no-store`); la autenticación entrante
(`X-API-Key` en tiempo constante antes de negocio/HA), TLS y exposición solo LAN en
[`ADR-0008`](../adr/ADR-0008-exposicion-lan-autenticacion-y-tls.md); la ausencia de Actuator
en [`ADR-0009`](../adr/ADR-0009-alcance-tecnico-sin-spring-ai-persistencia-ni-mcp.md). Este
apartado fija la responsabilidad de cada subpaquete:

| Subpaquete | Responsabilidad | Límites |
|---|---|---|
| `presentation.controller` | Endpoint `GET /api/v1/energy/state`; invoca el servicio de negocio y devuelve el DTO | Sin lógica de negocio ni acceso a datos (ARCH-02, ARCH-05, ARCH-06) |
| `presentation.dto` | Records de respuesta (estado global, magnitudes con valor/unidad de origen/unidad canónica/resolución/entidad de origen/`entityId`/marca temporal/estado/motivo/anomalías, balances, `net`, dispersión, `generatedAt`, `error`) | No se usa en negocio ni en datos (ARCH-07) |
| `presentation.mapper` | Dominio → DTO; formateo de marcas temporales en `Europe/Madrid` (REQ-107, CA-18) | Sin cálculos energéticos |
| `presentation.http` | Filtro de autenticación (`X-API-Key`, 401 sin datos antes de negocio/HA), configuración TLS/bind, mapeo `OK`/`PARTIAL` → HTTP 200 y `UNAVAILABLE` → HTTP 503; cabecera `Cache-Control: no-store` (REQ-108); errores tipados sin datos internos (REQ-113) | No decide el estado global (lo hace negocio); sin secretos de HA |

## 5. Flujo de la consulta extremo a extremo (por capas)

```text
Cliente LAN
   │  petición HTTP autenticada
   ▼
[1] presentation.http     → comprueba credencial entrante (X-API-Key); si falla: 401 sin datos
                            y sin invocar negocio ni HA
   ▼
[2] presentation.controller → invoca el servicio de negocio (solo delega)
   ▼
[3] business.service      → pide al lector (interfaz data.client) las 5 claves lógicas
   ▼
[4] data.adapter          → por clave: ¿entity_id configurado?  no → NOT_CONFIGURED (sin HTTP)
                            sí → GET /api/states/<entity_id> (allowlist, sin redirects,
                                 timeout acotado, sin reintentos)
   ▼
[5] data.mapper           → JSON → RawReading (estado crudo, unidad reportada, marcas)
                            fallo de HA (401/403, 5xx, timeout, 3xx, ilegible) → fallo ascendente
   ▼
[6] business.mapper       → RawReading → Measurement: unidad, kW→W, signos, anomalías, frescura
                            (Clock inyectado, last_updated, 60 s, fail-closed)
   ▼
[7] business.rule         → estados por magnitud, estado global (D-07), net y balances con
                            precondiciones y tolerancia, dispersión
   ▼
[8] business.service      → construye EnergyState (5 magnitudes, 2 balances, metadatos)
   ▼
[9] presentation.mapper   → EnergyState → DTO (Europe/Madrid, resolución, trazabilidad)
   ▼
[10] presentation.http    → 200 (OK/PARTIAL) o 503 (UNAVAILABLE), Cache-Control: no-store,
                            cuerpo tipado sin URL/token/clases internas
```

Reglas de frontera que el flujo garantiza:

- Presentación **nunca** llama a `data.*` (paso [2] no salta a [4]).
- Datos **nunca** interpreta dominio (pasos [4]–[5] no calculan W, signos ni frescura).
- Negocio **nunca** conoce HTTP entrante ni detalles del cliente REST (solo la interfaz y
  `data.model`).
- El estado global y las derivadas se deciden en negocio (pasos [6]–[7]), no en presentación.

## 6. Trazabilidad de requisitos funcionales (REQ-001…REQ-013)

| REQ | Elemento(s) de diseño | ADR / regla | CA |
|---|---|---|---|
| REQ-001 | Catálogo de 5 magnitudes y 5 fuentes primarias; `EnergyState.measurements` siempre con las 5; `null` + `PARTIAL`/`UNAVAILABLE` si falta | ADR-0005 §1; `business.rule` catálogo y estado global | CA-1, CA-9 |
| REQ-002 | `Power` en W entero; `MagnitudeDeclaration` con unidad nativa/canónica y resolución; `business.rule` validador de unidad y conversor kW→W; resolución declarada en DTO | ADR-0005 §3, §8; CA-3 | CA-1, CA-3 |
| REQ-003 | Normalizador de signos (`import ≥ 0`, `export ≥ 0`, `net = import − export`); `net` solo con ambas `OK`; regla de contraste con medidor firmado (fixtures) | ADR-0005 §4, §5; `business.rule` | CA-4, CA-5 |
| REQ-004 | Regla de anomalía negativa: nunca negativo; `0` recortado + anomalía declarada (por defecto; Q-10 diferida) | ADR-0005 §4; `business.rule` | CA-19 |
| REQ-005 | `MagnitudeDeclaration.friendlyName` literal exacto de `entities.yaml`; mapeo `sourceKey → entity_id` explícito en configuración externa (`data.config`), nunca derivado del nombre ni resuelto por `/api/states` | ADR-0004 §5; ADR-0005 §1 | CA-2, CA-15, CA-16 |
| REQ-006 | `Balance` de importación y de producción con precondición de las 3 entradas `OK`; tolerancia `max(50 W, 2 % del consumo)` exacta; incoherencia marcada sin ocultar valores | ADR-0005 §5; `business.rule` evaluador de balances | CA-6, CA-7 |
| REQ-007 | `SourceSystem` y catálogo cerrado; solo fuentes primarias B/dispositivo; prohibición A/B en reglas | ADR-0005 §2, §6; `business.rule` catálogo | CA-12, CA-14 |
| REQ-008 | Solo potencia en W; sin magnitudes en kWh; excluidas las entidades de energía | ADR-0005 §2, §6; `Power` | CA-14 |
| REQ-009 | `MeasurementStatus` + `GlobalStatus`; `UNAVAILABLE`/`STALE` → `null`; sin `0` sustitutivo; derivadas solo con entradas `OK`; fallo ascendente → `UNAVAILABLE` global | ADR-0006 §3; ADR-0004 §4; `business.rule` política de estados | CA-8, CA-9, CA-22 |
| REQ-010 | `last_updated` como marca de frescura; antigüedad con `Clock`; frontera 60 s; `STALE` → `null`; marca ausente/ilegible → `UNAVAILABLE` (*fail-closed*); `last_changed` conservada | ADR-0006 §1–§3 | CA-10, CA-11, CA-18 |
| REQ-011 | Cliente REST solo `GET /api/states/<entity_id>` en `data.adapter`; sin `/api/services/*`, sin POST/PUT/DELETE, sin MCP ni Spring AI | ADR-0004 §1, §3; ADR-0003 (ARCH-04, ARCH-09) | CA-13 |
| REQ-012 | `friendlyName` exacto en `MagnitudeDeclaration`; `Measurement` y DTO identifican la entidad de origen (y `entity_id` configurado cuando se conozca) | ADR-0004 §5; ADR-0005 §7; `business.model` | CA-1, CA-12 |
| REQ-013 | Allowlist cerrada a las 5 primarias; sin `/api/states`; `ReadResult` solo para las claves pedidas; sin persistencia | ADR-0004 §3, §5; ADR-0003 | CA-12, CA-17 |

## 7. Trazabilidad de criterios de aceptación (CA-1…CA-19)

> CA-20…CA-26 corresponden a NFR/seguridad/integración y se cubren en la fase 2b; la matriz
> completa CA-1…CA-26 con tipo de prueba y capa está en
> [`ADR-0010`](../adr/ADR-0010-estrategia-de-pruebas-sin-ha-real.md) §4 y en
> [`HEA-001-diseno.md`](HEA-001-diseno.md) §7.

| CA | Dónde se satisface en el diseño | Capa de la prueba prevista |
|---|---|---|
| CA-1 | Catálogo de 5 magnitudes + `EnergyState` con las 5 y su trazabilidad; resolución declarada (fixtures con resolución propia, S-12) | Negocio (unitaria) + contrato en Presentación (fase 2b) |
| CA-2 | `friendlyName` literal exacto; catálogo cerrado; variante tipográfica no resuelve | Negocio (catálogo) |
| CA-3 | Conversor kW→W exacto solo para origen kW; sin conversión para origen W; resolución declarada | Negocio (unitaria) |
| CA-4 | Normalizador de signos y regla de contraste con `Medidor de energía Potencia activa` (fixtures) | Negocio (unitaria) |
| CA-5 | `Consumo actual red` nunca en crudo; `net = import − export`; sin campos negativos normalizados | Negocio (unitaria) + contrato (fase 2b) |
| CA-6 | Evaluador de balance de importación con precondición de frescura y tolerancia `max(50 W, 2 % consumo)` | Negocio (unitaria) |
| CA-7 | Evaluador de balance de producción con precondición y tolerancia; caso 10 W y caso fuera de tolerancia | Negocio (unitaria) |
| CA-8 | `RawReading` `STATE_UNKNOWN`/`STATE_UNAVAILABLE`/`NOT_FOUND` → `Measurement` `UNAVAILABLE` con motivo y `null`; sin derivadas | Negocio (unitaria) + Datos (stub HTTP para 404) |
| CA-9 | Política de estados (ADR-0006 §3): `OK`/`PARTIAL`/`UNAVAILABLE`, frontera 60/61 s, *fail-closed*, prohibiciones transversales; 503 en fallo ascendente | Negocio (unitaria parametrizada) + Presentación (códigos HTTP, fase 2b) + Datos (stub HTTP) |
| CA-10 | Regla de frescura con `last_updated` y `Clock`; `STALE` > 60 s → `null`; marca ausente/ilegible → `UNAVAILABLE` | Negocio (unitaria) |
| CA-11 | `Measurement.sourceTimestamp` por magnitud; `EnergyState.sourceTimestampSpread`; `generatedAt` distinta; sin marca global única | Negocio (unitaria) + contrato (fase 2b) |
| CA-12 | Catálogo cerrado (solo primarias B/dispositivo); allowlist de lectura de 5 primarias; sin sistema A ni energía integrada | Negocio (unitaria de catálogo) + Datos (allowlist) |
| CA-13 | Cliente REST solo GET en `data.adapter`; sin MCP ni Spring AI (revisión de dependencias) | Datos (prueba con stub HTTP) + revisión |
| CA-14 | Solo `Power` en W; sin kWh en el modelo ni en el DTO | Negocio + contrato (fase 2b) |
| CA-15 | `friendlyName` literal (acentos, `、` fullwidth) sin normalización | Negocio (catálogo) |
| CA-16 | Mapeo `sourceKey → entity_id` explícito en `data.config`; 404 → `NOT_FOUND` → `UNAVAILABLE`; no se deriva del nombre | Datos (unitaria con stub) + Negocio |
| CA-17 | Sin estado mutable compartido ni persistencia; `data.repository` vacío; determinismo con el mismo estado y reloj | Negocio + revisión de configuración/dependencias |
| CA-18 | `Instant` en dominio; formateo `Europe/Madrid` solo en `presentation.mapper`; pruebas de invierno/verano | Presentación (unitaria) + Negocio (marcas en `Instant`) |
| CA-19 | Regla de anomalía negativa: `0` recortado + anomalía declarada; nunca negativo ni `0` sin aviso | Negocio (unitaria) |

## 8. Huecos declarados: estado tras la fase 2b (2026-12-21)

**Resueltos en fase 2b:**

- **Contrato HTTP** → [`ADR-0007`](../adr/ADR-0007-contrato-de-la-api-de-estado-energetico.md)
  y [`HEA-001-contrato-api.md`](HEA-001-contrato-api.md): `GET /api/v1/energy/state`; esquema
  JSON exacto; formato numérico entero W (Q-3 como valor por defecto revisable); `net` como
  objeto nullable (Q-7 como valor por defecto revisable); `sourceChangedAt` (`last_changed`)
  expuesto como informativo; códigos 200/503/401/404/405/500 y cuerpo de error tipado
  (REQ-113); `Cache-Control: no-store` (REQ-108).
- **Autenticación/TLS de la API entrante** →
  [`ADR-0008`](../adr/ADR-0008-exposicion-lan-autenticacion-y-tls.md): `X-API-Key` estática en
  tiempo constante en `presentation.http` antes de negocio/HA (401 sin datos; Q-2 con mecanismo
  adoptado como decisión de diseño, formalmente diferida), TLS en el servidor embebido, bind a
  LAN, sin Actuator (REQ-113), TLS hacia HA verificado con truststore externo opcional,
  secretos por entorno y rotación/revocación documentada (REQ-111).
- **Pruebas sin HA real** → [`ADR-0010`](../adr/ADR-0010-estrategia-de-pruebas-sin-ha-real.md):
  pirámide por capa (ARCH-12), stub HTTP `com.sun.net.httpserver.HttpServer` del JDK, fixtures
  sintéticos etiquetados, ArchUnit ARCH-01…ARCH-13, `src/integrationTest`; matriz CA-1…CA-26.
- **Esqueleto Gradle/QNAP** → [`ADR-0011`](../adr/ADR-0011-esqueleto-gradle-y-despliegue-qnap.md):
  proyecto Gradle 9.7.1 único, Java 25 LTS toolchain, Spring Boot 4.x por BOM, paquete base
  `com.homeenergyai` confirmado, `src/main`/`src/test`/`src/integrationTest`, configuración
  `@ConfigurationProperties` sin secretos, propuesta 1 GB contenedor / heap 512 MB; versiones
  exactas de dependencias a confirmar en implementación.
- **Alcance técnico sin Spring AI/persistencia/MCP** →
  [`ADR-0009`](../adr/ADR-0009-alcance-tecnico-sin-spring-ai-persistencia-ni-mcp.md): fija
  DT-1…DT-6, dependencias permitidas/prohibidas y pruebas de ausencia.

**Sigue pendiente (no bloquea el diseño, sí la implementación/operación):**

- **Preguntas diferidas con valor por defecto revisable:** Q-2 (mecanismo adoptado en
  ADR-0008), Q-3 (entero W), Q-7 (`net` como objeto nullable), Q-9 (incoherencia se marca sin
  ocultar valores ni cambiar estado), Q-10 (`0` recortado + anomalía declarada), Q-14 (p95
  ≤ 2 s y timeouts provisionales), Q-15 (multivivienda), Q-16 (batería física → R-11).
- **Hipótesis a verificar (spike de solo lectura, con autorización humana):** campos y formato
  de la API REST de HA y semántica de `last_updated` (S-11); resolución en W (S-12); valor de
  `Inversor Potencia activa` (S-9); `entity_id` reales (D-5).
- **Versiones/APIs exactas:** Spring Boot 4.x patch, ArchUnit, JUnit, plugins de Gradle y
  propiedades exactas de configuración TLS/source set se fijan en implementación verificando
  documentación oficial (ADR-0011).
- **Verificación en despliegue (G7, autorización humana):** medición real de latencia/memoria
  (CA-20), conectividad externa bloqueada (CA-23), revisión de logs reales sin secretos
  (parte de CA-21), healthcheck sin Actuator, rotación de secretos.
- **Riesgos abiertos:** brecha AC/DC entre `Inversor Potencia activa` y `Autoconsumo actual`;
  batería física (R-11); renombrado de entidades en HA (R-1); token de HA con permisos de
  escritura (R-13, mitigado en ADR-0004/ADR-0008); certificado TLS de HA en LAN.
- **Nada de lo anterior está ejecutado:** no hay build, ni código, ni pruebas, ni consulta a
  HA, ni despliegue (estado 2026-12-21). La evaluación de G2 queda para el orquestador y los
  revisores.
