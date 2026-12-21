# HEA-001 — Visión de conjunto del diseño

> Estado: **diseño (G2) completo — pendiente de evaluación G2 (2026-12-21)**. Consolida el
> diseño de **US-001 / HEA-001** (consulta del estado energético instantáneo) aplicando la
> arquitectura obligatoria de tres capas de [`ADR-0003`](../adr/ADR-0003-arquitectura-tres-capas.md)
> y los ADR-0004…ADR-0011. Documentos de detalle:
> [`HEA-001-dominio-y-fuentes.md`](HEA-001-dominio-y-fuentes.md) (dominio, fuentes, reglas y
> flujo) y [`HEA-001-contrato-api.md`](HEA-001-contrato-api.md) (contrato HTTP).
> **No hay código, proyecto Gradle, pruebas ni despliegue ejecutados**; no se ha consultado
> Home Assistant en vivo. Los valores y entidades citados son de diseño/fixture; las
> hipótesis S-9/S-11/S-12 y los `entity_id` reales (D-5) siguen sin verificar.

## 1. Resumen de la solución

HEA-001 es una API privada de solo lectura, accesible únicamente desde la LAN, que devuelve
el estado energético instantáneo de la vivienda con cinco magnitudes de potencia en vatios
(`pvProduction`, `houseConsumption`, `gridImport`, `gridExport`, `selfConsumption`), su
estado de disponibilidad/frescura (`OK`/`STALE`/`UNAVAILABLE`), trazabilidad a la entidad
exacta de Home Assistant, balances de coherencia con tolerancia, marcas temporales reales de
HA en `Europe/Madrid` y un estado global (`OK`/`PARTIAL`/`UNAVAILABLE`) con código HTTP
200/503 (D-07).

- **Integración:** API REST de HA, solo `GET /api/states/<entity_id>` sobre las cinco
  entidades primarias, allowlist cerrada, sin MCP ni Spring AI, sin persistencia, sin
  escritura en HA (DT-1…DT-5, ADR-0004, ADR-0009).
- **Capas:** `presentation → business → data` (ADR-0003), sin capas nuevas.
- **Paquete base:** `com.homeenergyai` (ADR-0011).

## 2. Componentes por capa

### 2.1 Presentación (`presentation`)

| Componente | Responsabilidad | Límites |
|---|---|---|
| `presentation.controller` | Endpoint `GET /api/v1/energy/state`; delega en `business.service` | Sin reglas ni acceso a `data.*` (ARCH-05, ARCH-06) |
| `presentation.dto` | Records de respuesta/error del contrato (ADR-0007) | Nunca usados en negocio/datos (ARCH-07) |
| `presentation.mapper` | `EnergyState` → DTO; formato de fechas en `Europe/Madrid` | Sin cálculos energéticos |
| `presentation.http` | Filtro `X-API-Key` (401 antes de negocio/HA), TLS/bind, códigos 200/503, `Cache-Control: no-store`, cuerpo de error tipado | No decide `OK`/`PARTIAL`/`UNAVAILABLE`; sin secretos de HA |

### 2.2 Negocio (`business`)

| Componente | Responsabilidad | ADR |
|---|---|---|
| `business.model` | Modelo de dominio: `Magnitude`, `Power` (W entero), `Measurement`, `MeasurementStatus`, `GlobalStatus`, `Balance`, `EnergyState`, anomalías, motivos, `Instant` | ADR-0005, ADR-0006 |
| `business.rule` | Catálogo de las 5 magnitudes (nombre exacto, unidad, resolución, sistema, papel), validación de unidad, conversión kW→W, normalización de signos, anomalía negativa, frescura (`last_updated`, 60 s, `Clock` inyectado), política de estados, `net`, balances y tolerancia, dispersión | ADR-0005, ADR-0006 |
| `business.mapper` | `RawReading` → `Measurement` (aplica reglas) | ADR-0004, ADR-0005, ADR-0006 |
| `business.service` | Caso de uso: pide las 5 claves a `data.client`, aplica reglas y construye `EnergyState` | ADR-0003, ADR-0006 |

### 2.3 Acceso a datos (`data`)

