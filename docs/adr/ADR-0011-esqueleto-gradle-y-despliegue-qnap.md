# ADR-0011 — Esqueleto Gradle, paquete base y límites operativos en QNAP

- **Estado:** Aceptada (confirma el paquete base y los subpaquetes propuestos en
  `layered-architecture.md` y en `HEA-001-dominio-y-fuentes.md`; fija la estructura de
  proyecto, política de dependencias y límites operativos propuestos para el QNAP; las
  versiones exactas de dependencias y los valores de límites se confirman en implementación
  y en la medición de G7)
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (stack Java 25 LTS / Spring Boot 4.x / Gradle 9.7.1 / Docker / QNAP
  8 GB, REQ-102, DT-6) y `architect` (estructura y propuesta de límites)
- **Requisitos relacionados:** REQ-101, REQ-102, REQ-103, REQ-108, REQ-113; CA-13, CA-17,
  CA-20, CA-23, CA-24; `ADR-0002` (línea base de stack), `ADR-0003` (tres capas),
  `ADR-0004` (REST), `ADR-0008` (LAN/auth/TLS), `ADR-0009` (alcance), `ADR-0010` (pruebas)

## Contexto

### Hechos y decisiones ya fijados

- **Stack:** Java 25 LTS, Spring Boot 4.x, Gradle 9.7.1, Docker; despliegue futuro en QNAP
  TS-251+ con 8 GB de RAM (Container Station/Docker) (ADR-0002).
- **Tres capas obligatorias** con paquetes por capa (ADR-0003, `layered-architecture.md`);
  paquete base **propuesto** `com.homeenergyai` y subpaquetes
  `presentation.{controller,dto,mapper,http}`, `business.{service,model,rule,mapper}`,
  `data.{client,adapter,mapper,model,config,repository}`.
- **Alcance de HEA-001:** sin Spring AI, sin MCP, sin persistencia, sin escritura en HA
  (ADR-0009); REST de HA solo GET con allowlist (ADR-0004); API LAN con token estático y TLS
  embebido (ADR-0008); sin Actuator.
- **Pruebas:** unitarias por capa + ArchUnit en `src/test` y `integrationTest` separado
  (ADR-0010).
- **REQ-102 / CA-20:** límite de memoria explícito decidido en diseño, sin crecimiento con
  el número de consultas, sin persistencia.
- **DT-6:** no se despliega ni se publica en HEA-001; no se crean Dockerfiles en este ADR.
- **No verificado:** versiones exactas (Spring Boot 4.x patch, ArchUnit, JUnit, plugins),
  APIs exactas de Spring Boot 4.x/Gradle 9.7.1 y consumo real en el QNAP. No se inventan
  versiones ni cifras medidas.

### Fuerzas

- Un único módulo Gradle con paquetes por capa es suficiente: ArchUnit protege las capas
  (ARCH-01…ARCH-13) y se evita la complejidad de un build multi-módulo en un QNAP pequeño.
- El QNAP de 8 GB aloja otros servicios (Container Station, HA u otros contenedores según
  despliegue); el servicio debe consumir una fracción pequeña y acotada de memoria, sin
  sidecars (ADR-0008) y sin estado.
- La configuración debe ser externalizada y validada al arrancar, con secretos solo desde
  entorno/gestor de secretos.
- Las pruebas unitarias deben ser rápidas y sin Spring; la integración, separada.

## Decisión

**Se adopta un único proyecto Gradle 9.7.1 (wrapper) con Java 25 LTS vía toolchain, Spring
Boot 4.x por BOM, paquete base `com.homeenergyai` y los subpaquetes por capa de
`layered-architecture.md` sin capas nuevas, con `src/main`, `src/test` (unitarias por capa +
`architecture`) y un *source set* `src/integrationTest` con tarea `integrationTest`; las
versiones exactas se fijan en implementación verificando documentación oficial; la
configuración se externaliza con `@ConfigurationProperties` validadas y sin secretos
versionados; y para el QNAP se propone un límite de contenedor de 1 GB con heap JVM de
512 MB, ajustable tras medir en G7.**

### 1. Proyecto Gradle, Java y Spring Boot

- **Proyecto único** (sin submódulos), Gradle **9.7.1** con wrapper versionado
  (`gradlew`, `gradlew.bat`, `gradle/wrapper/`), Kotlin DSL (`settings.gradle.kts`,
  `build.gradle.kts`).
