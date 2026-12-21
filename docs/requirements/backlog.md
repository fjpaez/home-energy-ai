# Backlog — Home Energy AI

> Estado: **US-001 / HEA-001 actualizada el 2026-12-21 con las decisiones aprobadas por el
> usuario** (incluida **D-07**, que cierra **Q-4b**) y con la **reevaluación de G1 del
> 2026-12-21: G1 SUPERADA** (26/26 criterios de aceptación verificables; ninguna pregunta
> crítica abierta). Historia en estado **Lista para diseño**: el siguiente paso es
> **`/design HEA-001`**. Ninguna historia aprobada aún; no hay funcionalidades energéticas
> desarrolladas.
> Fuente de las entidades: snapshot de Home Assistant **2026-12-18** (`docs/ha-entities.md`,
> `entities.yaml`). No se ha consultado HA en vivo para elaborar este backlog y no se ha
> ejecutado ninguna prueba ni comando de shell.

## Historias de usuario

| ID | Alias | Título | Prioridad | Estado | Fuente de energía / periodo | ¿Escribe en HA? | Archivo |
|---|---|---|---|---|---|---|---|
| US-001 | HEA-001 | Consulta del estado energético actual | Must | **Lista para diseño** (G1 SUPERADA 2026-12-21) | **Instantáneo** — potencias en W: producción = AC del inversor (`Inversor Potencia activa`), consumo = `house_consumption_power`, import/export/autoconsumo = plantillas `Energia *` / `Autoconsumo actual` (sistema B) contrastadas con el medidor; sin totales del sistema A | **No** (solo lectura, GET a la API REST de HA) | [US-001-consulta-estado-energetico-actual.md](./US-001-consulta-estado-energetico-actual.md) |

## Decisiones aprobadas (usuario, 2026-12-21)

### Respuestas a preguntas críticas

| ID | Pregunta | Decisión | Cierra |
|---|---|---|---|
| D-01 | Q-1 — producción FV | Salida AC del inversor: `Inversor Potencia activa` (W). `Produccion actual placas` e `inverter_pv_power` pasan a alternates/contrastes | Q-1 |
| D-02 | Q-2 — exposición | API privada accesible **únicamente desde LAN**; mecanismo de autenticación a ADR de `/design` | Q-2 (exposición) |
| D-03 | Q-4a — frescura | Antigüedad máxima **60 s** | Q-4a |
| D-04 | Q-5 — marcas temporales | **Timestamps reales de HA** (`last_changed`/`last_updated`) por entidad, vía API REST | Q-5, Q-13 |
| D-05 | Q-6 — tolerancia | **`max(50 W, 2 % del consumo)`** (consumo 5 300 W → 106 W) | Q-6 |
| D-06 | Q-8 — fuente | **Sensores existentes de HA**; sin cálculo propio como fuente primaria (implica usar `Autoconsumo actual`) | Q-8, Q-11 |
| D-07 | Q-4b — respuesta parcial vs error total | **Política obligatoria**: `200 + OK` (todo disponible y fresco), `200 + PARTIAL` (alguna `UNAVAILABLE`/`STALE` y al menos una válida), `503 + UNAVAILABLE` (HA inaccesible o ninguna medición utilizable); `STALE` > 60 s; `UNAVAILABLE` = ausente/`unknown`/`unavailable`; valores `STALE`/`UNAVAILABLE` = `null`; prohibido el `0` sustitutivo, las derivadas con faltantes y los balances con lecturas obsoletas | Q-4b |

### Decisiones técnicas aprobadas

| ID | Decisión |
|---|---|
| DT-1 | OpenCode usa MCP para desarrollo y diagnóstico; **el MCP no forma parte de la aplicación** |
| DT-2 | Spring Boot usará la **API REST de HA** (no MCP) para leer el estado |
| DT-3 | **No** se incorpora Spring AI en HEA-001 |
| DT-4 | **No** se incorpora persistencia en HEA-001 |
| DT-5 | **No** se modifica Home Assistant |
| DT-6 | **No** se despliega ni se publica nada |