| Componente | Responsabilidad | Límites |
|---|---|---|
| `data.client` | Interfaz `EnergySourceReader` (claves lógicas → `ReadResult`/`RawReading`) | No conoce tipos de `business` (ARCH-04) |
| `data.adapter` | Adaptador REST: resuelve `entity_id` por clave en configuración; solo `GET /api/states/<entity_id>`; allowlist, sin redirects, timeouts, sin reintentos; clasifica respuestas/errores | Sin lógica energética |
| `data.mapper` | JSON de HA → `RawReading` (estado crudo, unidad reportada, `last_changed`/`last_updated` como instante o ausente/ilegible) | No interpreta valores ni unidades |
| `data.model` | `RawReading`, `TimestampReading`, `ReadResult`, `ReadFailureReason` | Sin dominio ni DTO |
| `data.config` | `@ConfigurationProperties`: URL base HA, token (entorno), mapeo `sourceKey → entity_id`, timeouts, truststore | Secretos fuera del repo; sin secretos entrantes |
| `data.repository` | Vacío (sin persistencia, DT-4) | — |

## 3. Flujo extremo a extremo

```text
Cliente LAN (HTTPS + X-API-Key)
   │
   ▼ [1] presentation.http   filtro auth: inválida → 401 sin datos, sin negocio ni HA
   ▼ [2] presentation.controller  GET /api/v1/energy/state → business.service
   ▼ [3] business.service    pide las 5 claves lógicas a data.client (EnergySourceReader)
   ▼ [4] data.adapter        por clave: sin entity_id → NOT_CONFIGURED (sin HTTP);
                             con entity_id → GET /api/states/<entity_id>
                             (allowlist, sin redirects, timeout, presupuesto, sin reintentos)
   ▼ [5] data.mapper         JSON → RawReading; fallo de HA → fallo ascendente tipificado
   ▼ [6] business.mapper     RawReading → Measurement: unidad, kW→W, signos, anomalías,
                             frescura (last_updated, Clock, 60 s, fail-closed)
   ▼ [7] business.rule       estados por magnitud, estado global (D-07), net, balances,
                             tolerancia, dispersión
   ▼ [8] business.service    construye EnergyState (5 magnitudes, 2 balances, metadatos)
   ▼ [9] presentation.mapper EnergyState → DTO; fechas Europe/Madrid
   ▼ [10] presentation.http  200 (OK/PARTIAL) o 503 (UNAVAILABLE); Cache-Control: no-store;
                             error tipado sin URL/token/clases/entidades
```

Fronteras garantizadas: presentación no accede a `data.*`; datos no interpreta dominio;
negocio no conoce HTTP ni el cliente REST; el estado global y las derivadas se deciden en
negocio.

## 4. Requisitos no funcionales (REQ-101…REQ-113)

| NFR | Respuesta arquitectónica | ADR | CA |
|---|---|---|---|
| REQ-101 Rendimiento | Hasta 5 GET secuenciales con timeout por llamada (propuesta 1 s) y presupuesto total (propuesta 2 s); objetivo provisional p95 ≤ 2 s en LAN (Q-14); sin reintentos | ADR-0004, ADR-0011 | CA-20 |
| REQ-102 Recursos | Un solo contenedor, sin sidecar; propuesta 1 GB de límite y heap 512 MB; sin estado entre consultas; sin persistencia; ajustable tras medir en G7 | ADR-0008, ADR-0011 | CA-17, CA-20, CA-24 |
| REQ-103 Seguridad | API solo LAN con bind configurable; HTTPS obligatorio; `X-API-Key` en tiempo constante; secretos fuera del repo; sin escritura en HA; sin Spring AI ni persistencia | ADR-0004, ADR-0008, ADR-0009 | CA-13, CA-21, CA-23, CA-25, CA-26 |
| REQ-104 Privacidad | Solo 5 entidades por `entity_id`; prohibido `/api/states` completo; sin persistir ni registrar estados completos; sin caché | ADR-0004 | CA-12, CA-21, CA-24, CA-26 |
| REQ-105 Fiabilidad | Fallo de HA (sin respuesta, 5xx, timeout, ilegible, 401/403, redirect) → 503 `UNAVAILABLE` tipado; sin ceros ni última lectura | ADR-0004, ADR-0007, ADR-0008 | CA-9, CA-22, CA-25 |
| REQ-106 Observabilidad | Log por consulta: magnitud, entidad, resultado, duración, causa; sin secretos ni volcado del hogar | ADR-0004, ADR-0008 | CA-21 |
| REQ-107 Tiempo | Dominio en `Instant`; formato `Europe/Madrid` con offset CET/CEST en presentación; `generatedAt` distinta de marcas de origen | ADR-0006, ADR-0007 | CA-18 |
| REQ-108 Operación | Idempotente, solo lectura, sin estado persistente ni caché; `Cache-Control: no-store` en todas las respuestas | ADR-0007, ADR-0009 | CA-17, CA-24 |
| REQ-109 Auth entrante | `X-API-Key` estática en `presentation.http`, tiempo constante, 401 sin datos antes de negocio/HA; credencial válida + HA caído → 503; TLS obligatorio | ADR-0008 | CA-25, CA-23, CA-22 |
| REQ-110 Cliente REST | Solo `GET /api/states/<entity_id>`; allowlist cerrada; sin POST/PUT/DELETE/PATCH; sin `/api/services/*`; sin URL dinámica; sin redirects; prueba que falla ante petición no permitida | ADR-0004 | CA-13, CA-26 |
| REQ-111 Token HA | Token de larga duración desde entorno/gestor de secretos, nunca en repo/logs/errores; procedimiento de rotación/revocación; usuario dedicado no admin recomendado | ADR-0004, ADR-0008 | CA-21 |
| REQ-112 Minimización | Mapeo `friendly_name → entity_id` configurado fuera de la ruta; prohibido `/api/states` completo y su fallback; sin estados completos registrados; sin caché | ADR-0004 | CA-12, CA-24, CA-26 |
| REQ-113 Errores/Actuator | Errores tipados (`code`/`reason`/`message`) sin URL/token/stacktrace/clases/inventario; sin Actuator ni health público; 401 solo con `error` | ADR-0007, ADR-0008, ADR-0009 | CA-21, CA-22, CA-23, CA-25 |

