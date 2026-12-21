# Arquitectura en tres capas — modelo, paquetes y reglas

> Estado: **vigente** (decisión vinculante del usuario, 2026-12-21; registrada en
> [`ADR-0003`](../adr/ADR-0003-arquitectura-tres-capas.md)).
> **No hay código ni proyecto Gradle todavía**: este documento describe la estructura y las
> reglas que deberán cumplirse cuando se cree. Ninguna regla ArchUnit se ha ejecutado aún.

## 1. Las tres capas y la dirección permitida

```text
                        ┌──────────────────────────────────────────────────────┐
  Petición HTTP (LAN,   │  CAPA 1 · PRESENTACIÓN                               │
  autenticada) ────────►│  controllers REST · DTO · mapeo dominio↔DTO ·        │
                        │  tratamiento HTTP (200/503, cabeceras, errores)      │
                        └───────────────────────┬──────────────────────────────┘
                                                │  permitido (único sentido)
                                                ▼
                        ┌──────────────────────────────────────────────────────┐
                        │  CAPA 2 · NEGOCIO                                    │
                        │  servicios · modelo de dominio · reglas energéticas  │
                        │  (signos, unidades, resolución, frescura 60 s,       │
                        │  tolerancia, política OK/PARTIAL/UNAVAILABLE) ·      │
                        │  validaciones · cálculos · mapeo crudo→dominio       │
                        └───────────────────────┬──────────────────────────────┘
                                                │  permitido (único sentido)
                                                ▼
                        ┌──────────────────────────────────────────────────────┐
                        │  CAPA 3 · ACCESO A DATOS                             │
                        │  interfaz de lectura · cliente REST de HA (solo GET, │
                        │  allowlist, sin redirects) · adaptadores · mapeo     │
                        │  JSON→lectura cruda · persistencia futura (vacía)    │
                        └───────────────────────┬──────────────────────────────┘
                                                │  HTTPS GET /api/states/<entity_id>
                                                ▼
                                     Home Assistant 2026.12.2 (API REST)
```

**Permitido:** `Presentación → Negocio → Datos` y las dependencias dentro de una misma capa.
**Prohibido:**

- `Datos → Negocio` y `Datos → Presentación` (dependencias inversas).
- `Negocio → Presentación` (dependencia inversa).
- `Presentación → Datos` (salto de capa: controller que llama al cliente de HA).
- Lógica de negocio o reglas energéticas fuera de negocio.
- DTO HTTP usados como modelo de dominio (en negocio o datos).

## 2. Paquetes para HEA-001 (confirmados)

> **Confirmado por [`ADR-0011`](../adr/ADR-0011-esqueleto-gradle-y-despliegue-qnap.md)
> (2026-12-21).** El **paquete base** es `com.homeenergyai` y los subpaquetes por capa son
> los de este apartado; no se crean capas ni paquetes transversales nuevos. Los nombres
> exactos de clases se confirman en implementación (propuestas en
> [`HEA-001-dominio-y-fuentes.md`](HEA-001-dominio-y-fuentes.md)). Es coherente con Java 25
> LTS y Spring Boot 4.x (paquetes por capa, `record` para DTO y valores inmutables,
> inyección por constructor).

```text
com.homeenergyai                      ← paquete base confirmado; clase de arranque Spring Boot
├── presentation                      ← CAPA 1 · PRESENTACIÓN
│   ├── controller                    ← @RestController (endpoints REST)
│   ├── dto                           ← records de petición y respuesta HTTP
│   ├── mapper                        ← mapeo dominio → DTO (solo presentación)
│   └── http                          ← tratamiento HTTP: códigos 200/503, Cache-Control,
│                                       errores tipados, autenticación entrante
├── business                          ← CAPA 2 · NEGOCIO
│   ├── service                       ← @Service: casos de uso (orquestación)
│   ├── model                         ← modelo de dominio (magnitudes, valores, estados,
│   │                                   frescura, balance); sin Spring Web/Jackson
│   ├── rule                          ← reglas energéticas: signos, kW→W, resolución,
│   │                                   frescura 60 s, tolerancia max(50 W, 2 %),
│   │                                   política OK/PARTIAL/UNAVAILABLE, prohibición del 0
│   └── mapper                        ← lectura cruda → modelo de dominio (aplica reglas)
└── data                              ← CAPA 3 · ACCESO A DATOS
    ├── client                        ← interfaz de lectura + cliente REST de HA
    │                                   (solo GET, allowlist, sin redirects)
    ├── adapter                       ← adaptador de lectura; traduce fallos a error tipado
    ├── mapper                        ← JSON de HA → lectura cruda (sin interpretar dominio)
    ├── model                         ← lectura cruda (valor tal cual, unidad reportada,
    │                                   last_changed/last_updated); no es dominio ni DTO
    ├── config                        ← configuración del cliente HTTP, token, timeouts
    └── repository                    ← reservado para persistencia futura (vacío en HEA-001,
                                        DT-4)
```

