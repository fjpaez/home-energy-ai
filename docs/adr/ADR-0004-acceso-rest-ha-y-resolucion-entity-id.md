# ADR-0004 — Acceso a Home Assistant por API REST y resolución de `entity_id`

- **Estado:** Aceptada (canal REST, solo GET y allowlist derivados de DT-1/DT-2/DT-5 y de
  REQ-110/REQ-112 aprobados por el usuario; el detalle técnico lo decide `architect`; los
  campos exactos de la API REST y la semántica de los timestamps quedan como **hipótesis a
  verificar** — S-11)
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (DT-1, DT-2, DT-5; REQ-110, REQ-112) y `architect` (detalle técnico)
- **Requisitos relacionados:** REQ-005, REQ-010, REQ-011, REQ-012, REQ-013, REQ-104, REQ-106,
  REQ-110, REQ-111, REQ-112, REQ-113; CA-2, CA-8, CA-9(f), CA-10, CA-13, CA-15, CA-16, CA-21,
  CA-22, CA-26; `ADR-0003` (arquitectura de tres capas), `ADR-0005` (fuentes/unidades),
  `ADR-0006` (frescura/timestamps)

## Contexto

### Hechos y decisiones ya fijados

- La aplicación usa la **API REST de Home Assistant**, no su MCP (DT-2). El MCP solo lo usa
  OpenCode para desarrollo/diagnóstico (DT-1); el MCP no forma parte de la aplicación. La
  aplicación **no modifica HA** (DT-5) y es de **solo lectura** (REQ-011).
- La API REST de HA se consulta por `entity_id` (`GET /api/states/<entity_id>`), pero el
  repositorio **no contiene `entity_id` reales**: `entities.yaml` guarda `friendly_name`
  exactos (acentos, comas, `、` fullwidth) obtenidos del snapshot 2026-12-18 y el MCP no
  devuelve `entity_id` (§1, §5.4, §10 de `docs/ha-entities.md`; D-5, R-12, S-10).
- El token de larga duración de la API REST de HA puede tener permisos de escritura aunque la
  aplicación solo lea (R-13, REQ-111). Debe venir de entorno/gestor de secretos y nunca
  aparecer en el repo, respuestas, logs ni errores.
- **Privacidad (REQ-104, REQ-112):** está prohibido `GET /api/states` completo en cada
  consulta y como *fallback*; el mapeo `friendly_name` → `entity_id` debe estar configurado o
  resuelto **fuera de la ruta de cada petición**. No se registran ni persisten estados del
  hogar.
- **Cliente REST (REQ-110, CA-26):** solo `GET` sobre una allowlist de rutas; prohibidos
  POST/PUT/DELETE/PATCH, `/api/services/*`, URLs construidas a partir de nombres de entidad y
  seguir redirects; una prueba debe fallar ante cualquier petición no permitida.
- **Fiabilidad (REQ-105, REQ-009, CA-9(f), CA-22):** HA sin respuesta, 5xx, timeout,
  respuesta ilegible o 401/403 de HA → `503 + UNAVAILABLE` tipado; si HA responde y alguna
  medición es utilizable → `200 + PARTIAL` (D-07).
- **No verificado en este repositorio** (se declara como hipótesis/spike, no se inventa):
  - los campos exactos y el formato JSON que devuelve la API REST de HA 2026.12.2 para
    `GET /api/states/<entity_id>` (S-11), incluido si `state` es siempre cadena y si la unidad
    viene en `attributes.unit_of_measurement`;
  - el nombre/forma exacta de la cabecera de autorización con token de larga duración;
  - la disponibilidad de TLS con certificado válido en la LAN del usuario (posible
    certificado autofirmado de HA);
  - los `entity_id` reales de las cinco entidades (D-5, R-12);
  - el comportamiento de la API REST bajo carga o caída parcial.
  Ninguna consulta en vivo a HA se ha ejecutado para este ADR (ver «Implementación y
  verificación»).

### Fuerzas

- El cliente REST es el punto de mayor riesgo de seguridad de HEA-001 (token con permisos
  potenciales de escritura, riesgo de fuga de datos del hogar). Debe quedar **pequeño,
  auditable y confinado** en la capa de acceso a datos, sin lógica energética (R-06,
  ADR-0003).
