# ADR-0010 — Estrategia de pruebas sin Home Assistant real, fixtures sintéticos y ArchUnit

- **Estado:** Aceptada (estrategia de pruebas delegada a `/design` por REQ-102/CA-20,
  REQ-103/CA-21, REQ-105/CA-22, REQ-109/CA-25, REQ-110/CA-26, REQ-113 y ADR-0003; sin
  versiones de dependencias fijadas aquí; validación de herramientas/versiones en la
  implementación)
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (criterios de aceptación CA-1…CA-26 y ADR-0003 R-08) y `architect`
  (pirámide, stub HTTP y organización de pruebas)
- **Requisitos relacionados:** REQ-001…REQ-013, REQ-101…REQ-113; CA-1…CA-26; `ADR-0003`
  (tres capas, ARCH-01…ARCH-13), `ADR-0004` (REST), `ADR-0005` (dominio), `ADR-0006`
  (frescura), `ADR-0007` (contrato), `ADR-0008` (auth/TLS), `ADR-0009` (alcance),
  `ADR-0011` (esqueleto Gradle)

## Contexto

### Hechos y decisiones ya fijados

- No existe proyecto Gradle, ni código, ni pruebas; **nada se ha ejecutado**. Este ADR define
  la estrategia que se aplicará cuando exista build.
- **ADR-0003 / `layered-architecture.md`:** pruebas unitarias por capa aisladas (ARCH-12),
  suite ArchUnit obligatoria (ARCH-01…ARCH-13), pruebas de integración separadas; el build
  falla si se incumple una regla de arquitectura.
- **Criterios de aceptación CA-1…CA-26** verificables con fixtures/stubs deterministas y
  revisión documental; **nunca** contra Home Assistant real (CA-9, CA-25, CA-26).
- **Fixtures:** deterministas y sintéticos; valores como `Inversor Potencia activa` son
  sintéticos (S-9); resolución declarada en el fixture (1 W/10 W, hipótesis S-12); los datos
  del snapshot 2026-12-18 son ilustrativos (importación `4.94` kW, exportación `0.00` kW,
  autoconsumo `0.36` kW, consumo `5300` W).
- **Sin secretos:** tokens de prueba ficticios; nunca credenciales reales ni `.env`.
- **QNAP/REQ-102:** el presupuesto de latencia p95 ≤ 2 s es provisional (Q-14) y se verifica
  con latencia simulada dentro de ese objetivo (CA-20); la memoria se verifica por límite
  configurado y revisión (CA-20).
- **Versiones:** ArchUnit, JUnit, Spring Test, Spring Boot patch y cualquier herramienta se
  fijan en implementación verificando documentación oficial y se registran con justificación
  (ADR-0011); no se inventan versiones.

### Fuerzas

- Las reglas energéticas deben probarse sin Spring ni HTTP (rápidas y deterministas, reloj
  fijo); el cliente REST debe probarse contra un stub HTTP local que permita verificar
  GET-only, allowlist, redirects, códigos y timeouts; la capa web debe probarse sin negocio
  real; la integración debe comprobar el cableado completo y la autenticación antes de HA.
- El stub HTTP no debe introducir dependencias con versiones no verificadas si el JDK ya
  ofrece un servidor HTTP embebido.

## Decisión

**Se adopta una pirámide de pruebas en cuatro niveles —unitarias puras de Negocio (JUnit, sin
Spring, `Clock.fixed` e interfaz de datos simulada), unitarias de Datos con el cliente real
contra un stub HTTP local basado en `com.sun.net.httpserver.HttpServer` del JDK, unitarias de
Presentación con negocio simulado y pruebas de arquitectura ArchUnit— más una suite de
integración en un *source set* `integrationTest` con el cableado Spring completo, stub de HA
y autenticación real; todos los fixtures son deterministas y sintéticos, nunca se usa Home
Assistant real y el stub HTTP es el servidor embebido del JDK (sin versión externa).**

### 1. Niveles, ubicación y comandos