Notas:

- **No son capas adicionales**: son subpaquetes dentro de las tres capas obligatorias.
- La **configuración de Spring** se ubica en el subpaquete de la capa a la que sirve
  (`presentation.http` para seguridad/entrada; `data.config` para el cliente HTTP y el token).
  No se crea un paquete `config` transversal ni una cuarta capa.
- La **clase de arranque** (`@SpringBootApplication`, nombre a confirmar) vive en el paquete
  base y no constituye una capa.
- Las **interfaces que negocio consume** (p. ej. la lectura del estado energético) se
  declaran en `data.client`; las implementaciones viven en `data.adapter`. Así la dirección de
  dependencia sigue siendo `Negocio → Datos` y no se invierte.

## 3. Dependencias permitidas y prohibidas por paquete

### 3.1 Matriz por capa

| Origen (fila) → Destino (columna) | `presentation` | `business` | `data` |
|---|---|---|---|
| **`presentation`** | Permitido (dentro de la capa) | **Permitido** | **PROHIBIDO** (R-04, R-05) |
| **`business`** | **PROHIBIDO** (R-04) | Permitido | **Permitido** |
| **`data`** | **PROHIBIDO** (R-04) | **PROHIBIDO** (R-04, R-07) | Permitido |

### 3.2 Matriz por subpaquete (confirmada)

| Paquete origen | Puede depender de | Prohibido |
|---|---|---|
| `presentation.controller` | `presentation.dto`, `presentation.mapper`, `presentation.http`, `business.service`, `business.model` | `data.*`, `business.rule.*`, `business.mapper.*`, cualquier otro |
| `presentation.dto` | JDK y, si el contrato lo exige, anotaciones de serialización | `business.*`, `data.*` |
| `presentation.mapper` | `presentation.dto`, `business.model` | `data.*`, `business.rule.*` |
| `presentation.http` | `presentation.dto`, `business.model`, `business.service` (para traducir excepciones tipadas) | `data.*`, secretos de HA |
| `business.service` | `business.model`, `business.rule`, `business.mapper`, `data.client` (interfaces), `data.model` | `presentation.*`, `data.adapter.*`, `data.config.*`, `data.repository.*` |
| `business.model` | JDK (tipos de valor, `Instant`, `BigDecimal`, …) | `presentation.*`, `data.*`, Spring Web, Jackson |
| `business.rule` | `business.model` | `presentation.*`, `data.*` |
| `business.mapper` | `business.model`, `business.rule`, `data.model` | `presentation.*`, `data.adapter.*`, `data.config.*` |
| `data.client` | `data.model`, `data.mapper`, `data.config` | `presentation.*`, `business.*` |
| `data.adapter` | `data.client`, `data.model`, `data.mapper`, `data.config` | `presentation.*`, `business.*` |
| `data.mapper` | `data.model` | `presentation.*`, `business.*` |
| `data.model` | JDK | `presentation.*`, `business.*`, `data.client.*` (evitar ciclos) |
| `data.config` | framework de configuración de Spring | `presentation.*`, `business.*` |
| `data.repository` (reservado) | — (hoy vacío) | `presentation.*`, `business.*` |

## 4. Catálogo de reglas ArchUnit

> **Versión de ArchUnit: no fijada.** Se decidirá y justificará en la implementación
> verificando compatibilidad con Java 25 LTS y el framework de pruebas del proyecto, y se
> registrará en el build (ADR-0010, ADR-0011). Las reglas se describen por su **semántica**;
> la forma exacta de la API de ArchUnit (p. ej. `layeredArchitecture()` frente a
> `noClasses()`) se ajustará a la versión elegida. Las reglas se aplican a las clases
> compiladas de producción y, donde se indica, a las de test.

