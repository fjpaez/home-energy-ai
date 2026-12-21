# US-001 — Consulta del estado energético actual

> **Alias de la petición:** HEA-001.
> **Naturaleza del documento:** requisitos elaborados **a partir del snapshot documentado de
> Home Assistant de 2026-12-18** (`docs/ha-entities.md`, `entities.yaml`) y **actualizados el
> 2026-12-21 con las decisiones aprobadas por el usuario** (ver «Decisiones aprobadas»).
> **No se ha realizado ninguna consulta en vivo a Home Assistant** para redactarlo, no se ha
> ejecutado ninguna herramienta MCP y no se ha ejecutado ninguna prueba. Los valores numéricos
> citados del snapshot son ilustrativos; los valores marcados como **«sintéticos»** no proceden
> del snapshot.
> **Estado: Lista para diseño — G1 SUPERADA (2026-12-21).** La política de respuesta parcial
> frente a error total (Q-4b) quedó decidida por el usuario (**D-07**) y CA-9 es verificable. No
> queda ningún bloqueo de G1; solo **dependencias diferidas a `/design`**. Ver «Evaluación formal
> de G1».
>
> **Honestidad de estado:** este documento contiene **requisitos**, no implementación. **No hay
> código, ni proyecto Gradle, ni build, ni pruebas ejecutadas, ni diseño/ADR aprobado todavía**;
> `/design` es el siguiente paso y G2 aún no se ha superado.

- **Requisito(s):** REQ-001 … REQ-013 (funcionales), REQ-101 … REQ-113 (no funcionales)
- **Prioridad:** Must
- **Estado:** **Lista para diseño** (G1 SUPERADA 2026-12-21; sin código, build ni pruebas ejecutadas)
- **Fecha:** 2026-12-21 (actualización con decisiones aprobadas; **cierre de Q-4b con D-07 y
  reevaluación de G1: 2026-12-21**)
- **Fuente de energía / periodo (si aplica):** **Estado instantáneo (potencia, W)** tomado de
  **sensores existentes de Home Assistant** (D-06): producción = **salida AC del inversor**
  (`Inversor Potencia activa`, W, D-01); consumo = `house_consumption_power` (W); importación =
  `Energia actual importada` (kW); exportación = `Energia actual exportada` (kW); autoconsumo =
  `Autoconsumo actual` (kW). Se apoya en la capa de plantillas `Energia *` (sistema B,
  `docs/ha-entities.md` §2) y en medidas de dispositivo, contrastadas con el medidor. **No se usan
  totales del sistema A** (`Inversor Rendimiento total`, `Medidor de energía Consumo`,
  `Energia total exportada`, `house_consumption_energy_total`) ni agregados diarios/mensuales de
  ningún sistema. Motivo: A y B no son comparables (distinto punto de inicio) y esta historia no
  trata energía acumulada sino potencia instantánea.
- **¿Escribe en Home Assistant?** **No.** Solo lectura mediante **GET a la API REST de HA**
  (REQ-011, DT-2). No requiere autorización de mutación. Tampoco se modifica HA en esta historia
  (DT-5).

---

## Historia

Como **habitante de la vivienda** (o responsable de su gestión energética), quiero **obtener
en una sola consulta el estado energético instantáneo de la casa —producción fotovoltaica,
consumo de la vivienda, potencia importada de la red, potencia exportada a la red y
autoconsumo— expresado con signos y unidades normalizados**, para **saber en cada momento de
dónde sale y a dónde va la electricidad, y poder construir sobre ese dato informes, avisos o
automatizaciones futuras sin reinterpretar las convenciones contradictorias de Home
Assistant**.

---

## Decisiones aprobadas (2026-12-21)

> Registradas por `product-owner` a partir de la respuesta del **usuario** del 2026-12-21.
> Decisor: **usuario**. No se ha supuesto ninguna otra decisión; lo que sigue pendiente figura
> en «Preguntas abiertas» con su clasificación.

### Respuestas a las preguntas críticas

| ID | Pregunta | Decisión aprobada | Preguntas que cierra | REQ / CA afectados |
|---|---|---|---|---|
| **D-01** | Q-1 — ¿Qué es «producción fotovoltaica»? | Producción FV = **salida AC del inversor**, entidad `Inversor Potencia activa` (W). `Produccion actual placas` (kW, plantilla; posible DC) e `inverter_pv_power` / `Inversor Potencia de entrada` (W, DC) pasan a alternates/contrastes, **no** fuentes primarias. | Q-1 | REQ-001, REQ-002, REQ-006, REQ-012; CA-1, CA-3, CA-7, CA-19; inventario §5.1 |
| **D-02** | Q-2 — ¿Quién consume y cómo se expone? | **API privada accesible únicamente desde LAN**, sin exposición remota. El mecanismo concreto de autenticación/transporte queda a ADR de `/design` (Q-2 **Diferida** en su parte de mecanismo). | Q-2 (exposición) | REQ-103, REQ-104, REQ-109; CA-21, CA-23, CA-25 |
| **D-03** | Q-4a — Antigüedad máxima aceptable | **60 segundos** por magnitud. | Q-4a | REQ-010; CA-10 |
| **D-04** | Q-5 — Semántica de la marca temporal | **Utilizar timestamps reales de Home Assistant** (`last_changed` / `last_updated`) por entidad, obtenidos vía API REST. | Q-5, Q-13 | REQ-010, REQ-107; CA-10, CA-11, CA-18 |
| **D-05** | Q-6 — Tolerancia del balance instantáneo | **`max(50 W, 2 % del consumo)`**. Ejemplo: consumo 5 300 W → `max(50, 106) = 106 W`. | Q-6 | REQ-006; CA-6, CA-7 |
| **D-06** | Q-8 — ¿Plantilla de HA o cálculo propio? | **Utilizar los sensores existentes de Home Assistant**; sin cálculo propio como fuente primaria. Implica usar la plantilla existente `Autoconsumo actual` para el autoconsumo. | Q-8, Q-11 | REQ-001, REQ-002, REQ-007, REQ-012; CA-1, CA-12; inventario §5.1 |
| **D-07** | Q-4b — Política de respuesta parcial vs error total | **Política obligatoria de estados globales**: (1) **HTTP 200 + `OK`** cuando todas las mediciones están disponibles y actualizadas; (2) **HTTP 200 + `PARTIAL`** cuando hay al menos una medición válida y alguna `UNAVAILABLE` o `STALE`; (3) **HTTP 503 + `UNAVAILABLE`** cuando HA es inaccesible o ninguna medición resulta utilizable. **`STALE`** = antigüedad superior a **60 s**; **`UNAVAILABLE`** = sensor ausente, `unknown` o `unavailable`. Los valores `STALE` y `UNAVAILABLE` se representan como **`null`**; **prohibido sustituirlos por `0`**; **no se calculan métricas derivadas** (balance, neto) cuando faltan las mediciones necesarias; **no se usan mediciones obsoletas** para calcular balances energéticos. | Q-4b | REQ-001, REQ-006, REQ-009, REQ-010, REQ-105; CA-6, CA-7, CA-8, CA-9, CA-10, CA-22 |

> **Q-4b queda RESUELTA** por D-07 (decisión del usuario, 2026-12-21). La política es **uniforme**
> para `unavailable`/`unknown`/ausente/404 y para `STALE`: nunca se produce un error total por la
> falta de *algunas* mediciones; el error total (503) se reserva a la indisponibilidad de HA o a
> que **ninguna** medición sea utilizable. Ver REQ-009 y CA-9.

### Decisiones técnicas aprobadas

| ID | Decisión | Impacto en requisitos |
|---|---|---|
| **DT-1** | OpenCode utiliza MCP para desarrollo y diagnóstico; **el MCP no forma parte de la aplicación**. | REQ-011, REQ-103; CA-13 |
| **DT-2** | Spring Boot utilizará la **API REST de Home Assistant** (no MCP) para leer el estado. | REQ-010, REQ-011, REQ-104, REQ-105, REQ-110, REQ-112; CA-13, CA-22, CA-23, CA-26; sustituye la dependencia MCP (Q-12 obsoleta) |
| **DT-3** | **No** se incorpora Spring AI en HEA-001. | REQ-103, REQ-106, REQ-113; CA-13, CA-21; S-8 |
| **DT-4** | **No** se incorpora persistencia en HEA-001. | REQ-102, REQ-104, REQ-108, REQ-112; CA-17, CA-24; cierra Q-17 |
| **DT-5** | **No** se modifica Home Assistant. | REQ-011; CA-13 |
| **DT-6** | **No** se despliega ni se publica nada. | REQ-103; CA-23; puerta G7 humana |

---

## Contexto y valor

### Problema

Home Assistant ya mide los flujos energéticos de la vivienda, pero los expone de forma que no
es directamente consumible por un sistema propio:

- **Tres convenciones de signo mezcladas** (`docs/ha-entities.md` §6): `Energia actual
  importada` es positiva al importar; `Consumo actual red` es su espejo negativo;
  `Medidor de energía Potencia activa` usa orientación "generador" (importar = negativo).
- **Varias entidades para el mismo flujo con redondeos distintos** (§7): `Autoconsumo actual`
  0,36 kW, `Potencia de salida` 0,36 kW, `Produccion actual placas` 0,37 kW; y la producción
  AC del inversor (`Inversor Potencia activa`) es una entidad distinta de la plantilla
  `Produccion actual placas` (D-01).
- **Dos contabilidades no comparables** (§2): usar por error un total del sistema A como si
  fuera un valor instantáneo, o mezclar A y B, produce cifras falsas.
- **Nombres exactos frágiles** (§8): acentos inconsistentes (`Energia` ×30 sin tilde frente a
  `Energía` ×6), comas y caracteres fullwidth (`Smart plug--Wi-Fi、BLE`). Además, el snapshot
  **no contiene `entity_id`** (§1, §10): los nombres de `entities.yaml` son `friendly_name` y el
  repositorio no tiene los `entity_id` reales, que la API REST necesita como clave de consulta
  (§5.4, D-5).
- **No hay garantía de actualización simultánea** de los sensores: son integraciones distintas
  (medidor, inversor, plantillas) con cadencias distintas. Tratarlos como una foto simultánea
  es una suposición, no un hecho; por eso se usan los timestamps reales de HA (D-04).

### Valor esperado

- Una única fuente de verdad normalizada (`import ≥ 0`, `export ≥ 0`, `net = import −
  export`, potencias en W) reutilizable por cualquier funcionalidad posterior.
- Eliminación de la clase de error "se usó el signo crudo" y "se mezcló A con B" antes de que
  exista código que los propague.
- Base para una futura API REST que devuelva el estado energético actual (esta historia fija
  **qué** debe devolver y **con qué garantías**, no cómo se implementa).

### Alcance incluido

1. Las **cinco magnitudes instantáneas** de potencia: producción fotovoltaica (AC del
   inversor), consumo de la vivienda, importación de red, exportación a red y autoconsumo.
2. Normalización de **signos** y **unidades** de esas cinco magnitudes.
3. Comportamiento declarado ante entidad **`unavailable` / `unknown` / ausente / obsoleta**.
4. Tratamiento explícito de la **no simultaneidad** de las lecturas (marca temporal real por
   magnitud y política de frescura de 60 s).
5. **Trazabilidad de la fuente**: qué entidad exacta de HA alimenta cada magnitud.
6. Garantía de que la funcionalidad es de **solo lectura** sobre HA.
7. Lectura del estado de HA mediante **GET a la API REST** (DT-2), sin MCP ni LLM en la
   aplicación (DT-1, DT-3).
8. **Seguridad de la API entrante y del cliente REST** (REQ-103, REQ-104, REQ-109…REQ-113):
   autenticación de la API, cliente solo GET con allowlist, gestión del token de HA,
   minimización de lecturas y errores/Actuator sin fugas.

### Alcance excluido (explícito)

| Excluido | Motivo |
|---|---|
| Agregados históricos diarios/mensuales/anuales | Requieren fijar periodo y fuente A/B; historia distinta (`docs/ha-entities.md` §2, §11) |
| Totales de por vida (sistema A) | No son instantáneos y no son comparables con B |
| Costes, tarifas, precios, compensación de excedentes | Dependen de `input_number` (no escribibles vía MCP) y de fórmulas tarifarias no definidas |
| Cualquier **escritura** en Home Assistant (encender/apagar, scripts, `number`, `input_number`) | Regla 11 del harness; DT-5; además no hay servicio genérico (§1) |
| Uso del **MCP de Home Assistant dentro de la aplicación** | DT-1: MCP solo para desarrollo/diagnóstico con OpenCode; la aplicación usa la API REST (DT-2) |
| Control de climatización / aire acondicionado (18 `switch`, 2 `script`) | Sin entidad `climate` ni consigna de temperatura (§1, `entities.yaml` `canonical.ac`) |
| Otros sensores del hogar (calidad de aire, growbox, clima interior, enchufes individuales, medias de fase, batería) | Fuera del objetivo; el snapshot contiene 361 entidades y no se deben volcar (§10) |
| Persistencia / histórico propio | **Excluido por decisión aprobada** (DT-4; cierra Q-17) |
| Predicción, optimización, recomendaciones, uso de LLM / Spring AI | No necesario para devolver el estado actual; **no se incorpora Spring AI en HEA-001** (DT-3) |
| Multivivienda / multiinstalación | Supuesto S-1 (una sola vivienda); a confirmar (Q-15, Diferida) |
| Despliegue o publicación | DT-6: no se despliega ni se publica nada; requiere autorización humana explícita (G7) |

### Enlaces

- `docs/ha-entities.md` §1 (superficie MCP), §2 (dos contabilidades), §5 (unidades y
  `device_class` incorrectos), §6 (signos), §7 (posibles fuentes compartidas), §8 (higiene de
  nombres), §10 (inventario), §11 (decisiones recomendadas).
- `entities.yaml` → `canonical.solar`, `canonical.grid`, `canonical.house`,
  `canonical.self_consumption`, `sign_convention`, `unit_canonical`, `exclude`, `gaps`.
- `docs/sdlc/quality-gates.md` (G1/DoR), `docs/architecture/system-context.md` (límites),
  `docs/adr/ADR-0002-linea-base-stack.md` (stack y restricciones).

---

## Requisitos funcionales

> Numeración: `REQ-001…REQ-099` funcionales; `REQ-100+` no funcionales.

