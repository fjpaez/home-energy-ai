# ADR-0005 — Fuentes canónicas, unidades, signos y tolerancias de las magnitudes instantáneas

- **Estado:** Aceptada (fuentes, unidades de trabajo, tolerancia y prohibiciones derivadas de
  D-01, D-05, D-06, D-07 y REQ-001…REQ-009/REQ-012 aprobados por el usuario; el detalle de
  normalización y su ubicación en capas lo decide `architect`; las resoluciones en W de S-12
  y el valor de `Inversor Potencia activa` (S-9) son **hipótesis a verificar**)
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (D-01, D-05, D-06, D-07) y `architect` (detalle técnico)
- **Requisitos relacionados:** REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007,
  REQ-008, REQ-009, REQ-012, REQ-013; CA-1, CA-2, CA-3, CA-4, CA-5, CA-6, CA-7, CA-8, CA-9,
  CA-12, CA-14, CA-15, CA-19; `ADR-0003` (tres capas), `ADR-0004` (acceso REST),
  `ADR-0006` (frescura/timestamps)

## Contexto

### Hechos y decisiones ya fijados

- **D-01:** producción FV = **salida AC del inversor**, entidad `Inversor Potencia activa` (W).
  `Produccion actual placas` (kW, plantilla) e `inverter_pv_power` / `Inversor Potencia de
  entrada` (W, DC) son alternates/contrastes, **no** fuentes primarias.
- **D-06:** las fuentes son los **sensores existentes de HA**; sin cálculo propio como fuente
  primaria. Implica usar `Autoconsumo actual` (cierra Q-11) y `house_consumption_power` como
  consumo.
- **D-05:** tolerancia de coherencia `max(50 W, 2 % del consumo)`; ejemplo: consumo 5 300 W →
  `max(50, 106) = 106 W`.
- **D-07:** `STALE`/`UNAVAILABLE` → `null`; prohibido el `0` sustitutivo; no se calculan
  derivadas (balance, `net`) si faltan entradas; no se usan lecturas obsoletas en balances.
- **D-04/D-03:** marcas temporales reales de HA y frescura máxima 60 s (detalle en ADR-0006).
- **Convenciones de HA** (`docs/ha-entities.md` §6, §7; `entities.yaml` `sign_convention`):
  hay tres convenciones de signo mezcladas; `Medidor de energía Potencia activa` es firmado
  (importar = negativo); las plantillas `Energia actual *` son positivas al importar/exportar;
  `Consumo actual red` es el espejo negativo de la importación. La capa propia debe normalizar
  siempre a `import ≥ 0`, `export ≥ 0`, `net = import − export`.
- **Dos contabilidades no comparables** (`docs/ha-entities.md` §2): **sistema A** (medidor +
  inversor, totales de por vida: `Inversor Rendimiento total`, `Energia total exportada`,
  `Medidor de energía Consumo`, `house_consumption_energy_total`,
  `inverter_yield_self_use_total`) y **sistema B** (capa de plantillas `Energia *`, valores
  integrados desde su creación: `Energia importada integrada`, `Energia exportada integrada`,
  `Energia Autoconsumo`, `Energia Consumida casa`). El **balance instantáneo** es coherente
  usando la capa `Energia *` en español (snapshot: `4,94 + 0,36 = 5,30 kW` y
  `0,37 − 0,00 = 0,36 kW`).
- **Unidades** (`entities.yaml` `unit_canonical`): potencia → `W`. `Inversor Potencia activa` y
  `house_consumption_power` reportan `W`; `Energia actual importada`, `Energia actual
  exportada` y `Autoconsumo actual` reportan `kW` (2 decimales en el snapshot).
- **No verificado (se declara hipótesis, no se inventa):** la **resolución** de los sensores
  en W (hipótesis de trabajo [H] **1 W**, S-12); la resolución de 10 W de las plantillas en
  kW (inferida de los 2 decimales, también a confirmar); el **valor numérico** de
  `Inversor Potencia activa` (el snapshot no lo trae; S-9); si existe batería física (Q-16,
  R-11); la brecha AC/DC entre `Inversor Potencia activa` y `Autoconsumo actual` con
  producción alta y consumo bajo; la evolución real de los valores de HA.

## Decisión

