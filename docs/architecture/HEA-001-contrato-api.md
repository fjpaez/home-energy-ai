# HEA-001 — Contrato de la API de estado energético

> Estado: **diseño (G2) — fase 2b (2026-12-21)**. Desarrolla
> [`ADR-0007`](../adr/ADR-0007-contrato-de-la-api-de-estado-energetico.md) y es coherente con
> [`ADR-0005`](../adr/ADR-0005-fuentes-unidades-signos-y-tolerancias.md),
> [`ADR-0006`](../adr/ADR-0006-frescura-timestamps-y-estados.md),
> [`ADR-0008`](../adr/ADR-0008-exposicion-lan-autenticacion-y-tls.md) y
> [`HEA-001-dominio-y-fuentes.md`](HEA-001-dominio-y-fuentes.md).
> **No hay código ni pruebas ejecutadas.** Los valores de los ejemplos son **sintéticos / de
> fixture** (S-9/S-12) y los `entityId` son placeholders que no corresponden a entidades
> reales (D-5). No se ha consultado Home Assistant.

## 1. Endpoint y transporte

| Elemento | Valor |
|---|---|
| Método y ruta | `GET /api/v1/energy/state` |
| Otros endpoints de negocio | Ninguno; ruta desconocida → 404 tipado; método distinto de GET → 405 tipado |
| Cuerpo de petición / query params | Ninguno |
| Autenticación | Cabecera `X-API-Key: <credencial>` (ADR-0008); ausente/inválida → 401 sin datos y sin llamar a HA |
| Transporte | HTTPS obligatorio en la LAN (TLS en el servidor embebido, ADR-0008) |
| Cabeceras de respuesta | `Content-Type: application/json` y `Cache-Control: no-store` en **todas** las respuestas (200, 503, 401, 404, 405, 500) |
| Actuator / salud | No existen en HEA-001 (ADR-0008/ADR-0009) |

## 2. Esquema de la respuesta

### 2.1 Raíz (200 `OK`/`PARTIAL` y 503 `UNAVAILABLE`)

| Campo | Tipo | Presencia | Descripción |
|---|---|---|---|
| `status` | `"OK"` \| `"PARTIAL"` \| `"UNAVAILABLE"` | siempre | Estado global calculado en Negocio (ADR-0006) |
| `generatedAt` | string ISO-8601 con offset | siempre | Instante de generación (reloj de la aplicación), `Europe/Madrid`; distinto de las marcas de origen |
| `sourceTimestampSpread` | objeto \| `null` | siempre | `{ oldestSourceTimestamp, newestSourceTimestamp, spreadSeconds }`; `null` si hay menos de dos marcas de origen conocidas |
| `measurements` | objeto | siempre | Cinco claves fijas: `pvProduction`, `houseConsumption`, `gridImport`, `gridExport`, `selfConsumption` |
| `balances` | objeto | siempre | `importBalance` y `productionBalance` |
| `net` | objeto | siempre | `{ value, unit, reason }`; `net = import − export` si importación y exportación están `OK` (Q-7: valor por defecto revisable) |
| `error` | objeto | solo en 503 `UNAVAILABLE` | `{ code, reason?, message }` tipado y genérico |

### 2.2 Magnitud (`measurements.<clave>`)

| Campo | Tipo | Descripción |
|---|---|---|
| `value` | integer \| `null` | W enteros; **no `null` solo si `status = OK`**; `null` en `STALE`/`UNAVAILABLE` |
| `unit` | `"W"` | Unidad canónica; nunca kWh (CA-14) |
| `sourceUnit` | `"W"` \| `"kW"` | Unidad nativa esperada del origen |
| `resolutionW` | integer | Resolución declarada (`1` o `10`; hipótesis S-12) |
| `status` | `"OK"` \| `"STALE"` \| `"UNAVAILABLE"` | Estado por magnitud |
| `reason` | string \| `null` | `null` si `OK`; `AGE_EXCEEDED` si `STALE`; códigos de `UNAVAILABLE` (ver §4) |
| `anomalies` | array de string | `[]` o `["NEGATIVE_SOURCE_VALUE"]` (valor `0` recortado + anomalía declarada) |
| `sourceEntity` | string | Nombre exacto literal de `entities.yaml` (REQ-012, CA-2, CA-15) |
| `entityId` | string \| `null` | `entity_id` configurado externamente; `null` si no está configurado; nunca derivado del nombre (CA-16) |
| `sourceTimestamp` | string ISO-8601 con offset \| `null` | Marca de frescura (`last_updated`) en `Europe/Madrid` |
| `sourceChangedAt` | string ISO-8601 con offset \| `null` | Marca de último cambio de valor (`last_changed`), informativa |