| ID | Requisito | Verificación |
|---|---|---|
| **REQ-001** | La funcionalidad debe devolver, para la vivienda, el **estado energético instantáneo** con estas cinco magnitudes de **potencia**: (a) producción fotovoltaica, entendida como **salida AC del inversor** (`Inversor Potencia activa`, W) (D-01); (b) consumo de la vivienda (`house_consumption_power`, W); (c) potencia importada de la red (`Energia actual importada`, kW); (d) potencia exportada a la red (`Energia actual exportada`, kW); (e) autoconsumo (`Autoconsumo actual`, kW) (D-06). Si alguna de las cinco no está disponible o está obsoleta, se aplica la política de REQ-009/D-07: esa magnitud toma `null` y el estado global pasa a `PARTIAL` (o a `UNAVAILABLE` con HTTP 503 si ninguna resulta utilizable); la respuesta nunca omite la existencia de la magnitud ni la sustituye por otra entidad. | CA-1, CA-9 |
| **REQ-002** | Cada magnitud debe devolverse con **valor numérico + unidad canónica `W` + unidad de origen reportada por HA + resolución declarada por magnitud**. La resolución de origen **no está documentada en `entities.yaml` para los sensores en W** (solo declara la unidad `W`): para producción (`Inversor Potencia activa`) y consumo (`house_consumption_power`) se adopta como **hipótesis de trabajo [H] 1 W** (valores publicados como enteros en W), a confirmar en diseño (S-12). Para importación, exportación y autoconsumo (plantillas en `kW`) la resolución observada en los valores del snapshot es de dos decimales = 0,01 kW = **10 W**, también a confirmar en diseño. La conversión de kW a W debe ser explícita y reversible dentro de la resolución declarada. La respuesta **no debe aparentar precisión que el origen no tiene**. Formato numérico exacto (Q-3, Diferida): valor por defecto explícito W como número entero. | CA-1, CA-3 |
| **REQ-003** | Las magnitudes de red deben normalizarse a **`import ≥ 0` y `export ≥ 0`**; el valor neto, si se expone, debe ser **`net = import − export`**. Ningún valor normalizado puede ser negativo. Importación y exportación se toman de `Energia actual importada` / `Energia actual exportada` (ya positivas); el medidor firmado (`Medidor de energía Potencia activa`) se usa solo como contraste. **`net` es una métrica derivada (D-07):** si importación o exportación es `null` (`UNAVAILABLE`/`STALE`), `net` **no se calcula** —se expone como `null` u omitido— y nunca se obtiene sustituyendo por `0` ni usando una lectura obsoleta. | CA-4, CA-5, CA-9 |
| **REQ-004** | Producción y autoconsumo deben entregarse **no negativos**; un valor negativo en el origen debe tratarse como **anomalía declarada**: nunca se propaga el negativo y nunca se devuelve 0 sin declarar la anomalía. La opción de presentación concreta (marcar anomalía y devolver valor, recortar a 0 con aviso, o error) está pendiente de Q-10 (Diferida); el mínimo anterior es el comportamiento verificable en HEA-001. | CA-19 |
| **REQ-005** | Cada magnitud debe mapearse a **entidades de `entities.yaml` citadas literalmente** (acentos, comas, `、` fullwidth incluidos). Prohibido inventar nombres, normalizarlos o derivar `entity_id` a partir del nombre. El paso de `friendly_name` exacto a `entity_id` (clave de consulta de la API REST) debe hacerse mediante un mapeo explícito resuelto contra la API REST o la UI de HA; **el repositorio no contiene `entity_id` reales**. | CA-2, CA-15, CA-16 |
| **REQ-006** | La respuesta debe permitir **verificar el balance instantáneo** con tolerancia **`max(50 W, 2 % del consumo de la vivienda)`** (D-05): `import + autoconsumo ≈ consumo vivienda` y `producción − export ≈ autoconsumo`. Ejemplo: consumo 5 300 W → tolerancia `max(50, 106) = 106 W`. La respuesta debe indicar si el balance es coherente o no; qué hacer cuando no cuadra está pendiente de Q-9 (Diferida). **Precondición de datos por balance (D-07):** el **balance de importación** (`import + autoconsumo ≈ consumo`) exige **importación + autoconsumo + consumo** disponibles y frescos (antigüedad ≤ 60 s); el **balance de producción** (`producción − export ≈ autoconsumo`) exige **producción + exportación + autoconsumo** disponibles y frescos. Si falta o está `STALE` alguna entrada necesaria, **ese balance no se evalúa** (se omite o se declara **no evaluable**, nunca «coherente» ni valor calculado con `null`/`STALE`); **prohibido** sustituir por `0` o usar una lectura obsoleta. La tolerancia `max(50 W, 2 % del consumo)` no cambia. El tratamiento de un balance **no coherente** sigue diferido en Q-9 y no se reinventa aquí. | CA-6, CA-7, CA-9 |
| **REQ-007** | Debe quedar garantizado que el estado instantáneo **no mezcla sistemas A y B** y **no usa energía acumulada** como si fuera potencia. | CA-12, CA-14 |
| **REQ-008** | La funcionalidad debe **distinguir potencia instantánea (W) de energía acumulada (kWh)**; en esta historia no se devuelve ninguna magnitud en kWh. | CA-14 |
| **REQ-009** | **Política de disponibilidad y respuesta parcial (D-07, cierra Q-4b).** La respuesta tiene **un estado global** y un **código HTTP** fijados: (1) **HTTP 200 + `OK`** cuando **todas** las mediciones están disponibles y actualizadas; (2) **HTTP 200 + `PARTIAL`** cuando hay **al menos una medición válida** y **alguna** medición `UNAVAILABLE` o `STALE`; (3) **HTTP 503 + `UNAVAILABLE`** cuando Home Assistant es inaccesible o **ninguna** medición resulta utilizable. Definiciones: **`STALE`** = antigüedad superior a **60 s** (REQ-010, D-03); **`UNAVAILABLE`** = sensor **ausente**, en estado `unknown` o `unavailable` (incluye 404 de la API REST y estado ilegible). **Representación:** los valores `STALE` y `UNAVAILABLE` se devuelven como **`null`** en el campo de la magnitud, con su estado y su motivo. **Prohibiciones:** devolver un valor numérico inventado, inferido, de otra entidad, o un **`0` silencioso** que sustituya un valor desconocido; **calcular métricas derivadas** (balance, neto u otras) cuando falten las mediciones necesarias; **usar mediciones obsoletas** (`STALE`) para calcular balances energéticos. **Distinción obligatoria:** el **401/403 de la API REST de HA** (credencial del cliente hacia HA ausente/inválida/sin permisos) **no** es un rechazo de la petición entrante de nuestro consumidor —eso es REQ-109/CA-25— sino un **fallo de HA ascendente**: se trata como **HA no accesible → HTTP 503 + `UNAVAILABLE`**, sin filtrar URL, token ni credenciales. **Fail-closed de frescura:** si no puede determinarse la antigüedad de una magnitud (sin marca temporal o marca ilegible), esa magnitud queda **`UNAVAILABLE` con valor `null`** (nunca `OK`). **Alcance:** los estados `OK`/`PARTIAL`/`UNAVAILABLE` dependen solo de **disponibilidad y frescura**; el tratamiento de anomalías negativas (REQ-004/CA-19, Q-10 diferida) y del balance no coherente (REQ-006/CA-6/CA-7, Q-9 diferida) no se redefine aquí y no contradice esta tabla. | CA-8, CA-9, CA-10, CA-22, CA-25 |
| **REQ-010** | Cada magnitud debe acompañarse de su **marca temporal real de origen de Home Assistant** (`last_changed` / `last_updated`) obtenida por la API REST, por magnitud, y de una **política de frescura**: un valor con antigüedad superior a **60 s** (D-03) se marca como **obsoleto (`STALE`)**, su valor se devuelve como **`null`** (REQ-009) y no se presenta como actual ni se usa para balances; si la respuesta de HA no aportara marca temporal o esta fuera ilegible, la magnitud queda **`UNAVAILABLE` con valor `null`** (*fail-closed*, REQ-009) y se declara el motivo en lugar de asumir frescura o simultaneidad. Los campos temporales exactos que expone la API REST en HA 2026.12.2 se confirman en diseño (no verificado en este repo). **La elección entre `last_changed` y `last_updated` es dependencia de diseño (ADR de `/design`)** y afecta a la detección de `STALE`: con `last_changed`, un valor constante legítimo (p. ej. exportación `0.00` de noche, L-1/L-2) podría superar 60 s y quedar `STALE` (200 `PARTIAL`, balance no evaluable). No se decide el campo en requisitos (ver R-15). | CA-10, CA-11, CA-18 |
| **REQ-011** | La funcionalidad es de **solo lectura** y se apoya exclusivamente en **GET a la API REST de Home Assistant** (DT-2): prohibido POST/PUT/DELETE, llamadas a servicios (`/api/services/*`), escritura de estados y cualquier modificación de HA (DT-5). La aplicación **no usa el MCP de HA ni un LLM/Spring AI** (DT-1, DT-3). Debe ser imposible que un fallo lógico provoque una escritura. | CA-13 |
| **REQ-012** | La respuesta debe ser **trazable**: para cada magnitud debe identificarse la entidad exacta de HA que la alimenta (nombre exacto de `entities.yaml` y, cuando se conozca, su `entity_id`), de modo que una auditoría pueda reproducir la lectura. | CA-1, CA-12 |
| **REQ-013** | La funcionalidad debe **limitar las entidades que consume** a las **cinco primarias** del inventario y, opcionalmente, a los contrastes declarados en él; no debe depender de volcar el catálogo completo de 361 entidades. Con REST, la consulta se hará por `entity_id` siempre que sea posible; si la resolución del mapeo exige una lectura completa de `/api/states`, será una decisión de diseño con control de privacidad (REQ-104). | CA-12, CA-17 |

---

## Requisitos no funcionales

| ID | Área | Requisito | Verificación |
|---|---|---|---|
| **REQ-101** | Rendimiento | Una consulta del estado actual debe completarse dentro de un presupuesto de latencia objetivo de **p95 ≤ 2 s en red local** (valor **provisional** del borrador; Q-14 Diferida, no confirmada por el usuario) sin degradar HA. | CA-20 |
| **REQ-102** | Recursos | La funcionalidad debe operar dentro de los recursos del **QNAP TS-251+ con 8 GB de RAM**; el consumo de memoria del servicio debe tener un límite explícito decidido en diseño y no crecer con el número de consultas (sin acumulación de estado en memoria) y sin persistencia (DT-4). | CA-17, CA-20, CA-24 |
| **REQ-103** | Seguridad | La API debe ser **privada y accesible únicamente desde la LAN** (D-02), sin exposición remota (sin port forwarding, proxy público ni túnel). Todo acceso debe estar **autenticado** y el transporte protegido (HTTPS); el **mecanismo concreto** (credencial de la API entrante, gestión de TLS, usuarios/roles) se fija en ADR de `/design`. El token de larga duración de la API REST de HA y cualquier credencial **nunca** deben aparecer en respuestas, logs ni documentos versionados. La funcionalidad no ofrece ningún camino de escritura hacia HA y no incorpora Spring AI ni persistencia (DT-3, DT-4). Se detalla en REQ-109 (autenticación de la API entrante), REQ-110 (cliente REST solo GET con allowlist), REQ-111 (token REST de HA), REQ-112 (minimización) y REQ-113 (errores/Actuator). | CA-13, CA-21, CA-23, CA-25, CA-26 |
| **REQ-104** | Privacidad | Deben leerse **solo** las entidades necesarias para las cinco magnitudes y, si se usan, sus contrastes declarados. Con REST se evitará volcar las 361 entidades consultando por `entity_id`; si resolver el mapeo `friendly_name` → `entity_id` exige leer `/api/states` completo, será una decisión de diseño con control de privacidad (no registrar ni persistir los valores leídos; usar solo nombres/identificadores para el mapeo). No deben persistirse valores del hogar ni registrarse más allá de lo imprescindible para diagnosticar. Se concreta en REQ-112. | CA-12, CA-21, CA-24, CA-26 |
| **REQ-105** | Fiabilidad | **Fallo de Home Assistant ascendente (D-07, cierra Q-4b).** Si la API REST de HA **no responde**, devuelve **HTTP 5xx**, **timeout**, **respuesta ilegible** o **401/403** (credencial del cliente hacia HA inválida o sin permisos), la funcionalidad debe devolver **HTTP 503 + estado `UNAVAILABLE`**, controlado y **tipado**, con el **motivo** de la indisponibilidad. El cuerpo del error **no** contiene URL internas, token, credenciales, stacktrace ni nombres de clases internas (REQ-113). **Prohibido:** devolver **200** cuando no hay ninguna medición utilizable, devolver **ceros**, devolver una **lectura anterior** presentada como actual (no hay persistencia, DT-4) o inventar/inferir valores. Si HA responde y **alguna** medición es utilizable, no se aplica este requisito sino la respuesta parcial de REQ-009 (`200 + PARTIAL`). | CA-9, CA-22, CA-25 |
| **REQ-106** | Observabilidad | Debe registrarse, por consulta, al menos: magnitud, entidad de origen, resultado (OK / no disponible / obsoleto), duración y causa de error, **sin secretos ni credenciales** (token de HA incluido) y sin volcar el estado completo del hogar. | CA-21 |
| **REQ-107** | Tiempo | Todas las marcas temporales expuestas (procedentes de los timestamps reales de HA, en el formato que exponga la API REST) y cualquier noción de "ahora" deben expresarse en zona **`Europe/Madrid`**, con el offset correcto en horario de verano e invierno. | CA-18 |
| **REQ-108** | Operación | La funcionalidad debe ser **idempotente, de solo lectura y sin estado persistente**: consultas repetidas con el mismo estado de HA producen la misma salida (salvo marcas temporales de lectura), no alteran HA y no guardan histórico ni caché persistente entre consultas (DT-4). **Sin caché de respuestas:** las respuestas (200 `OK`/`PARTIAL` y 503 `UNAVAILABLE`) no deben ser almacenables en caché; la respuesta debe impedirlo (`Cache-Control: no-store` o equivalente a fijar en contrato/ADR) y ninguna caché intermedia puede presentar un valor `STALE` como actual. | CA-17, CA-24 |
| **REQ-109** | Seguridad — autenticación de la API entrante | Toda petición a la API de estado energético debe presentar una **credencial válida**; una petición sin credencial, con credencial inválida o caducada debe rechazarse con **401/403 sin devolver datos** (ni valores, ni entidades, ni trazas). **La autenticación se comprueba antes de consultar Home Assistant:** una petición rechazada no debe emitir **ninguna** petición a HA. Con credencial entrante válida y HA caído, la respuesta es **503 + `UNAVAILABLE`** (REQ-105), nunca 401/403. El transporte debe ir cifrado (TLS/HTTPS). El **mecanismo concreto** (tipo de credencial, TLS, terminación en proxy, usuarios/roles) lo elige el ADR de `/design`; este requisito no lo fija. | CA-25, CA-23, CA-22 |
| **REQ-110** | Seguridad — cliente REST de HA solo GET con allowlist | El cliente de la API REST de HA solo puede emitir **GET** sobre una **allowlist de rutas** (lectura de estado por `entity_id`); prohibidos POST/PUT/DELETE/PATCH, `/api/services/*`, cualquier URL construida dinámicamente a partir de nombres de entidad (la URL se forma solo con el `entity_id` del mapeo explícito) y el seguimiento de redirects (3xx no se siguen). Debe existir una prueba que falle ante cualquier petición no permitida. | CA-13, CA-26 |
| **REQ-111** | Seguridad — token REST de HA | El token de larga duración de la API REST de HA se obtiene de **entorno/gestor de secretos**, **nunca** del repositorio, y nunca aparece en respuestas, logs ni mensajes de error. Debe existir procedimiento documentado de **rotación/revocación**. Se recomienda usuario de HA dedicado **no administrador** si HA lo permite (decisión de diseño/operación, no de requisitos). | CA-21 |
| **REQ-112** | Privacidad — minimización de lecturas | El mapeo `friendly_name` → `entity_id` debe estar **configurado o resuelto fuera de la ruta de cada petición** (no se resuelve consultando HA en cada consulta). Está **prohibido** `GET /api/states` completo en cada consulta y prohibido cualquier fallback a esa lectura cuando falle la consulta por `entity_id`. No se persisten ni se registran estados completos del hogar. **Tampoco se cachean respuestas entre peticiones** (REQ-108) ni se admite que una caché intermedia reutilice una respuesta para presentar un valor `STALE` como actual (REQ-108, CA-24). | CA-12, CA-24, CA-26 |
| **REQ-113** | Seguridad — errores y Actuator | Las respuestas de error (incluido el **503 `UNAVAILABLE`** y el rechazo **401/403** de la API entrante) deben ser **tipadas** y no contener URL internas, token, credenciales, stacktrace, nombres de clases internas, **causa interna detallada ni un listado de las entidades del inventario** (evitar enumeración). No debe existir Actuator público; si se expone un endpoint de salud, debe ser **solo interno** y protegido con autenticación (decisión de implementación en `/design`). | CA-21, CA-22, CA-23, CA-25 |

