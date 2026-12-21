# ADR-0006 — Frescura, timestamps reales y estados de las magnitudes

- **Estado:** Aceptada (la política de estados y la frescura de 60 s están aprobadas por el
  usuario en D-03, D-04, D-07; la elección `last_changed` vs `last_updated` es una dependencia
  de diseño delegada por REQ-010 y la decide `architect`; la semántica real de los campos en
  HA 2026.12.2 es una **hipótesis a verificar** — S-11)
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (D-03, D-04, D-07) y `architect` (elección del campo y detalle)
- **Requisitos relacionados:** REQ-009, REQ-010, REQ-105, REQ-107, REQ-108; CA-8, CA-9
  (a)…(h), CA-10, CA-11, CA-18, CA-22, CA-24; `ADR-0003` (tres capas), `ADR-0004` (acceso
  REST), `ADR-0005` (fuentes/unidades/signos)

## Contexto

### Hechos y decisiones ya fijados

- **D-04:** se usan los **timestamps reales de HA** (`last_changed` / `last_updated`) por
  entidad, obtenidos por la API REST. No se usa la hora de recepción de la aplicación.
- **D-03:** antigüedad máxima aceptable **60 s** por magnitud.
- **D-07:** política de estados globales: `200 + OK` si todas las mediciones están
  disponibles y actualizadas; `200 + PARTIAL` si hay al menos una válida y alguna
  `UNAVAILABLE` o `STALE`; `503 + UNAVAILABLE` si HA es inaccesible o ninguna medición es
  utilizable. `STALE` = antigüedad > 60 s; `UNAVAILABLE` = sensor ausente, `unknown` o
  `unavailable` (incluye 404 REST y estado ilegible). Valores `STALE`/`UNAVAILABLE` → `null`;
  prohibido el `0` sustitutivo; no se calculan derivadas con faltantes; no se usan lecturas
  obsoletas en balances.
- **REQ-009:** si no puede determinarse la antigüedad (sin marca temporal o marca ilegible),
  la magnitud queda `UNAVAILABLE` con valor `null` (*fail-closed*, nunca `OK`). El estado
  global depende **solo** de disponibilidad y frescura (no de anomalías ni de coherencia).
- **REQ-010 / CA-10 / CA-11 / CA-18:** marca temporal **por magnitud**; no se declara una
  única marca global que implique simultaneidad; se informa la dispersión temporal observada;
  si se incluye una marca de generación de la respuesta, se distingue de las marcas de origen;
  todo se expresa en `Europe/Madrid` con el offset correcto (CET/CEST).
- **R-15 (riesgo abierto que este ADR debe resolver):** si se elige `last_changed`, un valor
  constante legítimo (p. ej. exportación `0.00` de noche o producción `0` W) no actualiza su
  marca y puede superar los 60 s sin cambiar → `STALE` crónico → `200 + PARTIAL` persistente y
  balances no evaluables de forma recurrente (L-1, L-2, L-6).
- **No verificado (hipótesis, no se inventa):** la semántica exacta de `last_changed` y
  `last_updated` en HA 2026.12.2 (cuándo se actualiza cada uno, si las plantillas los
  actualizan en cada evaluación, formato exacto y zona de la cadena temporal) (S-11); la
  existencia de otros campos temporales que HA pudiera exponer no se asume.

## Decisión

**La marca de frescura de cada magnitud es `last_updated`; la antigüedad se calcula en la
capa de Negocio con un reloj inyectado (`java.time.Clock`), en `Instant` (UTC), con frontera
`antigüedad ≤ 60 s` = actualizado y `> 60 s` = `STALE`; la presentación formatea en
`Europe/Madrid`; los estados y el `null` siguen D-07/REQ-009 sin `0` sustitutivo; la
respuesta expone la marca temporal de origen por magnitud, la dispersión observada y una
marca de generación distinta.**

### 1. Elección entre `last_changed` y `last_updated` (resuelve R-15)

**Se elige `last_updated` como marca de frescura.**

- **Motivo:** `last_changed` solo cambia cuando cambia el **valor** del estado; un valor
  legítimamente constante (exportación `0.00` de noche, producción `0` W, un sensor que
  repite el mismo valor) mantiene una marca antigua aunque el sensor esté reportando, y
  quedaría `STALE` de forma crónica con 60 s de umbral (R-15, L-1, L-2). Eso produciría
  `200 + PARTIAL` persistentes y balances no evaluables sin que haya un fallo de datos.
  `last_updated` refleja la última actualización del estado de la entidad (no solo del valor)
  y es el campo que permite distinguir un sensor congelado real (L-6) de un valor estable
  legítimo.