Correspondencia clave → `sourceEntity` → `sourceUnit` → `resolutionW` (hipótesis S-12):

| Clave | `sourceEntity` (exacto) | `sourceUnit` | `resolutionW` [H] |
|---|---|---|---|
| `pvProduction` | `Inversor Potencia activa` | `W` | `1` |
| `houseConsumption` | `house_consumption_power` | `W` | `1` |
| `gridImport` | `Energia actual importada` | `kW` | `10` |
| `gridExport` | `Energia actual exportada` | `kW` | `10` |
| `selfConsumption` | `Autoconsumo actual` | `kW` | `10` |

### 2.3 Balance (`balances.importBalance`, `balances.productionBalance`)

| Campo | Tipo | Descripción |
|---|---|---|
| `evaluable` | boolean | `true` solo si las tres entradas requeridas están `OK` |
| `coherent` | boolean \| `null` | `null` si no evaluable; `true`/`false` si evaluable |
| `deviationW` | integer \| `null` | Desviación absoluta en W; `null` si no evaluable |
| `toleranceW` | integer \| `null` | `max(50 W, 2 % del consumo)` truncado a entero; `null` si no evaluable |
| `reason` | string \| `null` | `null` si evaluable; `REQUIRED_INPUT_NOT_OK` si no evaluable |

- `importBalance`: `|gridImport + selfConsumption − houseConsumption|`; requiere esas tres
  magnitudes en `OK`.
- `productionBalance`: `|pvProduction − gridExport − selfConsumption|`; requiere esas tres
  magnitudes en `OK`.
- La tolerancia se evalúa con aritmética decimal exacta; para desviaciones enteras,
  `deviationW ≤ toleranceW` equivale a `deviationW ≤ max(50, 0,02 × consumo)` exacto.
- La incoherencia (`coherent = false`) no oculta valores ni cambia `status`/HTTP (Q-9
  diferida).

### 2.4 `net` y `error`

| Objeto | Campo | Tipo | Descripción |
|---|---|---|---|
| `net` | `value` | integer \| `null` | `import − export` en W solo si ambas magnitudes `OK`; si no, `null` |
| `net` | `unit` | `"W"` | Unidad |
| `net` | `reason` | string \| `null` | `null` si hay valor; `REQUIRED_INPUT_NOT_OK` si `value` es `null` |
| `error` | `code` | string | `UPSTREAM_UNAVAILABLE`, `NO_USABLE_MEASUREMENTS`, `UNAUTHORIZED`, `NOT_FOUND`, `METHOD_NOT_ALLOWED`, `INTERNAL_ERROR` |
| `error` | `reason` | string \| `null` | Solo en `UPSTREAM_UNAVAILABLE`: `UNREACHABLE`, `TIMEOUT`, `HTTP_5XX`, `HTTP_ERROR`, `AUTH_REJECTED`, `REDIRECT`, `UNREADABLE` |
| `error` | `message` | string | Mensaje genérico estable; nunca URL, token, clases internas ni entidades |

## 3. Códigos HTTP y errores

| Situación | HTTP | `status` | Cuerpo | Cabeceras |
|---|---|---|---|---|
| Las cinco magnitudes `OK` | 200 | `OK` | Cuerpo completo, sin `error` | `Content-Type: application/json`, `Cache-Control: no-store` |
| Al menos una `OK` y alguna `STALE`/`UNAVAILABLE` | 200 | `PARTIAL` | Cuerpo completo; afectadas `null` + `status`/`reason` | `Content-Type: application/json`, `Cache-Control: no-store` |
| HA inaccesible / timeout / 5xx / ilegible / 401-403 de HA / redirect | 503 | `UNAVAILABLE` | Cuerpo completo con las 5 magnitudes `null` + `UPSTREAM_FAILURE`; `error.code = UPSTREAM_UNAVAILABLE` + `reason` | `Content-Type: application/json`, `Cache-Control: no-store` |
| HA responde pero ninguna magnitud utilizable | 503 | `UNAVAILABLE` | Cuerpo completo con los estados reales; `error.code = NO_USABLE_MEASUREMENTS` | `Content-Type: application/json`, `Cache-Control: no-store` |
| Sin credencial / credencial inválida o revocada | 401 | — | Solo `{"error":{"code":"UNAUTHORIZED","message":"Credencial ausente o inválida"}}` | `Content-Type: application/json`, `Cache-Control: no-store` |
| Ruta desconocida | 404 | — | `{"error":{"code":"NOT_FOUND","message":"Recurso no encontrado"}}` | `Content-Type: application/json`, `Cache-Control: no-store` |
| Método no permitido | 405 | — | `{"error":{"code":"METHOD_NOT_ALLOWED","message":"Método no permitido"}}` | `Content-Type: application/json`, `Cache-Control: no-store` |
| Fallo interno inesperado | 500 | — | `{"error":{"code":"INTERNAL_ERROR","message":"Error interno"}}` | `Content-Type: application/json`, `Cache-Control: no-store` |