## 5. Seguridad y privacidad

- **Límites de confianza:** cliente LAN autenticado → API HTTPS (`X-API-Key`) → aplicación →
  HA HTTPS (token de larga duración). Dos secretos separados por capa: `HEA_API_TOKEN` en
  `presentation.http` y `HA_TOKEN` en `data.config`; ninguno se cruza.
- **Autenticación antes de negocio/HA:** el filtro de `presentation.http` rechaza con 401 sin
  datos y con cero llamadas a HA (CA-25).
- **Solo lectura:** cliente REST GET-only con allowlist cerrada y sin redirects (REQ-110);
  ninguna dependencia de escritura ni MCP/Spring AI (ADR-0009).
- **Privacidad:** solo cinco `entity_id` configurados; prohibido volcar `/api/states`;
  registros mínimos sin valores completos del hogar; sin persistencia ni caché (REQ-104,
  REQ-112).
- **Errores:** tipados, cerrados, sin enumeración de entidades ni datos internos (REQ-113).
- **Secretos:** entorno/gestor de secretos; fail-fast si falta un secreto obligatorio; rotación
  y revocación documentadas en ADR-0008 §6; runbook de despliegue en fase G7.
- **TLS:** entrada en el servidor embebido con keystore externo; hacia HA, verificación activa
  con truststore externo si el certificado es interno; no se desactiva la verificación
  (ADR-0008 §4).
- **Riesgos abiertos:** token de HA con permisos de escritura (R-13, mitigado por GET-only y
  usuario dedicado); certificado interno de HA; exposición accidental a Internet (prohibiciones
  documentadas y prueba manual en G7, CA-23).

## 6. Pruebas (resumen)

Estrategia completa en [`ADR-0010`](../adr/ADR-0010-estrategia-de-pruebas-sin-ha-real.md):

- **Unitarias de Negocio** puras (sin Spring, `Clock.fixed`, interfaz `EnergySourceReader`
  simulada) con fixtures sintéticos y resolución declarada.
- **Unitarias de Datos** con el cliente real contra stub HTTP local
  (`com.sun.net.httpserver.HttpServer` del JDK): GET-only, allowlist, sin redirects, 404,
  401/403, 5xx, timeout, ilegible, `NOT_CONFIGURED`, token fuera de logs/errores.
- **Unitarias de Presentación** con negocio simulado: contrato ADR-0007, 200/503, 401 sin
  invocar negocio, `Cache-Control: no-store`, `Europe/Madrid` invierno/verano.
- **Arquitectura:** ArchUnit ARCH-01…ARCH-13 en `src/test/java/com/homeenergyai/architecture/`
  (versión de ArchUnit a confirmar en implementación).
- **Integración** en `src/integrationTest`: contexto Spring completo + stub de HA + auth real;
  CA-9(a)…(h), CA-22, CA-24, CA-25, CA-26, CA-13, CA-20 (latencia simulada).