- **Qué se conserva igualmente:** la lectura cruda (`data.model`) transporta **ambas** marcas
  (`last_changed` y `last_updated`, cada una como instante o ausente/ilegible). La regla de
  frescura de negocio usa `last_updated`; cambiar de campo sería un cambio localizado en una
  regla de negocio (sujeto a nuevo ADR).
- **Hipótesis a verificar (S-11):** que `last_updated` se actualiza en cada reporte/evaluación
  de la entidad (incluidas las plantillas) en HA 2026.12.2. Si el spike demuestra que no es
  así, se reabre este ADR; el diseño ya tolera la ausencia/ilegibilidad de la marca
  (*fail-closed* → `UNAVAILABLE`).
- Si la respuesta de HA **no aporta** `last_updated` o no es legible → la magnitud queda
  `UNAVAILABLE` con valor `null` y motivo de marca temporal ausente/ilegible; nunca se asume
  frescura ni simultaneidad (REQ-010, CA-9(h), CA-10).

### 2. Cálculo de la antigüedad y frontera de 60 s

- **Reloj inyectado:** negocio recibe un `java.time.Clock` (inyección por constructor) y
  obtiene «ahora» con `clock.instant()`. Prohibido `Instant.now()`, `LocalDateTime.now()` o
  `System.currentTimeMillis()` dentro de reglas/servicios (permite pruebas deterministas sin
  HA real).
- **Instantes internos:** todo el dominio trabaja con `Instant` (UTC). La zona
  `Europe/Madrid` se aplica solo al **formatear** la salida en Presentación (REQ-107, CA-18);
  nunca se usa la zona del contenedor ni se comparan horas locales.
- **Frontera:** `antigüedad = ahora − marca de origen` (en segundos, calculada con instantes).
  - `antigüedad ≤ 60 s` → magnitud **actualizada** (no `STALE`).
  - `antigüedad > 60 s` (60 s + 1 s en adelante) → magnitud **`STALE`** → valor `null`
    (REQ-009, CA-9(d), CA-10).
  - El umbral de 60 s es una constante de dominio fijada por D-03 (expresada como
    `Duration.ofSeconds(60)` en negocio); **no** es configurable en tiempo de ejecución en
    HEA-001; cambiarlo exige nuevo ADR/requisito.
- **Marca en el futuro (desfase de reloj):** si la marca de origen es posterior a «ahora»,
  la antigüedad se trata como `0` (actualizada) y se registra un aviso; no se convierte en
  `STALE` por un desfase de reloj. Se documenta como caso límite de diseño.
- **Precondición de derivadas:** `net`, balances y cualquier derivada exigen que sus
  entradas estén **actualizadas** (no `STALE`) y disponibles; si no, no se evalúan (D-07).

### 3. Semántica de estados, `null` y marcas temporales expuestas

**Estado por magnitud:**

| Estado | Cuándo | Valor | Marca de origen |
|---|---|---|---|
| `OK` | Dato disponible, unidad válida, marca legible y antigüedad ≤ 60 s | valor numérico en W | `last_updated` (y `last_changed` conservada) |
| `STALE` | Dato disponible y legible, pero antigüedad > 60 s | `null` | se expone la marca de origen que lo justifica |
| `UNAVAILABLE` | Sensor ausente / 404 / sin `entity_id` configurado / `unknown` / `unavailable` / estado ilegible / unidad inesperada / marca temporal ausente o ilegible | `null` | `null` si no hay marca legible |

- **`null`** significa ausencia u obsolescencia y **nunca** se sustituye por `0` (D-07). `0`
  solo es válido como valor medido real (L-1/L-2). Un `0` por anomalía negativa recortada
  (ADR-0005) va acompañado de anomalía declarada.
- **Estado global** (lo calcula negocio; presentación lo traduce a HTTP):
  - `OK`: las cinco magnitudes en `OK` → HTTP 200.
  - `PARTIAL`: al menos una magnitud `OK` y al menos una `STALE` o `UNAVAILABLE` → HTTP 200.
  - `UNAVAILABLE`: fallo ascendente de HA (ADR-0004 §4) o ninguna magnitud utilizable →
    HTTP 503.
  - El estado global **no** depende de anomalías negativas ni de la coherencia de balances
    (REQ-009); esas se exponen aparte (ADR-0005).