**Se fijan como fuentes canónicas de HEA-001 las cinco entidades primarias aprobadas
(D-01/D-06), con unidad de trabajo el vatio entero, normalización de signos y derivación
explícitas, tolerancia `max(50 W, 2 % del consumo)`, prohibición de mezclar los sistemas A y
B, prohibición del `0` sustitutivo, y **todas las reglas energéticas ubicadas en la capa de
Negocio** (`business.rule`/`business.model`/`business.service`/`business.mapper`); la capa de
Datos solo entrega lecturas crudas.**

### 1. Fuente canónica por magnitud (D-01, D-06)

| Magnitud | Entidad primaria (nombre exacto de `entities.yaml`) | Unidad nativa | Unidad de trabajo | Resolución declarada | Papel |
|---|---|---|---|---|---|
| Producción FV | `Inversor Potencia activa` | W | W entero | **[H] 1 W** (S-12) | Principal (salida AC del inversor) |
| Consumo vivienda | `house_consumption_power` | W | W entero | **[H] 1 W** (S-12) | Principal (sensor existente; no se recalcula) |
| Importación red | `Energia actual importada` | kW | W entero | **10 W** (0,01 kW, inferida; S-12) | Principal (positiva al importar) |
| Exportación red | `Energia actual exportada` | kW | W entero | **10 W** (0,01 kW, inferida; S-12) | Principal (positiva al exportar) |
| Autoconsumo | `Autoconsumo actual` | kW | W entero | **10 W** (0,01 kW, inferida; S-12) | Principal (plantilla existente; no se recalcula) |

- **No hay cálculo propio como fuente primaria** (D-06): el balance y `net` son métricas
  derivadas de verificación, no fuentes.
- La **resolución** es la del origen y se declara por magnitud; convertir kW→W **no aumenta**
  la precisión (REQ-002, CA-3). Los valores de resolución son hipótesis a confirmar (S-12) y
  se parametrizan como declaración de la magnitud en negocio; si el spike los corrige, cambia
  solo esa declaración.

### 2. Tabla por entidad: papel, sistema de contabilidad y uso

> Nombres literales de `entities.yaml`. «Sistema» distingue: **A** (medidor + inversor,
> totales de por vida), **B** (plantillas `Energia *` / `house_*` de periodo corto) y
> **medida de dispositivo** (inversor o medidor). Solo las cinco primarias alimentan las
> magnitudes; el resto es contraste o exclusión.

| Entidad (exacta) | Magnitud relacionada | Unidad nativa | Papel | Sistema | ¿Se usa en HEA-001? |
|---|---|---|---|---|---|
| `Inversor Potencia activa` | Producción FV | W | **Principal** | Medida de dispositivo (inversor, AC) | **Sí** (lectura) |
| `Produccion actual placas` | Producción FV | kW | Contraste (posible DC, redondeo 10 W) | B (plantilla `Energia *`) | No (solo contraste en fixtures) |
| `inverter_pv_power` | Producción FV (DC) | W | Contraste (suma de strings, DC) | Medida de dispositivo (inversor) | No |
| `Inversor Potencia de entrada` | Producción FV (DC) | W | Contraste (entrada DC) | Medida de dispositivo (inversor) | No |
| `house_consumption_power` | Consumo vivienda | W | **Principal** | B (plantilla `house_*` derivada) | **Sí** (lectura) |
| `Consumo actual casa` | Consumo vivienda | kW | Alternate / contraste (10 W) | B (plantilla) | No |
| `Energia actual importada` | Importación red | kW | **Principal** | B (plantilla `Energia *`) | **Sí** (lectura) |
| `Medidor de energía Potencia activa` | Importación / exportación | W | Contraste firmado (importar = negativo) | Medida de dispositivo (medidor) | No (solo regla de contraste en fixtures) |
| `Consumo actual red` | Importación / exportación (neto) | kW | Contraste **prohibido en crudo** (importar = negativo) | B (plantilla) | No |
| `Energia actual exportada` | Exportación red | kW | **Principal** | B (plantilla `Energia *`) | **Sí** (lectura) |
| `Autoconsumo actual` | Autoconsumo | kW | **Principal** | B (plantilla `Energia *`) | **Sí** (lectura) |
| `Potencia de salida` | Autoconsumo | kW | Alternate / contraste | B (plantilla) | No |
| `Inversor Rendimiento total` | — (energía acumulada) | kWh | **Sistema A — excluido** | A | No |
| `Energia total exportada` | — (energía acumulada) | kWh | **Sistema A — excluido** | A | No |
| `Medidor de energía Consumo` | — (energía acumulada) | kWh | **Sistema A — excluido** | A | No |
| `house_consumption_energy_total` | — (energía acumulada) | kWh | **Sistema A — excluido** | A | No |
| `inverter_yield_self_use_total` | — (energía acumulada) | kWh | **Sistema A — excluido** | A | No |
| `Energia importada integrada` | — (energía integrada) | kWh | **Sistema B — energía, no potencia; excluido** | B | No |
| `Energia exportada integrada` | — (energía integrada) | kWh | **Sistema B — energía, no potencia; excluido** | B | No |
| `Energia Autoconsumo` | — (energía integrada) | kWh | **Sistema B — energía, no potencia; excluido** | B | No |
| `Energia Consumida casa` | — (energía integrada) | kWh | **Sistema B — energía, no potencia; excluido** | B | No |
| `battery_charge_discharge_power_with_loss` | — (posible batería) | W | **Fuera de alcance (S-6, Q-16, R-11)** | B / dispositivo (no verificado) | No |
| `Carga Batería Virtual (€)` | — (compensación monetaria) | € | **Fuera de alcance** | B | No |

