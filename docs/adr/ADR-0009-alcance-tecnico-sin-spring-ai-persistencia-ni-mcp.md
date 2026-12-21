# ADR-0009 — Alcance técnico de HEA-001: sin Spring AI, sin MCP, sin persistencia y sin escritura

- **Estado:** Aceptada (fija decisiones ya aprobadas por el usuario: DT-1, DT-2, DT-3, DT-4,
  DT-5 y DT-6; no incorpora tecnología nueva)
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (DT-1…DT-6)
- **Requisitos relacionados:** REQ-011, REQ-013, REQ-102, REQ-103, REQ-104, REQ-108,
  REQ-110, REQ-112; CA-13, CA-17, CA-24, CA-26; `ADR-0002` (línea base de stack),
  `ADR-0003` (tres capas), `ADR-0004` (acceso REST), `ADR-0008` (LAN/auth/TLS),
  `ADR-0010` (pruebas), `ADR-0011` (esqueleto Gradle/QNAP)

## Contexto

### Hechos y decisiones ya fijados

- **DT-1:** la aplicación **no** usa el MCP de Home Assistant; el MCP queda solo para
  desarrollo/diagnóstico con OpenCode.
- **DT-2:** Spring Boot usa la **API REST de Home Assistant** (no MCP) para leer el estado.
- **DT-3:** **no** se incorpora Spring AI ni LLM en HEA-001.
- **DT-4:** **no** se incorpora persistencia en HEA-001 (sin base de datos, sin histórico,
  sin caché persistente; cierra Q-17).
- **DT-5:** la aplicación **no** modifica HA: solo lectura por `GET` (REQ-011, REQ-110).
- **DT-6:** no se despliega ni se publica nada en HEA-001 (puerta G7 humana).
- **REQ-108 / CA-24:** sin estado persistente, sin caché de respuestas y sin crecimiento de
  estado en memoria entre consultas.
- **REQ-102:** operar en QNAP TS-251+ con 8 GB; límite de memoria explícito y sin
  acumulación de estado.
- **REQ-113 / CA-23:** sin Actuator público.
- La línea base de stack (`ADR-0002`) menciona Spring AI y MCP como capacidades del proyecto;
  HEA-001 las excluye expresamente y este ADR fija el alcance técnico de la historia.

### Fuerzas

- La historia es una consulta de solo lectura de cinco magnitudes instantáneas; no necesita
  IA, ni persistencia, ni herramientas MCP.
- Cada dependencia añadida es superficie de ataque, consumo en QNAP y deuda de
  mantenimiento; el principio es el mínimo necesario.
- Las prohibiciones deben ser verificables (revisión de dependencias, pruebas que fallen si
  aparece una dependencia prohibida).

## Decisión

**HEA-001 se implementa exclusivamente con Spring Boot Web (cliente HTTP, validación y
serialización Jackson provista por el BOM), el cliente HTTP del JDK para HA y dependencias de
prueba; quedan expresamente prohibidos Spring AI/LLM, cualquier SDK o cliente MCP, JPA/JDBC/
Spring Data/cualquier base de datos o driver, cachés (Redis, Caffeine, caché de Spring),
Actuator público, mensajería y cualquier camino de escritura hacia Home Assistant.**

### 1. Decisiones fijadas

| Decisión | Contenido | Verificación |
|---|---|---|
| DT-1 | La aplicación no incluye cliente MCP ni conoce el protocolo MCP; el MCP solo lo usa OpenCode fuera de la aplicación | Revisión de dependencias + prueba que falla si existe una clase MCP en el classpath |
| DT-2 | La lectura de HA se hace por API REST (`GET /api/states/<entity_id>`, ADR-0004) | Pruebas de datos con stub HTTP (CA-26) |
| DT-3 | Sin Spring AI ni LLM ni proveedor de IA | Revisión de dependencias + prueba de ausencia de clases `org.springframework.ai.*` |
| DT-4 | Sin persistencia: sin base de datos, sin ORM, sin ficheros de datos del hogar, sin caché persistente ni en memoria entre consultas | Revisión de dependencias/configuración + pruebas de CA-24/CA-17 |
| DT-5 | Sin escritura en HA: solo `GET`; prohibidos POST/PUT/DELETE/PATCH y `/api/services/*` | Prueba que falla ante petición no permitida (CA-13, CA-26) |
| DT-6 | Sin despliegue ni publicación en HEA-001 | No hay Dockerfile/pipeline en esta historia; puerta G7 humana |

### 2. Dependencias permitidas y prohibidas