**Códigos `reason` por magnitud:**

| `status` | `reason` |
|---|---|
| `OK` | `null` |
| `STALE` | `AGE_EXCEEDED` |
| `UNAVAILABLE` | `NOT_CONFIGURED`, `NOT_FOUND`, `STATE_UNKNOWN`, `STATE_UNAVAILABLE`, `ILLEGIBLE_STATE`, `UNEXPECTED_UNIT`, `MISSING_TIMESTAMP`, `ILLEGIBLE_TIMESTAMP`, `UPSTREAM_FAILURE`, `NO_USABLE_MEASUREMENTS` |

**Distinción crítica 401 vs 503:** un 401/403 **de HA** → **503 `UNAVAILABLE`**
(`error.reason = AUTH_REJECTED`), nunca 401/403 hacia el consumidor. Un 401 de la API
entrante solo ocurre por credencial del consumidor y se resuelve antes de invocar negocio o
HA (ADR-0008, REQ-105/REQ-109).

## 4. Invariantes

1. `measurements` contiene siempre las cinco claves fijas (REQ-001).
2. `value` es no `null` si y solo si `status = OK`.
3. `null` nunca se sustituye por `0`; `0` solo es valor medido real o `0` recortado con
   anomalía `NEGATIVE_SOURCE_VALUE`.
4. `status = OK` ⇔ las cinco en `OK`; `status = UNAVAILABLE` ⇔ fallo ascendente o ninguna en
   `OK`; en otro caso `PARTIAL`. El estado global no depende de anomalías ni de coherencia.
5. Balance no evaluable ⇒ `coherent`/`deviationW`/`toleranceW` `null` y
   `reason = REQUIRED_INPUT_NOT_OK`; nunca `coherent = true`.
6. `net.value` no `null` ⇔ `gridImport` y `gridExport` en `OK`.
7. `unit` siempre `"W"`; ningún campo en `kWh` ni energía acumulada.
8. `sourceEntity` es el literal exacto de `entities.yaml`; `entityId` es `null` o el valor
   configurado, nunca derivado del nombre.
9. Todas las marcas temporales llevan offset de `Europe/Madrid`; `generatedAt` es la marca de
   generación.
10. Sin URL de HA, tokens, credenciales, stacktrace, clases internas ni inventario de
    entidades en el cuerpo; en 401 solo el objeto `error`.
11. En 503 por fallo ascendente: las cinco magnitudes `value: null`, `status: UNAVAILABLE`,
    `reason: UPSTREAM_FAILURE`, timestamps `null`; sin ceros ni última lectura.

## 5. Ejemplos (valores sintéticos / de fixture)

> `entityId` = placeholders `sensor.ejemplo_placeholder_*` (no son `entity_id` reales, D-5).
> `pvProduction = 370` W es sintética (S-9). Offset de invierno (`+01:00`).

### 5.1 200 `OK`

Fixture tipo CA-7: importación `4.94 kW` → `4940` W, exportación `0.00` kW → `0` W,
autoconsumo `0.36` kW → `360` W, consumo `5300` W, producción `370` W (sintética).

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

### 5.2 200 `PARTIAL`

`Energia actual importada` en `unavailable`; el resto fresco. El balance de importación y
`net` no se evalúan; el balance de producción sí (sus tres entradas están `OK`).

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

### 5.3 503 `UNAVAILABLE` (fallo ascendente de HA: timeout)