> **Numeración:** REQ-109…REQ-113 se añaden como requisitos **no funcionales independientes**
> (convención `REQ-100+` = NFR) para que cada control de seguridad sea verificable y trazable
> por separado. REQ-103 y REQ-104 se mantienen como requisitos marco y remiten a ellos; no se
> renumera nada. Ninguno de estos requisitos decide el mecanismo concreto de autenticación/TLS:
> eso sigue correspondiendo al ADR de `/design`.

---

## Inventario de sensores necesarios

> Nombres **literales** de `entities.yaml` (snapshot 2026-12-18). La columna «origen» distingue
> medida de dispositivo/integración frente a valor derivado (plantilla de HA o cálculo).
> La clasificación de origen se apoya en `docs/ha-entities.md` §10, que agrupa varias de estas
> entidades bajo «Energía — capa de plantillas española».

### 5.1 Magnitudes requeridas (fuente primaria decidida el 2026-12-21)

> La producción primaria es la **salida AC del inversor** (D-01). `Produccion actual placas` e
> `inverter_pv_power` dejan de ser fuentes primarias y pasan a alternates/contrastes. Las cinco
> magnitudes usan **sensores existentes de HA** (D-06), sin cálculo propio como fuente primaria.
> La «resolución» es la del origen; convertir kW→W no aumenta la precisión. **`entities.yaml`
> solo declara la unidad (`W` o `kW`), no la resolución**: la resolución en W es una hipótesis
> de trabajo [H] a confirmar en diseño (S-12).

| # | Magnitud | Entidad primaria (exacta) | Alternates / contrastes (no primarias) | Unidad HA | Unidad canónica | Resolución origen | Origen | Notas / avisos |
|---|---|---|---|---|---|---|---|---|
| 1 | Producción fotovoltaica instantánea | `Inversor Potencia activa` | `Produccion actual placas` (kW, plantilla; posible DC), `inverter_pv_power` (W, DC), `Inversor Potencia de entrada` (W, DC) | W | W | **No documentada** en `entities.yaml` (solo unidad `W`); hipótesis [H] **1 W** (S-12) | **Medida de integración (inversor)** — salida AC | D-01 (Q-1): producción = AC del inversor. El snapshot **no documenta el valor numérico** de `Inversor Potencia activa` ni su resolución; los fixtures que la usan son **sintéticos** y se declaran como tales. `Produccion actual placas` 0,37 kW frente a `Autoconsumo actual`/`Potencia de salida` 0,36 kW queda como **contraste histórico de redondeo**, no como fuente. |
| 2 | Consumo eléctrico instantáneo de la vivienda | `house_consumption_power` | `Consumo actual casa` (kW) | W | W | **No documentada** en `entities.yaml` (solo unidad `W`); hipótesis [H] **1 W** (S-12) | **Derivado** (plantilla `house_*`, sensor existente de HA) | D-06 (Q-8): se usa el sensor existente, no se recalcula. §2: cuadra en el snapshot (`4,94 + 0,36 = 5,30 kW`). |
| 3 | Potencia importada de la red | `Energia actual importada` | Contraste: `Medidor de energía Potencia activa` (W, firmado, importar = negativo); `Consumo actual red` (neto con signo, **no usar en crudo**) | kW | W | **10 W** (0,01 kW) — inferida de los valores del snapshot (2 decimales); a confirmar en diseño (S-12) | **Derivado** (plantilla `Energia *`, sensor existente de HA) | D-06. Positiva al importar. |
| 4 | Potencia exportada a la red | `Energia actual exportada` | Contraste: `Medidor de energía Potencia activa` (W, firmado) | kW | W | **10 W** (0,01 kW) — inferida de los valores del snapshot (2 decimales); a confirmar en diseño (S-12) | **Derivado** (plantilla `Energia *`, sensor existente de HA) | D-06. Positiva al exportar; 0,00 kW en el snapshot. |
| 5 | Autoconsumo instantáneo | `Autoconsumo actual` | `Potencia de salida` (kW) | kW | W | **10 W** (0,01 kW) — inferida de los valores del snapshot (2 decimales); a confirmar en diseño (S-12) | **Derivado** (plantilla `Energia *`, sensor existente de HA) | D-06 (Q-8) → **cierra Q-11**: se usa la plantilla existente `Autoconsumo actual`; **no** se recalcula (`producción − exportación`, `min(producción, consumo)`) como fuente primaria. |

### 5.2 Entidades de contraste (no son fuente primaria)

Sirven para **validar** la normalización y el balance. Solo pueden leerse si están declaradas en
este inventario y **nunca** alimentan las cinco magnitudes.

| Entidad (exacta) | Unidad HA | Unidad canónica | Origen | Papel y aviso |
|---|---|---|---|---|
| `Medidor de energía Potencia activa` | W | W | **Medida de dispositivo** (medidor) | Firmada, orientación "generador": **importar = negativo** (`−4 944 W` en el snapshot). Contraste de import/export: `import = max(0, −valor)`, `export = max(0, +valor)`. |
| `Medidor de energía Corriente` | A | A | Medida de dispositivo | Firmada (`−23,17 A` en el snapshot). Solo fase A activa. |
| `Medidor de energía Tensión` | V | V | Medida de dispositivo | Sin signo problemático. |
| `Medidor de energía Frecuencia` | Hz | Hz | Medida de dispositivo | Informativa. |
| `Medidor de energía Potencia reactiva` | var | var | Medida de dispositivo | Fuera de las 5 magnitudes (reactiva). |
| `Medidor de energía Factor de potencia` | *(sin unidad)* | — | Medida de dispositivo | `−1.0` en el snapshot; `device_class` y signo **sospechosos** (§5). **No usar** para validar nada. |
| `Produccion actual placas` | kW | W | Derivado (plantilla `Energia *`) | **Antigua primaria de producción**; tras D-01 es solo contraste. Posible DC y redondeo de 10 W; **no** es la fuente primaria de producción. |
| `inverter_pv_power` | W | W | Medida de integración (inversor) | Suma de los dos strings (DC); ≈ `Inversor Potencia de entrada`. Contraste de producción DC. |
| `Inversor Potencia de entrada` | W | W | Medida de integración (inversor) | Entrada DC; alternates `inverter_input_power_with_correction`. Contraste. |
| `Consumo actual casa` | kW | W | Derivado | Alternate de consumo; resolución 10 W. |
| `Potencia de salida` | kW | W | Derivado | Alternate de autoconsumo. |
| `Consumo actual red` | kW | W | Derivado | Neto con signo invertido (importar = negativo); **prohibido consumirlo en crudo**. |

### 5.3 Entidades que **NO** son medidas válidas para esta historia

| Entidad (exacta) | Motivo | Fuente |
|---|---|---|
| `Inversor Energía calificada` | **Capacidad nominal estática** (6 000 W), no una medida; `device_class: power` incorrecto | §5, `entities.yaml` `exclude.static_config` |
| `Inversor Potencia máxima activa` | Duplica la anterior; también estática | §5, `exclude.static_config` |
| `Inversor Alarmas` | **Roto**: estado `None` (no `unknown`) | §5, `exclude.broken` |
| `Koogeek 2 Potencia` | **Roto**: 0 W con 3 959 mA en `Current Ele Koogeek 2` | §5, `exclude.broken` |
| `Q3W DLI` | Unidad mal etiquetada (integral acumulado); el DLI real es `Q3W DLI (mol/d·m²)` | §5, `exclude.broken` |
| `Fase B Current`, `Fase B Power`, `Fase B Voltage`, `Fase C Current`, `Fase C Power`, `Fase C Voltage`, `Inversor Corriente de fase B`, `Inversor Corriente de fase C`, `Inversor Tensión de fase B`, `Inversor Tensión de fase C`, `Inversor Tensión de línea B-C`, `Inversor Tensión de línea C-A` | Instalación **monofásica**: ruido a 0 | §5, `exclude.noise_phases` |
| `Energia Consumida red` | Energía acumulada neta (kWh), no potencia | `canonical.energy_balance.integrated_net_consumption` |
| `Energia Producida placas`, `solar_yield`, `solar_yield_without_correction` | Contadores heredados con **otra base temporal**; no instantáneos | `canonical.solar.production_total_legacy` |
| `Inversor Rendimiento total`, `Energia total exportada`, `Medidor de energía Consumo`, `house_consumption_energy_total`, `inverter_yield_self_use_total` | **Sistema A**: energía acumulada de por vida | §2 |
| `Energia importada integrada`, `Energia exportada integrada`, `Energia Consumida casa`, `Energia Autoconsumo` | **Sistema B**: energía integrada, no potencia | §2 |
| `battery_charge_discharge_power_with_loss`, `Carga Batería Virtual (€)` | Batería: magnitud distinta y significado no verificado (¿física o compensación de excedentes?) → fuera de alcance | `canonical.energy_balance` |
| `Estimated Production` | Estimación, no medida; no figura en el mapa canónico como primaria | §10 |
| `Energia diaria/mensual *`, `power_meter_*_daily/weekly/monthly/yearly`, `house_consumption_energy_*` | Agregados por periodo (fuera de alcance) | §2, §11 |
| `Smart plug--Wi-Fi、BLE Potencia`, `Consumo actual Estufa`, `Consumo actual Termo` | Cargas individuales; además `Estufa`/`Termo` parecen compartir fuente | §7 |
| `Fase A Current/Power/Voltage` | Solo fase A; útil como contraste de tensión/corriente, no como magnitud del balance | §5 |

### 5.4 Resolución de `entity_id` (pendiente de diseño/implementación)

- El repositorio **no contiene ningún `entity_id` real**. Los nombres de `entities.yaml` son
  `friendly_name` exactos (acentos, comas, `、` fullwidth) capturados del snapshot vía MCP, que
  **no devuelve `entity_id`**.
- La aplicación leerá la **API REST de HA** (DT-2), que consulta por `entity_id`
  (`/api/states/<entity_id>`). El paso de `friendly_name` exacto a `entity_id` se resolverá en
  diseño/implementación contra la API REST o la UI de HA; **no se deriva del nombre** (ni slug,
  ni minúsculas, ni sustitución de caracteres).
- El mapeo resultante debe ser explícito y auditable (REQ-012); no se versiona ningún
  `entity_id` inventado.
- Si resolver el mapeo exige leer `/api/states` completo (361 entidades), es una **decisión de
  diseño con control de privacidad** (REQ-104, R-14): no registrar ni persistir los valores
  leídos; usar solo nombres/identificadores para construir el mapeo.
- Dependencia registrada como **D-5**; riesgo como **R-12**.

---

## Fuente por magnitud (decidida el 2026-12-21)

| Magnitud | Fuente primaria (decidida) | Base | Qué queda para diseño (`architect`) |
|---|---|---|---|
| Producción FV | `Inversor Potencia activa` (W, AC) | D-01 / Q-1 | `entity_id` real; confirmar que el estado es numérico y su unidad en HA |
| Consumo vivienda | `house_consumption_power` (W) | D-06 / Q-8 | `entity_id` real; si se usa `Consumo actual casa` como alternate, conversión kW→W con resolución 10 W |
| Importación red | `Energia actual importada` (kW) | D-06 / Q-8 | `entity_id` real; conversión kW→W; contraste opcional con el medidor |
| Exportación red | `Energia actual exportada` (kW) | D-06 / Q-8 | Ídem |
| Autoconsumo | `Autoconsumo actual` (kW) | D-06 / Q-8 (cierra Q-11) | `entity_id` real; conversión kW→W; no recalcular como fuente primaria |

**Consecuencia para requisitos:** las cinco magnitudes se leen de **sensores existentes de HA**
(D-06); **no hay cálculo propio como fuente primaria**. La verificación del balance (REQ-006) se
hace con esos valores y la tolerancia de D-05. Las decisiones de implementación (cliente REST,
caché, reintentos, mapeo de `entity_id`, campos temporales exactos) quedan para `/design`.

---

## Convención de signos y unidades (a nivel de requisito)

1. **Signos normalizados en la capa propia** (`docs/ha-entities.md` §6, `entities.yaml`
   `sign_convention`):
   - `import ≥ 0`, `export ≥ 0`, `net = import − export`.
   - **Prohibido consumir valores negativos en crudo** de `Consumo actual red`,
     `Medidor de energía Potencia activa`, `Medidor de energía Corriente`,
     `Energia Consumida red` o `Consumo diario red`.
   - Regla de contraste obligatoria contra el medidor:
     `import = max(0, −Medidor de energía Potencia activa)` y
     `export = max(0, +Medidor de energía Potencia activa)`.
2. **Unidades** (`entities.yaml` `unit_canonical`): potencia en **W** (`power: W`). Producción
   (`Inversor Potencia activa`) y consumo (`house_consumption_power`) reportan **W**; las
   plantillas `Energia actual importada`, `Energia actual exportada` y `Autoconsumo actual`
   reportan **kW** (también `Produccion actual placas`, `Potencia de salida` y
   `Consumo actual casa`, hoy alternates/contrastes). La conversión kW↔W debe ser una operación
   explícita, documentada y probada; **convertir no aumenta la precisión**.
3. **Potencia ≠ energía**: esta historia devuelve solo W. Cualquier kWh (incluidos los
   agregados `Energia *`) queda fuera y no puede presentarse en el mismo campo.
