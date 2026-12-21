# ADR-0007 — Contrato de la API de estado energético

- **Estado:** Aceptada (contrato delegado a `/design` por REQ-001…REQ-013, REQ-105, REQ-107,
  REQ-108, REQ-113 y D-07; los valores por defecto de las preguntas diferidas **Q-3** (formato
  numérico) y **Q-7** (`net`) se fijan aquí como **valores por defecto revisables**, sin
  cerrar formalmente esas preguntas)
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (D-01…D-07, REQ-001…013, REQ-105/107/108/113) y `architect` (esquema
  y detalle de contrato; Q-3/Q-7 con confirmación posterior del usuario)
- **Requisitos relacionados:** REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-009,
  REQ-010, REQ-012, REQ-105, REQ-107, REQ-108, REQ-109, REQ-113; CA-1, CA-5, CA-6, CA-7,
  CA-8, CA-9, CA-10, CA-11, CA-14, CA-18, CA-19, CA-22, CA-24, CA-25; `ADR-0003` (tres capas),
  `ADR-0004` (acceso REST), `ADR-0005` (fuentes/signos/tolerancias), `ADR-0006`
  (frescura/timestamps/estados), `ADR-0008` (auth/TLS), `ADR-0009` (alcance)

## Contexto

### Hechos y decisiones ya fijados

- **D-07 / REQ-009:** estado global y código HTTP fijados: `200 + OK` (las cinco magnitudes
  disponibles y frescas), `200 + PARTIAL` (al menos una válida y alguna `UNAVAILABLE`/`STALE`),
  `503 + UNAVAILABLE` (HA inaccesible o ninguna medición utilizable). `STALE` = antigüedad
  > 60 s; `UNAVAILABLE` = ausente/`unknown`/`unavailable`/404/ilegible; valores
  `STALE`/`UNAVAILABLE` → `null`; prohibido `0` sustitutivo; sin derivadas con faltantes ni
  balances con lecturas obsoletas.
- **REQ-001:** las cinco magnitudes de potencia siempre presentes en la respuesta; nunca se
  omite su existencia ni se sustituyen por otra entidad.
- **REQ-002:** cada magnitud con valor + unidad canónica `W` + unidad de origen reportada +
  resolución declarada; la conversión kW→W no aparenta más precisión de la del origen.
  **Q-3 (Diferida):** valor por defecto explícito W como número entero.
- **REQ-003 / Q-7 (Diferida):** `net` no es obligatorio; si se expone, `net = import − export`
  y solo si importación y exportación son válidas (si no, no se calcula; nunca `0`
  sustitutivo).
- **REQ-006:** balances `import + autoconsumo ≈ consumo` y `producción − exportación ≈
  autoconsumo` con tolerancia `max(50 W, 2 % del consumo)`; precondición de las tres entradas
  frescas y disponibles; si falta una, el balance **no se evalúa** (no «coherente»); Q-9
  diferida: la incoherencia se marca sin ocultar valores ni cambiar el estado global.
- **REQ-010 / REQ-107 / ADR-0006:** marca temporal de origen por magnitud (frescura con
  `last_updated`; `last_changed` se conserva en la lectura cruda), dispersión temporal
  observada y marca de generación distinta; todo en `Europe/Madrid` con offset CET/CEST.
- **REQ-012:** trazabilidad por magnitud: nombre exacto de `entities.yaml` y, cuando se
  conozca, `entity_id` (el repositorio no contiene `entity_id` reales; D-5).
- **REQ-108 / CA-24:** respuestas 200 y 503 no almacenables en caché (`Cache-Control:
  no-store`).
- **REQ-109 / CA-25:** petición sin credencial válida → 401/403 **sin datos** y sin consultar
  HA; con credencial válida y HA caído → 503, nunca 401/403.
- **REQ-113 / CA-22:** errores tipados, sin URL internas, token, credenciales, stacktrace,
  nombres de clases internas, causa interna detallada ni listado de las entidades del
  inventario (sin enumeración).
- **REQ-011 / ADR-0004:** solo lectura por `GET`; el contrato no ofrece ningún camino de
  escritura.
- **Estado actual:** no existe código ni proyecto Gradle; los nombres de campo de este ADR
  son **contrato de diseño** y los ejemplos usan **valores sintéticos** (S-9/S-12). No se ha
  consultado HA en vivo.

### Fuerzas

- El consumidor es un cliente de la LAN autenticado (D-02); el contrato debe ser **estable,
  tipado y auditable**, con invariantes verificables por pruebas de contrato (CA-1, CA-5,
  CA-6, CA-7, CA-9, CA-11, CA-14, CA-18, CA-19, CA-22, CA-24, CA-25).
- El contrato debe impedir por construcción la confusión `null` ↔ `0` (L-23), la mezcla de
  potencia y energía (CA-14) y la exposición de datos internos en errores (REQ-113).
- La ruta propuesta en `HEA-001-dominio-y-fuentes.md` (`GET /api/energy/state`, «a confirmar»)
  se refina aquí con versionado de prefijo para permitir evolución del contrato.

## Decisión