Detalle, impacto y trazabilidad a REQ/CA en `US-001` → «Decisiones aprobadas».

## Requisitos funcionales

> Numeración `REQ-001…REQ-099`. Todos pertenecen a US-001.

| ID | Título | Historia | Prioridad | Estado | Fuente de energía / periodo | ¿Escribe en HA? |
|---|---|---|---|---|---|---|
| REQ-001 | Devolver las 5 magnitudes de potencia instantánea; producción = **AC del inversor** (`Inversor Potencia activa`, W) (D-01) | US-001 | Must | Lista para diseño (actualizado 2026-12-21) | Instantáneo (sensores existentes de HA, D-06) | No |
| REQ-002 | Valor + unidad canónica W + unidad de origen + resolución declarada por magnitud (resolución en W no documentada en `entities.yaml`: hipótesis [H] 1 W, S-12; 10 W en plantillas kW inferida del snapshot; a confirmar en diseño); conversión kW→W explícita (D-01, D-06) | US-001 | Must | Lista para diseño (actualizado 2026-12-21) | Instantáneo | No |
| REQ-003 | Normalizar signos: `import ≥ 0`, `export ≥ 0`, `net = import − export`; prohibido el crudo negativo | US-001 | Must | Lista para diseño | Instantáneo | No |
| REQ-004 | Producción y autoconsumo no negativos; negativos tratados como anomalía declarada (nunca negativo, nunca 0 silencioso; opción concreta Q-10 diferida) | US-001 | Must | Lista para diseño (actualizado 2026-12-21) | Instantáneo | No |
| REQ-005 | Mapeo a entidades de `entities.yaml` citadas literalmente; sin inventar nombres ni derivar `entity_id`; mapeo `friendly_name` → `entity_id` explícito vía REST/UI | US-001 | Must | Lista para diseño (actualizado 2026-12-21) | No aplica | No |
| REQ-006 | Balance instantáneo verificable con tolerancia **`max(50 W, 2 % del consumo)`** (D-05) | US-001 | Must | Lista para diseño (tolerancia D-05; escalada Q-9 diferida) | Instantáneo | No |
| REQ-007 | Prohibido mezclar sistemas A y B o usar energía acumulada como potencia | US-001 | Must | Lista para diseño | Instantáneo (solo B) | No |
| REQ-008 | Distinguir potencia (W) de energía acumulada (kWh); sin kWh en esta historia | US-001 | Must | Lista para diseño | No aplica | No |
| REQ-009 | Política de disponibilidad y respuesta parcial (D-07, cierra Q-4b): `200 + OK` / `200 + PARTIAL` / `503 + UNAVAILABLE`; `STALE`/`UNAVAILABLE` → `null`; sin 0 silencioso, sin derivadas con faltantes ni balances con lecturas obsoletas | US-001 | Must | Lista para diseño (D-07) | No aplica | No |
| REQ-010 | Marca temporal **real de HA** (`last_changed`/`last_updated`) por magnitud vía REST + frescura **60 s** → `STALE` (D-03, D-04) | US-001 | Must | Lista para diseño (resuelto 2026-12-21) | Instantáneo | No |
| REQ-011 | Solo lectura: solo **GET** a la API REST de HA; prohibido POST/servicios; sin MCP ni LLM en la aplicación (DT-1, DT-2, DT-3, DT-5) | US-001 | Must | Lista para diseño (actualizado 2026-12-21) | No aplica | **No** |
| REQ-012 | Trazabilidad: entidad exacta de HA que alimenta cada magnitud | US-001 | Must | Lista para diseño | No aplica | No |
| REQ-013 | Consumir solo las entidades del inventario (5 primarias + contrastes declarados); consultar por `entity_id`; no volcar las 361 | US-001 | Must | Lista para diseño (actualizado 2026-12-21) | No aplica | No |