4. **Sistemas A/B**: el estado instantáneo se apoya en la capa `Energia *` (sistema B) y en
   medidas de dispositivo; **nunca** se combinan en la misma respuesta valores del sistema A.
   Un cambio de fuente por magnitud debe documentarse y quedar en un ADR.
5. **Zona horaria**: `Europe/Madrid` para marcas temporales y para cualquier definición de
   "ahora" (`docs/sdlc/project-context.md`, skill `energy-domain`).
6. **Redondeo y resolución**: `entities.yaml` solo declara la **unidad** (`W` o `kW`), no la
   resolución. Para producción y consumo (origen en `W`) la resolución **no está verificada**:
   se adopta la hipótesis de trabajo [H] **1 W** (valores publicados como enteros en W), a
   confirmar en diseño (S-12). Para importación, exportación y autoconsumo (plantillas en `kW`)
   la resolución observada en los valores del snapshot es **0,01 kW = 10 W** (dos decimales),
   también a confirmar en diseño. La respuesta declara la resolución que aplica y no debe
   aparentar precisión que el origen no tiene. Formato exacto de salida: Q-3 **Diferida** (valor
   por defecto explícito: W entero).

---

## Criterios de aceptación

> Todos son observables y verificables con **fixtures deterministas** (nunca con HA real). Los
> valores del snapshot 2026-12-18 15:00 son ilustrativos; **los valores marcados como
> «sintéticos» no proceden del snapshot** (en particular, el snapshot no documenta el valor de
> `Inversor Potencia activa`). **26 criterios, los 26 verificables** (CA-9 desbloqueada por D-07,
> 2026-12-21). Los **estados globales** `OK` / `PARTIAL` / `UNAVAILABLE` y los **códigos HTTP**
> 200 / 503 quedan fijados aquí (REQ-009, REQ-105); los **nombres exactos de los campos** del
> cuerpo y el esquema JSON se fijan en el ADR del contrato de API en `/design`. En los criterios de
> abajo, «estado global» se refiere al campo que expone `OK`/`PARTIAL`/`UNAVAILABLE` (nombre exacto
> en `/design`), y «valor `null`» al campo numérico de la magnitud.

- [ ] **CA-1 — Cinco magnitudes presentes y bien tipadas.** Given un fixture con las cinco
  entidades primarias: `Inversor Potencia activa` = `360` W (**sintético**; el snapshot no trae
  este valor), `house_consumption_power` = `5300` W, `Energia actual importada` = `4.94` kW,
  `Energia actual exportada` = `0.00` kW, `Autoconsumo actual` = `0.36` kW When se solicita el
  estado energético actual Then la respuesta contiene **exactamente** cinco magnitudes de
  potencia, cada una con valor numérico, unidad canónica `W`, unidad de origen (`W` o `kW`),
  resolución declarada (en el fixture: **1 W** declarado para las magnitudes de origen `W` —es
  resolución del fixture, no una resolución confirmada de HA; ver S-12— y **10 W** para las de
  origen `kW`) y la entidad de HA que la alimenta; la producción se alimenta de
  `Inversor Potencia activa` y no de `Produccion actual placas` ni de `inverter_pv_power`
  (REQ-001, REQ-002, REQ-012).

- [ ] **CA-2 — Nombres exactos, sin tolerancia a variantes.** Given el mapa de entidades
  canónico When se resuelve una magnitud Then la búsqueda usa el literal exacto de
  `entities.yaml`; y Given una variante alterada (p. ej. `Producción actual placas` con tilde,
  o `Smart plug--Wi-Fi,BLE` con coma ASCII) When se intenta resolver Then **no** se resuelve y
  se reporta entidad no encontrada, sin coincidencia difusa ni corrección automática
  (REQ-005).

- [ ] **CA-3 — Conversión kW→W explícita y solo donde el origen está en kW.** Given
  `Energia actual importada` = `4.94` kW When se normaliza Then el valor es `4940` W con
  resolución declarada de 10 W (inferida de los 2 decimales del snapshot; a confirmar, S-12);
  Given `Energia actual exportada` = `0.00` kW Then `0` W; Given `Autoconsumo actual` = `0.36`
  kW Then `360` W. Given `Inversor Potencia activa` = `360` W (**sintético**) Then el valor es
  `360` W **sin conversión** (unidad de origen W; la resolución declarada en el fixture es 1 W,
  hipótesis [H] no confirmada de HA, S-12). La respuesta declara la resolución que aplica a cada
  magnitud y no presenta más decimales significativos de los que el origen justifica (REQ-002).

- [ ] **CA-4 — Normalización de signos desde el medidor firmado (contraste).** Given
  `Medidor de energía Potencia activa` = `−4944` W (importando) When se aplica la regla de
  contraste Then `import = 4944` W y `export = 0` W; y Given `Medidor de energía Potencia
  activa` = `+1500` W (exportando) Then `export = 1500` W e `import = 0` W. En ningún caso
  `import` o `export` resultan negativos (REQ-003).

- [ ] **CA-5 — Prohibido el crudo negativo.** Given `Consumo actual red` = `−4.94` kW When se
  construye la respuesta Then ese valor **no** se expone como importación ni como exportación
  sin normalizar, y no aparece ningún campo normalizado con signo negativo; si se expone el
  neto, es `net = import − export` (REQ-003).

- [ ] **CA-6 — Invariante importación + autoconsumo ≈ consumo vivienda.** Given el fixture del
  snapshot (import `4.94` kW → `4940` W, autoconsumo `0.36` kW → `360` W, consumo `5300` W)
  **con las tres magnitudes disponibles y frescas (antigüedad ≤ 60 s)** When se valida el
  balance con tolerancia `max(50 W, 2 % × 5300 W) = max(50, 106) = 106` W Then la desviación
  `|4940 + 360 − 5300| = 0` W es ≤ 106 W y la respuesta indica **balance coherente** (estado
  global `OK`). Given otro fixture con import `4.50` kW (`4500` W), autoconsumo `360` W y
  consumo `5300` W (todas frescas) Then la desviación `440` W > 106 W y la respuesta indica
  **balance no coherente** (el comportamiento adicional — degradar o rechazar — está diferido en
  Q-9). Given un fixture donde falta o está `STALE` **una de las tres entradas del balance de
  importación** (importación, autoconsumo o consumo) —p. ej. importación `null`— When se solicita
  el estado Then ese balance **no se evalúa** (se omite o se declara no evaluable, nunca
  «coherente» ni calculado con `null`/`STALE`), no se sustituye el hueco por `0` ni se usa el
  valor obsoleto, y el estado global es `PARTIAL` (o `503 + UNAVAILABLE` si ninguna medición es
  utilizable); si el balance de producción tiene sus tres entradas disponibles y frescas, puede
  evaluarse de forma independiente (REQ-006, REQ-009, D-07).

- [ ] **CA-7 — Invariante producción − exportación ≈ autoconsumo.** Given un fixture
  **sintético** con `Inversor Potencia activa` = `370` W, `Energia actual exportada` = `0.00`
  kW, `Autoconsumo actual` = `0.36` kW y `house_consumption_power` = `5300` W, **todas
  disponibles y frescas (≤ 60 s)**, When se valida el balance con tolerancia
  `max(50, 106) = 106` W Then la desviación `|370 − 0 − 360| = 10` W es ≤ 106 W y el balance se
  marca coherente (el redondeo de 10 W del origen kW queda absorbido por la tolerancia).
  Given otro fixture con `Inversor Potencia activa` = `1500` W (**sintético**) y el resto igual
  (frescas) Then la desviación `1140` W > 106 W y el balance se marca no coherente. Given un
  fixture donde falta o está `STALE` **una de las tres entradas del balance de producción**
  (producción, exportación o autoconsumo) When se solicita el estado Then la invariante
  producción − exportación ≈ autoconsumo **no se evalúa** (omitida o declarada no evaluable con
  motivo, nunca «coherente») y la lectura obsoleta no se usa; el balance de importación puede
  evaluarse de forma independiente si sus entradas están completas y frescas (REQ-006, REQ-009,
  REQ-010, D-07).

- [ ] **CA-8 — Sin invención ante `unavailable` / `unknown` / ausente.** Given un fixture donde
  `Energia actual importada` = `unavailable` (y otro donde = `unknown`, y otro donde la consulta
  REST por `entity_id` devuelve 404) **y el resto de magnitudes disponibles y frescas** When se
  solicita el estado Then la magnitud importación tiene valor **`null`** y se declara
  **`UNAVAILABLE` con motivo**; el estado global es **`PARTIAL`** con **HTTP 200**; **no** se
  devuelve `0` ni un valor inferido a partir de otras magnitudes; las demás magnitudes conservan
  su valor numérico y su marca de disponibilidad, y las derivadas que dependan de la importación
  (balance, `net`) **no se calculan** (REQ-009, D-07).

- [ ] **CA-9 — Política de respuesta parcial vs error total (D-07).** Criterio verificable con
  **fixtures/stub deterministas** (sin HA real). Escenarios obligatorios:
  - **(a) Todo disponible y fresco → `200 + OK`.** Given las cinco magnitudes con valor numérico
    y antigüedad ≤ 60 s When se solicita el estado Then la respuesta es **HTTP 200** con estado
    global **`OK`**, las cinco magnitudes con valor numérico, y el balance/derivadas se calculan
    si sus entradas están completas.
  - **(b) Una o más `UNAVAILABLE` y al menos una válida → `200 + PARTIAL`.** Given un fixture
    donde una magnitud es `unavailable` (y otro con `unknown`, y otro con sensor ausente / 404
    REST) y las demás son válidas y frescas When se solicita el estado Then la respuesta es
    **HTTP 200** con estado **`PARTIAL`**, el valor de la afectada es **`null`** (con motivo),
    las válidas conservan su valor numérico, **no** aparece `0` sustitutivo y **no** se calculan
    derivadas que requieran la magnitud ausente.
  - **(c) Una o más `STALE` y otras frescas → `200 + PARTIAL`.** Given una magnitud con
    antigüedad de **61 s** (o mayor) y las demás frescas When se solicita el estado Then la
    respuesta es **HTTP 200** con estado **`PARTIAL`**, el valor `STALE` es **`null`**, y esa
    lectura **no** se usa para el balance ni para ninguna derivada.
  - **(d) Frontera de frescura observable.** Given la misma magnitud con antigüedad de **60 s**
    When se solicita el estado Then es **fresca** (valor numérico, no `null`, estado `OK` si el
    resto también lo está); Given antigüedad de **60 s + 1 s** Then es **`STALE`** (`null`,
    `PARTIAL`). La frontera 60 s / >60 s es observable en la respuesta.
  - **(e) Nada utilizable → `503 + UNAVAILABLE`.** Given un fixture donde **todas** las
    magnitudes son `UNAVAILABLE` o `STALE` (ninguna utilizable) When se solicita el estado Then
    la respuesta es **HTTP 503** con estado **`UNAVAILABLE`**, todos los valores `null` y **sin**
    datos inventados, ceros ni derivadas.
  - **(f) HA inaccesible o respuesta inutilizable → `503 + UNAVAILABLE`.** Given un stub que
    simula HA **sin respuesta**, **timeout**, **HTTP 5xx**, **respuesta ilegible** o **401/403 de
    HA** When se solicita el estado Then la respuesta es **HTTP 503** con estado **`UNAVAILABLE`**
    (nunca **401/403** hacia el cliente, que es la auth entrante de CA-25), **sin** ceros, **sin**
    última lectura y **sin** URL/token/credenciales/stacktrace ni enumeración de entidades en el
    cuerpo.
  - **(g) Prohibiciones transversales verificadas explícitamente.** En todos los escenarios
    anteriores se comprueba que: (g1) **ningún** valor desconocido u obsoleto se sustituye por
    `0` (y que `0` solo aparece como valor medido real, p. ej. noche/exportación nula); (g2) no
    se calculan **derivadas** (balance, `net`) con entradas `null`/`STALE` —quedan omitidas o
    `null` con motivo, nunca «coherentes»—; (g3) ninguna medición `STALE` se usa en un balance
    energético.
  - **(h) Antigüedad indeterminable → fail-closed.** Given un fixture donde HA no aporta marca
    temporal o la marca es ilegible When se solicita el estado Then esa magnitud queda
    **`UNAVAILABLE` con valor `null`** (nunca `OK`, nunca tratada como fresca) y el estado global
    pasa a **`PARTIAL`** si hay otras válidas, o a **`503 + UNAVAILABLE`** si ninguna lo es.

  Nota: los **nombres exactos de los campos** del cuerpo y el esquema JSON se fijan en el ADR del
  contrato de API de `/design`; aquí quedan fijados el **código HTTP** y el **estado global**
  (`OK` / `PARTIAL` / `UNAVAILABLE`) (REQ-009, REQ-105, D-07).

- [ ] **CA-10 — Frescura por magnitud con timestamps reales.** Given un fixture donde la marca
  temporal real de origen de `Energia actual importada` (`last_changed`/`last_updated`, la que
  fije el contrato) es anterior en más de **60 s** al instante de la consulta When se construye
  la respuesta Then esa magnitud se marca **obsoleta** (`STALE`), su valor es **`null`** y no se
  presenta como valor actual ni se usa en balances; Given otra magnitud con marca de 30 s Then no
  se marca `STALE` y conserva su valor numérico. Si la respuesta de HA **no aportara marca
  temporal o esta fuera ilegible**, la magnitud queda **`UNAVAILABLE` con valor `null`**
  (*fail-closed*: no se asume frescura ni simultaneidad, y nunca se marca `OK`) (REQ-010, REQ-009,
  D-03, D-04, D-07). Nota de diseño (no decidida en requisitos): la elección entre `last_changed` y
  `last_updated` se fija en el ADR de `/design`; con `last_changed`, un valor constante legítimo
  (p. ej. exportación `0.00` de noche, L-1/L-2) podría superar 60 s y quedar `STALE` (200
  `PARTIAL`, balance no evaluable) (R-15).

- [ ] **CA-11 — Actualizaciones no simultáneas.** Given un fixture donde las marcas temporales
  reales de las cinco entidades difieren (p. ej. medidor 12 s antes que la plantilla de
  autoconsumo) When se construye la respuesta Then la respuesta expone la marca temporal **por
  magnitud** y no declara una única marca global que implique simultaneidad; se informa la
  dispersión temporal observada. Si se incluye una marca de generación de la respuesta, se
  distingue explícitamente de las marcas de origen (REQ-010, D-04).