- **Java 25 LTS** con *toolchain* de Gradle (fija la versión de lenguaje/compilación y evita
  depender de la JVM del host).
- **Spring Boot 4.x** aplicado con el plugin de Spring Boot y su BOM (dependency management);
  las dependencias de Spring/Jackson/validación se declaran **sin versión explícita** (las
  gestiona el BOM). La versión patch concreta de Spring Boot 4.x se fija en implementación
  verificando documentación oficial y se registra en el build; **no se inventa aquí**.
- **Idioma de claves JSON** en inglés (ADR-0007); textos de mensaje de error en español.

### 2. Paquete base y estructura de fuentes

**Paquete base confirmado: `com.homeenergyai`.** Subpaquetes confirmados sin cambios
(`layered-architecture.md` §2):

```text
com.homeenergyai                      ← @SpringBootApplication (clase de arranque; no es capa)
├── presentation
│   ├── controller   ├── dto   ├── mapper   └── http
├── business
│   ├── service      ├── model ├── rule     └── mapper
└── data
    ├── client       ├── adapter ├── mapper ├── model ├── config └── repository (vacío)
```

No se crea ningún paquete transversal `config` ni una cuarta capa. La configuración de Spring
vive en el subpaquete de la capa que sirve (`presentation.http`, `data.config`).

| Ruta | Contenido | Propietario (harness) |
|---|---|---|
| `settings.gradle.kts`, `build.gradle.kts`, `gradle.properties`, `gradle/wrapper/**` | Build, toolchain, BOM, dependencias permitidas, source sets y tareas | `backend-developer` |
| `src/main/java/com/homeenergyai/**` | Clases de producción por capa (controladores, dominio, reglas, adaptador REST, configuración) | `backend-developer` |
| `src/main/resources/application.yml` (o `.properties`) | Configuración externalizada con placeholders de entorno; **sin secretos**; perfil de test si aplica | `backend-developer` |
| `src/test/java/com/homeenergyai/**` | Unitarias por capa (`business`, `data`, `presentation`) + `architecture` (ArchUnit) | `test-engineer` |
| `src/test/resources/**` | Fixtures sintéticos y configuración de test sin secretos reales | `test-engineer` |
| `src/integrationTest/java/**` y `src/integrationTest/resources/**` | Pruebas de integración con stub de HA y autenticación | `test-engineer` |
| Dockerfile, Compose, `.dockerignore`, runbook, pipeline CI | Empaquetado y operación (fase posterior; **no** en HEA-001) | `devops-engineer` |

- **`integrationTest` como *source set* propio:** se configura con el soporte de test suites de
  Gradle (`jvm-test-suite`) o `sourceSets` equivalente (DSL exacta a confirmar con la
  documentación de Gradle 9.7.1); tarea `integrationTest`; `check`/`build` la incluye para que
  `./gradlew build` ejecute unitarias + arquitectura + integración.
- **Sin código de producción en `src/test`** y sin pruebas en `src/main`.

### 3. Dependencias (sin versiones inventadas)

- **Gestión:** BOM de Spring Boot para todo lo que cubre; ArchUnit como `testImplementation`
  con versión a confirmar en implementación (compatibilidad con Java 25 LTS y JUnit del
  proyecto); JUnit/Spring Test desde el soporte de test del BOM.
- **Cliente HTTP hacia HA:** `java.net.http.HttpClient` del JDK 25 (sin dependencia externa);
  permite `GET`, `Redirect.NEVER`, timeouts de conexión y lectura y cabeceras explícitas
  (API exacta verificada contra la documentación de Java 25 en implementación).
- **Stub HTTP de pruebas:** `com.sun.net.httpserver.HttpServer` del JDK (ADR-0010); sin
  dependencia externa.
- **Prohibidas** (ADR-0009): Spring AI, MCP, JPA/JDBC/Spring Data, drivers de BD, cachés,
  Actuator, mensajería, Spring Security/IdP.
- **Registro de versiones:** al fijar cada versión se anota en el build/PR la referencia a la
  documentación oficial verificada; no se usan versiones «a ojo».

### 4. Configuración externalizada y validación