## Requisitos no funcionales

> Numeración `REQ-100+`. Todos aplican a US-001.

| ID | Área | Requisito | Estado |
|---|---|---|---|
| REQ-101 | Rendimiento | Consulta dentro de presupuesto de latencia (provisional p95 ≤ 2 s en LAN; Q-14 diferida) sin degradar HA | Lista para diseño |
| REQ-102 | Recursos | Operar en QNAP TS-251+ con 8 GB: límite de memoria explícito, sin crecimiento por consulta, sin persistencia | Lista para diseño |
| REQ-103 | Seguridad | API **solo LAN** (D-02), autenticada y con transporte protegido (HTTPS; mecanismo a ADR); token de HA y credenciales fuera de respuestas/logs/repo; sin camino de escritura; sin Spring AI ni persistencia. Marco de REQ-109…REQ-113 | Lista para diseño (mecanismo de auth a `/design`) |
| REQ-104 | Privacidad | Leer solo las entidades necesarias (consulta por `entity_id`); si resolver `entity_id` exige leer `/api/states` completo, decisión de diseño con control de privacidad; no persistir ni registrar valores del hogar más de lo imprescindible. Concretado en REQ-112 | Lista para diseño (actualizado 2026-12-21) |
| REQ-105 | Fiabilidad | Fallo de la API REST de HA (sin respuesta, 5xx, timeout, 401/403) → **HTTP 503 + `UNAVAILABLE`** tipado (D-07); sin 200 cuando no hay ninguna medición utilizable, sin ceros ni última lectura como actual; si HA responde y alguna medición es utilizable → `200 + PARTIAL` (REQ-009) | Lista para diseño (D-07) |
| REQ-106 | Observabilidad | Registro por consulta: magnitud, entidad, resultado (OK/no disponible/obsoleto), duración, causa; sin secretos ni volcado del hogar | Lista para diseño |
| REQ-107 | Tiempo | Marcas temporales (timestamps reales de HA) y «ahora» en `Europe/Madrid` con offset correcto (CET/CEST) | Lista para diseño |
| REQ-108 | Operación | Idempotente, de solo lectura y sin estado persistente: mismas entradas → misma salida (salvo marcas temporales) | Lista para diseño |
| REQ-109 | Seguridad — auth de la API entrante | Toda petición requiere credencial válida; sin credencial/inválida/caducada → 401/403 **sin datos**; TLS; el mecanismo concreto lo elige el ADR de `/design` | Lista para diseño (nuevo 2026-12-21) |
| REQ-110 | Seguridad — cliente REST de HA | Solo GET sobre allowlist de rutas; prohibidos POST/PUT/DELETE/PATCH, `/api/services/*`, URLs dinámicas desde nombres y seguir redirects; prueba que falla ante petición no permitida | Lista para diseño (nuevo 2026-12-21) |
| REQ-111 | Seguridad — token REST de HA | Fuera del repo (entorno/gestor de secretos), nunca en respuestas/logs/errores; rotación/revocación documentada; usuario HA no-admin si HA lo permite (diseño/operación) | Lista para diseño (nuevo 2026-12-21) |
| REQ-112 | Privacidad — minimización | Mapa `entity_id` configurado/resuelto fuera de la ruta de petición; prohibido `GET /api/states` completo por consulta y como fallback; no persistir ni loggear estados completos | Lista para diseño (nuevo 2026-12-21) |
| REQ-113 | Seguridad — errores/Actuator | Errores tipados sin URL/token/stacktrace ni clases internas; sin Actuator público (health solo interno con auth si existe) | Lista para diseño (nuevo 2026-12-21) |

## Preguntas de US-001: resueltas, diferidas y bloqueantes (2026-12-21)