- La resolución de `entity_id` no puede depender del nombre ni resolverse en cada petición
  (REQ-005, REQ-112): si un `entity_id` falta o no existe, el comportamiento debe ser
  explícito y respetar D-07 (ausencia → `UNAVAILABLE`, nunca `0` ni otra entidad).
- La latencia objetivo es p95 ≤ 2 s en LAN (REQ-101, provisional, Q-14) y el presupuesto de
  recursos es el QNAP de 8 GB (REQ-102): pocas llamadas, sin reintentos que las multipliquen,
  sin caché ni estado entre consultas (REQ-108).

## Decisión

**La aplicación accede a Home Assistant únicamente mediante `GET` a la API REST
`/api/states/<entity_id>` sobre HTTPS en la LAN, con un cliente confinado en la capa de
acceso a datos, allowlist cerrada a las cinco entidades primarias de HEA-001, sin redirects,
sin reintentos automáticos, sin `GET /api/states` completo y con un mapeo explícito
`friendly_name` exacto → `entity_id` configurado fuera del repositorio y fuera de la ruta de
cada petición.**

### 1. Canal, endpoint y autenticación

- **Endpoint único permitido:** `GET /api/states/<entity_id>` (uno por entidad configurada).
  Cualquier otra ruta, método o patrón está prohibido por construcción (REQ-110, CA-26).
- **Transporte:** HTTPS hacia la URL base de HA configurada (LAN). La validación del
  certificado TLS **no se desactiva** sin ADR; si la instancia de HA usara un certificado
  interno, se resolverá en el ADR de exposición/auth de la API (fase 2b) o en operación, no
  aquí.
- **Autenticación hacia HA:** token de larga duración obtenido de **entorno/gestor de
  secretos** (nunca del repositorio), enviado en la cabecera de autorización que exija la API
  REST de HA (forma exacta a verificar en el spike/implementación). El token solo lo conoce
  la configuración de la capa de datos (`data.config`); no se registra ni se devuelve
  (REQ-111, CA-21).
- **Sin escritura:** el cliente no implementa ningún método de escritura ni conoce
  `/api/services/*` (REQ-011, DT-5).

### 2. Campos esperados de la respuesta REST (hipótesis a verificar, S-11)

La capa de datos leerá, de cada respuesta, **solo** lo necesario para una lectura cruda:

| Dato | Origen esperado en la respuesta REST **[H]** | Uso |
|---|---|---|
| Identificador de la entidad | `entity_id` | Trazabilidad (REQ-012) |
| Estado crudo | `state` (texto) | Valor tal cual se entrega a negocio; **no** se interpreta en datos |
| Unidad reportada por HA | `attributes.unit_of_measurement` (opcional) | Se entrega cruda; negocio valida la unidad esperada |
| Marca de cambio de estado | `last_changed` (texto ISO 8601 esperado) | Se conserva en la lectura cruda (ADR-0006) |
| Marca de última actualización | `last_updated` (texto ISO 8601 esperado) | Se conserva en la lectura cruda; candidata a marca de frescura (ADR-0006) |

**Ninguno de estos campos se da por verificado contra HA 2026.12.2** (S-11). El diseño es
tolerante a ausencias: si un campo esperado no está o no es legible, la lectura cruda lo
declara ausente/ilegible y negocio aplica *fail-closed* (magnitud `UNAVAILABLE`, valor `null`;
REQ-009, REQ-010, CA-9(h)). Si el cuerpo no es JSON analizable o falta `state`, se trata como
**respuesta ilegible** (fallo ascendente, ver §4). Si el spike descubre campos distintos o
adicionales, se actualiza este ADR o se crea uno nuevo; no se usan campos no documentados.

### 3. Allowlist y alcance de lecturas en HEA-001

- **Allowlist cerrada** = los `entity_id` configurados para las **cinco magnitudes primarias**
  de HEA-001 (ADR-0005): producción FV (`Inversor Potencia activa`), consumo
  (`house_consumption_power`), importación (`Energia actual importada`), exportación
  (`Energia actual exportada`) y autoconsumo (`Autoconsumo actual`).