`@ConfigurationProperties` validadas al arrancar (Jakarta Bean Validation), separadas por
capa. Nombres de variables de entorno **propuestos** (los nombres exactos de propiedades se
fijan en implementación):

| Propiedad / variable (propuesta) | Capa / paquete | Obligatoria | Contenido |
|---|---|---|---|
| `HEA_BIND_ADDRESS` | `presentation.http` | sí (producción) | Dirección LAN en la que escucha la API (ADR-0008) |
| `HEA_HTTPS_PORT` | `presentation.http` | no (por defecto propuesto `8443`) | Puerto HTTPS de la aplicación |
| `HEA_API_TOKEN` | `presentation.http` | sí | Credencial entrante (`X-API-Key`), desde entorno/gestor de secretos |
| `HEA_TLS_KEYSTORE_PATH` / `HEA_TLS_KEYSTORE_PASSWORD` | `presentation.http` | sí | Keystore PKCS#12 externo para HTTPS (ADR-0008) |
| `HA_BASE_URL` | `data.config` | sí | URL base HTTPS de HA (LAN) |
| `HA_TOKEN` | `data.config` | sí | Token de larga duración de HA, desde entorno/gestor de secretos |
| `HA_TRUSTSTORE_PATH` / `HA_TRUSTSTORE_PASSWORD` | `data.config` | no | Truststore adicional si el certificado de HA es interno (ADR-0008) |
| `HA_CONNECT_TIMEOUT_MS` / `HA_READ_TIMEOUT_MS` | `data.config` | no (propuesta `1000`/`1000`) | Timeouts acotados por llamada (Q-14 revisable) |
| `HEA_QUERY_BUDGET_MS` | `data.config` | no (propuesta `2000`) | Presupuesto total por consulta (provisional, alineado con p95 ≤ 2 s; Q-14) |
| `HEA_ENTITY_ID_PV_PRODUCTION` | `data.config` | no | `entity_id` de `Inversor Potencia activa` (si falta → `NOT_CONFIGURED`) |
| `HEA_ENTITY_ID_HOUSE_CONSUMPTION` | `data.config` | no | `entity_id` de `house_consumption_power` |
| `HEA_ENTITY_ID_GRID_IMPORT` | `data.config` | no | `entity_id` de `Energia actual importada` |
| `HEA_ENTITY_ID_GRID_EXPORT` | `data.config` | no | `entity_id` de `Energia actual exportada` |
| `HEA_ENTITY_ID_SELF_CONSUMPTION` | `data.config` | no | `entity_id` de `Autoconsumo actual` |

- **Validación al arrancar:** formato de URL (HTTPS), `entity_id` con forma de identificador
  de HA, puerto válido, timeouts positivos y presupuesto coherente, token entrante no vacío y
  keystore legible; si falta un secreto obligatorio o es inválido → **fail-fast** con mensaje
  que nombra la variable/propiedad pero **nunca** su valor. Un `entity_id` ausente **no**
  impide arrancar (→ `NOT_CONFIGURED`, ADR-0004).
- **Secretos:** solo desde entorno/gestor de secretos; `application.yml` solo contiene
  placeholders (`${HA_TOKEN}`) y valores no secretos; `.env`/keystores nunca versionados.
- **Umbral de frescura (60 s) y tolerancia `max(50 W, 2 %)`:** constantes de dominio
  (ADR-0005/0006), **no** configurables.
- **Perfiles:** un perfil de producción con HTTPS y secretos obligatorios; la configuración
  de pruebas usa valores de test y el stub local (ADR-0010); no se rebaja la seguridad en
  producción mediante perfiles.

### 5. Límites operativos propuestos para QNAP (8 GB)