Reglas de uso de la tabla:

- **Solo las cinco primarias** alimentan las magnitudes (REQ-001, REQ-013, CA-12).
- Las entidades de **contraste** se citan para reglas verificables con fixtures (CA-4,
  CA-5); en HEA-001 **no se leen** en la ruta de la petición (ADR-0004 §3).
- Las entidades de **sistema A** y las de **energía integrada del sistema B** nunca se usan
  como magnitud instantánea (REQ-007, REQ-008, CA-12, CA-14).
- Ninguna magnitud en **kWh** se devuelve en HEA-001 (REQ-008).

### 3. Unidades y conversión

- **Unidad de trabajo:** vatio entero (`W`), sin decimales; tipo de valor propuesto en el
  modelo de dominio: potencia en `long` vatios con su resolución declarada en W (sin `double`;
  la conversión se hace con aritmética decimal exacta para no arrastrar errores de coma
  flotante).
- **Conversión kW→W explícita y reversible dentro de la resolución declarada:** solo se aplica
  a las magnitudes cuyo origen está en kW (`Energia actual importada`, `Energia actual
  exportada`, `Autoconsumo actual`); las de origen W no se convierten (REQ-002, CA-3). Ej.:
  `4.94` kW → `4940` W; `0.36` kW → `360` W; `0.00` kW → `0` W.
- **Validación de unidad reportada:** negocio compara la unidad nativa esperada de cada
  magnitud con la reportada por HA; si falta o no coincide, la magnitud queda `UNAVAILABLE` con
  valor `null` y motivo (no se adivina la unidad; *fail-closed*).
- **Formato de salida numérica** (Q-3, diferida): valor por defecto W como número entero con
  resolución declarada; el nombre exacto de los campos y el formato se fijan en el ADR del
  contrato de API (fase 2b).

### 4. Normalización de signos

- **Regla general:** ningún valor normalizado puede ser negativo; `import ≥ 0`, `export ≥ 0`;
  `net = import − export` (REQ-003).
- **Magnitudes principales:** `Energia actual importada` y `Energia actual exportada` se
  toman como positivas; si el origen trajera un valor negativo en importación o exportación se
  trata como anomalía declarada (no se propaga el negativo). `Inversor Potencia activa` y
  `Autoconsumo actual` deben ser no negativos: un negativo en el origen es **anomalía
  declarada** (REQ-004, CA-19).
- **Regla de contraste con el medidor firmado** (se implementa y prueba en negocio con
  fixtures; no se usa para leer en HEA-001): `import = max(0, −Medidor de energía Potencia
  activa)` y `export = max(0, +Medidor de energía Potencia activa)` (CA-4). `Consumo actual
  red` **nunca** se consume en crudo (CA-5).