- **No se leen las entidades de contraste en la ruta de la petición en HEA-001** (p. ej.
  `Medidor de energía Potencia activa`, `Produccion actual placas`). Las reglas de contraste
  se verifican con fixtures en negocio (CA-4, CA-5). Ampliar la allowlist a contrastes exige
  ADR nuevo y justificación de privacidad/latencia.
- **Prohibido** `GET /api/states` completo (ni por consulta ni como *fallback*), cualquier
  `/api/services/*`, cualquier URL construida a partir de un nombre de entidad y cualquier
  ruta no listada (REQ-110, REQ-112, CA-26). La URL se forma solo con el `entity_id` del
  mapeo explícito.
- **Sin redirects:** una respuesta 3xx no se sigue y se trata como fallo controlado
  (REQ-110, CA-26).
- **Timeouts acotados y sin reintentos:** el cliente tendrá *timeouts* de conexión y lectura
  acotados y un presupuesto por consulta compatible con p95 ≤ 2 s (REQ-101); **sin reintentos
  automáticos** en HEA-001 (un reintento multiplicaría llamadas a HA y empeoraría la
  latencia). Los valores concretos se fijan en la configuración/ADR del esqueleto (fase 2b);
  no se fijan aquí.
- **Sin caché ni estado entre consultas** (REQ-108, REQ-112): cada consulta emite como máximo
  una petición por entidad configurada.

### 4. Clasificación de respuestas y errores (frontera datos → negocio)

| Situación en la llamada REST | Resultado en la capa de datos | Consecuencia en negocio (ADR-0006) |
|---|---|---|
| HTTP 200, cuerpo JSON analizable con `state` | Lectura cruda `FOUND` (estado crudo, unidad reportada, marcas temporales) | Negocio interpreta y clasifica la magnitud (`OK`/`STALE`/`UNAVAILABLE`) |
| HTTP 200, `state` = `unknown` o `unavailable` o texto no numérico | Lectura cruda `FOUND` con el estado crudo | Magnitud `UNAVAILABLE` con motivo; valor `null` (REQ-009, CA-8, L-10) |
| HTTP 200, JSON analizable pero **sin marca temporal o ilegible** | Lectura cruda con marca ausente/ilegible | *Fail-closed*: magnitud `UNAVAILABLE`, valor `null` (REQ-010, CA-9(h), CA-10) |
| HTTP 404 | Lectura cruda `NOT_FOUND` | Magnitud `UNAVAILABLE` con motivo; valor `null`; sin *fallback* a otra entidad (CA-8, CA-16, L-16) |
| Clave de fuente sin `entity_id` configurado | Lectura cruda `NOT_CONFIGURED` (no se emite petición HTTP) | Magnitud `UNAVAILABLE` con motivo; valor `null` (REQ-009) |
| HTTP 401/403 de HA | Fallo ascendente tipado `AUTH_REJECTED` | Estado global `UNAVAILABLE` → HTTP 503 (REQ-105, CA-9(f), CA-22); **no** es el 401/403 entrante de CA-25 |
| HTTP 5xx, timeout, error de conexión/DNS, 3xx, cuerpo no analizable o sin `state` | Fallo ascendente tipado (`HTTP_5XX`, `TIMEOUT`, `UNREACHABLE`, `REDIRECT`, `UNREADABLE`) | Estado global `UNAVAILABLE` → HTTP 503 (REQ-105, CA-9(f), CA-22) |

Notas:

- **Un fallo ascendente (401/403, 5xx, timeout, ilegible, redirect) aborta la consulta y
  produce `503 + UNAVAILABLE`**, coherente con REQ-105 y CA-9(f), aunque alguna llamada
  previa hubiera respondido 200. Solo la indisponibilidad **por entidad** (404,
  `unknown`/`unavailable`, texto ilegible, marca temporal ausente) permite `200 + PARTIAL`.
- Los errores de datos son **tipificados**; el mensaje/estructura que llegue a presentación
  no contendrá URL internas, token ni causa interna detallada (REQ-113).
- La capa de datos **no** decide `OK`/`PARTIAL`/`STALE` ni interpreta el valor: solo informa
  de lo ocurrido en la llamada y entrega el dato crudo (ADR-0003, R-06).