- **Nunca HA real; sin secretos reales.** Comandos previstos: `./gradlew test`,
  `./gradlew integrationTest`, `./gradlew build`.
- **Estado: NO EJECUTADO** (no hay proyecto Gradle ni código).

## 7. Matriz de trazabilidad de criterios de aceptación (CA-1…CA-26)

> Tipo de prueba y capa según ADR-0010; detalle de diseño en
> `HEA-001-dominio-y-fuentes.md` §7 y `HEA-001-contrato-api.md` §6.

| CA | Respuesta de diseño | Tipo de prueba / capa | Estado de diseño |
|---|---|---|---|
| CA-1 | 5 magnitudes y fuentes primarias; `EnergyState`/DTO siempre con las 5; resolución declarada | Unitaria Negocio + contrato Presentación + integración | Cubierto |
| CA-2 | Catálogo con `sourceEntity` literal exacto; variante tipográfica no resuelve | Unitaria Negocio (catálogo) | Cubierto |
| CA-3 | Conversor kW→W exacto solo origen kW; origen W sin conversión; `resolutionW` | Unitaria Negocio | Cubierto |
| CA-4 | Regla de contraste `max(0, −x)`/`max(0, +x)` con medidor firmado (fixtures) | Unitaria Negocio | Cubierto |
| CA-5 | `Consumo actual red` prohibido en crudo; `net = import − export`; sin negativos normalizados | Unitaria Negocio + contrato Presentación | Cubierto |
| CA-6 | `importBalance` con precondición de 3 entradas `OK`, tolerancia 106 W, no evaluable sin frescura | Unitaria Negocio + integración | Cubierto |
| CA-7 | `productionBalance` con precondición y tolerancia (10 W coherente, 1140 W incoherente) | Unitaria Negocio + integración | Cubierto |
| CA-8 | `unknown`/`unavailable`/404 → `UNAVAILABLE` + `null` + motivo; `PARTIAL`; sin derivadas | Unitaria Negocio + Datos (stub 404) + integración | Cubierto |
| CA-9 | Política D-07: 200 `OK`/`PARTIAL`, 503 `UNAVAILABLE`; 8 escenarios (a)…(h); frontera 60/61 s; 503 sin fugas | Unitaria Negocio (a–e, g, h) + Datos (f) + contrato Presentación + integración (a–h) | Cubierto |
| CA-10 | Frescura con `last_updated` y `Clock`; `STALE` > 60 s → `null`; fail-closed sin marca/ilegible | Unitaria Negocio | Cubierto |
| CA-11 | Marcas por magnitud, `sourceTimestampSpread`, `generatedAt` distinta; sin marca global única | Unitaria Negocio + contrato Presentación | Cubierto |
| CA-12 | Catálogo cerrado a 5 primarias; allowlist; sin sistema A ni energía integrada | Unitaria Negocio + Datos + integración | Cubierto |
| CA-13 | Cliente REST solo GET; sin MCP/Spring AI (revisión de dependencias) | Unitaria Datos + integración + revisión | Cubierto |
| CA-14 | Solo `Power` en W; sin kWh en modelo ni DTO | Unitaria Negocio + contrato Presentación | Cubierto |
| CA-15 | Literal exacto (acentos, `、` fullwidth) sin normalización | Unitaria Negocio (catálogo) | Cubierto |
| CA-16 | Mapeo `sourceKey → entity_id` explícito en `data.config`; 404 → `UNAVAILABLE`; no derivado del nombre | Unitaria Datos + Negocio + integración | Cubierto |
| CA-17 | Sin estado mutable compartido ni persistencia; determinismo con reloj fijo | Unitaria Negocio + integración + revisión | Cubierto |
| CA-18 | `Instant` en dominio; formato `Europe/Madrid` invierno/verano en Presentación | Unitaria Presentación + Negocio | Cubierto |
| CA-19 | Negativo → nunca negativo; `0` recortado + anomalía `NEGATIVE_SOURCE_VALUE` (Q-10 revisable) | Unitaria Negocio + contrato Presentación | Cubierto |
| CA-20 | Timeouts y presupuesto (Q-14 provisional); límite de contenedor 1 GB/heap 512 MB propuesto; sin crecimiento de estado | Integración (latencia simulada) + revisión + medición en G7 | Cubierto en diseño; **medición real en G7** |
| CA-21 | Sin secretos en respuestas/logs; token de HA/entrante fuera de repo; log por consulta; rotación/revocación documentada | Unitarias Datos/Presentación + integración + revisión config/logs | Cubierto en diseño; **revisión de logs real en G7** |
| CA-22 | Fallo HA → 503 `UNAVAILABLE` tipado sin URL/token/stacktrace/enumeración; 401/403 de HA → 503 | Unitaria Datos + contrato Presentación + integración | Cubierto |
| CA-23 | Bind LAN, sin port forwarding/proxy público/túnel, sin Actuator público | Revisión config + integración (sin Actuator) + prueba manual en G7 | Cubierto en diseño; **conectividad externa en G7** |
| CA-24 | Sin persistencia ni caché; `Cache-Control: no-store` en 200 y 503; sin dependencias de BD/caché | Integración + revisión dependencias/config | Cubierto |
| CA-25 | 401 sin datos y cero llamadas a HA sin credencial/inválida/revocada; válida + HA caído → 503 | Unitaria Presentación + integración | Cubierto |
| CA-26 | Allowlist GET-only, sin URL dinámica, sin seguir 3xx; prueba falla ante petición no permitida | Unitaria Datos + integración + revisión | Cubierto |