**Se expone un único endpoint de negocio `GET /api/v1/energy/state`, que devuelve un cuerpo
JSON tipado con `status` (`OK`/`PARTIAL`/`UNAVAILABLE`), las cinco magnitudes siempre
presentes (claves fijas `pvProduction`, `houseConsumption`, `gridImport`, `gridExport`,
`selfConsumption`), `balances` (dos balances evaluables de forma independiente), `net`
(objeto con valor nullable), metadatos temporales en `Europe/Madrid` y un objeto `error`
tipado solo cuando procede; con HTTP 200 para `OK`/`PARTIAL`, 503 para `UNAVAILABLE`, 401
para credencial ausente/inválida, `Cache-Control: no-store` en todas las respuestas y
`Content-Type: application/json`.**

### 1. Endpoint y método

| Elemento | Decisión |
|---|---|
| Método y ruta | `GET /api/v1/energy/state` (ruta versionada; refina la propuesta `GET /api/energy/state` de `HEA-001-dominio-y-fuentes.md`, que estaba marcada «a confirmar») |
| Otros endpoints de negocio | **Ninguno** en HEA-001; cualquier otra ruta → 404 con error tipado (sin enumeración de rutas) y cualquier otro método sobre la ruta → 405 con error tipado |
| Endpoint de salud / Actuator | **No existe** en HEA-001 (ADR-0008, ADR-0009): sin Actuator público ni privado |
| Autenticación | Credencial entrante obligatoria (ADR-0008) comprobada **antes** de invocar negocio o HA; 401 sin datos |
| Cuerpo de petición | No aplica (GET sin cuerpo); parámetros de consulta: ninguno |

### 2. Esquema JSON y campos exactos

#### 2.1 Nivel raíz (respuesta 200 `OK`/`PARTIAL` y 503 `UNAVAILABLE`)

| Campo | Tipo | Presencia | Descripción |
|---|---|---|---|
| `status` | string enum | siempre | Estado global: `OK`, `PARTIAL`, `UNAVAILABLE` (lo calcula Negocio, ADR-0006) |
| `generatedAt` | string ISO-8601 con offset | siempre | Instante de generación de la respuesta (reloj de la aplicación, `Europe/Madrid` con offset); distinto de las marcas de origen (CA-11) |
| `sourceTimestampSpread` | object \| `null` | siempre | Dispersión observada entre las marcas de origen (`sourceTimestamp`) de las magnitudes con marca conocida; `null` si hay menos de dos marcas conocidas (CA-11) |
| `measurements` | object | siempre | Las **cinco** claves fijas: `pvProduction`, `houseConsumption`, `gridImport`, `gridExport`, `selfConsumption`; ninguna se omite (REQ-001) |
| `balances` | object | siempre | Claves fijas `importBalance` y `productionBalance` (REQ-006) |
| `net` | object | siempre | `net = import − export` si procede; objeto con `value` nullable (Q-7: valor por defecto revisable) |
| `error` | object | solo en 503 `UNAVAILABLE` | Error tipado (`code`, `reason` opcional, `message` genérico) sin datos internos (REQ-113) |

`sourceTimestampSpread`:

| Campo | Tipo | Descripción |
|---|---|---|
| `oldestSourceTimestamp` | string ISO-8601 con offset \| `null` | Marca de origen más antigua considerada |
| `newestSourceTimestamp` | string ISO-8601 con offset \| `null` | Marca de origen más reciente considerada |
| `spreadSeconds` | integer ≥ 0 \| `null` | Diferencia en segundos entre la más reciente y la más antigua |

No se declara ninguna marca global que implique simultaneidad de las cinco mediciones
(CA-11): `generatedAt` es la marca de generación y las de origen van por magnitud.

#### 2.2 Magnitud (`measurements.<clave>`)

| Campo | Tipo | Presencia | Descripción |
|---|---|---|---|
| `value` | integer \| `null` | siempre | Potencia en vatios enteros (Q-3: entero W); **`null` salvo `status = OK`** (y `null` también en 503 global) |
| `unit` | string | siempre | Unidad canónica, siempre `"W"` (REQ-002; nunca `kWh`, CA-14) |
| `sourceUnit` | string | siempre | Unidad nativa esperada del origen: `"W"` para `pvProduction`/`houseConsumption`, `"kW"` para `gridImport`/`gridExport`/`selfConsumption` (ADR-0005) |
| `resolutionW` | integer | siempre | Resolución declarada de la magnitud en W (`1` o `10`; hipótesis S-12, revisable si el spike la corrige) |
| `status` | string enum | siempre | Estado por magnitud: `OK`, `STALE`, `UNAVAILABLE` (ADR-0006) |
| `reason` | string enum \| `null` | siempre | `null` si `OK`; `AGE_EXCEEDED` si `STALE`; si `UNAVAILABLE`: `NOT_CONFIGURED`, `NOT_FOUND`, `STATE_UNKNOWN`, `STATE_UNAVAILABLE`, `ILLEGIBLE_STATE`, `UNEXPECTED_UNIT`, `MISSING_TIMESTAMP`, `ILLEGIBLE_TIMESTAMP`, `UPSTREAM_FAILURE` (fallo ascendente de HA que invalida toda la consulta) o `NO_USABLE_MEASUREMENTS` (503 sin fallo ascendente) |
| `anomalies` | array de string | siempre | Vacío si no hay anomalía; `["NEGATIVE_SOURCE_VALUE"]` si el origen trajo un negativo (valor `0` recortado + anomalía declarada, ADR-0005; Q-10 revisable) |
| `sourceEntity` | string | siempre | Nombre exacto de `entities.yaml` (literal, con acentos y caracteres especiales; REQ-012, CA-2, CA-15): `Inversor Potencia activa`, `house_consumption_power`, `Energia actual importada`, `Energia actual exportada`, `Autoconsumo actual` |
| `entityId` | string \| `null` | siempre | `entity_id` configurado externamente (REQ-012); `null` si la clave no está configurada; **nunca** derivado del nombre ni inventado (D-5) |
| `sourceTimestamp` | string ISO-8601 con offset \| `null` | siempre | Marca de origen usada para la frescura (`last_updated`, ADR-0006) en `Europe/Madrid`; `null` si no hay marca legible o la magnitud no está disponible |
| `sourceChangedAt` | string ISO-8601 con offset \| `null` | siempre | Marca de último cambio de valor (`last_changed`, informativa; ADR-0006) en `Europe/Madrid`; `null` si no está disponible |