- [ ] **CA-12 — Sin mezcla A/B y sin entidades fuera de inventario.** Given un fixture que
  incluye simultáneamente totales del sistema A (`Inversor Rendimiento total`,
  `Medidor de energía Consumo`, `Energia total exportada`, `house_consumption_energy_total`),
  valores integrados del sistema B (`Energia importada integrada`, `Energia exportada
  integrada`, `Energia Consumida casa`) y contrastes (`Produccion actual placas`,
  `inverter_pv_power`, `Medidor de energía Potencia activa`, `Consumo actual casa`,
  `Potencia de salida`) When se solicita el estado instantáneo Then las cinco magnitudes se
  alimentan **solo** de `Inversor Potencia activa`, `house_consumption_power`,
  `Energia actual importada`, `Energia actual exportada` y `Autoconsumo actual`; ninguna
  entidad del sistema A ni de energía integrada aparece como fuente, y el conjunto de entidades
  leídas es subconjunto del inventario declarado (5 primarias + contrastes declarados)
  (REQ-007, REQ-012, REQ-013).

- [ ] **CA-13 — Solo lectura por REST.** Given la funcionalidad completa When se ejecuta
  cualquier camino de la consulta (éxito, error HTTP de HA, entidad no disponible, timeout)
  Then **solo** se emiten peticiones HTTP **GET** a la API REST de HA; no se emite ningún
  POST/PUT/DELETE, ni llamada a `/api/services/*`, ni escritura de estados; la aplicación no
  contiene cliente MCP ni dependencia de LLM/Spring AI. Verificado por prueba que falla si se
  intenta otra cosa, por revisión de la configuración del cliente HTTP y por revisión de
  dependencias (REQ-011, REQ-103; DT-1, DT-2, DT-3, DT-5).

- [ ] **CA-14 — Potencia ≠ energía.** Given la respuesta completa When se inspecciona el
  esquema Then todas las magnitudes son de potencia en `W`, no existe ningún campo en `kWh`
  dentro del estado instantáneo y no se presenta un acumulado como si fuera un valor actual
  (REQ-007, REQ-008).

- [ ] **CA-15 — Caracteres especiales y acentos.** Given entidades con caracteres especiales
  (`Smart plug--Wi-Fi、BLE` con `、` fullwidth) o con acentos inconsistentes (`Energia` sin
  tilde frente a `Energía` con tilde) When se resuelven por nombre Then el literal se respeta
  byte a byte y una variante tipográfica no resuelve (REQ-005).

- [ ] **CA-16 — `friendly_name` sin `entity_id` en el repo.** Given un mapeo donde el
  `entity_id` real no es el slug del `friendly_name` (el repositorio no contiene `entity_id`)
  When se resuelve una magnitud Then la aplicación usa el **mapeo explícito** resuelto contra la
  API REST/UI y **no** construye ni asume el `entity_id` a partir del nombre; si el mapeo falta
  o la consulta REST devuelve 404, la magnitud se declara no disponible (REQ-005, REQ-009).

- [ ] **CA-17 — Determinismo y repetibilidad.** Given dos consultas consecutivas con estado de
  HA idéntico When se comparan las respuestas Then son iguales salvo las marcas temporales de
  lectura, y ninguna consulta altera el estado de HA ni acumula memoria o estado persistente
  entre llamadas (REQ-013, REQ-108, REQ-102).

- [ ] **CA-18 — Zona horaria `Europe/Madrid`.** Given un fixture en horario de invierno y otro
  en horario de verano, con timestamps de HA en el formato que exponga la API REST (p. ej.
  ISO 8601 en UTC) When se exponen las marcas temporales Then el offset es el correcto para
  `Europe/Madrid` en cada caso (CET/CEST) y no se usa UTC sin declararlo ni la zona del
  contenedor (REQ-010, REQ-107, D-04).

- [ ] **CA-19 — Valor negativo anómalo en producción.** Given `Inversor Potencia activa` =
  `−50` W (**sintético**, valor físicamente imposible) When se construye la respuesta Then la
  producción **no se devuelve negativa** y la anomalía se declara explícitamente (en el estado
  de la magnitud o como error explícito de la operación); en ningún caso se devuelve `0` sin
  declaración de anomalía. La opción concreta entre las contempladas en Q-10 (Diferida) no
  cambia el resultado verificable (REQ-004).

- [ ] **CA-20 — Presupuesto de latencia y recursos.** Given un fixture que responde con latencia
  simulada dentro del presupuesto When se ejecuta la consulta Then se completa dentro del
  objetivo **provisional** de p95 ≤ 2 s en LAN (Q-14 Diferida; no confirmado por el usuario) y
  el servicio respeta el límite de memoria decidido en diseño para el QNAP de 8 GB, sin
  crecimiento entre consultas (REQ-101, REQ-102).

- [ ] **CA-21 — Sin secretos y con registro suficiente.** Given cualquier ejecución, incluida
  una con error de autenticación contra la API REST de HA (HTTP 401/403) When se inspeccionan
  respuesta y logs Then no aparecen el token de HA, credenciales de la API entrante, URLs con
  credenciales ni volcados del estado completo del hogar, y sí consta magnitud, entidad,
  resultado, duración y causa de error. Revisión de configuración: el token de HA proviene de
  entorno/gestor de secretos (no del repositorio) y existe procedimiento documentado de
  rotación/revocación (REQ-103, REQ-104, REQ-106, REQ-111).

- [ ] **CA-22 — Fallo de HA controlado → `503 + UNAVAILABLE`.** Given que la API REST de HA no
  responde, devuelve HTTP 5xx, timeout, respuesta ilegible **o 401/403 de HA** When se solicita el
  estado (con credencial entrante válida) Then la respuesta es **HTTP 503** con estado
  **`UNAVAILABLE`** (nunca 200, nunca 401/403 hacia el cliente, nunca ceros, nunca el valor de la
  última consulta presentado como actual) y el cuerpo del error es **tipado** y **no** contiene
  URL internas, token, credenciales, stacktrace, nombres de clases internas **ni un listado de
  las entidades del inventario** (sin enumeración) (REQ-105, REQ-113, D-07).

- [ ] **CA-23 — API solo LAN, sin exposición remota.** Given la configuración del servicio y del
  entorno de despliegue When se inspecciona y se intenta conectar desde fuera de la LAN Then el
  servicio escucha únicamente en la interfaz/dirección de la LAN, no existe configuración de
  port forwarding, proxy inverso público ni túnel que lo exponga a Internet, no existe Actuator
  público (si hay endpoint de salud, es interno y autenticado) y una conexión desde fuera de la
  LAN no obtiene respuesta. Verificación: revisión de configuración versionada (no debe
  contener exposición remota) y, cuando exista despliegue, prueba de conectividad externa con
  evidencia manual en G7 (requiere autorización) (REQ-103, REQ-109, REQ-113, D-02).

- [ ] **CA-24 — Sin persistencia y sin caché de respuestas.** Given cualquier secuencia de
  consultas When se inspecciona el servicio tras ejecutarlas Then no se ha escrito ningún
  fichero, base de datos ni volumen con valores del hogar o estado histórico, no existe capa de
  persistencia ni dependencia de base de datos, y tras reiniciar el servicio no se recupera
  estado previo. Además, las respuestas **200 (`OK`/`PARTIAL`) y 503 (`UNAVAILABLE`)** no son
  cacheables: la respuesta incluye cabecera de no almacenamiento (`Cache-Control: no-store` o
  equivalente a fijar en contrato/ADR) y ninguna caché intermedia puede reutilizar una respuesta
  anterior para presentar un valor `STALE` como actual. Verificación: prueba (no se invocan
  escrituras a disco/BD ni se crean ficheros de datos; cabecera de no-caché presente en 200 y 503)
  y revisión de configuración/dependencias (REQ-102, REQ-104, REQ-108, REQ-112; DT-4).

- [ ] **CA-25 — Petición sin credencial válida rechazada sin datos y sin consultar HA.** Given un
  stub de la API de estado energético configurado con el mecanismo de autenticación que fije el
  ADR de `/design`, **y un stub de HA que registra las llamadas recibidas**, When se envía una
  petición **sin credencial**, con credencial **inválida** y con credencial **caducada** Then la
  respuesta es **401/403**, su cuerpo **no contiene datos** (ni valores, ni entidades, ni trazas,
  ni URL internas) y el stub de HA registra **cero llamadas** (la autenticación se resuelve antes
  de consultar HA); Given una petición con credencial válida y HA disponible Then se atiende; y
  Given una petición con credencial **válida** y HA caído Then la respuesta es **503 + `UNAVAILABLE`**
  (nunca 401/403). La prueba se parametriza con el mecanismo elegido y los casos «sin credencial»
  y «cero llamadas a HA» no dependen de cuál sea (REQ-109, REQ-105, D-02, D-07).

- [ ] **CA-26 — Cliente REST con allowlist y sin redirects.** Given el cliente REST de HA When
  se intenta emitir una petición fuera de la allowlist (POST/PUT/DELETE/PATCH, `/api/services/*`,
  URL construida dinámicamente a partir de un nombre de entidad, o `GET /api/states` completo)
  Then la petición se rechaza en el cliente y la prueba falla si llega a emitirse; Given un stub
  HTTP que responde con un redirect 3xx Then el cliente **no** sigue el redirect y devuelve error
  controlado. Verificado con stub HTTP (REQ-110, REQ-112).

---

## Casos límite

| # | Caso | Comportamiento esperado | Estado |
|---|---|---|---|
| L-1 | **Noche**: producción `0` W, exportación `0,00` kW | **`0` es un valor medido válido**, no ausencia ni error (`null` es ausencia/obsolescencia): no se sustituye ni se trata como `unavailable`; `autoconsumo = 0`; balance coherente (import = consumo). Con `last_changed`, un `0.00` constante podría superar 60 s y quedar `STALE` (ver R-15) | Definido (CA-1, CA-6, CA-9 (g1), D-07) |
| L-2 | **Exportación nula** con producción > 0 y consumo > 0 | `export = 0` es un valor medido válido, no un error y **distinto de `null`**; no confundir con `unavailable`/`STALE`. Con `last_changed`, un `0.00` constante podría superar 60 s y quedar `STALE` (ver R-15) | Definido (CA-1, CA-8, CA-9 (g1), D-07) |
| L-3 | **Redondeo de 0,01 kW** en las plantillas (histórico `0.37` vs `0.36` para el flujo de producción/autoconsumo) | Diferencia de 10 W tolerada; no se intenta "corregir" el redondeo ni sumar ambas entidades. La producción primaria es AC en W (D-01); `Produccion actual placas` es solo contraste | Definido (CA-7, D-05) |
| L-4 | **Valores negativos anómalos** (producción o autoconsumo < 0) | Anomalía declarada; nunca se propaga el negativo ni se devuelve 0 sin aviso. Opción concreta de presentación diferida (Q-10) | Mínimo definido (REQ-004, CA-19) |
| L-5 | **Arranque / `unknown`**: HA recién reiniciado, plantillas sin primer valor | Magnitud **`UNAVAILABLE` con valor `null`** y motivo, sin 0 silencioso; estado global **`PARTIAL`** (200) si hay otras válidas o **`503 + UNAVAILABLE`** si ninguna; las derivadas que la usen no se evalúan | Definido (CA-8, CA-9 (b), D-07) |
| L-6 | **Sensor congelado**: mismo valor durante horas sin actualizarse | Detectable con los timestamps reales de HA (D-04) y el umbral de 60 s (D-03): la magnitud se marca **`STALE`** con valor **`null`**, no se usa para balances; estado global **`PARTIAL`** (200) si hay otras válidas o **`503 + UNAVAILABLE`** si ninguna | Definido (CA-10, CA-9 (c)(e); Q-13 resuelta) |
| L-7 | **Duplicados por nombre exacto** (`Thermal Comfort *`, `Denon AVR`, `Tele`) | Ninguno de esos nombres pertenece al inventario de las 5 magnitudes; la resolución por nombre exacto no debe aceptar coincidencias ambiguas | Definido (CA-2) |
| L-8 | **Caracteres especiales / acentos** (`、` fullwidth, `Energia` vs `Energía`) | Literal exacto; sin normalización Unicode ni slugs | Definido (CA-15) |
| L-9 | **`friendly_name` sin `entity_id`** | Mapeo explícito resuelto contra la API REST/UI; no se construye `entity_id` desde el nombre | Definido (CA-16, D-5) |
| L-10 | **Entidad presente pero con estado textual** (`None`, `off`, vacío) | Se trata como ilegible → no disponible | Definido (CA-8); `Inversor Alarmas` es el precedente real |
| L-11 | **Instalación monofásica** con entidades de fase B/C a 0 | No se usan; no se suman fases para calcular importación | Definido (§5, tabla 5.3) |
| L-12 | **Dos consultas en paralelo** | Sin interferencia, sin estado compartido mutable ni persistencia | Definido (CA-17, CA-24) |
| L-13 | **Cambio de hora** (DST) | Offsets correctos; no hay saltos en marcas temporales | Definido (CA-18) |
| L-14 | **Divergencia plantilla vs medidor** (plantilla dice `4.94` kW y medidor `−4900` W) | La fuente primaria es la plantilla (D-06); si se lee el contraste y difiere más allá de la tolerancia, se informa como contraste, sin sustituir la fuente. Escalada: Q-9 (Diferida) | Definido parcialmente (D-06, Q-9) |
| L-15 | **HA accesible pero lento** | Timeout acotado → **HTTP 503 + `UNAVAILABLE`** controlado (o `PARTIAL` si HA responde a tiempo con alguna magnitud `UNAVAILABLE`/`STALE`), no espera indefinida; el valor exacto del timeout se fija en diseño (Q-14 Diferida) | Definido (CA-9 (f), CA-22); valor de timeout en diseño |
| L-16 | **`entity_id` desconocido o mapeado a entidad inexistente** (404 en REST) | La magnitud queda **`UNAVAILABLE` con valor `null`** y motivo; estado global **`PARTIAL`** (200) si hay otras válidas; no se cae a otra entidad ni a un valor por defecto | Definido (CA-8, CA-16, CA-9 (b)) |
| L-17 | **Token REST del cliente hacia HA caducado o sin permisos** (401/403 de HA) | Fallo de **HA ascendente**: **HTTP 503 + `UNAVAILABLE`** (nunca 401/403 hacia el cliente, nunca 200), sin reintentos infinitos ni datos inventados, sin filtrar token/URL. Distinto del 401/403 de la **API entrante** (petición sin credencial válida → 401/403 sin datos y sin llamar a HA; CA-25) | Definido (CA-22, CA-9 (f), CA-21, CA-25, REQ-105) |
| L-18 | **Todas las magnitudes `UNAVAILABLE` o `STALE`** (ninguna utilizable) | **HTTP 503 + `UNAVAILABLE`**, todos los valores `null`, sin inventar, sin ceros y sin derivadas | Definido (CA-9 (e), REQ-009, D-07) |
| L-19 | **Mezcla** de `UNAVAILABLE`/`STALE` con al menos una magnitud válida y fresca | **HTTP 200 + `PARTIAL`**; las afectadas `null` con motivo; las válidas conservan valor; las derivadas que dependan de las afectadas no se evalúan | Definido (CA-9 (b)(c), REQ-009, D-07) |
| L-20 | **Petición entrante sin credencial válida** (con HA disponible o caído) | **401/403 sin datos** y **cero llamadas a HA** (se autentica antes de consultar HA). Credencial válida + HA caído → **503**, nunca 401 | Definido (REQ-109, CA-25, CA-22) |
| L-21 | **Marca temporal ausente o ilegible** en una magnitud | *Fail-closed*: la magnitud queda **`UNAVAILABLE` con valor `null`** (nunca `OK`); `PARTIAL` si hay otras válidas o `503 + UNAVAILABLE` si ninguna | Definido (REQ-009, REQ-010, CA-10, CA-9 (h)) |
| L-22 | **Respuesta almacenada en caché** (intermedia o cliente) y reintento posterior | Las respuestas 200 (`OK`/`PARTIAL`) y 503 (`UNAVAILABLE`) son **no cacheables** (`Cache-Control: no-store` o equivalente a fijar en contrato); ninguna caché puede presentar un valor `STALE` como actual | Definido (REQ-108, REQ-112, CA-24) |
| L-23 | **Consumidor confunde `null` con `0`** | El contrato debe impedir interpretar `null` como `0`: `0` es una medida válida (L-1, L-2) y `null` significa ausencia/obsolescencia; se prohíbe el `0` sustitutivo | Definido (REQ-009, CA-9 (g1), D-07) |
| L-24 | **Balance con una entrada `null`/`STALE`** | Ese balance **no se evalúa** (omitido o declarado no evaluable, nunca «coherente»); la otra invariante puede evaluarse de forma independiente si sus tres entradas están disponibles y frescas | Definido (REQ-006, CA-6, CA-7, CA-9 (g2)(g3)) |