**Huecos declarados:** CA-20 (medición real de latencia/memoria), CA-23 (prueba de
conectividad externa) y parte de CA-21 (revisión de logs en ejecución real) requieren el
despliegue G7 con autorización humana; en HEA-001 se cubren con revisión de configuración y
pruebas con stubs/límites. Preguntas diferidas: Q-3/Q-7 (valores por defecto en ADR-0007,
revisables), Q-9/Q-10 (comportamiento por defecto en ADR-0005), Q-14 (latencia provisional),
Q-16 (batería → R-11), Q-15 (multi-vivienda), Q-2 (mecanismo adoptado en ADR-0008 como
decisión de diseño, formalmente diferida). Hipótesis a verificar con spike de solo lectura
autorizado: S-9 (valor de `Inversor Potencia activa`), S-11 (campos REST y semántica de
`last_updated`), S-12 (resolución 1 W/10 W), `entity_id` reales (D-5).

## 8. Trazabilidad de requisitos funcionales (REQ-001…REQ-013)

| REQ | Respuesta de diseño | ADR | CA |
|---|---|---|---|
| REQ-001 | Catálogo de 5 magnitudes y fuentes primarias; `EnergyState`/DTO siempre con las 5; `null` + `PARTIAL`/`UNAVAILABLE` si falta | ADR-0005 §1, ADR-0007 | CA-1, CA-9 |
| REQ-002 | `Power` en W entero; `unit`/`sourceUnit`/`resolutionW`; validador de unidad y conversor kW→W | ADR-0005 §3/§8, ADR-0007 §2.2/§3 | CA-1, CA-3 |
| REQ-003 | Normalización `import ≥ 0`, `export ≥ 0`; `net = import − export` solo con ambas `OK`; contraste con medidor firmado (fixtures) | ADR-0005 §4/§5, ADR-0007 §2.4/§5 | CA-4, CA-5 |
| REQ-004 | Anomalía negativa: nunca negativo; `0` recortado + `anomalies` declarada (Q-10 revisable) | ADR-0005 §4, ADR-0007 §2.2 | CA-19 |
| REQ-005 | `sourceEntity` literal exacto de `entities.yaml`; mapeo `sourceKey → entity_id` explícito en `data.config`, nunca derivado ni resuelto por `/api/states` | ADR-0004 §5, ADR-0005 §1, ADR-0007 §2.2 | CA-2, CA-15, CA-16 |
| REQ-006 | `balances` con precondición de 3 entradas `OK`; tolerancia `max(50 W, 2 % consumo)` exacta; incoherencia sin ocultar valores | ADR-0005 §5, ADR-0007 §2.3 | CA-6, CA-7 |
| REQ-007 | `SourceSystem` y catálogo cerrado; solo primarias B/dispositivo; prohibición A/B | ADR-0005 §2/§6, ADR-0009 | CA-12, CA-14 |
| REQ-008 | Solo potencia en W; sin kWh en modelo/DTO; excluidas entidades de energía | ADR-0005 §2/§6, ADR-0007 §2.2 | CA-14 |
| REQ-009 | `status` global + HTTP 200/503 (D-07); `null`; sin `0` sustitutivo; derivadas solo con entradas `OK`; fallo ascendente → `UNAVAILABLE` | ADR-0004 §4, ADR-0006 §3, ADR-0007 §4/§5 | CA-8, CA-9, CA-22 |
| REQ-010 | `last_updated` como marca de frescura; `Clock`; frontera 60 s; `STALE` → `null`; fail-closed; `sourceChangedAt` informativa | ADR-0006 §1–§3, ADR-0007 §2.2 | CA-10, CA-11, CA-18 |
| REQ-011 | Cliente REST solo `GET /api/states/<entity_id>`; sin `/api/services/*`, sin MCP ni Spring AI | ADR-0004 §1/§3, ADR-0009 | CA-13 |
| REQ-012 | `sourceEntity` exacto y `entityId` configurado o `null` en la respuesta | ADR-0004 §5, ADR-0007 §2.2 | CA-1, CA-12 |
| REQ-013 | Allowlist cerrada a 5 primarias; sin `/api/states`; sin persistencia | ADR-0004 §3/§5, ADR-0009 | CA-12, CA-17 |