Convenciones: `<base>` = paquete base confirmado (`com.homeenergyai`, ADR-0011);
«prohibición» = regla del usuario R-01…R-10 de ADR-0003.

| ID | Nombre de la regla | Qué exige / prohíbe (semántica ArchUnit) | Prohibición del usuario | REQ/CA que protege |
|---|---|---|---|---|
| **ARCH-01** | `dependencias_solo_hacia_abajo_entre_capas` | Arquitectura por capas: `presentation` solo puede ser accedida por `presentation`; `business` solo por `presentation` (y `business`); `data` solo por `business` (y `data`). Ninguna capa accede a otra en sentido inverso | R-04 | REQ-103, REQ-110 |
| **ARCH-02** | `presentacion_no_accede_a_datos` | Ninguna clase de `<base>.presentation..` depende de `<base>.data..` (refuerza ARCH-01 de forma explícita y trazable) | R-04, R-05 | REQ-110, REQ-112, REQ-113 |
| **ARCH-03** | `negocio_no_accede_a_presentacion` | Ninguna clase de `<base>.business..` depende de `<base>.presentation..` | R-04, R-06 (DTO como dominio) | REQ-009 |
| **ARCH-04** | `datos_no_accede_a_negocio_ni_presentacion` | Ninguna clase de `<base>.data..` depende de `<base>.business..` ni de `<base>.presentation..` | R-04, R-06 (lógica energética en cliente REST) | REQ-110, REQ-111 |
| **ARCH-05** | `controller_solo_invoca_servicios_de_negocio` | Las clases de `<base>.presentation.controller..` solo pueden acceder a `<base>.presentation..`, `<base>.business.service..` y `<base>.business.model..`. Prohibido acceder a `<base>.business.rule..`, `<base>.business.mapper..`, `<base>.data..` | R-05, R-06 | REQ-006, REQ-009, REQ-113 |
| **ARCH-06** | `firmas_de_controller_solo_con_dtos` | Los métodos públicos de `<base>.presentation.controller..` solo usan en parámetros y retorno tipos de `<base>.presentation.dto..` o tipos del framework HTTP; prohibido exponer tipos de `business.model` o de `data.model` | R-06 (DTO ≠ dominio), R-08 | REQ-113 |
| **ARCH-07** | `negocio_y_datos_no_usan_dtos_http` | Ninguna clase de `<base>.business..` ni de `<base>.data..` depende de `<base>.presentation.dto..` | R-06 (prohibido DTO HTTP como modelo de dominio) | REQ-009, REQ-113 |
| **ARCH-08** | `modelo_de_dominio_aislado_en_negocio` | Las clases de `<base>.business.model..` no dependen de `<base>.presentation..`, `<base>.data..`, ni de paquetes de Spring Web/Jackson/HTTP | R-02, R-06 | REQ-002, REQ-007, REQ-008 |
| **ARCH-09** | `reglas_energeticas_solo_en_negocio` | Clases cuyo nombre coincide con patrones de cálculo/normalización/validación energética (`*Calculator*`, `*Normalizer*`, `*Balance*`, `*Tolerance*`, `*Freshness*`, `*Validator*`, `*Converter*`) deben residir en `<base>.business..`; prohibidas en `<base>.data..` y `<base>.presentation.controller..` | R-06, R-07 | REQ-002, REQ-003, REQ-004, REQ-006, REQ-009, REQ-010 |
| **ARCH-10** | `sin_ciclos_entre_paquetes_de_capa` | Los subpaquetes de las tres capas (y los paquetes del paquete base) no forman ciclos de dependencia (`slices` libres de ciclos) | R-04 | REQ-103 |
| **ARCH-11** | `inyeccion_solo_por_constructor` | Prohibido `@Autowired`, `@Inject` o `@Resource` en campos y métodos de las clases de producción de las tres capas; los campos de dependencia de clases anotadas `@RestController`, `@Service`, `@Component` o `@Repository` deben ser `private final` inicializados en constructor; prohibida la inyección por setter. Excluidas `@Configuration` y la clase de arranque | R-07 | REQ-102 |
| **ARCH-12** | `pruebas_unitarias_aisladas_por_capa` | Sobre clases de test: los tests de `<base>.business..` no acceden a `<base>.presentation..` ni a adaptadores concretos (`<base>.data.adapter..`, `<base>.data.client..` implementaciones), solo a las interfaces y a `data.model` que simulan; los tests de `<base>.presentation..` no acceden a `<base>.data..`; los tests de `<base>.data..` no acceden a `<base>.business..` ni a `<base>.presentation..` | R-08 | REQ-104, CA-13 |
| **ARCH-13** | `nomenclatura_de_capas` (informativa) | Clases de `<base>.presentation.controller..` anotadas `@RestController` y con nombre terminado en `Controller`; clases de `<base>.business.service..` anotadas `@Service`; adaptadores en `<base>.data..` con sufijo `Client`, `Adapter` o `Mapper` | R-01, R-02, R-03 | — |