> Los **nombres exactos de artefactos y las versiones** de Spring Boot 4.x, Jackson,
> validación, JUnit, Spring Test y ArchUnit **no se fijan en este ADR**: se resuelven en la
> implementación verificando la documentación oficial y se registran con justificación en
> `ADR-0011`/build (sin inventar versiones).

**Permitidas (mínimo necesario):**

- Spring Boot Web (servidor embebido, `@RestController`, filtros `jakarta.servlet`).
- Soporte de validación de configuración (`@ConfigurationProperties` + Jakarta Bean
  Validation, provisto por el starter correspondiente del BOM).
- Jackson (JSON de la API y lectura de la respuesta de HA), provisto por el BOM de Spring Boot.
- Cliente HTTP del JDK (`java.net.http.HttpClient`, parte de Java 25 LTS) para llamar a HA
  con control de `GET`, redirects y timeouts; no requiere dependencia externa.
- Dependencias de prueba: soporte de test de Spring Boot (JUnit incluido), ArchUnit como
  `testImplementation` (versión a confirmar) y el stub HTTP basado en
  `com.sun.net.httpserver.HttpServer` del JDK (ADR-0010).
- Opcional: procesador de metadatos de configuración de Spring Boot si se usa (sin versión
  propia, vía BOM).

**Prohibidas explícitamente en HEA-001:**

| Categoría | Ejemplos / artefactos | Motivo |
|---|---|---|
| IA / LLM | `spring-ai-*`, SDK de proveedores de IA, LangChain4j, etc. | DT-3; no necesario para HEA-001 |
| MCP | SDK/cliente MCP de cualquier lenguaje, dependencias del servidor MCP de HA | DT-1, DT-2 |
| Persistencia relacional | Spring Data JPA, Hibernate, JDBC, Flyway/Liquibase, HikariCP | DT-4, REQ-102 |
| Bases de datos / drivers | H2, PostgreSQL, MySQL, SQLite, MongoDB, etc. | DT-4, CA-24 |
| Caché | Redis, Caffeine, Ehcache, `spring-boot-starter-cache`, caché HTTP intermedia | REQ-108, CA-24 |
| Actuator público | `spring-boot-starter-actuator` con endpoints expuestos | REQ-113, CA-23 |
| Mensajería / integración | Kafka, RabbitMQ, etc. | No necesario; consumo QNAP |
| Seguridad de usuarios | OAuth/OIDC, Keycloak, Spring Security con store de usuarios | ADR-0008: token estático sin usuarios |
| Escritura HA | Cliente de servicios REST de HA, llamadas a `/api/services/*` | DT-5, REQ-110 |

### 3. Cómo se hace cumplir

- **Revisión de dependencias:** `code-reviewer`/`security-reviewer` revisan el build
  (`build.gradle.kts` y árbol de dependencias con `./gradlew dependencies`) contra las listas
  anteriores.
- **Pruebas de ausencia:** prueba unitaria/estructural que falla si `org.springframework.ai.*`
  o una clase de cliente MCP está presente en el classpath (verificación por reflexión/
  `Class.forName` esperando `ClassNotFoundException` o inspección equivalente; detalle en
  implementación).
- **Pruebas de comportamiento:** CA-13/CA-26 (solo GET), CA-24 (sin escrituras/ficheros y
  `Cache-Control: no-store`), CA-17 (determinismo).
- **Sin archivos de datos:** `data.repository` queda vacío (ADR-0003); el contenedor no
  monta volúmenes de datos del hogar (solo keystore/truststore y configuración).

### 4. Ubicación en las tres capas (ADR-0003)

- Las restricciones no crean capas ni paquetes nuevos: se reflejan en los subpaquetes
  existentes (`presentation`, `business`, `data`).
- La ausencia de IA evita cualquier capa de orquestación de IA; la ausencia de persistencia
  deja `data.repository` vacío; la ausencia de MCP concentra toda la integración en
  `data.adapter`/`data.client` con REST.