### 5. Resolución `friendly_name` → `entity_id`

- **Mapeo explícito y configurado**, no derivado: cada magnitud tiene una **clave lógica de
  fuente** (p. ej. `pv_production`, `house_consumption`, `grid_import`, `grid_export`,
  `self_consumption`; nombres definitivos en el diseño de implementación) que se asocia en
  configuración externa al `entity_id` real de HA. La configuración vive **fuera del
  repositorio** (variables de entorno o fichero externo de configuración del despliegue) y se
  carga en `data.config`; nunca se versionan `entity_id` reales ni se inventan (REQ-005,
  D-5).
- El **procedimiento documentado** para obtener cada `entity_id` (una vez, fuera de la
  aplicación y con autorización) es consultar la UI de HA o una consulta REST puntual
  autorizada; su resultado se copia a la configuración. La aplicación **no** resuelve el
  mapeo en tiempo de ejecución ni llama a `/api/states` para descubrirlo (REQ-112, R-14).
- El catálogo canónico de las cinco magnitudes en negocio conserva el **`friendly_name`
  exacto** de `entities.yaml` (literal, con acentos y caracteres especiales) para trazabilidad
  (REQ-012, CA-2, CA-15) y la **unidad nativa esperada**; la configuración solo aporta el
  `entity_id` y la URL/token de HA.
- **Si una clave no tiene `entity_id` configurado:** la aplicación **arranca igualmente**
  (no se convierte en un fallo de arranque), no se emite petición para esa clave y la
  magnitud correspondiente resulta `UNAVAILABLE` con valor `null` y motivo (política D-07:
  `200 + PARTIAL` si hay otras válidas; `503 + UNAVAILABLE` si ninguna). La configuración se
  valida al arrancar en cuanto a **formato** (no vacío, forma de `entity_id` de HA), no en
  cuanto a existencia en HA.
- **Si el `entity_id` está configurado pero HA devuelve 404:** `NOT_FOUND` → magnitud
  `UNAVAILABLE` con valor `null`; nunca se cae a otra entidad ni a un valor por defecto
  (CA-8, CA-16, L-16).

### 6. Ubicación en la arquitectura de tres capas (ADR-0003)

| Elemento | Capa / paquete | Responsabilidad |
|---|---|---|
| Interfaz de lectura (`EnergySourceReader` o nombre equivalente, a confirmar) | `data.client` | Contrato que consume negocio: recibe claves lógicas de fuente y devuelve lecturas crudas o fallo ascendente tipado |
| Adaptador del cliente REST | `data.adapter` | Resuelve `entity_id` desde configuración, emite solo `GET /api/states/<entity_id>`, aplica allowlist, timeouts, sin redirects, sin reintentos; clasifica respuestas y errores (§4) |
| Mapeo JSON → lectura cruda | `data.mapper` | Extrae `state`, unidad reportada, `last_changed`/`last_updated`; marca ausente/ilegible; **sin** interpretar unidades ni signos |
| Modelo de lectura cruda | `data.model` | `RawReading` (clave de fuente, `entity_id`, resultado, estado crudo, unidad reportada, marcas temporales) y fallo ascendente tipado |
| Configuración del cliente y del mapeo | `data.config` | URL base, token (desde entorno), timeouts, mapeo clave lógica → `entity_id` |
| Consumo de la interfaz | `business.service` / `business.mapper` | Pide las cinco claves, interpreta y clasifica según ADR-0005/ADR-0006 |

Cumple ARCH-01/02/03/04/05/07/09/10/11 de `docs/architecture/layered-architecture.md`:
presentación no conoce `data.*`; negocio depende solo de `data.client` y `data.model`; datos
no depende de negocio ni de presentación y no contiene reglas energéticas.

### 7. Observabilidad y privacidad del cliente

- Registro por consulta y por entidad: magnitud/clave, `entity_id` o nombre exacto, resultado
  (encontrada / no encontrada / no configurada / fallo), duración y causa (REQ-106).
- **Nunca** se registran ni devuelven el token, la cabecera de autorización, la URL con
  credenciales, el cuerpo completo de HA ni estados de entidades fuera de la allowlist
  (REQ-104, REQ-111, REQ-112, CA-21).