```json
{
  "status": "UNAVAILABLE",
  "generatedAt": "2026-12-21T15:00:07+01:00",
  "sourceTimestampSpread": null,
  "measurements": {
    "pvProduction": {
      "value": null, "unit": "W", "sourceUnit": "W", "resolutionW": 1,
      "status": "UNAVAILABLE", "reason": "UPSTREAM_FAILURE", "anomalies": [],
      "sourceEntity": "Inversor Potencia activa",
      "entityId": "sensor.ejemplo_placeholder_pv",
      "sourceTimestamp": null, "sourceChangedAt": null
    },
    "houseConsumption": {
      "value": null, "unit": "W", "sourceUnit": "W", "resolutionW": 1,
      "status": "UNAVAILABLE", "reason": "UPSTREAM_FAILURE", "anomalies": [],
      "sourceEntity": "house_consumption_power",
      "entityId": "sensor.ejemplo_placeholder_consumo",
      "sourceTimestamp": null, "sourceChangedAt": null
    },
    "gridImport": {
      "value": null, "unit": "W", "sourceUnit": "kW", "resolutionW": 10,
      "status": "UNAVAILABLE", "reason": "UPSTREAM_FAILURE", "anomalies": [],
      "sourceEntity": "Energia actual importada",
      "entityId": "sensor.ejemplo_placeholder_import",
      "sourceTimestamp": null, "sourceChangedAt": null
    },
    "gridExport": {
      "value": null, "unit": "W", "sourceUnit": "kW", "resolutionW": 10,
      "status": "UNAVAILABLE", "reason": "UPSTREAM_FAILURE", "anomalies": [],
      "sourceEntity": "Energia actual exportada",
      "entityId": "sensor.ejemplo_placeholder_export",
      "sourceTimestamp": null, "sourceChangedAt": null
    },
    "selfConsumption": {
      "value": null, "unit": "W", "sourceUnit": "kW", "resolutionW": 10,
      "status": "UNAVAILABLE", "reason": "UPSTREAM_FAILURE", "anomalies": [],
      "sourceEntity": "Autoconsumo actual",
      "entityId": "sensor.ejemplo_placeholder_autoconsumo",
      "sourceTimestamp": null, "sourceChangedAt": null
    }
  },
  "balances": {
    "importBalance": {
      "evaluable": false, "coherent": null, "deviationW": null, "toleranceW": null,
      "reason": "REQUIRED_INPUT_NOT_OK"
    },
    "productionBalance": {
      "evaluable": false, "coherent": null, "deviationW": null, "toleranceW": null,
      "reason": "REQUIRED_INPUT_NOT_OK"
    }
  },
  "net": { "value": null, "unit": "W", "reason": "REQUIRED_INPUT_NOT_OK" },
  "error": {
    "code": "UPSTREAM_UNAVAILABLE",
    "reason": "TIMEOUT",
    "message": "Home Assistant no está disponible"
  }
}
```

> Nota de formato: los objetos de `measurements` y `balances` se muestran compactados en este
> ejemplo por legibilidad; el JSON real es el mismo (no cambia el contrato). `HTTP 503`,
> `Cache-Control: no-store`.

### 5.4 401 (sin credencial / credencial inválida)

```json
{
  "error": {
    "code": "UNAUTHORIZED",
    "message": "Credencial ausente o inválida"
  }
}
```

> Sin `measurements`, sin entidades, sin trazas. `HTTP 401`, `Cache-Control: no-store`.

## 6. Trazabilidad del contrato

| Requisito / CA | Dónde se cumple |
|---|---|
| REQ-001 | `measurements` con las cinco claves fijas siempre presentes |
| REQ-002 | `value`/`unit`/`sourceUnit`/`resolutionW`; enteros W; sin aparentar precisión |
| REQ-003 | `gridImport`/`gridExport` no negativos; `net = import − export` solo con ambas `OK` |
| REQ-004 | `anomalies` con `NEGATIVE_SOURCE_VALUE`; nunca negativo |
| REQ-005 / REQ-012 | `sourceEntity` literal exacto y `entityId` configurado o `null` |
| REQ-006 | `balances` con `evaluable`/`coherent`/`deviationW`/`toleranceW`/`reason` |
| REQ-009 / D-07 | `status` + códigos HTTP 200/503; `null`; sin `0` sustitutivo |
| REQ-010 / REQ-107 | `sourceTimestamp`, `sourceChangedAt`, `generatedAt`, `sourceTimestampSpread` en `Europe/Madrid` |
| REQ-108 | `Cache-Control: no-store` en todas las respuestas |
| REQ-109 / CA-25 | 401 solo con `error`, antes de negocio y HA |
| REQ-113 / CA-22 | `error` cerrado (`code`/`reason`/`message`) sin datos internos |
| CA-1, CA-5, CA-6, CA-7, CA-9, CA-11, CA-14, CA-18, CA-19, CA-22, CA-24, CA-25 | Ver `HEA-001-diseno.md` §7 (matriz CA) y ADR-0010 |