| Nivel | Qué prueba | Qué simula | Ubicación | Comando |
|---|---|---|---|---|
| **Unitarias de Negocio** | Reglas energéticas (ADR-0005/0006): signos, kW→W, resolución, frescura 60/61 s, *fail-closed*, política `OK`/`PARTIAL`/`UNAVAILABLE`, `null` vs `0`, derivadas y balances con precondiciones, tolerancia `max(50 W, 2 % consumo)`, anomalía negativa, catálogo y trazabilidad | Interfaz `EnergySourceReader` de `data.client` con doble de prueba que devuelve `ReadResult`/`RawReading`; `Clock.fixed` | `src/test/java/com/homeenergyai/business/...` | `./gradlew test` |
| **Unitarias de Datos** | Adaptador REST real + cliente HTTP real contra stub: solo `GET`, allowlist, sin redirects, sin `/api/states` completo ni fallback, 404 → `NOT_FOUND`, 401/403/5xx/timeout/ilegible → fallo ascendente tipificado, clave sin `entity_id` → `NOT_CONFIGURED` sin petición, token fuera de logs/errores, mapeo JSON → `RawReading` sin lógica energética | Stub HTTP local (`com.sun.net.httpserver.HttpServer`) que registra peticiones y programa respuestas/retrasos | `src/test/java/com/homeenergyai/data/...` | `./gradlew test` |
| **Unitarias de Presentación** | Controller + mapper + tratamiento HTTP con negocio simulado: campos exactos del contrato (ADR-0007), 200 `OK`/`PARTIAL`, 503 `UNAVAILABLE`, 401/404/405, `Cache-Control: no-store` en 200 y 503, `Content-Type`, cuerpo de error sin datos internos, 401 sin invocar negocio, formato `Europe/Madrid` invierno/verano, controller solo delega | `business.service` simulado (doble de prueba); soporte de test web de Spring Boot (artefacto/anotaciones exactas a confirmar en implementación) | `src/test/java/com/homeenergyai/presentation/...` | `./gradlew test` |
| **Arquitectura** | ARCH-01…ARCH-13 sobre bytecode compilado (`layered-architecture.md`) | Nada (análisis estático) | `src/test/java/com/homeenergyai/architecture/...` | `./gradlew test` |
| **Integración** | Cableado Spring completo + filtro de autenticación + controller + negocio + datos + stub HA: CA-9(a)…(h), CA-22, CA-24, CA-25, CA-26, CA-13 de extremo a extremo; latencia simulada dentro del presupuesto provisional (CA-20) | Stub HTTP de HA + credenciales de prueba; configuración de test externalizada; **sin** HA real | `src/integrationTest/java/...` (source set propio, ADR-0011) | `./gradlew integrationTest` |

- **Aislamiento por capa (ARCH-12):** los tests de negocio no acceden a `presentation.*` ni a
  implementaciones de `data.adapter`/`data.client`; los de presentación no acceden a `data.*`;
  los de datos no acceden a `business.*`/`presentation.*`.
- **`./gradlew build`** ejecuta unitarias + arquitectura + integración (ADR-0011).
- **Estado actual: NO EJECUTADO** (no existe build ni código). No se ha consultado HA.

### 2. Herramienta de stub HTTP

- **Decisión:** usar el servidor HTTP embebido del JDK, `com.sun.net.httpserver.HttpServer`
  (módulo `jdk.httpserver` de Java 25 LTS), en las pruebas de datos y de integración. No
  requiere dependencia externa ni versión que fijar; permite:
  - registrar cada petición recibida (método, path, cabeceras, cuerpo) para afirmar
    GET-only, allowlist y cero llamadas en rechazos de autenticación;
  - programar respuestas por ruta/entidad: 200 con JSON, 404, 401, 403, 5xx, 3xx con
    `Location`, cuerpo no JSON, cuerpo sin `state`, sin marca temporal o con marca ilegible;
  - simular latencia (retraso en el handler) para timeout y presupuesto de latencia (CA-20).
- **Alternativa considerada:** WireMock u otra librería de stub; no se elige en HEA-001 para
  no introducir una dependencia con versión a verificar; si en implementación se necesitara
  (p. ej. coincidencia avanzada), se evaluará con ADR y versión verificada.
- El stub **nunca** abre conexiones a HA real; escucha en `127.0.0.1` en puerto efímero.

### 3. Fixtures y datos de prueba