- **Anomalía por valor negativo** (REQ-004, CA-19; Q-10 diferida): la magnitud **nunca** se
  devuelve negativa y **nunca** se devuelve `0` sin declarar la anomalía. Decisión por
  defecto de HEA-001: la magnitud conserva el estado de disponibilidad/frescura que le
  corresponda y se acompaña de una **anomalía declarada** (código/motivo) con valor `0` W
  recortado; si el usuario concreta otra opción de Q-10, cambia solo la regla de negocio.
  `0` por anomalía declarada ≠ `0` medido (L-1/L-2) ≠ `null` (ausencia/obsolescencia).

### 5. Derivadas y coherencia (solo con datos válidos y frescos)

- **`net` (opcional, Q-7 diferida):** si se expone, `net = import − export`. Solo se calcula
  si **importación y exportación** son válidas y frescas; si alguna es `null`/`STALE`, `net`
  no se calcula (se omite o `null` con motivo; nunca `0` sustitutivo; D-07, REQ-003).
- **Balance de importación:** `import + autoconsumo ≈ consumo`. Precondición: importación,
  autoconsumo y consumo **válidos y frescos**; si falta o está `STALE` alguna, el balance
  **no se evalúa** (se omite o se declara no evaluable; nunca «coherente»).
- **Balance de producción:** `producción − exportación ≈ autoconsumo`. Precondición:
  producción, exportación y autoconsumo **válidos y frescos**; si falta o está `STALE`
  alguna, **no se evalúa**. Ambos balances se evalúan de forma independiente.
- **Tolerancia (D-05):** `max(50 W, 2 % del consumo de la vivienda)`, calculada con
  aritmética decimal exacta sobre el consumo en W y la desviación en W entera; ejemplo
  5 300 W → `max(50, 106) = 106 W`. No se redondea a la baja la tolerancia ni se redondea
  antes de comparar.
- **Cuando se supera la tolerancia (Q-9 diferida):** se marca **anomalía de coherencia**
  (balance no coherente) **sin ocultar ni sustituir los valores**; el estado global
  `OK`/`PARTIAL`/`UNAVAILABLE` depende solo de disponibilidad y frescura (REQ-009), no de la
  coherencia. No se degrada ni se rechaza la respuesta en HEA-001.

### 6. Prohibición de mezclar sistemas y de valores sustitutivos

- **Prohibido** combinar en la misma respuesta o cálculo valores del sistema A con valores
  del sistema B o con medidas de dispositivo fuera de las fuentes declaradas (REQ-007). El
  estado instantáneo se apoya en la capa `Energia *` (B) y en la medida AC del inversor.
- **Prohibido** usar totales de por vida o energía integrada como si fueran potencia
  (REQ-008).
- **Prohibido** el `0` sustitutivo de un valor desconocido u obsoleto; el `0` solo es válido
  como valor medido real (p. ej. exportación `0.00` de noche) (D-07, CA-9(g1), L-1/L-2/L-23).
- **Prohibido** calcular derivadas o balances con entradas `null`/`STALE` (D-07, CA-9(g2)(g3)).
- **Prohibido** usar `Consumo actual red`, `Medidor de energía Potencia activa` o
  `Medidor de energía Corriente` en crudo (signos; `docs/ha-entities.md` §6).

### 7. Ubicación de cada regla en la arquitectura de tres capas (ADR-0003)

| Regla energética | Ubicación | Detalle |
|---|---|---|
| Catálogo de las 5 magnitudes: nombre exacto, unidad nativa, unidad de trabajo, resolución declarada, sistema, papel | `business.model` / `business.rule` (catálogo de magnitudes) | Conocimiento de dominio; no depende de Spring Web/Jackson |
| Validación de unidad reportada frente a la esperada | `business.rule` | *Fail-closed* → `UNAVAILABLE` |
| Conversión kW→W y resolución declarada | `business.rule` + `business.mapper` | Aritmética decimal exacta; sin `double` |
| Normalización de signos (incluida la regla de contraste con el medidor firmado) | `business.rule` | `import ≥ 0`, `export ≥ 0`, `net = import − export` |
| Detección de anomalía por valor negativo | `business.rule` | `0` recortado + anomalía declarada |
| Cálculo de `net` con precondición de validez/frescura | `business.rule` (o servicio que lo invoca) | `null`/omitido si falta alguna entrada |
| Balance de importación y de producción, tolerancia y anomalía de coherencia | `business.rule` | Precondición de frescura; no oculta valores |
| Clasificación de la magnitud (`OK`/`STALE`/`UNAVAILABLE`) y estado global | `business.rule` + `business.service` | Ver ADR-0006 |
| Trazabilidad por magnitud (nombre exacto de entidad) | `business.model` | Se expone vía contrato (fase 2b) |