#### 2.3 Balance (`balances.importBalance`, `balances.productionBalance`)

| Campo | Tipo | Presencia | Descripción |
|---|---|---|---|
| `evaluable` | boolean | siempre | `true` solo si las tres entradas requeridas están `OK` (disponibles y frescas) |
| `coherent` | boolean \| `null` | siempre | `null` si no evaluable; `true`/`false` si evaluable (`deviationW ≤ tolerancia exacta`) |
| `deviationW` | integer \| `null` | siempre | Desviación absoluta en W: `|import + autoconsumo − consumo|` o `|producción − exportación − autoconsumo|`; `null` si no evaluable |
| `toleranceW` | integer \| `null` | siempre | Tolerancia `max(50 W, 2 % del consumo)` expuesta como entero **truncado** (suelo) de la tolerancia exacta decimal; `null` si no evaluable. La comparación se hace con aritmética decimal exacta; para desviaciones enteras `deviationW ≤ toleranceW` es equivalente a `deviationW ≤ tolerancia exacta` |
| `reason` | string \| `null` | siempre | `null` si evaluable; `REQUIRED_INPUT_NOT_OK` si no evaluable (el detalle de qué entrada falla está en `measurements.<clave>.status`/`reason`) |

`importBalance` requiere `gridImport`, `selfConsumption` y `houseConsumption` en `OK`;
`productionBalance` requiere `pvProduction`, `gridExport` y `selfConsumption` en `OK`. Se
evalúan de forma independiente. La incoherencia (`coherent = false`) **no** oculta valores,
**no** cambia `status` global ni el código HTTP (REQ-009, Q-9 diferida).

#### 2.4 `net`

| Campo | Tipo | Presencia | Descripción |
|---|---|---|---|
| `value` | integer \| `null` | siempre | `import − export` en W solo si `gridImport` y `gridExport` están `OK`; `null` en cualquier otro caso (nunca `0` sustitutivo) |
| `unit` | string | siempre | `"W"` |
| `reason` | string \| `null` | siempre | `null` si hay valor; `REQUIRED_INPUT_NOT_OK` si `value` es `null` |

> **Q-7 (Diferida):** se adopta como **valor por defecto revisable** exponer `net` como objeto
> siempre presente con `value` nullable y `reason`. No se cierra la pregunta: si el usuario
> decide que `net` no se exponga o que sea obligatorio con otras reglas, se cambia el contrato
> con nuevo ADR.

#### 2.5 Error (`error`, solo en 503 y en respuestas de error 401/404/405/500)

| Campo | Tipo | Presencia | Descripción |
|---|---|---|---|
| `code` | string enum | siempre | Código estable: `UPSTREAM_UNAVAILABLE`, `NO_USABLE_MEASUREMENTS`, `UNAUTHORIZED`, `NOT_FOUND`, `METHOD_NOT_ALLOWED`, `INTERNAL_ERROR` |
| `reason` | string enum \| `null` | solo en `UPSTREAM_UNAVAILABLE` | Categoría gruesa de indisponibilidad de HA: `UNREACHABLE`, `TIMEOUT`, `HTTP_5XX`, `HTTP_ERROR` (otro estado HTTP inesperado distinto de 200/404/401/403), `AUTH_REJECTED` (401/403 de HA), `REDIRECT`, `UNREADABLE`. Es el «motivo» que exige REQ-105; no es causa interna detallada |
| `message` | string | siempre | Mensaje genérico y estable, en español, sin URL, token, credenciales, stacktrace, clases internas ni listado de entidades |

**Nunca** aparecen en el cuerpo: URL de HA, token de HA, credencial entrante, cabeceras,
nombre de clases internas, stacktrace, cuerpo de respuesta de HA ni el inventario de
entidades de HA (los cinco `sourceEntity` fijos del contrato no son el inventario de 361
entidades; CA-9(f), CA-22).

### 3. Formato numérico y de fechas (Q-3 diferida, valor por defecto)

- **Números:** enteros JSON en vatios (`W`), sin decimales ni notación científica. No se
  usan `double` ni números en coma flotante (ADR-0005). La resolución del origen se declara
  en `resolutionW` (hipótesis S-12: `1` para origen W y `10` para origen kW) y la respuesta no
  presenta más precisión de la que el origen justifica (REQ-002).