- **Deterministas y sintéticos:** cada fixture declara su resolución (p. ej. 1 W para origen
  W y 10 W para origen kW) y etiqueta los valores sintéticos (producción `370` W de CA-7,
  `−50` W de CA-19). Los valores del snapshot 2026-12-18 (`4.94` kW → `4940` W, `0.00` kW →
  `0` W, `0.36` kW → `360` W, `5300` W) se usan como casos ilustrativos, no como lecturas
  reales.
- **Timestamps fijos:** `Instant` de fixture y `Clock.fixed` en negocio; casos de invierno y
  verano (`+01:00`/`+02:00`) para CA-18; frontera 60 s y 61 s para CA-9(d)/CA-10.
- **Contraste (CA-4/CA-5):** fixtures con `Medidor de energía Potencia activa` = `−4944` W y
  `+1500` W y con `Consumo actual red` = `−4.94` kW para la regla de normalización.
- **Catálogo (CA-2/CA-15):** literales exactos de `entities.yaml`, incluyendo `、` fullwidth y
  `Energia` sin tilde; variante tipográfica que no debe resolver.
- **Secretos de prueba:** valores ficticios (`test-api-token`, `test-ha-token`); nunca
  secretos reales ni `.env`.
- **Sin Home Assistant real** en ninguna suite; sin red externa.

### 4. Matriz de cobertura CA-1…CA-26 → tipo de prueba y capa

> Los CA-1…CA-19 ya se detallan en `HEA-001-dominio-y-fuentes.md` §7; aquí se completa la
> matriz con tipo de prueba y capa para los 26.

| CA | Tipo de prueba | Capa / ubicación | Notas |
|---|---|---|---|
| CA-1 | Unitaria + contrato + integración | Negocio (reglas/catálogo), Presentación (contrato), `integrationTest` | Cinco magnitudes y trazabilidad; resolución declarada en fixture |
| CA-2 | Unitaria | Negocio (catálogo) | Nombres exactos; variante tipográfica no resuelve |
| CA-3 | Unitaria | Negocio (conversor/resolución) | kW→W exacto; origen W sin conversión |
| CA-4 | Unitaria | Negocio (normalizador) | Regla de contraste con medidor firmado (fixtures) |
| CA-5 | Unitaria + contrato | Negocio + Presentación | `Consumo actual red` prohibido en crudo; `net = import − export` |
| CA-6 | Unitaria + integración | Negocio (balances) + `integrationTest` | Coherente/no coherente/no evaluable por frescura; tolerancia 106 W |
| CA-7 | Unitaria + integración | Negocio (balances) + `integrationTest` | Caso 10 W absorbido; caso 1140 W no coherente; precondición |
| CA-8 | Unitaria + integración | Negocio + Datos (stub 404) + `integrationTest` | `unavailable`/`unknown`/404 → `null` + motivo; `PARTIAL`; sin derivadas |
| CA-9 | Unitaria + contrato + integración | Negocio (a–e, g, h), Datos (f), Presentación (códigos), `integrationTest` (a–h) | Ocho escenarios (a)…(h); frontera 60/61 s; 503 sin fugas |
| CA-10 | Unitaria | Negocio (frescura, `Clock.fixed`) | `last_updated`; `STALE` > 60 s → `null`; fail-closed |
| CA-11 | Unitaria + contrato | Negocio + Presentación | Marcas por magnitud, dispersión, `generatedAt` distinta |
| CA-12 | Unitaria + integración | Negocio (catálogo) + Datos (allowlist) + `integrationTest` | Sin sistema A ni energía integrada; solo 5 primarias |
| CA-13 | Unitaria + integración + revisión | Datos (stub) + `integrationTest` + revisión de dependencias/config | Solo GET; sin MCP/Spring AI (ADR-0009) |
| CA-14 | Unitaria + contrato | Negocio + Presentación | Solo W; sin kWh en el esquema |
| CA-15 | Unitaria | Negocio (catálogo) | Literal exacto con acentos/`、` |
| CA-16 | Unitaria + integración | Datos (stub) + Negocio | Mapeo explícito; 404 → `UNAVAILABLE`; no deriva del nombre |
| CA-17 | Unitaria + integración + revisión | Negocio + `integrationTest` + revisión de dependencias/config | Determinismo con reloj fijo; sin estado entre consultas |
| CA-18 | Unitaria + contrato | Presentación + Negocio | `Europe/Madrid` en invierno y verano |
| CA-19 | Unitaria + contrato | Negocio + Presentación | Negativo → no negativo, `0` + anomalía declarada |
| CA-20 | Integración + revisión + G7 | `integrationTest` (latencia simulada dentro de p95 ≤ 2 s provisional) + revisión de límites JVM/contenedor (ADR-0011) | Medición real en despliegue G7 (autorización humana); Q-14 provisional |
| CA-21 | Unitaria + integración + revisión | Datos (token fuera de logs/errores), Presentación (respuesta sin secretos), `integrationTest` (401/403 de HA), revisión de configuración/logs y del procedimiento de rotación (ADR-0008) | Incluye 401/403 contra HA sin filtrar token/URL |
| CA-22 | Unitaria + contrato + integración | Datos (fallos 5xx/timeout/401/403/ilegible), Presentación (cuerpo 503), `integrationTest` | 503 `UNAVAILABLE` tipado; sin URL/token/stacktrace/enumeración |
| CA-23 | Revisión + integración + G7 | Revisión de configuración versionada (bind LAN, sin Actuator, sin exposición remota); `integrationTest` (sin Actuator, ruta desconocida 404); prueba manual de conectividad externa en G7 (autorización) | La conectividad externa se evidencia en despliegue |
| CA-24 | Integración + revisión | `integrationTest` (sin escrituras/ficheros; `Cache-Control: no-store` en 200 y 503); revisión de dependencias/configuración (sin BD/caché/persistencia) | Sin estado tras reinicio (sin persistencia) |
| CA-25 | Unitaria + integración | Presentación (sin credencial/inválida/revocada → 401 sin datos y cero interacciones con negocio); `integrationTest` (stub HA registra **cero llamadas**; credencial válida + HA caído → 503) | Parametrizado con el mecanismo de ADR-0008 |
| CA-26 | Unitaria + integración + revisión | Datos (stub: petición no permitida falla, 3xx no se sigue, sin `/api/states` completo ni URL dinámica); `integrationTest`; revisión del cliente | Falla si se emite una petición no permitida |