- **Marcas temporales que se exponen (nivel de dominio; nombres exactos de campo en el
  contrato de API, fase 2b):**
  - por magnitud: la marca de origen usada para la frescura (`last_updated`) en
    `Europe/Madrid`; opcionalmente también `last_changed` si el contrato lo decide;
  - la **dispersión temporal** observada entre las marcas de origen de las magnitudes
    disponibles (p. ej. diferencia entre la más antigua y la más reciente), sin declarar una
    única marca global que implique simultaneidad (CA-11);
  - una **marca de generación de la respuesta** (reloj de la aplicación), explícitamente
    distinta de las marcas de origen (CA-11).

### 4. Frontera datos → negocio y capas (ADR-0003)

| Elemento | Capa / paquete | Responsabilidad |
|---|---|---|
| `last_changed` / `last_updated` crudos | `data.model` (lectura cruda) | Se transportan tal cual o como instantes parseados; si faltan o son ilegibles se marcan como ausente/ilegible |
| Parseo de la cadena temporal de HA | `data.mapper` | Formato → `Instant`; ausente/ilegible se declara, no se lanza como fallo global |
| Regla de frescura (60 s, `Clock` inyectado, elección `last_updated`) | `business.rule` | Clasifica `OK`/`STALE`/`UNAVAILABLE`; *fail-closed* |
| Estado global `OK`/`PARTIAL`/`UNAVAILABLE` | `business.rule` / `business.service` | Solo disponibilidad y frescura (D-07) |
| Dispersión y marca de generación | `business.service` / `business.model` | Marca de generación = `clock.instant()` |
| Formateo `Europe/Madrid` y mapeo estado → HTTP | `presentation.mapper` / `presentation.http` | 200 para `OK`/`PARTIAL`; 503 para `UNAVAILABLE`; `Cache-Control: no-store` (REQ-108) |

La capa de Datos **no** calcula antigüedad, no compara con el umbral, no decide `STALE` ni
`OK`/`PARTIAL`, y no sustituye valores (ADR-0003, R-06).

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes / coste | Motivo de descarte |
|---|---|---|---|
| **`last_changed`** como marca de frescura | Refleja el último cambio de valor; disponible en el snapshot documentado de HA | Valor constante legítimo (exportación `0.00`, producción `0`) supera 60 s → `STALE` crónico, `PARTIAL` recurrente y balances no evaluables (R-15, L-1, L-2) | Descartada por R-15: confunde valor estable con sensor congelado |
| **Regla combinada** (`last_updated` para frescura y `last_changed` solo informativo) | Igual que la decisión, con ambas marcas expuestas | Ya es lo elegido en lo esencial; exponer `last_changed` como campo obligatorio añadiría contrato | Se adopta `last_updated` para la regla y se conserva `last_changed` en la lectura cruda (opcional en el contrato) |
| **Marca de recepción de la aplicación** (hora en que se leyó de HA) | Siempre disponible y fresca | Enmascara sensores congelados (L-6); contradice D-04 (timestamps reales de HA) y CA-10 | Descartada por D-04 y REQ-010 |
| **Umbral configurable en tiempo de ejecución** | Flexibilidad operativa | D-03 fija 60 s; un cambio accidental alteraría la política D-07 sin control; complica pruebas | Descartada: constante de dominio; cambiar exige ADR/requisito |
| **Usar `last_reported` u otro campo temporal de HA** | Podría reflejar reportes sin cambio de estado | Campo no verificado en este repositorio; no se asume su existencia ni semántica (S-11) | Descartada: no se usan campos no verificados; si el spike lo confirma, se evalúa en revisión futura |
| **Comparar en hora local (`Europe/Madrid`) en negocio** | Menos conversión visible | Errores en cambio de hora (DST) y dependencia de la zona del contenedor; CA-18 exige offsets correctos | Descartada: `Instant` en dominio, `Europe/Madrid` solo al formatear |
| **Declarar una única marca global de la respuesta como marca de todas las magnitudes** | Respuesta más simple | Implica simultaneidad no garantizada (CA-11); oculta la antigüedad real por magnitud | Descartada por REQ-010/CA-11 |
| **Tratar marca ausente/ilegible como `OK`** | Evita `PARTIAL` | Viola REQ-009/REQ-010 (*fail-closed*) y CA-9(h) | Descartada |