---

## Supuestos y dependencias

- **S-1 — Una sola vivienda/instalación.** Todo el inventario corresponde a una única vivienda
  (fuente: alcance de la petición; confirmar en Q-15, Diferida).
- **S-2 — Vigencia del mapa.** Los nombres de `entities.yaml` siguen siendo válidos; el mapa es
  una foto del **2026-12-18** y HA puede haber cambiado (riesgo R-1).
- **S-3 — Disponibilidad de HA.** HA 2026.12.2 es accesible por **HTTPS desde la LAN mediante la
  API REST** con un **token de larga duración**; las credenciales viven fuera del repo y nunca
  aparecen en respuestas, logs ni documentos versionados (actualizado 2026-12-21; DT-2).
- **S-4 — Coherencia de la capa `Energia *` para estado instantáneo.** Se apoya en la
  conclusión de `docs/ha-entities.md` §2 («el balance instantáneo sí es coherente») y §11.1.
- **S-5 — Solo lectura.** Ninguna escritura es necesaria ni deseable para esta historia
  (`docs/ha-entities.md` §1, regla 11 del harness, DT-5).
- **S-6 — Batería fuera de alcance.** El snapshot muestra `battery_charge_discharge_power_with_loss`
  y `Carga Batería Virtual (€)`, pero su significado (batería física vs compensación de
  excedentes) **no está verificado**; no se incluye ninguna magnitud de batería (Q-16, Diferida;
  riesgo R-11).
- **S-7 — Valores ilustrativos.** Las cifras citadas del snapshot (4,94 / 0,36 / 0,37 / 0,00 /
  5,30 kW, −4 944 W) son del 2026-12-18, no actuales. Los valores marcados «sintéticos» son
  fixtures y no proceden de HA.
- **S-8 — Sin LLM ni Spring AI en la ruta.** La consulta del estado es determinista y no
  incorpora Spring AI en HEA-001 (DT-3). Si se introdujera en otra historia, el riesgo de
  interpretación cambiaría (R-9).
- **S-9 — Valor AC no documentado.** El snapshot no documenta el valor numérico de
  `Inversor Potencia activa` **ni su resolución** (ver S-12); los fixtures que lo usan son
  sintéticos y se declaran (CA-1, CA-3, CA-7, CA-19).
- **S-10 — Mapeo `entity_id` no incluido en el repo.** Los `entity_id` reales se resolverán en
  diseño/implementación (D-5, §5.4); no se inventan.
- **S-11 — Timestamps en la API REST.** La API REST de HA expone `last_changed`/`last_updated`
  por entidad (D-04). Los campos exactos y su semántica se confirman en diseño; no se han
  verificado en vivo en este repo.
- **S-12 — Resolución de los sensores en W no verificada.** `entities.yaml` solo declara la
  **unidad** (`W`), no la resolución, y el snapshot no incluye el valor de
  `Inversor Potencia activa`. Para producción (`Inversor Potencia activa`) y consumo
  (`house_consumption_power`) se adopta la **hipótesis de trabajo [H] 1 W** (valores publicados
  como enteros en W), a confirmar en diseño/spike de solo lectura con autorización. La
  resolución de 10 W de las plantillas en kW se infiere de los dos decimales observados en el
  snapshot y también está por confirmar. Los fixtures de CA-1/CA-3 declaran 1 W como resolución
  **del fixture**, no como resolución confirmada de HA (R-4).

- **Dependencia D-1 (actualizada):** **API REST de Home Assistant** (lectura
  `GET /api/states/<entity_id>`), disponible en la LAN con token de larga duración (S-3). El MCP
  de HA solo se usa en desarrollo/diagnóstico con OpenCode (DT-1), no en la aplicación.
- **Dependencia D-2 (reemplazada):** la antigua dependencia de los filtros MCP
  `name`/`domain`/`area` queda **obsoleta** (Q-12). Nueva dependencia: consulta por `entity_id`
  en la API REST y, si hiciera falta, lectura de `/api/states` para construir el mapeo (decisión
  de diseño con control de privacidad).
- **Dependencia D-3:** decisión de `architect` sobre el contrato de la API y el mapeo de
  `entity_id`.
- **Dependencia D-4:** ADR de `/design` sobre exposición, autenticación y transporte de la API
  entrante (Q-2, parte diferida) para REQ-103.
- **Dependencia D-5:** resolución del mapeo `friendly_name` → `entity_id` contra la API REST/UI
  (§5.4, R-12, R-14).

---

## Riesgos de producto

| # | Riesgo | Impacto | Mitigación propuesta (a nivel de requisito) |
|---|---|---|---|
| R-1 | **Cambios en HA** (renombrados, entidades eliminadas, integraciones caídas) | Magnitudes no disponibles o mal resueltas | Mapa explícito versionado + CA-8/CA-16 + detección de entidad ausente |
| R-2 | **Mezclar sistemas A y B** | Cifras falsas con apariencia correcta | CA-12, inventario cerrado, prohibición explícita (REQ-007) |
| R-3 | **Consumir crudos negativos** | Inversión de import/export | CA-4, CA-5, regla única de normalización |
| R-4 | **Resolución no verificada (S-12) y redondeo**: la resolución de los sensores en W (hipótesis 1 W) y la de las plantillas en kW (10 W inferida del snapshot) podrían no coincidir con HA; además hay discrepancias entre entidades | Falsos positivos de incoherencia, tolerancias mal fijadas o precisión aparente | D-05: tolerancia `max(50 W, 2 % del consumo)` (106 W con consumo 5 300 W), CA-6/CA-7; la respuesta declara la resolución que aplica y los fixtures declaran la suya; confirmar resoluciones en diseño (S-12) |
| R-5 | **Dependencia de la API REST y de los timestamps reales** (reemplaza el riesgo «el MCP no expone timestamps») | Si los campos temporales no fueran los esperados o no existieran, REQ-010 se degradaría | Confirmar en `/design`/spike de solo lectura (con autorización) los campos `last_changed`/`last_updated` y su semántica; REQ-010 cubre el caso defensivo (declarar ausencia); CA-10/CA-11 con fixtures |
| R-6 | **Consumo de vivienda derivado**: recalcularlo podría divergir de la plantilla de HA | Dos verdades para el mismo dato | D-06: se usa el sensor existente `house_consumption_power` como fuente primaria; cálculo propio prohibido como fuente (CA-12) |
| R-7 | **Varios nombres para flujos relacionados**: `Inversor Potencia activa` (AC, primaria), `Produccion actual placas` (kW), `inverter_pv_power` / `Inversor Potencia de entrada` (DC), `Autoconsumo actual` / `Potencia de salida` | Doble conteo o comparaciones erróneas | D-01 fija la producción AC; CA-1 (exactamente cinco magnitudes) + inventario con primarias y alternates marcados |
| R-8 | **Recursos QNAP 8 GB** | Servicio inestable u OOM | REQ-102, CA-20, límite decidido en diseño; sin persistencia reduce huella (DT-4) |
| R-9 | **Uso de LLM en la ruta de datos** (si se introdujera) | Interpretación errónea de datos del hogar / prompt injection | S-8 y DT-3: esta historia no incorpora Spring AI; si se añade, nueva historia y análisis de seguridad |
| R-10 | **Privacidad al leer el estado de HA** | Fuga innecesaria de información doméstica | REQ-013/REQ-104: consultar por `entity_id`; si hay que leer `/api/states` completo, R-14; CA-12 |
| R-11 | **Posible batería física**: `battery_charge_discharge_power_with_loss` sugiere lo contrario al supuesto S-6 | Si existe batería, el balance instantáneo (CA-6/CA-7) podría necesitar un término adicional y revisar REQ-006 | Q-16 (Diferida): confirmar si hay batería física antes de congelar el contrato; si existe, nueva revisión de requisitos |
| R-12 | **`entity_id` desconocido**: el repo no contiene `entity_id` reales y la API REST consulta por `entity_id` | Un mapeo erróneo daría 404 (magnitud no disponible) o leería la entidad equivocada | Mapeo explícito resuelto contra REST/UI (D-5), verificación de nombre y unidad, CA-16, CA-8, trazabilidad REQ-012 |
| R-13 | **Token REST de HA con permisos de escritura**: un token de larga duración suele permitir llamar a servicios y escribir estados aunque la aplicación solo haga GET | Un fallo o uso indebido del cliente podría mutar HA | Cliente restringido a GET con allowlist de rutas y sin redirects, con pruebas que fallen ante cualquier petición no permitida (REQ-110, CA-13, CA-26); token en entorno/gestor de secretos, fuera de repo/logs/errores y con rotación/revocación documentada (REQ-111, CA-21); usuario de HA dedicado no-admin si HA lo permite (decisión de diseño/operación); puerta humana para cualquier mutación (regla 11) |
| R-14 | **Privacidad al resolver `entity_id`**: si el mapeo exige leer `/api/states` completo, se leen estados de las 361 entidades (toda la casa) | Exposición innecesaria de datos del hogar | Mapeo configurado/resuelto fuera de la ruta de cada petición; prohibido `GET /api/states` completo en cada consulta y como fallback (REQ-112, CA-26); preferir mapeo explícito o consulta por `entity_id`; si se lee completo una sola vez en diseño/arranque, sin registrar ni persistir valores y usando solo nombres/identificadores (REQ-104, REQ-013) |
| R-15 | **`last_changed` frente a `last_updated` en la detección de frescura**: si en diseño se elige `last_changed`, un **valor constante legítimo** (p. ej. exportación `0.00` de noche o producción `0` W) no actualiza su marca y puede superar los 60 s sin cambiar | `STALE` crónico en magnitudes legítimamente estables → respuestas **`200 + PARTIAL`** persistentes, balances no evaluables de forma recurrente y molestia falsa para el consumidor; no es un fallo de datos (D-07 ya fija `STALE` → `null` + `PARTIAL`), pero degrada la utilidad | La elección entre `last_changed` y `last_updated` es **dependencia de diseño** y se decide en el **ADR de frescura/timestamps de `/design`** (REQ-010, CA-9 (d), CA-10), sopesando este riesgo; la política D-07 ya fija el comportamiento observable (`STALE` → `null` + `200 PARTIAL`, nunca `OK` ni valor obsoleto), por lo que el criterio de G1 no depende de esta decisión; verificación con fixtures en CA-9 (d), CA-10, L-1 y L-2 |

---

## Preguntas abiertas — clasificación (2026-12-21)

> **Histórico conservado:** las preguntas Q-1…Q-17 se mantienen más abajo con su texto original y
> su estado actualizado. Criterios de clasificación: **Resuelta** = decisión del usuario
> registrada y sin evidencia pendiente; **Diferida** = no bloquea G1 porque el requisito/CA es
> verificable con un valor por defecto explícito o la decisión corresponde a `/design`;
> **Bloqueante** = impide verificar un CA o cerrar G1.