| ID | Resumen | Estado |
|---|---|---|
| Q-1 | Definición de producción FV | **Resuelta** (D-01) |
| Q-2 | Exposición y autenticación | **Diferida** (LAN resuelta, D-02; mecanismo a ADR; rechazo sin credencial ya cubierto por REQ-109/CA-25) |
| Q-3 | Formato/precisión de salida | **Diferida** (por defecto W entero + resolución declarada) |
| Q-4a | Antigüedad máxima | **Resuelta** (60 s, D-03) |
| Q-4b | Respuesta parcial vs error total | **Resuelta** (D-07, 2026-12-21) |
| Q-5 | Semántica de la marca temporal | **Resuelta** (timestamps reales, D-04) |
| Q-6 | Tolerancia del balance | **Resuelta** (`max(50 W, 2 % del consumo)`, D-05) |
| Q-7 | ¿Neto obligatorio? | **Diferida** (no obligatorio; si se expone, `net = import − export`) |
| Q-8 | ¿Plantilla o cálculo propio? | **Resuelta** (sensores existentes de HA, D-06) |
| Q-9 | ¿Qué hacer si el balance no cuadra? | **Diferida** (se informa coherencia; escalada a decidir) |
| Q-10 | Política ante valores anómalos | **Diferida** (mínimo: anomalía declarada, nunca negativo, nunca 0 silencioso) |
| Q-11 | Definición de autoconsumo | **Resuelta** por Q-8 (`Autoconsumo actual`) |
| Q-12 | Filtros MCP | **Obsoleta/reemplazada** por DT-2 (nueva dependencia: resolver `entity_id` y limitar la lectura) |
| Q-13 | Sensores congelados | **Resuelta** por Q-5 |
| Q-14 | Latencia y disponibilidad | **Diferida** (provisional p95 ≤ 2 s en LAN) |
| Q-15 | Multivivienda | **Diferida** (S-1: una vivienda) |
| Q-16 | ¿Batería física? | **Diferida** (S-6; riesgo R-11) |
| Q-17 | ¿Histórico/persistencia? | **Resuelta** (sin persistencia, DT-4) |

## Preguntas abiertas de producto (histórico)

> Estado a 2026-12-21. El histórico se conserva; las preguntas ya cubiertas o trasladadas se
> marcan como tales y enlazan a su destino.

1. ~~¿Cuál es el primer problema de usuario a resolver (visualizar, predecir, optimizar
   tarifa, gestionar excedentes, controlar climatización…)?~~ → **Cubierta parcialmente**: se
   elige **consultar el estado energético actual** (US-001). Predicción, tarifas, excedentes y
   climatización quedan fuera de alcance y sin historia asignada.
2. ~~¿Qué periodo y fuente de energía son prioritarios (sistema A histórico o sistema B de
   día/mes)? ¿Se requiere histórico persistido o solo estado actual?~~ → **Cubierta**: prioridad
   = **estado instantáneo** sobre la capa `Energia *` (sistema B) y medidas de dispositivo, sin
   histórico. Persistencia: **resuelta en US-001 Q-17 / DT-4 (sin persistencia)**.
3. ~~¿Se contempla escritura en Home Assistant (encender/apagar, scripts de aire) o solo
   lectura en la primera fase?~~ → **Cubierta**: primera fase **solo lectura** (REQ-011,
   CA-13). Cualquier escritura futura requerirá autorización humana explícita (regla 11).
4. ~~¿Qué datos deben persistirse y durante cuánto tiempo, dado el QNAP de 8 GB?~~ →
   **Resuelta en US-001 Q-17 / DT-4**: sin persistencia en HEA-001.
5. ~~¿Usuarios/roles previstos y requisito de acceso remoto/autenticación?~~ → **Parcialmente
   trasladada** a US-001 **Q-2**: exposición resuelta (API solo LAN, D-02); mecanismo de
   autenticación diferido a ADR de `/design`.