- **`net` y `deviationW`/`toleranceW`:** enteros JSON en W.
- **Fechas:** cadenas ISO-8601 con offset explícito de `Europe/Madrid` (`+01:00` en CET,
  `+02:00` en CEST), p. ej. `2026-12-21T15:00:00+01:00`; nunca UTC sin offset ni la zona del
  contenedor (REQ-107, CA-18). La conversión desde los timestamps de HA se hace en
  `presentation.mapper`; el dominio trabaja en `Instant` (ADR-0006).
- **Booleanos y `null`:** `null` significa ausencia u obsolescencia y **nunca** se sustituye
  por `0`; `0` solo aparece como valor medido real (p. ej. exportación `0.00` de noche) o como
  `0` recortado acompañado de anomalía declarada `NEGATIVE_SOURCE_VALUE` (ADR-0005, L-23).

### 4. Códigos HTTP, cabeceras y cuerpo por caso

| Caso | HTTP | `status` | Cuerpo | Cabeceras |
|---|---|---|---|---|
| Las cinco magnitudes `OK` | **200** | `OK` | Cuerpo completo; `error` ausente | `Content-Type: application/json`, `Cache-Control: no-store` |
| Al menos una `OK` y alguna `STALE` o `UNAVAILABLE` | **200** | `PARTIAL` | Cuerpo completo; `error` ausente; valores afectados `null` con `status`/`reason`; derivadas afectadas no evaluables | `Content-Type: application/json`, `Cache-Control: no-store` |
| HA inaccesible / 5xx / timeout / ilegible / 401/403 de HA / redirect | **503** | `UNAVAILABLE` | Cuerpo completo con las cinco magnitudes `value: null`, `status: UNAVAILABLE`, `reason: UPSTREAM_FAILURE`, timestamps `null`; balances no evaluables; `net.value: null`; `error.code: UPSTREAM_UNAVAILABLE` + `reason`; `sourceTimestampSpread: null`; `generatedAt` presente | `Content-Type: application/json`, `Cache-Control: no-store` |
| HA responde pero ninguna magnitud utilizable (todas `STALE`/`UNAVAILABLE`) | **503** | `UNAVAILABLE` | Cuerpo completo con los `status`/`reason` reales de cada magnitud (valores `null`); balances no evaluables; `net.value: null`; `error.code: NO_USABLE_MEASUREMENTS` | `Content-Type: application/json`, `Cache-Control: no-store` |
| Petición sin credencial entrante, credencial inválida o revocada | **401** | — | **Solo** `{ "error": { "code": "UNAUTHORIZED", "message": "Credencial ausente o inválida" } }`; sin `measurements`, sin entidades, sin trazas | `Content-Type: application/json`, `Cache-Control: no-store` |
| Ruta desconocida | **404** | — | `{ "error": { "code": "NOT_FOUND", "message": "Recurso no encontrado" } }` | `Content-Type: application/json`, `Cache-Control: no-store` |
| Método no permitido sobre la ruta | **405** | — | `{ "error": { "code": "METHOD_NOT_ALLOWED", "message": "Método no permitido" } }` | `Content-Type: application/json`, `Cache-Control: no-store` |
| Fallo interno inesperado | **500** | — | `{ "error": { "code": "INTERNAL_ERROR", "message": "Error interno" } }`; sin stacktrace ni clases internas | `Content-Type: application/json`, `Cache-Control: no-store` |

Notas:

- **401 vs 503 (REQ-105/REQ-109):** un 401/403 **de HA** es fallo ascendente → **503
  `UNAVAILABLE`** (nunca 401/403 hacia el consumidor). Un 401 de la API entrante solo ocurre
  cuando falla la credencial del consumidor y se resuelve **antes** de invocar negocio o HA
  (ADR-0008). El 403 no se emite en HEA-001 (no hay roles); queda reservado con el mismo
  cuerpo de error si en el futuro se añadiera autorización.
- **`Cache-Control: no-store`** se envía en **todas** las respuestas (al menos 200 y 503, y
  también 401/404/405/500); no se envían cabeceras de caché positivas (REQ-108, CA-24).
- **Sin CORS:** la API es solo LAN y sin UI de navegador en HEA-001; no se habilita CORS
  permisivo.

### 5. Invariantes del contrato (verificables)

1. `measurements` contiene **siempre** las cinco claves fijas; nunca se omite ni se añade una
   magnitud (REQ-001, REQ-013).
2. `measurements.<k>.value` es **no `null` si y solo si** `measurements.<k>.status = OK`;
   `STALE` y `UNAVAILABLE` implican `value = null` (D-07, REQ-009).
3. `value = null` **nunca** se sustituye por `0`; `0` solo es válido como valor medido (con
   `status = OK` y `anomalies` vacío) o como valor recortado con anomalía declarada
   `NEGATIVE_SOURCE_VALUE` (CA-9(g1), CA-19).
4. `status = OK` global ⇔ las cinco magnitudes en `OK`. `status = UNAVAILABLE` global ⇔ fallo
   ascendente de HA o ninguna magnitud en `OK`. En otro caso `status = PARTIAL` (D-07).
5. `status` global **no** depende de anomalías negativas ni de la coherencia de balances
   (REQ-009): solo de disponibilidad y frescura.