**Qué NO puede hacer la capa de Datos (`data.*`):** convertir unidades (kW→W), aplicar o
normalizar signos, interpretar el estado crudo como número, evaluar frescura ni antigüedad,
calcular `net`/balances/tolerancias, decidir `OK`/`PARTIAL`/`UNAVAILABLE`, sustituir valores
por `0`, ni conocer el catálogo de magnitudes o los sistemas A/B más allá de devolver la
lectura cruda. Solo extrae y entrega: estado crudo, unidad reportada, marcas temporales
(ausente/ilegible si procede) y resultado de la llamada (`FOUND`/`NOT_FOUND`/`NOT_CONFIGURED`
o fallo ascendente). **Qué NO puede hacer la capa de Presentación:** cálculos, conversiones,
normalización ni derivaciones; solo mapea el resultado de negocio a DTO y a HTTP.

### 8. Resolución en W (S-12) y valor no verificado (S-9)

- Se adoptan como **hipótesis de trabajo**: 1 W para `Inversor Potencia activa` y
  `house_consumption_power`; 10 W para las plantillas en kW (inferida de 2 decimales). Los
  fixtures declaran su propia resolución (CA-1, CA-3).
- El valor de `Inversor Potencia activa` no figura en el snapshot (S-9); los fixtures que lo
  usan son **sintéticos**.
- Confirmación: spike de solo lectura autorizado (fase 2b) o verificación en implementación;
  si difiere, se corrige la declaración de la magnitud en negocio y se registra.

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes / coste | Motivo de descarte |
|---|---|---|---|
| **Calcular producción/consumo/autoconsumo a partir de medidas de dispositivo** (inversor + medidor) | Una sola verdad física; sin plantillas | Contradice D-06; divergiría de las plantillas de HA (R-6); más lógica y más fuentes que verificar; el snapshot muestra redondeos y brecha AC/DC | Descartada por D-06 y R-6 |
| **Usar `Produccion actual placas` como producción** | Es la `primary` histórica de `entities.yaml` | D-01 fija la salida AC del inversor (`Inversor Potencia activa`); la plantilla puede ser DC y redondea a 10 W | Descartada por D-01 |
| **Recalcular autoconsumo** (`producción − exportación` o `min(producción, consumo)`) | Coherencia algebraica | D-06/Q-11 fijan `Autoconsumo actual`; los cálculos divergen cuando hay exportación | Descartada por D-06/Q-11 |
| **Usar `Consumo actual red` o el medidor firmado como fuente primaria de import/export** | Medida de dispositivo directa | Signos invertidos (REQ-003); `Consumo actual red` es neto con signo y prohibido en crudo; mezcla contabilidad de dispositivo con plantillas | Descartada: solo contraste; la fuente primaria es la plantilla positiva |
| **Unidad de trabajo kW** | Coincide con las plantillas | `entities.yaml` fija `unit_canonical: W`; obliga a decimales y a decidir redondeo en todas las magnitudes; REQ-002 pide W canónica | Descartada: se trabaja en W entero |
| **Trabajar con `double`** | Simple | Errores de coma flotante en conversión y tolerancia; precisión aparente | Descartada: aritmética decimal exacta y W entero |
| **Usar totales del sistema A o energía integrada del sistema B** | Valores "oficiales" de HA | No son potencia instantánea (REQ-008); A y B no son comparables (REQ-007, R-2) | Descartada: prohibida por REQ-007/REQ-008 |
| **Tolerancia fija (p. ej. ±50 W) o ±5 %** | Más simple | No cumple D-05; el redondeo de 10 W quedaría absorbido pero no escalaría con el consumo | Descartada por D-05 |
| **Degradar o rechazar la respuesta si el balance no cuadra** | Alerta fuerte | Q-9 está diferida; REQ-009 fija que el estado global depende solo de disponibilidad/frescura; ocultaría valores | Descartada para HEA-001: se marca anomalía de coherencia sin ocultar valores |
| **Devolver el valor negativo original en producción** | Fidelidad al origen | REQ-004/CA-19 prohíben propagar negativos | Descartada por REQ-004 |

## Consecuencias