## 9. Despliegue y operación (preparación)

- **Estado:** HEA-001 **no despliega ni publica** (DT-6); no se crean Dockerfiles/Compose en
  este diseño.
- **Preparación para `devops-engineer` (fase posterior, con autorización G7):** un único
  contenedor; Java 25 LTS; `JAVA_TOOL_OPTIONS` con `-Xmx512m`; límite de memoria de
  contenedor 1 GB (propuesta); HTTPS en la aplicación con keystore montado fuera del repo;
  variables de entorno/gestor de secretos (`HEA_*`, `HA_*`); bind a la IP LAN; sin puertos
  publicados al WAN ni túnel; sin Actuator; healthcheck de proceso/puerto; sin volúmenes de
  datos del hogar (ADR-0011 §5, ADR-0008).
- **Operación:** sin estado ni caché; reinicio seguro; rotación de secretos documentada
  (ADR-0008 §6); logs sin secretos.
- **Pendiente de autorización humana:** spike de solo lectura contra HA (S-9/S-11/S-12,
  `entity_id` reales), despliegue y medición en QNAP (G7), publicación (política `git push`
  denegada).

## 10. ADR relacionados

| ADR | Decisión | Estado |
|---|---|---|
| [ADR-0002](../adr/ADR-0002-linea-base-stack.md) | Línea base de stack y restricciones | Aceptada |
| [ADR-0003](../adr/ADR-0003-arquitectura-tres-capas.md) | Arquitectura obligatoria de tres capas | Aceptada |
| [ADR-0004](../adr/ADR-0004-acceso-rest-ha-y-resolucion-entity-id.md) | Acceso REST a HA y resolución de `entity_id` | Aceptada |
| [ADR-0005](../adr/ADR-0005-fuentes-unidades-signos-y-tolerancias.md) | Fuentes, unidades, signos y tolerancias | Aceptada |
| [ADR-0006](../adr/ADR-0006-frescura-timestamps-y-estados.md) | Frescura, timestamps y estados (`last_updated`) | Aceptada |
| [ADR-0007](../adr/ADR-0007-contrato-de-la-api-de-estado-energetico.md) | Contrato de la API de estado energético | Aceptada |
| [ADR-0008](../adr/ADR-0008-exposicion-lan-autenticacion-y-tls.md) | Exposición LAN, autenticación y TLS | Aceptada |
| [ADR-0009](../adr/ADR-0009-alcance-tecnico-sin-spring-ai-persistencia-ni-mcp.md) | Alcance técnico sin Spring AI/MCP/persistencia | Aceptada |
| [ADR-0010](../adr/ADR-0010-estrategia-de-pruebas-sin-ha-real.md) | Pruebas sin HA real, fixtures y ArchUnit | Aceptada |
| [ADR-0011](../adr/ADR-0011-esqueleto-gradle-y-despliegue-qnap.md) | Esqueleto Gradle y límites QNAP | Aceptada |

## 11. Estado de la evaluación G2

Este documento y los ADR-0004…ADR-0011 son **evidencia de diseño**; la evaluación de G2
corresponde al orquestador y a los revisores (`code-reviewer`, `security-reviewer`). **No se
declara G2 superada.** Estado de ejecución: **NO EJECUTADO** (sin build, sin pruebas, sin
consulta a HA, sin despliegue). Siguiente número de ADR libre: **ADR-0012**.