- Una futura historia con IA o persistencia requerirá **ADR nuevo**, **aprobación humana**
  (ADR-0003 R-10 para capas adicionales) y no podrá romper la dirección de dependencias.

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes / coste | Motivo de descarte |
|---|---|---|---|
| **Incluir Spring AI y MCP en HEA-001** | Reutilizar el stack previsto en ADR-0002; herramientas MCP | Contradice DT-1/DT-3; el MCP no da `entity_id` ni timestamps por entidad; superficie de escritura amplia; recursos QNAP | Descartada por DT-1/DT-3 y REQ-010/REQ-110 |
| **Añadir H2 o SQLite para "cachear" lecturas** | Menos llamadas a HA | Viola DT-4/REQ-108/REQ-112; riesgo de presentar datos obsoletos como actuales (L-6/L-22); escritura en disco en QNAP | Descartada por DT-4 y REQ-108 |
| **Caché en memoria (Caffeine o `ConcurrentHashMap`)** | Menos latencia | Viola REQ-108/REQ-112 (sin caché entre peticiones; podría servir `STALE` como actual); estado creciente en memoria (REQ-102) | Descartada: cada consulta lee de HA (máximo 5 GET) |
| **Incluir Actuator con health público** | Healthcheck estándar | Viola REQ-113/CA-23; superficie expuesta | Descartada: sin Actuator; healthcheck de proceso/puerto en G7 |
| **Incluir Spring Security** | Filtros y configuración de seguridad estándar | Dependencia adicional no necesaria para un filtro de token estático; más superficie y configuración | Descartada en HEA-001: filtro propio en `presentation.http` (ADR-0008) |
| **Usar el cliente HTTP de Spring (`RestClient`) o una librería externa** | Integración con Spring, más funcionalidades | Dependencia adicional; el JDK ya ofrece `java.net.http.HttpClient` con control de redirects/timeouts y sin versión externa | Descartada: JDK HttpClient (ADR-0011) |
| **Permitir escritura en HA para futuros casos** | Extensibilidad | Viola DT-5/REQ-011; riesgo de mutar HA (regla 11) | Descartada: cualquier escritura requiere otra historia y autorización humana |

## Consecuencias

- **Positivas:**
  - Superficie mínima y auditable; menos dependencias que actualizar y menos consumo en QNAP.
  - Sin riesgo de que un fallo lógico escriba en HA o de persistir datos del hogar.
  - CA-13, CA-17, CA-24 y CA-26 quedan protegidos por construcción y por revisión.
  - Alinea la aplicación con DT-1…DT-6 ya aprobados.
- **Negativas / costes:**
  - Si el proyecto quiere IA o persistencia más adelante, habrá que introducir dependencias
    y capas con ADR y aprobación humana.
  - La ausencia de caché implica hasta 5 llamadas `GET` por consulta (asumido en ADR-0004).
  - Sin Actuator, el healthcheck de contenedor debe resolverse en el despliegue (G7).
- **Riesgos y mitigaciones:**
  - **Dependencia transitiva prohibida:** revisión del árbol de dependencias y prueba de
    ausencia de clases de IA/MCP; cualquier añadido exige ADR.
  - **Presión para "cachear" por latencia (Q-14):** si la latencia medida lo exigiera, se
    evaluaría con ADR y respetando REQ-108/REQ-112 (nunca caché que presente `STALE` como
    actual).
  - **Evolución del stack:** versiones y artefactos se fijan en implementación verificando
    documentación oficial (ADR-0011).
- **Impacto en seguridad:** menos dependencias y sin Actuator; sin escritura en HA; sin
  almacenamiento de datos del hogar.
- **Impacto en operación (QNAP 8 GB):** memoria acotada sin estado persistente ni caché; un
  solo proceso (ADR-0011).
- **Impacto en pruebas:** revisión de dependencias + pruebas de ausencia + CA-13/17/24/26
  (ADR-0010).

## Implementación y verificación

- **Áreas implicadas (cuando exista build):** `build.gradle.kts` (lista de dependencias
  permitidas), `data.repository` vacío, configuración sin Actuator/caché/persistencia.
- **Estado hoy: NO EJECUTADO.** No hay proyecto Gradle, ni dependencias declaradas, ni
  código, ni pruebas, ni Dockerfiles.
- **Verificación exigida cuando exista build:** salida de `./gradlew dependencies` sin
  `spring-ai`, MCP, JPA/JDBC, drivers, caché ni Actuator; prueba de ausencia de clases
  prohibidas en verde; pruebas CA-13/CA-17/CA-24/CA-26 en verde; evidencia en
  `./gradlew test`/`./gradlew integrationTest`.

## Revisión futura

Se reabrirá este ADR, con aprobación humana y ADR nuevo cuando proceda, si:

- una historia futura incorpora IA/Spring AI, MCP, persistencia, caché o escritura en HA;
- se decide añadir Actuator restringido o un endpoint de salud interno (ADR-0008);
- se necesita un cliente HTTP o una librería de pruebas distinta;
- cambia la línea base de stack (ADR-0002).