Notas de aplicación:

- **ARCH-09 y ARCH-12** son heurísticas de apoyo: ArchUnit inspecciona bytecode, no
  semántica. Una regla energética escrita «a mano» dentro de un cliente REST con un nombre que
  no coincida con los patrones solo se detecta por revisión de código y por pruebas unitarias
  de negocio. La revisión (`code-reviewer`, `security-reviewer`) sigue siendo obligatoria.
- La exclusión de `@Configuration` y de la clase de arranque en ARCH-11 debe acotarse en la
  implementación para evitar falsos positivos; se validará con la primera compilación real.
- ARCH-12 requiere importar también las clases de test (opción de importación de ArchUnit
  correspondiente a la versión elegida); si la versión seleccionada no lo permitiera de forma
  sencilla, se sustituirá por reglas equivalentes y se documentará en el ADR del esqueleto.
- Toda regla nueva o relajada debe justificarse en un ADR y no puede contradecir R-01…R-10.

## 5. Estrategia de pruebas unitarias por capa

| Capa | Qué se prueba | Qué se simula (mock/stub) | Dónde viven las pruebas | Fuera de esta capa |
|---|---|---|---|---|
| **Presentación** (`presentation`) | Mapeo dominio → DTO; códigos HTTP 200/503/401; cabecera `Cache-Control: no-store`; cuerpo de error tipado sin datos internos; rechazo 401 **sin** invocar negocio; formato de marcas temporales en `Europe/Madrid`; que el controller solo delega; contrato ADR-0007 | Servicio de negocio (`business.service`) simulado; soporte de test web de Spring Boot (artefacto/anotaciones exactas a confirmar en implementación, ADR-0010) | `src/test/java/<base>/presentation/...` | Reglas energéticas (se prueban en negocio); llamadas reales a HA |
| **Negocio** (`business`) | Normalización de signos (`import ≥ 0`, `export ≥ 0`, `net = import − export`); conversión kW→W y resolución declarada; frescura 60 s / 61 s y *fail-closed*; política `OK`/`PARTIAL`/`UNAVAILABLE`; `null` frente a `0`; derivadas no calculadas con faltantes; tolerancia `max(50 W, 2 % del consumo)`; no mezcla A/B; anomalía negativa; trazabilidad por magnitud | Interfaz de lectura de la capa de datos (`data.client`) con stubs/mocks; reloj inyectado (`java.time.Clock`) para la frontera de 60 s | `src/test/java/<base>/business/...` | Arranque de Spring, HTTP entrante, JSON de HA |
| **Acceso a datos** (`data`) | Solo GET y allowlist; sin redirects; sin `GET /api/states` completo ni *fallback*; token fuera de logs/errores; traducción de 401/403/5xx/timeout/404 a error tipificado; mapeo JSON de HA → lectura cruda **sin** interpretar unidades ni signos | Stub HTTP local basado en `com.sun.net.httpserver.HttpServer` del JDK (ADR-0010); **nunca** Home Assistant real | `src/test/java/<base>/data/...` | Reglas energéticas y política de estados |
| **Arquitectura** | ARCH-01…ARCH-13 sobre el bytecode compilado | Nada (análisis estático; ArchUnit, versión a confirmar, ADR-0010/ADR-0011) | `src/test/java/<base>/architecture/...` | Comportamiento funcional |
| **Integración** (no unitaria) | Cableado Spring completo, CA-9 (a)…(h), CA-22, CA-25, CA-26 de extremo a extremo; latencia simulada (CA-20) | Stub de HA + credenciales de prueba (autenticación real) | `src/integrationTest/java/...` (source set propio, ADR-0010/ADR-0011) | — |