- **Positivas:**
  - Una única verdad normalizada (`import ≥ 0`, `export ≥ 0`, `net = import − export`,
    potencias en W) reutilizable por funcionalidades futuras.
  - Las reglas energéticas quedan en negocio, probables con fixtures sin Spring ni HA
    (CA-1…CA-9, CA-12, CA-14, CA-19).
  - La capa de datos no interpreta nada: el cliente REST queda pequeño y auditable (R-06).
  - La prohibición A/B y del `0` sustitutivo queda explícita y verificable.
- **Negativas / costes:**
  - Hay que mantener el catálogo de magnitudes (nombre exacto, unidad, resolución, sistema)
    y sincronizarlo con `entities.yaml` si HA cambia.
  - Las resoluciones en W son hipótesis: si el spike las corrige, hay que ajustar
    declaraciones y fixtures.
  - La anomalía por negativo se presenta como `0` recortado + aviso mientras Q-10 siga
    diferida; si el usuario elige otra opción, se cambia la regla en negocio.
- **Riesgos y mitigaciones:**
  - **Brecha AC/DC** entre `Inversor Potencia activa` y `Autoconsumo actual` con producción
    alta y consumo bajo → puede superar la tolerancia → se marcará anomalía de coherencia
    (no se oculta); a vigilar tras el spike; si es sistemática, revisar con requisitos.
  - **Batería física (Q-16, R-11):** si existiera, el balance necesitaría un término más;
    HEA-001 la excluye (S-6); confirmar antes de congelar el contrato.
  - **Valor y resolución de `Inversor Potencia activa` no verificados (S-9, S-12):** spike de
    solo lectura; fixtures marcados como sintéticos.
  - **Redondeo de 10 W en plantillas kW (L-3):** absorbido por la tolerancia de 106 W con
    consumo 5 300 W; se declara la resolución.
  - **Renombrado/cambio de entidades en HA (R-1):** catálogo con nombres exactos y
    verificación de nombre/unidad; 404 o unidad inesperada → `UNAVAILABLE`.
  - **Confusión `null` vs `0` (L-23):** tipos y reglas separan ausencia/obsolescencia de
    valor medido; pruebas específicas.
- **Impacto en seguridad:** no hay lógica de dominio en el cliente REST; el catálogo no
  contiene secretos; no se registran valores del hogar (REQ-104/REQ-112).
- **Impacto en operación (QNAP 8 GB):** cálculos triviales en memoria, sin estado ni caché
  (REQ-102).
- **Impacto en pruebas:** unitarias de negocio con fixtures deterministas y valores
  sintéticos declarados; sin HA real.

## Implementación y verificación

- **Áreas implicadas (cuando exista build):** `business.model` (tipos de magnitud/potencia),
  `business.rule` (signos, unidades, resolución, derivadas, tolerancia, coherencia,
  anomalías), `business.mapper` (lectura cruda → dominio) y `business.service` (política de
  estados). `data.*` sin lógica energética.
- **Estado hoy: NO EJECUTADO.** No hay proyecto Gradle, ni código, ni pruebas; **no se ha
  consultado HA**.
- **Verificación exigida cuando exista build:** pruebas unitarias de negocio (sin Spring, con
  la interfaz de datos simulada y reloj inyectado) que cubran: cinco magnitudes y fuentes
  (CA-1), nombres exactos y variantes que no resuelven (CA-2, CA-15), conversión kW→W y
  resolución declarada (CA-3), normalización de signos y regla de contraste (CA-4, CA-5),
  balances y tolerancia con precondiciones de frescura (CA-6, CA-7), sin mezcla A/B y sin
  kWh (CA-12, CA-14), anomalía negativa (CA-19), y prohibiciones transversales de CA-9(g).
  Evidencia: salida real de `./gradlew test`.

## Revisión futura

Se reabrirá este ADR, con aprobación humana y ADR nuevo cuando proceda, si:

- el spike confirma otras resoluciones o valores (S-9, S-12) o aparece batería física (Q-16);
- el usuario concreta Q-10 (presentación de anomalías) o Q-9 (escalada si el balance no
  cuadra) o decide cambiar de fuente (D-01/D-06);
- se amplía el alcance a agregados históricos, energía acumulada (kWh), costes o tarifas;
- se decide leer entidades de contraste en la ruta de la petición;
- cambian las entidades de HA o la convención de signos/unidades de las fuentes.