6. `balances.importBalance.evaluable` ⇔ `gridImport`, `selfConsumption` y `houseConsumption`
   en `OK`; `balances.productionBalance.evaluable` ⇔ `pvProduction`, `gridExport` y
   `selfConsumption` en `OK`. Si `evaluable = false`: `coherent`, `deviationW`, `toleranceW`
   son `null` y `reason = REQUIRED_INPUT_NOT_OK`; nunca `coherent = true` (REQ-006, D-07).
7. `net.value` no es `null` ⇔ `gridImport` y `gridExport` están `OK`; si es `null`,
   `reason = REQUIRED_INPUT_NOT_OK` (REQ-003, Q-7).
8. `unit` es siempre `"W"`; no existe ningún campo en `kWh` ni energía acumulada (CA-14).
9. `sourceEntity` es siempre el literal exacto de `entities.yaml` para esa clave (CA-2,
   CA-15); `entityId` es `null` o el valor configurado externamente, nunca derivado del nombre
   (REQ-012, CA-16).
10. Todas las marcas temporales expuestas llevan offset de `Europe/Madrid`; `generatedAt` es
    la marca de generación y no se presenta como marca de origen de ninguna magnitud (REQ-107,
    CA-11, CA-18).
11. El cuerpo no contiene URL de HA, tokens, credenciales, stacktrace, clases internas ni el
    inventario de entidades de HA (REQ-113, CA-21, CA-22).
12. En 503 `UNAVAILABLE` por fallo ascendente, las cinco magnitudes llevan `value: null`,
    `status: UNAVAILABLE`, `reason: UPSTREAM_FAILURE` y timestamps `null`; no hay ceros ni
    última lectura (REQ-105, CA-9(f), CA-22).
13. En 401 el cuerpo contiene **solo** el objeto `error` (ni valores, ni entidades, ni
    trazas) (REQ-109, CA-25).

### 6. Ejemplos (todos los valores son sintéticos / de fixture; no son lecturas reales)

> `entityId` usa placeholders `sensor.ejemplo_*` que **no** son `entity_id` reales (D-5).
> Timestamps con offset de invierno (`+01:00`). Producción `370` W es sintética (S-9).

**200 `OK`** (fixture tipo CA-7; importación `4.94 kW` → `4940` W, exportación `0.00` →
`0` W, autoconsumo `0.36` → `360` W, consumo `5300` W):

```json
{
  "status": "OK",
  "generatedAt": "2026-12-21T15:00:05+01:00",
  "sourceTimestampSpread": {
    "oldestSourceTimestamp": "2026-12-21T14:59:53+01:00",
    "newestSourceTimestamp": "2026-12-21T15:00:05+01:00",
    "spreadSeconds": 12
  },
  "measurements": {
    "pvProduction": {
      "value": 370,
      "unit": "W",
      "sourceUnit": "W",
      "resolutionW": 1,
      "status": "OK",
      "reason": null,
      "anomalies": [],
      "sourceEntity": "Inversor Potencia activa",
      "entityId": "sensor.ejemplo_placeholder_pv",
      "sourceTimestamp": "2026-12-21T15:00:05+01:00",
      "sourceChangedAt": "2026-12-21T14:59:40+01:00"
    },
    "houseConsumption": {
      "value": 5300,
      "unit": "W",
      "sourceUnit": "W",
      "resolutionW": 1,
      "status": "OK",
      "reason": null,
      "anomalies": [],
      "sourceEntity": "house_consumption_power",
      "entityId": "sensor.ejemplo_placeholder_consumo",
      "sourceTimestamp": "2026-12-21T15:00:03+01:00",
      "sourceChangedAt": "2026-12-21T15:00:03+01:00"
    },
    "gridImport": {
      "value": 4940,
      "unit": "W",
      "sourceUnit": "kW",
      "resolutionW": 10,
      "status": "OK",
      "reason": null,
      "anomalies": [],
      "sourceEntity": "Energia actual importada",
      "entityId": "sensor.ejemplo_placeholder_import",
      "sourceTimestamp": "2026-12-21T14:59:53+01:00",
      "sourceChangedAt": "2026-12-21T14:59:53+01:00"
    },
    "gridExport": {
      "value": 0,
      "unit": "W",
      "sourceUnit": "kW",
      "resolutionW": 10,
      "status": "OK",
      "reason": null,
      "anomalies": [],
      "sourceEntity": "Energia actual exportada",
      "entityId": "sensor.ejemplo_placeholder_export",
      "sourceTimestamp": "2026-12-21T15:00:01+01:00",
      "sourceChangedAt": "2026-12-20T17:12:00+01:00"
    },
    "selfConsumption": {
      "value": 360,
      "unit": "W",
      "sourceUnit": "kW",
      "resolutionW": 10,
      "status": "OK",
      "reason": null,
      "anomalies": [],
      "sourceEntity": "Autoconsumo actual",
      "entityId": "sensor.ejemplo_placeholder_autoconsumo",
      "sourceTimestamp": "2026-12-21T15:00:02+01:00",
      "sourceChangedAt": "2026-12-21T14:58:10+01:00"
    }
  },
  "balances": {
    "importBalance": {
      "evaluable": true,
      "coherent": true,
      "deviationW": 0,
      "toleranceW": 106,
      "reason": null
    },
    "productionBalance": {
      "evaluable": true,
      "coherent": true,
      "deviationW": 10,
      "toleranceW": 106,
      "reason": null
    }
  },
  "net": {
    "value": 4940,
    "unit": "W",
    "reason": null
  }
}
```