## 6. Verificación del cumplimiento

- **Comando previsto** (cuando exista proyecto Gradle): `./gradlew test` (unitarias por capa
  + pruebas de arquitectura) y `./gradlew integrationTest` (suite de integración en
  `src/integrationTest`, ADR-0010/ADR-0011); `./gradlew build` ejecuta todo. El build debe
  fallar si se incumple cualquier regla ARCH-01…ARCH-13.
- **Hoy: NO EJECUTADO.** No existe proyecto Gradle, ni `src/main`, ni `src/test`, ni
  `src/integrationTest`, ni dependencias declaradas. No hay evidencia de ejecución de ninguna
  regla ArchUnit.
- **Evidencia exigida** al implementar: salida real de `./gradlew test` con las pruebas de
  arquitectura en verde, y revisión de conformidad con R-01…R-10 por `code-reviewer` y
  `security-reviewer`.

## 7. Gobierno

- Cualquier **capa adicional** (p. ej. orquestación de IA, mensajería, modelo de lectura CQRS,
  puertos/adaptadores) requiere **aprobación humana explícita** y un **ADR nuevo**; no se crea
  por iniciativa de un agente (R-10, ADR-0003).
- Los subpaquetes dentro de las tres capas pueden ajustarse en el diseño de HEA-001 sin
  cambiar de capa; el diseño de HEA-001 los confirma en
  [`ADR-0011`](../adr/ADR-0011-esqueleto-gradle-y-despliegue-qnap.md). Cualquier cambio de
  capa o de dirección de dependencia reabre ADR-0003.
- Cualquier excepción a una regla ArchUnit debe documentarse en un ADR y aprobarse; no se
  desactiva una regla sin justificación registrada.

## 8. Decisiones de HEA-001 que aplican esta arquitectura

| ADR | Decisión | Dónde impacta en las capas |
|---|---|---|
| [`ADR-0004`](../adr/ADR-0004-acceso-rest-ha-y-resolucion-entity-id.md) | Acceso REST y `entity_id` | `data.client`/`adapter`/`mapper`/`model`/`config`; consumo desde `business.service`/`mapper` |
| [`ADR-0005`](../adr/ADR-0005-fuentes-unidades-signos-y-tolerancias.md) | Fuentes, unidades, signos, tolerancias | Todas las reglas en `business.model`/`rule`/`mapper`/`service`; `data.*` sin lógica |
| [`ADR-0006`](../adr/ADR-0006-frescura-timestamps-y-estados.md) | Frescura, timestamps, estados | `business.rule`/`service`; formato en `presentation.mapper`; marcas crudas en `data.model`/`mapper` |
| [`ADR-0007`](../adr/ADR-0007-contrato-de-la-api-de-estado-energetico.md) | Contrato API | DTO en `presentation.dto`; mapeo en `presentation.mapper`; códigos/cabeceras/errores en `presentation.http`; estado en `business` |
| [`ADR-0008`](../adr/ADR-0008-exposicion-lan-autenticacion-y-tls.md) | LAN, auth, TLS | Filtro y configuración TLS en `presentation.http`; token de HA y truststore en `data.config`; secretos separados por capa |
| [`ADR-0009`](../adr/ADR-0009-alcance-tecnico-sin-spring-ai-persistencia-ni-mcp.md) | Sin Spring AI/MCP/persistencia/escritura | Sin capas nuevas; `data.repository` vacío; sin Actuator |
| [`ADR-0010`](../adr/ADR-0010-estrategia-de-pruebas-sin-ha-real.md) | Pruebas y ArchUnit | `src/test` por capa + `architecture`; `src/integrationTest`; ARCH-12 |
| [`ADR-0011`](../adr/ADR-0011-esqueleto-gradle-y-despliegue-qnap.md) | Esqueleto Gradle/QNAP | Paquete base `com.homeenergyai` confirmado; un módulo; límites operativos |