## Consecuencias

- **Positivas:**
  - R-15 queda resuelto: un valor constante legítimo no se marca `STALE` mientras la entidad
    se actualice.
  - Frescura determinista y probable sin HA real (reloj inyectado; frontera 60/61 s).
  - Separación limpia: datos transportan marcas; negocio decide frescura y estado;
    presentación formatea y traduce a HTTP.
  - La política D-07 queda reflejada sin ambigüedad (`OK`/`PARTIAL`/`UNAVAILABLE`, `null`,
    sin `0` sustitutivo).
- **Negativas / costes:**
  - Depende de la semántica real de `last_updated` en HA 2026.12.2 (S-11), aún no
    verificada; si falla, el *fallback* a `last_changed` reactivaría R-15 y exigiría ADR.
  - Hay que inyectar `Clock` en las clases de negocio que evalúan frescura (disciplina de
    constructor, ARCH-11).
  - La respuesta lleva varias marcas (por magnitud, dispersión, generación) y eso complica
    algo el contrato (se concreta en fase 2b).
- **Riesgos y mitigaciones:**
  - **Semántica de `last_updated` no verificada (S-11):** spike de solo lectura; diseño
    tolerante a ausencia (fail-closed); conservar ambas marcas para cambio localizado.
  - **Desfase de reloj HA vs aplicación:** marca futura → antigüedad 0 con aviso; documentado.
  - **Plantillas que no refrescan la marca:** se detectaría como `STALE`; es el comportamiento
    deseado (sensor congelado) y se verifica con fixtures.
  - **Confusión de zonas en el cambio de hora:** `Instant` en dominio y pruebas de invierno y
    verano en presentación (CA-18).
- **Impacto en seguridad:** sin secretos en marcas temporales; los errores de timestamp no
  exponen datos internos (REQ-113).
- **Impacto en operación (QNAP 8 GB):** cálculo trivial con `Clock`; sin estado ni caché
  (REQ-102, REQ-108).
- **Impacto en pruebas:** unitarias de negocio con reloj fijo (`Clock.fixed`) y fixtures:
  antigüedad 60 s → actualizado; 61 s → `STALE`; sin marca/ilegible → `UNAVAILABLE`;
  escenarios de CA-9 (a)…(h); dispersión y marcas desalineadas (CA-11); en presentación,
  formato `Europe/Madrid` en invierno y verano (CA-18). Sin HA real.

## Implementación y verificación

- **Áreas implicadas (cuando exista build):** `data.mapper`/`data.model` (marcas crudas),
  `business.rule` (frescura y política de estados), `business.service`/`business.model`
  (estado global, dispersión, marca de generación), `presentation.mapper`/`presentation.http`
  (formato `Europe/Madrid`, códigos 200/503, cabeceras).
- **Estado hoy: NO EJECUTADO.** No hay proyecto Gradle, ni código, ni pruebas; **no se ha
  consultado HA**; la semántica de `last_updated` en HA 2026.12.2 no está verificada (S-11).
- **Verificación exigida cuando exista build:** pruebas unitarias de negocio con reloj
  inyectado (frontera 60/61 s, fail-closed, estados globales, precondiciones de derivadas) y
  de presentación (formato `Europe/Madrid` con offset de invierno y verano, 200 vs 503,
  `Cache-Control: no-store`); evidencia: salida real de `./gradlew test`.
- **Spike pendiente (solo lectura, con autorización):** confirmar qué campos temporales
  devuelve HA 2026.12.2 y si `last_updated` se actualiza con valores constantes.

## Revisión futura

Se reabrirá este ADR, con aprobación humana y ADR nuevo cuando proceda, si:

- el spike demuestra que `last_updated` no tiene la semántica esperada (se valoraría
  `last_changed` u otro campo verificado);
- cambia D-03 (umbral), D-04 (timestamps) o D-07 (política de estados);
- se incorpora tiempo real o caché (hoy prohibida);
- se decide exponer `last_changed` como campo obligatorio del contrato o se cambia el formato
  de marcas (fase 2b);
- HA cambia los campos temporales de su API REST.