| Aspecto | Propuesta inicial | Justificación / ajuste |
|---|---|---|
| Contenedor | **1 GB de límite de memoria** | Aplicación Spring Boot 4 sin persistencia, sin caché, sin IA, sin sidecar (un solo contenedor) y con hasta 5 GET por consulta; 1 GB es ~12,5 % de los 8 GB del QNAP y deja margen para el resto de servicios; rango ajustable 768 MB–1,5 GB tras medir en G7 |
| Heap JVM | **`-Xmx512m`** (máximo) | Heap amplio para un servicio sin estado; el resto del límite cubre metaspace, code cache, hilos y overhead nativo; se puede afinar tras medir |
| Estado en memoria | Sin estado entre consultas (REQ-102, REQ-108) | Cada consulta es autocontenida; no hay mapas crecientes ni caché; el consumo no crece con el número de consultas (CA-17, CA-20) |
| Arranque | Unos segundos (JVM + Spring Boot); fail-fast si falta configuración obligatoria | El contenedor no debe reiniciarse en bucle por configuración; healthcheck de proceso/puerto en G7 sin Actuator (ADR-0008) |
| Concurrencia | Peticiones concurrentes sin estado compartido mutable (L-12) | Hilos del servidor embebido; sin bloqueos ni caché; el límite de memoria acota el pico |
| Persistencia/volúmenes | Ninguno de datos del hogar; solo keystore/truststore y configuración montados como ficheros externos | DT-4, CA-24 |
| Llamadas a HA | Secuenciales por consulta con presupuesto total (propuesta 2 s) y timeout por llamada (propuesta 1 s) | Evita ráfagas y acota el tiempo ante HA lento (L-15); valores Q-14 revisables |

> Las cifras de memoria son una **propuesta de diseño razonada, no una medición**; CA-20 se
> verificará con la medición real en G7 (con autorización) y se ajustarán si procede. El
> empaquetado Docker (Dockerfile, Compose, healthcheck, usuario no root, `JAVA_TOOL_OPTIONS`
> con el límite de heap) es responsabilidad de `devops-engineer` en la fase de despliegue y
> **no se crea en HEA-001** (DT-6).

### 6. Verificación

- **Comandos previstos (cuando exista build):** `./gradlew build` (compila + unitarias +
  arquitectura + integración), `./gradlew test`, `./gradlew integrationTest`,
  `./gradlew dependencies` (revisión de dependencias permitidas/prohibidas).
- **Estado hoy: NO EJECUTADO.** No existe proyecto Gradle, wrapper, código, pruebas ni
  Dockerfiles; no se ha consultado HA ni medido memoria/latencia.
- **Pendiente de autorización humana:** despliegue y medición en QNAP (G7); spike de solo
  lectura contra HA para resolver S-9/S-11/S-12 y `entity_id` reales (D-5).
- **Evidencia exigida:** salida real de los comandos; revisión de `build.gradle.kts` y árbol
  de dependencias; medición de memoria/latencia en G7 cuando se autorice.

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes / coste | Motivo de descarte |
|---|---|---|---|
| **Un único módulo Gradle con paquetes por capa (elegido)** | Build simple; ArchUnit protege las capas (ARCH-01…ARCH-13); menos configuración en QNAP | Las capas no están separadas físicamente en módulos | Se elige: suficiente y más simple; un módulo por capa añade complejidad sin beneficio en HEA-001 |
| **Módulos Gradle separados por capa (`presentation`, `business`, `data`)** | Imposibilita dependencias inversas en compilación | Build multi-módulo, más configuración y tiempo; duplicación de dependencias; sobredimensionado | Descartada para HEA-001; revisable si el proyecto crece |
| **Kotlin DSL (elegido) frente a Groovy DSL** | Tipado y mejor soporte IDE; estándar actual de Gradle | Curva menor si el equipo prefiere Groovy | Se elige Kotlin DSL; cambiar a Groovy sería local y no afecta a la arquitectura |
| **Integración en el mismo `src/test` con etiquetas** | Menos configuración de build | Mezcla pruebas lentas/Spring con unitarias; separación de capas menos clara (ARCH-12) | Descartada: source set `integrationTest` con tarea propia |
| **Multi-proyecto por fuente (main/test/integrationTest en varios módulos)** | Aislamiento estricto | Complejidad innecesaria | Descartada |
| **Cliente HTTP de Spring o librería externa** | Integración con Spring | Dependencia adicional con versión a verificar; el JDK cubre la necesidad | Descartada: `java.net.http.HttpClient` (JDK 25) |
| **Límite de memoria menor (p. ej. 512 MB de contenedor)** | Menos huella | Riesgo de OOM por metaspace/overhead de JVM y Spring Boot 4; reinicios | Descartada como propuesta inicial: 1 GB con heap 512 MB, ajustable tras medir |
| **Límite de memoria mayor (p. ej. 2 GB)** | Holgura | Consume un cuarto del QNAP sin necesidad demostrada; perjudica a otros servicios | Descartada: 1 GB propuesto y medido en G7 |
| **Fijar versiones concretas en este ADR** | Reproducibilidad inmediata | No se han verificado versiones/APIs en este repositorio; inventarlas viola las reglas | Descartada: se fijan en implementación con documentación oficial y se registran |