**Huecos declarados:** CA-20 (latencia real y memoria en QNAP), CA-23 (conectividad externa) y
parte de CA-21 (revisión de logs en ejecución real) requieren el despliegue G7 con
autorización humana; en HEA-001 se verifican con revisión de configuración y pruebas con
límites/stubs. Q-14 (latencia objetivo) sigue diferida.

### 5. Pruebas de arquitectura (ArchUnit)

- Suite en `src/test/java/com/homeenergyai/architecture/` con las reglas ARCH-01…ARCH-13 de
  `layered-architecture.md`; el build falla si se incumple cualquier regla.
- **Versión de ArchUnit:** a confirmar en implementación (compatibilidad con Java 25 LTS y el
  framework de pruebas del proyecto), registrada en ADR-0011/build; si la importación de
  clases de test para ARCH-12 no fuera sencilla en la versión elegida, se sustituye por
  reglas equivalentes documentadas (nota de `layered-architecture.md`).
- Las pruebas de arquitectura son parte de `./gradlew test` (no se crea tarea separada salvo
  que ADR-0011 lo justifique).

### 6. Evidencias y estado

- **Evidencia exigida cuando exista build:** salida real de `./gradlew test` y
  `./gradlew integrationTest` (y `./gradlew build`) con todas las suites en verde; informe de
  cobertura de la matriz CA-1…CA-26; revisión de configuración/dependencias/logs por
  `code-reviewer`/`security-reviewer`.