- No se persiste ninguna lectura (DT-4, CA-24).

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes / coste | Motivo de descarte |
|---|---|---|---|
| **MCP oficial de HA dentro de la aplicación** | Ya configurado en OpenCode; herramienta de lectura `GetLiveContext` | No devuelve `entity_id` ni área; no garantiza `last_changed`/`last_updated` por entidad; OAuth y transporte de herramientas; superficie de escritura amplia (17 herramientas); difícil de acotar a 5 entidades y de verificar GET-only; contradice DT-1/DT-2 | Descartada por DT-1, DT-2 y REQ-110/REQ-010; el MCP queda solo para desarrollo/diagnóstico con OpenCode |
| **WebSocket API de HA** (suscripción a eventos de estado) | Empuje en tiempo real; menos peticiones si hay muchos consumidores | Conexión persistente y reconexión, más estado en memoria (REQ-102), mayor complejidad; no es necesaria para consultas puntuales de 5 magnitudes; API y mensajes no verificados en este repo | Sobredimensionada para HEA-001 (consulta a demanda, sin estado, DT-4); se reevaluaría si se necesitara tiempo real |
| **`GET /api/states` completo (361 entidades)** | Una sola petición; permite resolver `entity_id` por nombre | Vuelca todo el estado del hogar (privacidad, REQ-104/REQ-112); mayor carga y latencia; prohibido explícitamente por REQ-112 | Descartada por privacidad y por REQ-112/CA-26 |
| **Resolver `entity_id` dinámicamente** (derivar slug del `friendly_name` o buscar por nombre en `/api/states` en cada petición) | Cero configuración inicial | REQ-005 prohíbe derivar `entity_id` del nombre (acentos, comas, `、` fullwidth; el `entity_id` real puede no ser el slug); búsqueda por nombre en cada petición viola REQ-112 y añade latencia; R-12 | Descartada: mapeo explícito configurado y resuelto fuera de la ruta |
| **Leer `/api/states` una vez al arranque para construir el mapeo** | Configuración cero; mapeo automático | Lee las 361 entidades (privacidad, R-14/REQ-104); introduce un modo de fallo en arranque; un renombrado en HA deja mapeo obsoleto silencioso | Descartada: el mapeo se configura externamente; si se quisiera una resolución asistida, sería una operación manual autorizada fuera de la aplicación |
| **API de plantillas de HA** (evaluación de plantillas en servidor) | Cálculo en HA | Requiere `POST`, prohibido por REQ-011/REQ-110; desplaza reglas de negocio fuera de la aplicación | Descartada por método no permitido y por la arquitectura de tres capas |
| **Leer también las entidades de contraste en cada consulta** | Contraste en vivo con el medidor | Más llamadas y más entidades leídas (privacidad/latencia); no exigido por HEA-001; CA-4/CA-5 se verifican con fixtures | Descartada para HEA-001; posible ampliación con ADR y allowlist justificada |

## Consecuencias

- **Positivas:**
  - Cliente pequeño, auditable y confinado en `data.*`; imposible llamar a servicios o leer
    el estado completo si se respeta la allowlist (REQ-110, REQ-112).
  - Cero dependencia del MCP en la aplicación (DT-1/DT-2) y cero LLM (DT-3).
  - El comportamiento ante ausencia de configuración o 404 es explícito y compatible con D-07
    (`UNAVAILABLE` + `null`, nunca `0` ni otra entidad).
  - Testeable con un stub HTTP local, sin HA real (CA-26, CA-22, CA-16).
- **Negativas / costes:**
  - Hay que **configurar y mantener** el mapeo clave → `entity_id` en cada entorno y obtener
    los `entity_id` reales por procedimiento manual (D-5).
  - Una consulta emite hasta cinco peticiones `GET` (una por entidad); no hay caché ni
    reintentos (REQ-108).
  - Dependencia de la API REST y de sus campos (S-11) y de la disponibilidad de HA en LAN.