| ID | Pregunta (resumen) | Estado | Decisión / estado actual | Motivo | Quién la cierra | Evidencia que falta |
|---|---|---|---|---|---|---|
| Q-1 | Definición de producción FV | **Resuelta** | Salida AC del inversor, `Inversor Potencia activa` (W) (D-01) | Decisión del usuario 2026-12-21 | usuario (cerrada) | Ninguna |
| Q-2 | Exposición y autenticación | **Diferida** (exposición resuelta; mecanismo pendiente) | API privada solo LAN (D-02); mecanismo de autenticación/transporte a ADR de `/design`. El requisito de autenticación y el rechazo sin credencial ya están fijados y son verificables (REQ-109, CA-25) sin decidir el mecanismo | La exposición LAN está fijada (REQ-103, CA-23); el mecanismo concreto no está decidido y no se inventa. No bloquea ningún CA: CA-25 es independiente del mecanismo | `architect` (ADR de exposición/autenticación), con validación del usuario si implica usuarios/roles | ADR de exposición/autenticación que elija el mecanismo (token/TLS/proxy); ya no falta un CA de rechazo sin credencial (cubierto por CA-25) |
| Q-3 | Formato/precisión de salida | **Diferida** | Valor por defecto explícito (no es decisión del usuario): W como número entero; resolución declarada por magnitud (hipótesis [H] 1 W para origen W y 10 W para origen kW; S-12) (REQ-002) | REQ-002 y CA-1/CA-3 son verificables con la resolución declarada; el formato exacto es contrato de API | `architect` (contrato), con confirmación del usuario | Decisión de formato/redondeo en el ADR del contrato; confirmar resoluciones de origen (S-12) |
| Q-4a | Antigüedad máxima | **Resuelta** | 60 s (D-03) | Decisión del usuario | usuario | Ninguna |
| Q-4b | Respuesta parcial vs error total | **Resuelta** (D-07) | Política obligatoria de estados globales: `200 + OK` (todo disponible y fresco), `200 + PARTIAL` (alguna `UNAVAILABLE`/`STALE` y al menos una válida), `503 + UNAVAILABLE` (HA inaccesible o ninguna medición utilizable); `STALE` > 60 s; `UNAVAILABLE` = ausente/`unknown`/`unavailable`; ambos con valor `null`; prohibido el `0` sustitutivo, las derivadas con faltantes y los balances con lecturas obsoletas (D-07) | Decisión del usuario 2026-12-21; REQ-009, REQ-105 y CA-9 (a)…(h) la reflejan y son verificables | usuario (cerrada) | Ninguna |
| Q-5 | Semántica de la marca temporal | **Resuelta** | Timestamps reales de HA (`last_changed`/`last_updated`) vía API REST (D-04) | Decisión del usuario | usuario | Ninguna para G1; confirmación de los campos REST exactos en diseño |
| Q-6 | Tolerancia del balance | **Resuelta** | `max(50 W, 2 % del consumo)`; consumo 5 300 W → 106 W (D-05) | Decisión del usuario | usuario | Ninguna |
| Q-7 | ¿Neto obligatorio? | **Diferida** | Valor por defecto explícito: `net` no es obligatorio; si se expone, `net = import − export` (REQ-003, CA-5) | El requisito es verificable con la regla condicional; la obligatoriedad es decisión de contrato | usuario / `architect` (contrato) | Decisión sobre si `net` es campo obligatorio |
| Q-8 | ¿Plantilla o cálculo propio? | **Resuelta** | Sensores existentes de HA; sin cálculo propio como fuente primaria (D-06) | Decisión del usuario | usuario | Ninguna |
| Q-9 | ¿Qué hacer si el balance no cuadra? | **Diferida** | Valor por defecto explícito: la respuesta informa coherencia/incoherencia (CA-6, CA-7); degradar o rechazar no se exige en HEA-001 | CA-6/CA-7 son verificables con el indicador; la escalada no está decidida | usuario | Política si el balance excede la tolerancia (informar / degradar / rechazar) |
| Q-10 | Política ante valores anómalos | **Diferida** | Mínimo fijado en REQ-004/CA-19: anomalía declarada, nunca negativo, nunca 0 silencioso. Opción concreta (marcar y devolver / recortar con aviso / error) a decidir | CA-19 es verificable con el mínimo | usuario | Elección de la opción concreta de presentación |
| Q-11 | Definición de autoconsumo | **Resuelta** (por Q-8) | `Autoconsumo actual` (plantilla existente); no recalcular como fuente primaria | D-06 implica usar el sensor existente | usuario (vía Q-8) | Ninguna |
| Q-12 | Filtros MCP para no volcar 361 entidades | **Obsoleta / reemplazada** | Reemplazada por DT-2 (API REST). Nueva dependencia: resolver `entity_id` y limitar la lectura (D-5, REQ-013, REQ-104, R-12, R-14) | La aplicación ya no usa MCP (DT-1, DT-2) | `architect` (`/design`) | ADR con estrategia de resolución `friendly_name` → `entity_id` y control de privacidad |
| Q-13 | Sensores congelados | **Resuelta** (por Q-5) | Los timestamps reales permiten detectar obsolescencia/congelación; umbral 60 s → `STALE` | D-04 + D-03 | usuario (vía Q-5) | Ninguna |
| Q-14 | Latencia y disponibilidad | **Diferida** | Provisional: p95 ≤ 2 s en LAN para HEA-001 (valor provisional del borrador, no confirmado); disponibilidad y ventana de mantenimiento sin fijar | CA-20 es verificable contra el provisional; no se promete SLA | usuario (o `architect` si lo delega) | Confirmación de objetivo de latencia y disponibilidad |
| Q-15 | Multivivienda | **Diferida** | Supuesto S-1: una sola vivienda; sin parametrizar el mapa en HEA-001 | No afecta a ningún CA de HEA-001 | usuario | Confirmación de que no se requiere multiinstalación |
| Q-16 | ¿Batería física? | **Diferida** | Supuesto S-6: sin batería en el alcance; el balance usa las 5 magnitudes | HEA-001 excluye batería y los fixtures sintéticos permiten verificar CA-6/CA-7. Riesgo R-11: si hay batería física, revisar REQ-006 y tolerancias | usuario | Confirmación de si existe batería física; si existe, revisar balance |
| Q-17 | ¿Histórico/persistencia? | **Resuelta** | Sin persistencia (DT-4) | Decisión del usuario | usuario | Ninguna |

### Histórico de preguntas (texto original, con estado actualizado)

1. **[RESUELTA 2026-12-21 — D-01] Q-1 — ¿Qué es «producción fotovoltaica instantánea»?** ¿La
   salida AC del inversor (`Inversor Potencia activa`, W), la potencia DC de entrada
   (`Inversor Potencia de entrada` / `inverter_pv_power`, W) o la plantilla de HA
   `Produccion actual placas` (kW)? Cambia el valor y la comparación con el consumo.
   → **Decidido: salida AC del inversor (`Inversor Potencia activa`, W).**
2. **[DIFERIDA — D-02] Q-2 — ¿Quién consume esta funcionalidad y cómo se expone?** ¿Solo red
   local o también remoto? ¿Usuario único con token, varios usuarios/roles, o sin
   autenticación? Determina REQ-103 y el alcance de seguridad.
   → **Decidido: API privada accesible únicamente desde LAN.** Mecanismo de autenticación a
   ADR de `/design`; el rechazo de peticiones sin credencial válida queda cubierto por
   REQ-109/CA-25 sin decidir el mecanismo.
3. **[DIFERIDA] Q-3 — Unidades y precisión de salida.** ¿W enteros (hereda resolución de
   10 W), W con un decimal, o kW con dos decimales? ¿Qué regla de redondeo (p. ej. `HALF_UP`)?
   ¿Se admite notación científica?
   → Valor por defecto explícito: W entero + resolución declarada por magnitud; formato a
   contrato de API.
4. **[RESUELTA — D-03 y D-07] Q-4 — Política de frescura y de respuesta
   parcial.** ¿Cuál es la antigüedad máxima aceptable por magnitud (p. ej. 60 s, 5 min, 15 min)?
   ¿Y si falta una magnitud: se devuelve respuesta parcial marcada, o error de la operación
   completa?
   → **Q-4a resuelta: 60 s (D-03). Q-4b resuelta: política de respuesta parcial marcada
   (`200 + PARTIAL`) con error total (`503 + UNAVAILABLE`) solo para HA inaccesible o sin
   ninguna medición utilizable (D-07, 2026-12-21).**
5. **[RESUELTA — D-04] Q-5 — Semántica de la marca temporal.** ¿La respuesta debe llevar marca
   temporal de lectura, marca por entidad, o ambas? **No está verificado que
   `GetLiveContext` devuelva `last_changed`/`last_updated` por entidad**; si no lo hace, ¿se
   acepta declarar «marca temporal no disponible» o se autoriza una consulta en vivo para
   verificarlo?
   → **Decidido: timestamps reales de HA por entidad vía API REST.**
6. **[RESUELTA — D-05] Q-6 — Tolerancia del balance instantáneo.** ¿±10 W, ±50 W, ±2 % del
   mayor valor, otro? Debe ser **mayor o igual a un paso de redondeo (10 W)** para que el
   snapshot (0,37 vs 0,36 kW) pase. Propuesta por defecto a confirmar: ±50 W o 2 %, el mayor de
   los dos.
   → **Decidido: `max(50 W, 2 % del consumo)` (106 W con consumo 5 300 W).**
7. **[DIFERIDA] Q-7 — ¿El neto es obligatorio?** ¿Se requiere exponer `net = import − export`
   como campo propio, o basta con import y export (el consumidor lo deriva)?
   → Por defecto: no obligatorio; si se expone, `net = import − export`.
8. **[RESUELTA — D-06] Q-8 — ¿Fuente por magnitud: plantilla de HA o cálculo propio?** ¿Se
   confía en `Energia actual importada`, `Energia actual exportada`, `Autoconsumo actual`,
   `Produccion actual placas` y `house_consumption_power`, o se derivan de las medidas del
   medidor/inversor? Si se derivan, ¿qué se hace cuando difieren de la plantilla?
   → **Decidido: sensores existentes de HA; sin cálculo propio como fuente primaria.**
9. **[DIFERIDA] Q-9 — ¿Qué hacer si el balance no cuadra?** ¿Solo informar la incoherencia,
   degradar la respuesta a «no fiable», o rechazarla con error?
   → Por defecto: informar coherencia/incoherencia; escalada a decidir.
10. **[DIFERIDA] Q-10 — Política ante valores anómalos** (negativos imposibles, saltos, valores
    desmesurados): ¿marcar anomalía y devolver el valor, recortar a 0, o error?
    → Mínimo fijado: anomalía declarada, nunca negativo, nunca 0 silencioso; opción a decidir.
11. **[RESUELTA por Q-8] Q-11 — Definición de autoconsumo.** ¿Se usa la plantilla
    `Autoconsumo actual`, o se calcula como `producción − exportación` o como
    `min(producción, consumo)`? Las tres no coinciden necesariamente cuando hay exportación.
    → **Decidido: plantilla existente `Autoconsumo actual`; no recalcular como fuente primaria.**
12. **[OBSOLETA / REEMPLAZADA — DT-2] Q-12 — ¿Se usan filtros MCP para no volcar 361
    entidades?** ¿Se acepta que la funcionalidad consulte **solo** las entidades del inventario
    (≈ 5 primarias + contrastes) mediante filtros `name`/`domain`/`area`, y que se autorice una
    verificación en vivo del comportamiento de esos filtros?
    → **Reemplazada:** la aplicación usa la API REST. Nueva dependencia: resolver `entity_id` y
    limitar la lectura (D-5).
13. **[RESUELTA por Q-5] Q-13 — Sensores congelados.** ¿Se requiere detectar valores que no
    cambian durante mucho tiempo? Sin marca temporal de origen no es detectable; ¿se acepta esa
    limitación?
    → **Resuelta:** los timestamps reales permiten detectarlo; umbral 60 s → `STALE`.
14. **[DIFERIDA] Q-14 — Presupuesto de latencia y disponibilidad.** ¿Objetivo de latencia
    (candidato p95 ≤ 2 s) y de disponibilidad (p. ej. 99 % mensual)? ¿Hay ventana de
    mantenimiento?
    → Provisional p95 ≤ 2 s en LAN; disponibilidad sin fijar.
15. **[DIFERIDA] Q-15 — ¿Multivivienda?** ¿Se prevé soportar más de una instalación/vivienda en
    el futuro (lo que obligaría a parametrizar el mapa de entidades)?
    → Supuesto S-1: una sola vivienda.
16. **[DIFERIDA] Q-16 — ¿Existe batería física?** El snapshot incluye
    `battery_charge_discharge_power_with_loss` y `Carga Batería Virtual (€)`. ¿Hay batería
    real (afectaría al balance) o es solo compensación de excedentes?
    → Fuera de alcance (S-6); riesgo R-11 abierto.
17. **[RESUELTA — DT-4] Q-17 — ¿Se requiere histórico o persistencia en esta historia?**
    (Supuesto: no.) → **Decidido: sin persistencia.**

---

## Recomendación para iniciar `/design`

**G1 SUPERADA (2026-12-21): se recomienda iniciar `/design HEA-001`.** La política de respuesta
parcial vs error total (**Q-4b**) quedó decidida por el usuario (**D-07**) y reflejada en REQ-009,
REQ-105 y CA-9 (escenarios (a)…(h)), que son verificables con fixtures deterministas. No queda
ninguna pregunta crítica abierta: Q-4b está **Resuelta**; las 8 preguntas diferidas (Q-2, Q-3,
Q-7, Q-9, Q-10, Q-14, Q-15, Q-16) tienen valor por defecto explícito o están asignadas al
contrato/ADR de `/design`, y Q-12 está obsoleta por DT-2. Ver «Evaluación formal de G1».

Recomendado (no bloqueante) antes o durante `/design`:

- **Q-2** — mecanismo de autenticación/transporte de la API (ADR de `/design`).
- **Q-16** — confirmar si existe batería física; si existe, revisar REQ-006/CA-6/CA-7 (R-11).
- **Q-14** — confirmar latencia/disponibilidad; **Q-3** — formato numérico; **Q-7** — `net`
  obligatorio o no; **Q-9** — política si el balance no cuadra; **Q-10** — opción concreta de
  anomalía; **Q-15** — multivivienda.

ADR que se esperan (numeración y contenido a cargo de `architect`; **no se crean aquí**):

| ADR propuesto (tema) | Por qué es necesario | Requisitos afectados |
|---|---|---|
| ADR «Acceso a HA por API REST y resolución de `entity_id`» | Fijar el cliente REST (solo GET, allowlist de rutas, sin redirects), la resolución `friendly_name` → `entity_id` fuera de la ruta de cada petición, la limitación de lecturas y el control de privacidad si se lee `/api/states` | REQ-005, REQ-011, REQ-013, REQ-104, REQ-110, REQ-112 |
| ADR «Fuente canónica de las magnitudes instantáneas (producción AC)» | Fijar `Inversor Potencia activa` como producción AC y las plantillas existentes para el resto; prohibición de cálculo propio como fuente y de mezclar A/B; confirmar resoluciones de origen (S-12) | REQ-001, REQ-002, REQ-007, REQ-012 |
| ADR «Contrato de la API de estado energético» | Esquema de respuesta, campos obligatorios, resolución/formato numérico (Q-3), `net` (Q-7), semántica de `null` y concreción de la política de estados globales ya decidida en D-07 (nombres de campo, esquema) | REQ-001, REQ-002, REQ-009, REQ-012 |
| ADR «Frescura, timestamps reales y zona horaria» | Campos temporales de la API REST de HA, regla de frescura de 60 s, `STALE` y conversión a `Europe/Madrid` | REQ-010, REQ-107 |
| ADR «Exposición y autenticación de la API en LAN» | Fijar LAN-only, el mecanismo de autenticación y TLS (token/basic/mTLS, terminación en proxy…), el rechazo sin credencial y la ausencia de Actuator público; token REST de mínimo privilegio y rotación | REQ-103, REQ-104, REQ-109, REQ-111, REQ-113 |
| ADR «Alcance técnico de HEA-001: sin Spring AI, sin persistencia, sin MCP en la app» | Dejar constancia de DT-1…DT-6 y sus consecuencias (sin LLM, sin BD, sin despliegue) | REQ-011, REQ-102, REQ-103, REQ-108, REQ-113 |
| ADR «Pruebas sin HA real y fixtures sintéticos» | Fixtures deterministas, marcado de valores sintéticos (p. ej. `Inversor Potencia activa`) y de la resolución declarada del fixture (1 W, S-12), contrato HTTP simulado | CA-1, CA-3, CA-7, CA-19, CA-22, CA-25, CA-26 |
| ADR «Esqueleto Gradle y presupuesto de recursos en QNAP 8 GB» | Proyecto Java 25 / Spring Boot 4 / Gradle 9.7.1 y límites de memoria | REQ-101, REQ-102 |

Lo que **no** corresponde a requisitos y queda para `architect`: cliente HTTP y configuración,
caché, modelo de datos interno, framework HTTP, forma exacta de resolver y almacenar el mapeo
`entity_id`, formato exacto de los campos, política de reintentos, gestión de TLS y empaquetado.

---

## Evaluación formal de G1 (Definición de Ready) — 2026-12-21