- **Estado hoy: NO EJECUTADO.** No hay proyecto Gradle, ni `src/test`, ni
  `src/integrationTest`, ni dependencias declaradas, ni ninguna prueba ejecutada; no se ha
  consultado HA.

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes / coste | Motivo de descarte |
|---|---|---|---|
| **Stub HTTP con `com.sun.net.httpserver.HttpServer` del JDK (elegido)** | Sin dependencia externa ni versión a verificar; control total de respuestas, redirects y retrasos; registra peticiones | API algo verbosa; hay que montar helpers de fixture | Se elige: mínimo coste y sin versiones inventadas |
| **WireMock u otra librería de stub** | API cómoda, coincidencias avanzadas | Dependencia con versión a verificar; más peso | Descartada en HEA-001; revisable con ADR si se necesita |
| **Probar contra Home Assistant real o una instancia de desarrollo** | Máxima fidelidad | Contradice CA-9/CA-25/CA-26 («sin HA real»), no determinista, riesgo de tocar HA, depende de red/credenciales | Descartada |
| **Pruebas de negocio con Spring (`@SpringBootTest`)** | Menos dobles | Lentas, acoplan reglas a Spring, dificultan reloj fijo y ARCH-12 | Descartada: negocio puro sin Spring |
| **Un único source set para unitarias e integración** | Build más simple | Mezcla pruebas lentas/Spring con unitarias; dificulta `./gradlew test` rápido y ARCH-12 | Descartada: `integrationTest` separado (ADR-0011) |
| **Fixtures "reales" copiados de HA sin marcar** | Realismo | Valores no verificados (S-9/S-11/S-12); riesgo de confundir hipótesis con hechos | Descartada: fixtures sintéticos etiquetados |
| **Tarea separada `architectureTest`** | Aísla reglas | No aporta en HEA-001; `./gradlew test` debe fallar igualmente | Descartada salvo justificación en ADR-0011 |

## Consecuencias

- **Positivas:**
  - Pruebas rápidas y deterministas por capa; reglas energéticas sin Spring; cliente REST
    verificable sin HA real; contrato HTTP verificado campo a campo; autenticación comprobada
    antes de HA; arquitectura protegida por ArchUnit.
  - Sin dependencia de stub externa ni versiones inventadas.
  - Matriz CA-1…CA-26 completa con capa y tipo de prueba.
- **Negativas / costes:**
  - Hay que construir helpers de fixture y el stub JDK (más código de prueba inicial).
  - La integración requiere levantar contexto Spring y configurar credenciales de prueba.
  - Algunos CA (20, 23 y parte de 21) no se cierran completamente sin despliegue G7.
- **Riesgos y mitigaciones:**
  - **Fixtures que deriven en "verdad" no verificada:** etiquetado sintético y resolución
    declarada; revisión en `code-reviewer`.
  - **Reglas ArchUnit con falsos positivos (ARCH-11/ARCH-12):** validar con la primera
    compilación real; ajustar la expresión de la regla sin relajarla (ADR-0003 §7).
  - **Versiones no fijadas (ArchUnit/JUnit/Spring Boot):** se fijan en implementación con
    documentación oficial y se registran (ADR-0011).
  - **Tiempo de suite de integración:** mantener pocas pruebas de integración de alto valor
    y cubrir el resto en unitarias.
- **Impacto en seguridad:** fixtures sin secretos reales; stub solo en `127.0.0.1`; pruebas de
  ausencia de token en logs/errores.
- **Impacto en operación (QNAP 8 GB):** las pruebas no se ejecutan en QNAP; los límites de
  memoria se revisan en ADR-0011 y se miden en G7.
- **Impacto en CI/despliegue:** comandos previstos `./gradlew test` y
  `./gradlew integrationTest`; pipeline en la fase de Docker/CI (devops), sin publicar.

## Implementación y verificación

- **Áreas implicadas (cuando exista build):** `src/test/java/**` (unitarias por capa +
  `architecture`), `src/integrationTest/java/**` y recursos de fixture, configuración de test
  sin secretos reales. `test-engineer` escribe las pruebas; `backend-developer` deja las
  costuras necesarias (interfaces, configuración inyectable).
- **Estado hoy: NO EJECUTADO.** Sin proyecto Gradle, código, pruebas ni ejecución; no se ha
  consultado HA.
- **Verificación exigida:** `./gradlew test`, `./gradlew integrationTest`, `./gradlew build`
  en verde; matriz CA-1…CA-26 con evidencia por fila; revisión de seguridad de logs/config.

## Revisión futura

Se reabrirá este ADR, con aprobación humana y ADR nuevo cuando proceda, si:

- se elige otra herramienta de stub HTTP (p. ej. WireMock) o una versión concreta de
  ArchUnit/JUnit que cambie la estrategia;
- se añaden pruebas de rendimiento/carga formales o de contrato entre servicios;
- se incorpora despliegue/CI (fase Docker) con pruebas de integración en contenedor;
- cambia la arquitectura de capas (ADR-0003) o se añaden capas;
- se autoriza un spike o prueba de solo lectura contra HA real (fuera de esta estrategia).