**200 `PARTIAL`** (`Energia actual importada` en `unavailable`; el resto fresco):

```json
{
  "status": "PARTIAL",
  "generatedAt": "2026-12-21T15:00:05+01:00",
  "sourceTimestampSpread": {
    "oldestSourceTimestamp": "2026-12-21T15:00:01+01:00",
    "newestSourceTimestamp": "2026-12-21T15:00:05+01:00",
    "spreadSeconds": 4
  },
  "measurements": {
    "pvProduction": {
      "value": 370,
      "unit": "W",
      "sourceUnit": "W",
      "resolutionW": 1,
      "status": "OK",
      "reason": null,
      "anomalies": [],
      "sourceEntity": "Inversor Potencia activa",
      "entityId": "sensor.ejemplo_placeholder_pv",
      "sourceTimestamp": "2026-12-21T15:00:05+01:00",
      "sourceChangedAt": "2026-12-21T14:59:40+01:00"
    },
    "houseConsumption": {
      "value": 5300,
      "unit": "W",
      "sourceUnit": "W",
      "resolutionW": 1,
      "status": "OK",
      "reason": null,
      "anomalies": [],
      "sourceEntity": "house_consumption_power",
      "entityId": "sensor.ejemplo_placeholder_consumo",
      "sourceTimestamp": "2026-12-21T15:00:03+01:00",
      "sourceChangedAt": "2026-12-21T15:00:03+01:00"
    },
    "gridImport": {
      "value": null,
      "unit": "W",
      "sourceUnit": "kW",
      "resolutionW": 10,
      "status": "UNAVAILABLE",
      "reason": "STATE_UNAVAILABLE",
      "anomalies": [],
      "sourceEntity": "Energia actual importada",
      "entityId": "sensor.ejemplo_placeholder_import",
      "sourceTimestamp": null,
      "sourceChangedAt": null
    },
    "gridExport": {
      "value": 0,
      "unit": "W",
      "sourceUnit": "kW",
      "resolutionW": 10,
      "status": "OK",
      "reason": null,
      "anomalies": [],
      "sourceEntity": "Energia actual exportada",
      "entityId": "sensor.ejemplo_placeholder_export",
      "sourceTimestamp": "2026-12-21T15:00:01+01:00",
      "sourceChangedAt": "2026-12-20T17:12:00+01:00"
    },
    "selfConsumption": {
      "value": 360,
      "unit": "W",
      "sourceUnit": "kW",
      "resolutionW": 10,
      "status": "OK",
      "reason": null,
      "anomalies": [],
      "sourceEntity": "Autoconsumo actual",
      "entityId": "sensor.ejemplo_placeholder_autoconsumo",
      "sourceTimestamp": "2026-12-21T15:00:02+01:00",
      "sourceChangedAt": "2026-12-21T14:58:10+01:00"
    }
  },
  "balances": {
    "importBalance": {
      "evaluable": false,
      "coherent": null,
      "deviationW": null,
      "toleranceW": null,
      "reason": "REQUIRED_INPUT_NOT_OK"
    },
    "productionBalance": {
      "evaluable": true,
      "coherent": true,
      "deviationW": 10,
      "toleranceW": 106,
      "reason": null
    }
  },
  "net": {
    "value": null,
    "unit": "W",
    "reason": "REQUIRED_INPUT_NOT_OK"
  }
}
```

**503 `UNAVAILABLE`** (HA no responde / timeout; todas las magnitudes `null`):

```json
{
  "status": "UNAVAILABLE",
  "generatedAt": "2026-12-21T15:00:07+01:00",
  "sourceTimestampSpread": null,
  "measurements": {
    "pvProduction": {
      "value": null,
      "unit": "W",
      "sourceUnit": "W",
      "resolutionW": 1,
      "status": "UNAVAILABLE",
      "reason": "UPSTREAM_FAILURE",
      "anomalies": [],
      "sourceEntity": "Inversor Potencia activa",
      "entityId": "sensor.ejemplo_placeholder_pv",
      "sourceTimestamp": null,
      "sourceChangedAt": null
    },
    "houseConsumption": {
      "value": null,
      "unit": "W",
      "sourceUnit": "W",
      "resolutionW": 1,
      "status": "UNAVAILABLE",
      "reason": "UPSTREAM_FAILURE",
      "anomalies": [],
      "sourceEntity": "house_consumption_power",
      "entityId": "sensor.ejemplo_placeholder_consumo",
      "sourceTimestamp": null,
      "sourceChangedAt": null
    },
    "gridImport": {
      "value": null,
      "unit": "W",
      "sourceUnit": "kW",
      "resolutionW": 10,
      "status": "UNAVAILABLE",
      "reason": "UPSTREAM_FAILURE",
      "anomalies": [],
      "sourceEntity": "Energia actual importada",
      "entityId": "sensor.ejemplo_placeholder_import",
      "sourceTimestamp": null,
      "sourceChangedAt": null
    },
    "gridExport": {
      "value": null,
      "unit": "W",
      "sourceUnit": "kW",
      "resolutionW": 10,
      "status": "UNAVAILABLE",
      "reason": "UPSTREAM_FAILURE",
      "anomalies": [],
      "sourceEntity": "Energia actual exportada",
      "entityId": "sensor.ejemplo_placeholder_export",
      "sourceTimestamp": null,
      "sourceChangedAt": null
    },
    "selfConsumption": {
      "value": null,
      "unit": "W",
      "sourceUnit": "kW",
      "resolutionW": 10,
      "status": "UNAVAILABLE",
      "reason": "UPSTREAM_FAILURE",
      "anomalies": [],
      "sourceEntity": "Autoconsumo actual",
      "entityId": "sensor.ejemplo_placeholder_autoconsumo",
      "sourceTimestamp": null,
      "sourceChangedAt": null
    }
  },
  "balances": {
    "importBalance": {
      "evaluable": false,
      "coherent": null,
      "deviationW": null,
      "toleranceW": null,
      "reason": "REQUIRED_INPUT_NOT_OK"
    },
    "productionBalance": {
      "evaluable": false,
      "coherent": null,
      "deviationW": null,
      "toleranceW": null,
      "reason": "REQUIRED_INPUT_NOT_OK"
    }
  },
  "net": {
    "value": null,
    "unit": "W",
    "reason": "REQUIRED_INPUT_NOT_OK"
  },
  "error": {
    "code": "UPSTREAM_UNAVAILABLE",
    "reason": "TIMEOUT",
    "message": "Home Assistant no está disponible"
  }
}
```