- **Riesgos y mitigaciones:**
  - **Token con permisos de escritura (R-13):** cliente GET-only con allowlist y sin
    redirects (REQ-110); token fuera del repo/logs/errores (REQ-111); recomendar usuario de HA
    dedicado no administrador si HA lo permite; cualquier mutación es puerta humana (regla
    11). Pruebas que fallan si se emite una petición no permitida (CA-26).
  - **`entity_id` desconocido o erróneo (R-12):** mapeo explícito, verificación de nombre
    exacto y unidad esperada en negocio; 404 → `UNAVAILABLE` (CA-16); no se inventan
    `entity_id`.
  - **Campos REST y timestamps no verificados (S-11, R-5):** lectura tolerante; *fail-closed*
    si falta lo imprescindible; spike de solo lectura con autorización antes de congelar el
    contrato (fase 2b).
  - **TLS en LAN:** HA puede usar certificado no público; no se desactiva la verificación sin
    ADR; se decide en el ADR de exposición/auth (fase 2b) o en operación.
  - **Privacidad (R-10, R-14):** prohibido `/api/states`; solo 5 entidades; no se registran
    valores.
  - **Disponibilidad de HA (R-5/S-3):** fallo → 503 controlado (REQ-105); sin última lectura
    presentada como actual.
- **Impacto en seguridad:** superficie mínima (un único endpoint REST por entidad, solo GET);
  secretos solo en `data.config`; errores tipados sin URL/token/stacktrace (REQ-113).
- **Impacto en operación (QNAP 8 GB):** sin estado persistente ni caché; hasta 5 GET por
  consulta; sin reintentos; consumo de memoria acotado (REQ-102).
- **Impacto en pruebas:** pruebas unitarias de datos con stub HTTP local (sin HA real):
  solo GET, allowlist, sin redirects, 404 → `NOT_FOUND`, 401/403/5xx/timeout/ilegible →
  fallo ascendente, sin token en logs/errores, mapeo `NOT_CONFIGURED` sin petición (CA-26,
  CA-13, CA-22, CA-16, CA-21, CA-8).

## Implementación y verificación

- **Áreas implicadas (cuando exista build):** `data.client`, `data.adapter`, `data.mapper`,
  `data.model`, `data.config` y su consumo desde `business.service`/`business.mapper`
  (ADR-0003). No toca presentación.
- **Estado hoy: NO EJECUTADO.** No existe proyecto Gradle, ni código, ni pruebas. **No se ha
  consultado HA en vivo**; ningún campo REST se ha verificado contra HA 2026.12.2.
- **Spike/verificación pendiente (solo lectura, requiere autorización humana):** confirmar
  (1) forma de la respuesta de `GET /api/states/<entity_id>` y campos usados; (2) formato de
  `last_changed`/`last_updated`; (3) cabecera de autorización; (4) `entity_id` reales de las
  cinco entidades. El resultado se documentará y, si difiere de las hipótesis, se actualizará
  este ADR.
- **Verificación exigida cuando exista build:** pruebas unitarias de la capa de datos con
  stub HTTP local (herramienta y versión a fijar en el ADR de pruebas/esqueleto, fase 2b):
  allowlist y GET-only (falla ante cualquier petición no permitida), sin seguir 3xx, 404 →
  `NOT_FOUND`, 401/403/5xx/timeout/ilegible → fallo ascendente tipificado, clave sin
  `entity_id` → `NOT_CONFIGURED` sin petición, token y URL fuera de logs y errores, y que el
  cliente no contiene lógica de unidades ni de signos. Evidencia: salida real de
  `./gradlew test` y revisión de configuración.

## Revisión futura

Se reabrirá este ADR, con aprobación humana y ADR nuevo cuando proceda, si:

- el spike o la implementación muestran que los campos/timestamps de la API REST de HA
  difieren de las hipótesis S-11 o si HA cambia su API;
- se decide leer entidades de contraste en la ruta de la petición o ampliar la allowlist;
- se necesita tiempo real (WebSocket/empuje) o un segundo consumidor;
- cambia el mecanismo de autenticación/TLS hacia HA o se decide un usuario de HA dedicado;
- se plantea soporte multivivienda (Q-15) o múltiples instancias de HA;
- se incorpora persistencia (DT-4) o caché (hoy prohibidos).