Preguntas de US-001 pendientes (detalle en la historia): **resueltas** Q-1, Q-4a, Q-4b (D-07),
Q-5, Q-6, Q-8, Q-11, Q-13, Q-17; **diferidas** Q-2 (mecanismo), Q-3, Q-7, Q-9, Q-10, Q-14,
Q-15, Q-16; Q-12 obsoleta. **Ninguna pregunta crítica abierta.**

## Estado de G1 (resumen)

**G1 SUPERADA** (2026-12-21, reevaluada tras el cierre de **Q-4b** con **D-07**). Los **7
criterios CUMPLE**:

| # | Criterio | Veredicto | Evidencia (síntesis) |
|---|---|---|---|
| 1 | Requisitos funcionales verificables | **CUMPLE** | REQ-001…013 con verificación por CA; REQ-009/REQ-105 contienen la política completa de D-07 |
| 2 | CA definidos y verificables | **CUMPLE** | **26/26** verificables; CA-9 con escenarios (a)…(h) |
| 3 | Fuentes energéticas identificadas | **CUMPLE** | §5.1/§5.2/§5.4 de US-001; D-01, D-06; S-12 (resolución 1 W = hipótesis) |
| 4 | Convención de signos documentada | **CUMPLE** | §Convención de US-001; `entities.yaml` `sign_convention`; CA-4, CA-5 |
| 5 | Política de datos obsoletos definida | **CUMPLE** | D-03 (60 s), D-04 (timestamps), D-07 (`null` + `PARTIAL`/`UNAVAILABLE`), REQ-010, CA-9/CA-10 |
| 6 | Seguridad y alcance establecidos | **CUMPLE** | D-02, REQ-103/104, REQ-109…113, CA-13/21/23/24/25/26; DT-1…DT-6 |
| 7 | Sin decisiones críticas pendientes | **CUMPLE** | Q-4b **Resuelta** (D-07); 9 resueltas, 8 diferidas con valor por defecto o a `/design`, Q-12 obsoleta |

Detalle y evidencia por criterio en `US-001` → «Evaluación formal de G1». Historia en estado
**Lista para diseño**; siguiente paso: **`/design HEA-001`** (los ADR pendientes figuran más
abajo). La resolución de 1 W para sensores en W sigue siendo hipótesis de trabajo (S-12), no un
hecho verificado; ninguna prueba se ha ejecutado (no hay build/tests).

## ADRs pendientes (para `architect` en `/design`; no son requisitos)

- ADR «Acceso a HA por API REST y resolución de `entity_id`» (cliente solo GET con allowlist y
  sin redirects, estrategia de mapeo `friendly_name` → `entity_id` fuera de la ruta de petición
  y control de privacidad; REQ-110, REQ-112).
- ADR «Fuente canónica de las magnitudes instantáneas (producción AC = `Inversor Potencia activa`)».
- ADR «Contrato de la API de estado energético» (esquema, resolución/formato Q-3, `net` Q-7,
  política de estados globales ya decidida en D-07).
- ADR «Frescura, timestamps reales y zona horaria» (`last_changed`/`last_updated`, 60 s, `STALE`,
  `Europe/Madrid`).
- ADR «Exposición y autenticación de la API en LAN» (LAN-only, mecanismo de autenticación y TLS,
  rechazo sin credencial, sin Actuator público; token REST de mínimo privilegio y rotación;
  REQ-103, REQ-109, REQ-111, REQ-113).
- ADR «Alcance técnico de HEA-001: sin Spring AI, sin persistencia, sin MCP en la app».
- ADR «Pruebas sin HA real y fixtures sintéticos» (declarar sintéticos los valores de
  `Inversor Potencia activa` y la resolución declarada del fixture, S-12; incluye CA-25/CA-26).
- ADR «Esqueleto Gradle y presupuesto de recursos en QNAP 8 GB».

Ver la sección «Recomendación para iniciar `/design`» y «Evaluación formal de G1» de US-001.