**401** (sin credencial / credencial inválida; sin datos):

```json
{
  "error": {
    "code": "UNAUTHORIZED",
    "message": "Credencial ausente o inválida"
  }
}
```

### 7. Ubicación en la arquitectura de tres capas (ADR-0003)

| Elemento | Capa / paquete | Responsabilidad |
|---|---|---|
| DTO de respuesta y de error (`EnergyStateResponse`, `MeasurementDto`, `BalanceDto`, `NetDto`, `SourceTimestampSpreadDto`, `ErrorResponse`, nombres a confirmar) | `presentation.dto` | Records de salida HTTP; **nunca** se usan como modelo de dominio (ARCH-06, ARCH-07) |
| Mapeo `EnergyState` → DTO y formateo de fechas en `Europe/Madrid` | `presentation.mapper` | Sin cálculos energéticos ni decisión de estado |
| Controller `GET /api/v1/energy/state` | `presentation.controller` | Solo delega en `business.service`; no conoce `data.*` ni reglas (ARCH-05, ARCH-06) |
| Códigos HTTP, cabeceras (`Cache-Control: no-store`, `Content-Type`), cuerpo de error tipado, 401/404/405/500 | `presentation.http` | Traduce el resultado de negocio y las excepciones tipadas; no decide `OK`/`PARTIAL`/`UNAVAILABLE` |
| Cálculo de `status` global, `measurements`, `balances`, `net`, anomalías, dispersión y `generatedAt` | `business.rule` / `business.service` / `business.model` | Toda la semántica del contrato; presentación solo la serializa |
| Lectura cruda de HA | `data.*` | Sin conocimiento del contrato HTTP (ARCH-04) |

### 8. Observabilidad del contrato

- Registro por consulta: estado global, por magnitud (magnitud, `sourceEntity`, estado,
  motivo), duración total y causa de error (REQ-106), **sin** valores del hogar más allá de lo
  imprescindible, **sin** token de HA, **sin** credencial entrante, **sin** volcar estados
  completos (CA-21).
- No se registra el cuerpo completo de la respuesta ni de HA.

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes / coste | Motivo de descarte |
|---|---|---|---|
| **Esquema anidado por magnitud con claves fijas (elegido)** | `null` y `status`/`reason` viajan juntos; imposible confundir `0` con ausencia; fácil de validar y testear | Algo más verboso que un formato plano | Se elige: legibilidad y verificabilidad de invariantes (L-23, CA-9) |
| **Formato plano** (p. ej. `pvProductionW`, `pvProductionStatus`, …) | Menos anidamiento | Nombres repetitivos y fáciles de desalinear; peor evolución por magnitud | Descartado |
| **200 siempre con `status` en el cuerpo** | Cliente más simple | Contradice D-07/REQ-009 (`503 + UNAVAILABLE` fijado) | Descartado por D-07 |
| **Ruta sin versionar (`/api/energy/state`)** | Más corta | Dificulta evolucionar el contrato sin romper consumidores | Descartado: `/api/v1/energy/state` (la propuesta anterior estaba «a confirmar») |
| **`net` obligatorio con valor siempre numérico** | Campo siempre presente y simple | Contradice REQ-003/D-07 si faltan entradas; obligaría a inventar `0` | Descartado: objeto con `value` nullable y `reason` (Q-7 revisable) |
| **Omitir `net` por completo** | Menos campos | Q-7 no lo prohíbe; CA-5 menciona «si se expone el neto»; el campo es útil y verificable | Descartado: se expone como objeto nullable, revisable |
| **Exponer `last_changed` como marca de frescura** | Campo ya conocido | R-15: `STALE` crónico con valores constantes | Descartado en ADR-0006: frescura con `last_updated`; `sourceChangedAt` es informativo |
| **No incluir `entityId`** | Menos datos en la respuesta | Incumple REQ-012 («cuando se conozca, su `entity_id`») | Descartado: `entityId` nullable desde configuración externa |
| **Incluir detalle técnico del fallo de HA en `error`** | Diagnóstico | Viola REQ-113/CA-22 (causa interna, posible fuga) | Descartado: solo código y categoría gruesa (`reason`) |
| **Cuerpo de 401 con el esquema completo y valores `null`** | Uniformidad | CA-25 exige cuerpo **sin datos** (ni entidades ni valores); enumeraría las cinco entidades | Descartado: 401 solo con `error` |
| **Campos en español** | Coherencia con requisitos | Mezcla con nombres de dominio en inglés y con `entities.yaml`; sin ventaja técnica | Descartado: claves JSON en inglés, valores de `sourceEntity` literales de `entities.yaml` |