> Evaluación de `product-owner` contra `docs/sdlc/quality-gates.md`. G1 pasa si **cada criterio es
> observable y verificable** y **no hay preguntas críticas abiertas**. Evidencia documental: este
> documento, `docs/requirements/backlog.md`, `docs/requirements/README.md`,
> `docs/ha-entities.md` y `entities.yaml`. **No se ha ejecutado ninguna prueba ni consulta a HA**
> para esta evaluación; el veredicto es documental.

### Criterios de G1, uno a uno

| # | Criterio | Veredicto | Evidencia | Observaciones |
|---|---|---|---|---|
| 1 | **Requisitos funcionales verificables** | **CUMPLE** | REQ-001…REQ-013 con columna «Verificación» y CA asociados (§Requisitos funcionales, §Trazabilidad); REQ-009 (línea ~181) fija la política completa de D-07 (estados globales, códigos HTTP, definiciones `STALE`/`UNAVAILABLE`, `null`, prohibiciones y distinción 401/403) y CA-9 (a)…(h) la verifica; CA-8 y CA-22 cubren disponibilidad y fallo de HA | Los 13 REQ funcionales tienen CA asociado y verificable; la política parcial vs error ya **no** condiciona ningún requisito (D-07) |
| 2 | **Criterios de aceptación definidos (observables y verificables)** | **CUMPLE** | CA-1…CA-26 (§Criterios de aceptación): **26/26 verificables** con fixtures deterministas o revisión documental; CA-9 está desbloqueada por D-07 con 8 escenarios (a)…(h) que cubren los 9 puntos de la política | G1 exige que *cada* criterio sea verificable: lo es. Los nombres exactos de los campos del contrato se fijan en `/design`, pero el criterio (código HTTP + estado global + valor `null`) ya es observable |
| 3 | **Fuentes energéticas identificadas** | **CUMPLE** | §5.1 (5 magnitudes con entidad primaria; resolución en W como hipótesis [H], S-12), §5.2 (contrastes), §5.4 (`entity_id` pendiente), D-01 y D-06 | El snapshot no trae el valor AC (S-9) ni la resolución (S-12); los fixtures son sintéticos y declaran su resolución; el mapeo `entity_id` es dependencia de diseño (D-5), no cambia la fuente |
| 4 | **Convención de signos documentada** | **CUMPLE** | §Convención de signos y unidades; `entities.yaml` `sign_convention`; REQ-003; CA-4, CA-5 | — |
| 5 | **Política de datos obsoletos definida** | **CUMPLE** | D-03 (60 s), D-04 (timestamps reales), **D-07 (tratamiento a nivel de respuesta de `STALE`/`UNAVAILABLE`: `null`, `PARTIAL`/`UNAVAILABLE`)**, REQ-010, REQ-009, CA-9 (c)(d)(g3), CA-10, CA-11; L-6, L-18, L-19 | El tratamiento *a nivel de respuesta* de una magnitud `STALE` está fijado por D-07 (200 `PARTIAL`, valor `null`), ya no depende de ninguna pregunta abierta |
| 6 | **Seguridad y alcance establecidos** | **CUMPLE** | D-02 (solo LAN), REQ-103/104 y REQ-109…REQ-113 (auth de la API entrante, cliente REST solo GET con allowlist, token de HA fuera del repo con rotación, minimización de lecturas, errores sin fugas y sin Actuator público), DT-1…DT-6, CA-13, CA-21, CA-23, CA-24, CA-25, CA-26 | El **mecanismo** concreto de autenticación/TLS queda diferido a ADR (Q-2); el requisito de seguridad y el alcance están fijados y son verificables sin decidir el mecanismo (CA-25) |
| 7 | **Sin decisiones críticas pendientes** | **CUMPLE** | §Preguntas abiertas — clasificación: **Q-4b = Resuelta (D-07)**; 9 resueltas (Q-1, Q-4a, Q-4b, Q-5, Q-6, Q-8, Q-11, Q-13, Q-17), 8 diferidas con valor por defecto explícito o asignadas a `/design` (Q-2, Q-3, Q-7, Q-9, Q-10, Q-14, Q-15, Q-16) y Q-12 obsoleta | Ninguna pregunta crítica abierta: no hay ningún CA condicionado a una decisión pendiente. Revisión honesta de las diferidas: Q-16 (¿batería física?) es la de mayor impacto residual (R-11: podría añadir un término al balance de REQ-006), pero HEA-001 la excluye explícitamente (S-6) y CA-6/CA-7 son verificables con fixtures; se confirma en `/design` antes de congelar el contrato. Q-14 (latencia) tiene valor provisional explícito y CA-20 se verifica contra él |

### Veredicto

**G1 SUPERADA** (2026-12-21).

- Criterios que cumplen: **los 7** (1, 2, 3, 4, 5, 6 y 7).
- Criterios que no cumplen: **ninguno**.
- Causa del cambio respecto a la evaluación anterior del mismo día: el cierre de **Q-4b** con la
  decisión del usuario **D-07**, que completó REQ-009/REQ-105 y desbloqueó **CA-9** (ahora
  26/26 criterios verificables) y eliminó la única pregunta crítica abierta.
- **Evidencia de esta evaluación:** lectura y verificación de este documento (D-07, REQ-009,
  REQ-105, CA-9 (a)…(h), §Preguntas abiertas), `docs/requirements/backlog.md`,
  `docs/requirements/README.md` y `docs/sdlc/quality-gates.md`. **No se ha ejecutado ninguna
  prueba ni consulta a HA**; el veredicto es documental (G1 lo es por definición).

### Estado de las preguntas tras el cierre de Q-4b

| Estado | Preguntas |
|---|---|
| **Resueltas** (9) | Q-1 (D-01), Q-4a (D-03), **Q-4b (D-07)**, Q-5 (D-04), Q-6 (D-05), Q-8 (D-06), Q-11 (vía Q-8), Q-13 (vía Q-5), Q-17 (DT-4) |
| **Diferidas** (8) | Q-2 (mecanismo a ADR; rechazo sin credencial ya cubierto por REQ-109/CA-25), Q-3 (formato: W entero + resolución declarada), Q-7 (`net` no obligatorio), Q-9 (informar coherencia), Q-10 (mínimo: anomalía declarada), Q-14 (p95 ≤ 2 s provisional), Q-15 (S-1), Q-16 (S-6, riesgo R-11) |
| **Obsoletas** (1) | Q-12 (reemplazada por DT-2) |

**No hay bloqueos de G1.** Ninguna de las diferidas deja un CA sin verificar: todas tienen valor
por defecto explícito en el requisito/CA o están asignadas al contrato/ADR de `/design`, según el
criterio de clasificación de esta sección.

---

## Trazabilidad

### Requisitos → criterios de aceptación

| REQ | CA |
|---|---|
| REQ-001 | CA-1 |
| REQ-002 | CA-1, CA-3 |
| REQ-003 | CA-4, CA-5 |
| REQ-004 | CA-19 |
| REQ-005 | CA-2, CA-15, CA-16 |
| REQ-006 | CA-6, CA-7 |
| REQ-007 | CA-12, CA-14 |
| REQ-008 | CA-14 |
| REQ-009 | CA-8, CA-9, CA-22 |
| REQ-010 | CA-10, CA-11, CA-18 |
| REQ-011 | CA-13 |
| REQ-012 | CA-1, CA-12 |
| REQ-013 | CA-12, CA-17 |
| REQ-101 | CA-20 |
| REQ-102 | CA-17, CA-20, CA-24 |
| REQ-103 | CA-13, CA-21, CA-23, CA-25, CA-26 |
| REQ-104 | CA-12, CA-21, CA-24, CA-26 |
| REQ-105 | CA-9, CA-22 |
| REQ-106 | CA-21 |
| REQ-107 | CA-18 |
| REQ-108 | CA-17, CA-24 |
| REQ-109 | CA-25, CA-23 |
| REQ-110 | CA-13, CA-26 |
| REQ-111 | CA-21 |
| REQ-112 | CA-12, CA-24, CA-26 |
| REQ-113 | CA-21, CA-22, CA-23 |

### Criterios → prueba prevista (a ejecutar por `test-engineer`, sin HA real)

| CA | Tipo de prueba prevista | Notas |
|---|---|---|
| CA-1 | Unitaria de contrato (fixture de 5 entidades) | Producción AC sintética (360 W); resolución del fixture 1 W (S-12); campos obligatorios y cardinalidad |
| CA-2 | Unitaria de resolución de nombres | Variantes con/sin tilde, con coma ASCII |
| CA-3 | Unitaria de conversión kW→W | Incluye `0.00`, `0.36` y el caso W sin conversión (resolución del fixture 1 W, S-12) |
| CA-4 | Unitaria de normalización de signos (contraste) | Tabla de casos: −4944 W, +1500 W, 0 W |
| CA-5 | Unitaria + revisión de contrato | Prohibición de campos negativos |
| CA-6 | Unitaria de invariante | Tolerancia `max(50, 2 % × consumo)`; casos coherente e incoherente |
| CA-7 | Unitaria de invariante | Fixture AC sintético; caso 10 W y caso fuera de tolerancia |
| CA-8 | Unitaria con estados `unavailable`/`unknown`/404 | Prohibición de 0 silencioso |
| CA-9 | Unitaria parametrizada con fixtures: 8 escenarios (a)…(h) de la política D-07 (200 OK / 200 PARTIAL / 503 UNAVAILABLE, frontera 60 s, fail-closed, prohibiciones) | Verificable con fixtures deterministas (D-07, 2026-12-21) |
| CA-10 | Unitaria con timestamps reales > 60 s | Marca `STALE`; caso defensivo sin timestamp |
| CA-11 | Unitaria con marcas desalineadas | Marca por magnitud; sin simultaneidad implícita |
| CA-12 | Contrato de fuentes (lista blanca de entidades) | Falla si una magnitud usa una entidad no primaria o del sistema A |
| CA-13 | Prueba que falla si se emite no-GET o se llama a servicios + revisión de dependencias | Verifica además ausencia de MCP y de Spring AI |
| CA-14 | Revisión de esquema + unitaria | Sin campos `kWh` |
| CA-15 | Unitaria con `、` y acentos | Byte a byte |
| CA-16 | Unitaria con mapa cuyo `entity_id` ≠ slug | No derivar `entity_id`; 404 → no disponible |
| CA-17 | Unitaria de determinismo | Dos ejecuciones; sin estado entre llamadas |
| CA-18 | Unitaria con dos offsets | Invierno/verano |
| CA-19 | Unitaria con valor negativo sintético | Anomalía declarada, nunca negativo |
| CA-20 | Prueba de carga ligera / verificación de límites | Contra el objetivo provisional (Q-14) |
| CA-21 | Revisión de logs + prueba de ausencia de secretos + revisión documental | Incluye 401/403 contra HA y procedimiento de rotación/revocación del token |
| CA-22 | Unitaria con HA caído / HTTP 5xx / timeout | Respuesta de error tipada, sin URL/token/stacktrace |
| CA-23 | Revisión de configuración (LAN-only, sin exposición remota, sin Actuator público) | La conectividad externa se prueba en despliegue (G7, manual) |
| CA-24 | Prueba de ausencia de persistencia + revisión de dependencias/configuración | Sin ficheros/BD; sin estado tras reinicio |
| CA-25 | Unitaria con stub de la API (sin credencial / inválida / caducada / válida) | Independiente del mecanismo elegido en el ADR |
| CA-26 | Unitaria con stub HTTP: allowlist GET-only, sin URL dinámica, sin seguir 3xx | Falla si se emite una petición no permitida |

### Checklist de Definición de Ready (`docs/sdlc/quality-gates.md`)

- [x] Objetivo y alcance delimitados; fuera de alcance explícito.
- [x] Requisitos e historias con criterios Given/When/Then (26 CA; **26 verificables**).
- [x] Restricciones de dominio revisadas (entidades exactas, A/B, signos, unidades, zona
      horaria, límites MCP, producción AC, resolución en W como hipótesis S-12).
- [x] **Preguntas críticas resueltas o marcadas como bloqueo** — Q-1, Q-4a, **Q-4b (D-07)**,
      Q-5, Q-6, Q-8, Q-11, Q-13 y Q-17 resueltas; 8 diferidas con valor por defecto explícito o
      asignadas a `/design`; Q-12 obsoleta. **Ninguna pregunta crítica abierta.**
- [ ] Diseño/ADR aprobado — **NO**: corresponde a G2 (`/design`); no forma parte de la condición
      de paso de G1 según `docs/sdlc/quality-gates.md`.
- [x] Impacto de seguridad y despliegue identificado (REQ-103, REQ-104, REQ-109…REQ-113, CA-23,
      CA-24, CA-25, CA-26; DT-6: no se despliega nada en HEA-001).

**Conclusión: G1 SUPERADA (2026-12-21).** Sin bloqueos; historia en estado **Lista para
diseño**. Siguiente paso: `/design HEA-001`.

---

## Declaración de fuentes y límites de este documento

- Base: `docs/ha-entities.md` (snapshot **2026-12-18 15:00**, 361 entidades, 20 herramientas
  MCP), `entities.yaml` (v1, `generated_at: 2026-12-18`), `docs/sdlc/quality-gates.md`,
  `docs/sdlc/project-context.md`, `docs/architecture/system-context.md`,
  `docs/adr/ADR-0002-linea-base-stack.md`, y las skills `energy-domain` y `home-assistant`.
- **No se ha consultado Home Assistant en vivo** para redactar este documento y **no se ha
  ejecutado ninguna herramienta MCP** (ni de lectura ni de escritura). Tampoco se ha ejecutado
  ninguna prueba ni comando de build.
- Las decisiones de la sección «Decisiones aprobadas» proceden de la respuesta del **usuario**
  del 2026-12-21, transmitida por el orquestador; no se ha supuesto ninguna otra.
- Todos los nombres de entidad citados provienen literalmente de `entities.yaml`; **no se ha
  inventado ningún `entity_id`** ni ningún nombre de entidad. Los `entity_id` reales no están en
  el repositorio (§5.4).
- Ninguna cifra del snapshot es actual: son valores del 2026-12-18, citados como ilustración. Los
  valores marcados «sintéticos» son fixtures de prueba declarados y no proceden de HA.
- `entities.yaml` solo declara unidades, no resoluciones: la resolución de 1 W para sensores en
  W es una **hipótesis de trabajo [H] (S-12)**, no un hecho verificado, y los fixtures declaran
  su propia resolución. Tampoco se ha verificado en vivo el formato de los timestamps de la API
  REST (S-11).
- Las preguntas que corresponden al usuario **no se han supuesto**: figuran clasificadas en
  «Preguntas abiertas — clasificación»; **no queda ninguna pregunta crítica abierta**: Q-4b está
  resuelta con la decisión del usuario **D-07** (2026-12-21), 9 preguntas están resueltas, 8
  diferidas (con valor por defecto explícito o asignadas a `/design`) y Q-12 obsoleta.