## Consecuencias

- **Positivas:**
  - Esqueleto mínimo y coherente con Java 25 LTS, Spring Boot 4.x, Gradle 9.7.1 y las tres
    capas; paquete base y subpaquetes confirmados.
  - Build único con pruebas separadas por capa y comando de verificación completo
    (`./gradlew build`).
  - Configuración validada al arrancar, secretos fuera del repo y fail-fast ante errores de
    configuración.
  - Límite de memoria explícito y justificado para el QNAP, sin sidecars ni estado.
- **Negativas / costes:**
  - Hay que confirmar en implementación versiones/APIs de Spring Boot 4.x, Gradle 9.7.1,
    ArchUnit y JUnit; hasta entonces no hay build ejecutable.
  - El límite de memoria es una propuesta sin medición; puede requerir ajuste en G7.
  - El source set `integrationTest` añade algo de configuración de build.
  - Las llamadas secuenciales con presupuesto total pueden tardar hasta el presupuesto ante
    HA lento antes de devolver 503.
- **Riesgos y mitigaciones:**
  - **Versiones/APIs no verificadas:** fijar con documentación oficial en implementación y
    registrar; no inventar artefactos ni propiedades.
  - **OOM o consumo excesivo en QNAP (R-8):** límite de contenedor y heap, sin estado ni
    caché; medición en G7; ajuste documentado.
  - **Fallo de arranque por configuración:** validación con mensajes claros sin secretos;
    documentar variables obligatorias en el runbook (fase Docker).
  - **Latencia (Q-14 provisional):** presupuesto y timeouts acotados; medir en G7 y revisar
    si el usuario confirma otro objetivo.
  - **Deriva de dependencias:** revisión en cada cambio y lista de prohibidas de ADR-0009.
- **Impacto en seguridad:** secretos fuera del repo y validación fail-fast; un solo proceso
  sin Actuator; TLS y auth en `presentation.http`; token de HA en `data.config`.
- **Impacto en operación (QNAP 8 GB):** un contenedor, 1 GB de límite propuesto, sin
  persistencia ni sidecar; empaquetado Docker en fase posterior por `devops-engineer`.
- **Impacto en pruebas:** `./gradlew test` y `./gradlew integrationTest` (ADR-0010).

## Implementación y verificación

- **Áreas implicadas (cuando exista build):** `settings.gradle.kts`, `build.gradle.kts`,
  `gradle.properties`, wrapper; `src/main/java/com/homeenergyai/**`,
  `src/main/resources/application.yml`; `src/test/**` y `src/integrationTest/**` (pruebas).
  **No** se crean Dockerfiles, Compose ni pipeline en HEA-001.
- **Estado hoy: NO EJECUTADO.** No hay proyecto Gradle, código, pruebas ni despliegue; no se
  ha consultado HA.
- **Verificación exigida:** `./gradlew build` en verde cuando exista build; `./gradlew
  dependencies` sin dependencias prohibidas; revisión de configuración sin secretos; en G7
  (con autorización) medición de memoria/latencia y comprobación de que el contenedor respeta
  el límite.
- **Pendiente de autorización humana:** spike de solo lectura contra HA (S-9/S-11/S-12,
  `entity_id` reales) y despliegue/medición en QNAP (G7).

## Revisión futura

Se reabrirá este ADR, con aprobación humana y ADR nuevo cuando proceda, si:

- se confirman versiones/APIs que cambian el esqueleto (Spring Boot 4.x, Gradle 9.7.1,
  ArchUnit, JUnit) o el stack base (ADR-0002);
- la medición en QNAP (G7) exige ajustar el límite de memoria/heap o añadir/eliminar
  componentes;
- se decide dividir en módulos Gradle o cambiar a Groovy DSL;
- se incorpora Docker/Compose/CI (fase devops) con requisitos de build o healthcheck;
- se añade persistencia, IA, MCP o una capa nueva (ADR-0009, ADR-0003 R-10);
- cambia el objetivo de latencia (Q-14) o el presupuesto por consulta.