## Consecuencias

- **Positivas:**
  - Contrato explícito, tipado y con invariantes verificables que cubren D-07, REQ-113 y
    CA-1/5/6/7/9/11/14/18/19/22/24/25.
  - `null` ↔ `0` y potencia ↔ energía quedan separados por construcción (CA-14, L-23).
  - Presentación queda como capa delgada: serializa lo que decide Negocio (ARCH-05/06/07).
  - Errores tipados sin fugas y `Cache-Control: no-store` en todas las respuestas.
- **Negativas / costes:**
  - El cuerpo es más voluminoso (anidado y con marcas por magnitud) que un formato plano.
  - Cada evolución del contrato exige nuevo ADR/versión de prefijo (`/api/v1`).
  - Q-3/Q-7 quedan con valor por defecto revisable: un cambio de decisión del usuario
    modifica el contrato (y sus pruebas de contrato).
- **Riesgos y mitigaciones:**
  - **Confusión de consumidores con `null`/`0` (L-23):** invariantes 2/3 y pruebas de contrato
    específicas; `reason` explica la ausencia.
  - **Fuga de datos en errores (REQ-113):** cuerpo de error cerrado (solo `code`, `reason`,
    `message`), pruebas que fallan si aparece URL/token/clase interna; 401 sin datos.
  - **Enumeración de entidades:** en 503 solo aparecen las cinco claves fijas del contrato y
    sus `sourceEntity` literales; nunca el inventario de 361 entidades; 401 no incluye
    entidades.
  - **Resolución en W no verificada (S-12):** `resolutionW` es dato del contrato; si el spike
    la corrige se actualiza la declaración y los fixtures, no la estructura.
  - **Cambio de `last_updated` (S-11):** el campo expuesto `sourceTimestamp` se alimenta de
    la marca de frescura que fije ADR-0006; un cambio de campo no cambia el contrato.
  - **`net`/Q-7 o formato/Q-3 revisados por el usuario:** cambio localizado en DTO/mapper y
    pruebas de contrato.
- **Impacto en seguridad:** la respuesta no incluye secretos ni URLs internas; el 401 no
  revela datos; los errores no enumeran el inventario; no hay CORS.
- **Impacto en operación (QNAP 8 GB):** serialización JSON pequeña (~5 magnitudes), sin
  estado ni caché; `Cache-Control: no-store` evita almacenamiento intermedio (REQ-108).
- **Impacto en pruebas:** pruebas de contrato en `presentation` (esquema, campos exactos,
  códigos, cabeceras, formato de fechas) y de integración (ADR-0010).

## Implementación y verificación

- **Áreas implicadas (cuando exista build):** `presentation.controller`, `presentation.dto`,
  `presentation.mapper`, `presentation.http`; consumo de `business.service`/`business.model`.
  Negocio no conoce el contrato HTTP (ARCH-03/ARCH-07).
- **Estado hoy: NO EJECUTADO.** No hay proyecto Gradle, ni código, ni pruebas; no se ha
  consultado HA. Los ejemplos son sintéticos.
- **Verificación exigida cuando exista build:**
  - Pruebas de contrato en `presentation` con `business.service` simulado (framework web de
    prueba a fijar en ADR-0010): campos exactos y ausencia de campos extra, 200 `OK`,
    200 `PARTIAL`, 503 `UNAVAILABLE` (fallo ascendente y ninguna utilizable), 401 sin datos,
    404/405, `Cache-Control: no-store` en 200 y 503, `Content-Type: application/json`,
    formato `Europe/Madrid` en invierno y verano (CA-18), `net` y balances con `null` y
    `reason`, ausencia de kWh y de negativos normalizados, cuerpo de error sin URL/token/
    clase interna (CA-22).
  - Pruebas de integración (ADR-0010) para CA-9(a)…(h), CA-22, CA-24, CA-25.
  - Evidencia: salida real de `./gradlew test` y `./gradlew integrationTest`.

## Revisión futura

Se reabrirá este ADR, con aprobación humana y ADR nuevo cuando proceda, si:

- el usuario confirma o cambia Q-3 (formato/precisión) o Q-7 (`net` obligatorio/omitido);
- cambia D-07 (política de estados/códigos) o REQ-113;
- se añade un segundo consumidor o UI que exija CORS, paginación u otro formato;
- se añade autorización por roles (403) o multi-vivienda (Q-15);
- se incorpora `net` como magnitud de dominio o se añaden agregados (fuera de HEA-001);
- cambia la versión del contrato (`/api/v2`).
