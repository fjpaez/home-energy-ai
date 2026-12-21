# ADR-0008 — Exposición solo LAN, autenticación entrante y TLS

- **Estado:** Aceptada (exposición LAN y requisitos de autenticación/TLS fijados por D-02,
  REQ-103, REQ-109 y REQ-113; el **mecanismo concreto** queda delegado por Q-2/REQ-109 al ADR
  de `/design`; se adopta como **decisión de diseño revisable** sin usuarios ni roles y sin
  cerrar formalmente Q-2 hasta validación del usuario; validación operativa de TLS en G7)
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario (D-02, REQ-103, REQ-109, REQ-113) y `architect` (mecanismo concreto,
  delegado por los requisitos; sin implicación de usuarios/roles)
- **Requisitos relacionados:** REQ-103, REQ-104, REQ-105, REQ-109, REQ-111, REQ-113; CA-21,
  CA-22, CA-23, CA-25; `ADR-0003` (tres capas), `ADR-0004` (cliente REST y TLS hacia HA),
  `ADR-0007` (contrato y errores), `ADR-0009` (sin Actuator/Spring AI/persistencia),
  `ADR-0011` (configuración y esqueleto)

## Contexto

### Hechos y decisiones ya fijados

- **D-02:** la API es **privada y accesible únicamente desde la LAN**, sin exposición remota
  (sin port forwarding, proxy público ni túnel). El mecanismo concreto de autenticación y
  transporte se delega a este ADR (Q-2 diferida en su parte de mecanismo).
- **REQ-103:** todo acceso autenticado y transporte cifrado (HTTPS); ninguna credencial
  (token de HA ni de la API entrante) en respuestas, logs ni documentos versionados; sin
  camino de escritura hacia HA; sin Spring AI ni persistencia.
- **REQ-109 / CA-25:** toda petición a la API de estado debe presentar credencial válida; sin
  credencial, inválida o caducada → **401/403 sin datos** (ni valores, ni entidades, ni
  trazas) y **cero llamadas a HA** (se autentica antes de consultar HA). Con credencial válida
  y HA caído → **503 + `UNAVAILABLE`**, nunca 401/403.
- **REQ-105 / L-17:** el 401/403 **de HA** es fallo ascendente → 503, distinto del 401 de la
  API entrante.
- **REQ-113:** errores tipados sin URL internas, token, credenciales, stacktrace, clases
  internas ni listado de entidades; **no debe existir Actuator público**; si hay endpoint de
  salud, solo interno y autenticado.
- **REQ-111 / CA-21:** token REST de HA desde entorno/gestor de secretos, nunca del
  repositorio; procedimiento documentado de rotación/revocación; usuario de HA dedicado no
  administrador recomendado.
- **D-02 / despliegue:** QNAP TS-251+ con 8 GB (Container Station/Docker); evitar sidecars
  innecesarios (ADR-0002, ADR-0011). No se despliega nada en HEA-001 (DT-6; G7 humana).
- **Estado actual:** no hay código, proyecto Gradle ni Dockerfiles; este ADR no crea ninguno.
  No se ha verificado en vivo la instancia de HA del usuario ni sus certificados.

### Fuerzas

- El consumidor es un cliente de la LAN (p. ej. navegador/script/otro servicio local); no hay
  usuarios, roles ni interfaz web en HEA-001 (D-02, alcance de US-001).
- El presupuesto de recursos del QNAP (REQ-102) desaconseja añadir un proxy inverso o un IdP
  como componentes obligatorios.
- La superficie de ataque debe ser mínima: un único endpoint de negocio, un único filtro de
  autenticación, TLS obligatorio, sin Actuator, sin secretos en el repo.
- La seguridad hacia HA (token de larga duración potencialmente con permisos de escritura,
  R-13) y la verificación TLS hacia HA (posible certificado interno) deben quedar
  explícitas (enlaza ADR-0004).

## Decisión

**La aplicación escucha únicamente en la dirección/interfaz de la LAN configurada, con HTTPS
obligatorio terminado en el servidor embebido de la propia aplicación (keystore externo al
repositorio), autenticación entrante mediante una credencial estática de alta entropía
enviada en la cabecera `X-API-Key` y comparada en tiempo constante en un filtro de
`presentation.http` antes de invocar negocio o HA, sin usuarios/roles/sesiones/persistencia,
sin Actuator y con secretos (credencial entrante, token de HA y contraseñas de keystore/
truststore) solo desde entorno/gestor de secretos y con procedimiento de rotación/revocación
documentado.**

### 1. Exposición solo LAN (D-02, REQ-103, CA-23)

- **Bind:** el servidor escucha en la dirección/interfaz LAN configurada (`HEA_BIND_ADDRESS`,
  p. ej. la IP LAN del host/QNAP) y en un puerto configurable (`HEA_HTTPS_PORT`, propuesta
  por defecto `8443` en el contenedor; el mapeo al puerto LAN lo decide `devops-engineer` en
  el despliegue). No se escucha en `0.0.0.0` salvo que la dirección configurada sea una
  interfaz LAN concreta del host; la configuración de producción debe fijar la IP de la LAN.
- **Sin HTTP en claro:** solo HTTPS; no se habilita puerto HTTP de la aplicación.
- **Prohibiciones de despliegue (documentadas para `devops-engineer` y G7):** sin port
  forwarding en el router, sin proxy inverso público, sin túnel (ngrok, Cloudflare Tunnel,
  VPN de salida no autorizada), sin publicación de puertos en el WAN del QNAP. El runbook de
  despliegue (fase de Docker/G7) incluirá la comprobación manual de que una conexión desde
  fuera de la LAN no obtiene respuesta (CA-23).
- **Alcance:** un único endpoint de negocio `GET /api/v1/energy/state` (ADR-0007); no hay
  endpoints de salud, Actuator ni UI.

### 2. Autenticación de la API entrante (REQ-109, CA-25, Q-2 delegada)

- **Mecanismo:** credencial estática de alta entropía (generada por el usuario; p. ej. 32
  bytes aleatorios en base64/hex) enviada por el cliente en la cabecera **`X-API-Key`**.
  No hay usuarios, roles, sesiones, cookies, OAuth/OIDC ni base de datos.
- **Comparación:** en tiempo constante (`MessageDigest.isEqual` sobre los resúmenes SHA-256
  de la credencial recibida y la configurada, en UTF-8), para no filtrar longitud ni prefijos;
  se acepta exactamente una credencial configurada.
- **Dónde se comprueba:** en un filtro HTTP (`OncePerRequestFilter` o equivalente de
  `jakarta.servlet`/Spring Web) registrado en `presentation.http` y aplicado a `/api/**`,
  **antes** del controller y por tanto antes de `business.service` y de `data.adapter`. Una
  petición rechazada **no** invoca negocio ni emite ninguna petición a HA (CA-25).
- **Respuesta de rechazo:** **401** con cuerpo `{"error":{"code":"UNAUTHORIZED","message":"Credencial ausente o inválida"}}`
  (ADR-0007): sin valores, sin entidades, sin trazas, sin indicar si falta o es inválida, sin
  distinguir el motivo (evita oráculos). El 403 queda reservado si en el futuro se añadieran
  roles; no se emite en HEA-001.
- **«Caducada»:** la credencial estática no caduca por tiempo; una credencial revocada o
  rotada deja de coincidir → 401. Si en el futuro se necesita caducidad, será otro ADR.
- **Credencial ausente en configuración:** la aplicación **falla al arrancar** (fail-fast) con
  mensaje claro sin imprimir el valor (ADR-0011); nunca arranca sin autenticación.
- **Credencial en tránsito:** viaja solo por HTTPS (LAN); nunca se registra en logs (ni el
  valor ni la cabecera), ni se incluye en respuestas o errores (REQ-103, REQ-111, CA-21).
- **Separación de secretos:** la credencial entrante solo la conoce `presentation.http`; el
  token de HA solo `data.config`. Ninguna capa conoce el secreto de la otra (ARCH-02, ARCH-04,
  ARCH-12).

### 3. TLS de la API entrante (REQ-103, REQ-109)

- **Terminación:** **TLS en el servidor embebido de la propia aplicación** (Spring Boot
  `server.ssl.*` con keystore PKCS#12 externo; nombres exactos de propiedades a confirmar en
  la documentación de Spring Boot 4.x en implementación). Se descarta añadir un proxy inverso
  como componente obligatorio para HEA-001 (menos recursos en QNAP, un solo contenedor, menos
  superficie). Si ya existiera un proxy inverso en la LAN, terminar TLS allí sería una
  alternativa revisable con ADR (ver «Alternativas»).
- **Certificado:** certificado interno/autofirmado (o emitido por una CA interna del hogar)
  para el nombre/IP de la LAN del host, generado por el usuario y almacenado **fuera del
  repositorio** (p. ej. volumen del QNAP montado en el contenedor); el keystore y su
  contraseña se pasan por entorno/gestor de secretos (`HEA_TLS_KEYSTORE_PATH`,
  `HEA_TLS_KEYSTORE_PASSWORD`). El repositorio no contiene certificados ni contraseñas.
- **Confianza del cliente:** el consumidor debe confiar en el certificado interno (importación
  manual en su almacén o `curl --cacert`); se documentará en el runbook de despliegue (fase
  G7). No se desactiva la verificación de certificados en el servidor (no aplica) ni se
  rebaja el protocolo por debajo de TLS 1.2 (mínimo TLS 1.2; suites por defecto del servidor
  embebido).
- **Keystore ausente o ilegible:** fail-fast al arrancar (ADR-0011): HTTPS es obligatorio.

### 4. TLS hacia Home Assistant (enlaza ADR-0004)

- La verificación de certificado del servidor HA **no se desactiva** sin ADR. El cliente REST
  de `data.adapter` usa HTTPS y valida el certificado contra el truststore de la JVM y, si HA
  usa un certificado interno/autofirmado, contra un **truststore adicional configurado
  externamente** (`HA_TRUSTSTORE_PATH`, `HA_TRUSTSTORE_PASSWORD`) que contiene el certificado
  de HA.
- **Prohibido** en HEA-001: deshabilitar la verificación TLS, aceptar cualquier certificado,
  usar HTTP en claro hacia HA o seguir redirecciones (ADR-0004 §3, REQ-110).
- Si la instancia de HA no ofreciera HTTPS en LAN, se documenta como bloqueo operativo y se
  decide con nuevo ADR/operación; no se rebaja el transporte silenciosamente.

### 5. Actuator y endpoints de salud (REQ-113, CA-23)

- **No se incluye Actuator** como dependencia en HEA-001 (ADR-0009). No hay `/actuator/**`,
  ni `/actuator/env`, ni `/actuator/health` público o privado.
- **Endpoint de salud:** no existe en HEA-001. Si el despliegue (Docker/QNAP, fase G7)
  necesita una comprobación de salud, `devops-engineer` usará una comprobación de proceso/
  puerto sin exponer endpoints nuevos; si se quisiera un endpoint de salud, deberá ser
  **interno y autenticado** y se decidirá con ADR nuevo.
- Cualquier otro path que no sea `GET /api/v1/energy/state` responde 404 tipado (ADR-0007)
  sin enumerar rutas.

### 6. Gestión de secretos y rotación/revocación (REQ-111, CA-21)

| Secreto | Dónde se configura | Dónde se usa | Rotación / revocación |
|---|---|---|---|
| Credencial entrante (`HEA_API_TOKEN` / cabecera `X-API-Key`) | Entorno o gestor de secretos del despliegue; nunca en el repo | Solo `presentation.http` | Generar nuevo valor aleatorio → actualizar entorno/gestor → reiniciar contenedor (sin estado persistente) → el valor antiguo queda rechazado (401); comunicar el nuevo a los consumidores LAN |
| Token REST de HA (`HA_TOKEN`) | Entorno o gestor de secretos; nunca en el repo | Solo `data.config` | Crear token nuevo o usuario dedicado en HA → actualizar entorno → reiniciar → revocar el antiguo en HA; si se sospecha fuga, revocar primero en HA |
| Contraseña del keystore TLS entrante (`HEA_TLS_KEYSTORE_PASSWORD`) | Entorno/gestor de secretos | `presentation.http` (configuración TLS) | Regenerar keystore y contraseña, actualizar entorno y confiar en el nuevo certificado en los clientes |
| Contraseña del truststore de HA (`HA_TRUSTSTORE_PASSWORD`) | Entorno/gestor de secretos | `data.config` | Al rotar el certificado de HA, actualizar truststore y contraseña |

- **Recomendación operativa:** usar en HA un **usuario dedicado no administrador** (si HA lo
  permite) para el token de larga duración (REQ-111; decisión de operación, no de requisito).
- **Higiene:** los secretos no se versionan, no se registran en logs ni se devuelven en
  respuestas/errores; los mensajes de error de configuración indican el nombre de la variable
  o propiedad, nunca el valor.
- El procedimiento de rotación/revocación se incluirá en el runbook de despliegue
  (`devops-engineer`, fase G7) y queda documentado en este ADR como referencia para CA-21.

### 7. Ubicación en la arquitectura de tres capas (ADR-0003)

| Elemento | Capa / paquete | Responsabilidad |
|---|---|---|
| Filtro de autenticación entrante (`X-API-Key`, tiempo constante, 401 sin datos) | `presentation.http` | Se ejecuta antes del controller/negocio; conoce solo la credencial entrante |
| Configuración de seguridad/TLS de entrada (bind, keystore, puerto) | `presentation.http` | Propiedades validadas de la capa de presentación; sin secretos de HA |
| Configuración TLS/truststore y token de HA | `data.config` | Propiedades del cliente REST; sin secretos entrantes |
| Reglas de estado y de negocio | `business.*` | No conoce autenticación ni TLS; nunca se invoca en peticiones rechazadas |

Cumple ARCH-01/02/03/04/05/10/12 de `layered-architecture.md`: presentación no accede a
`data.*`; datos no accede a presentación ni negocio; los secretos están confinados en el
subpaquete de su capa.

### 8. Observabilidad (REQ-106, CA-21)

- Se registra por petición: resultado de la autenticación (aceptada/rechazada, sin el valor),
  estado global, magnitud/entidad/estado/motivo, duración y causa de error.
- **Nunca** se registran: valor de `X-API-Key`, `Authorization`, token de HA, contraseñas de
  keystore/truststore, cabeceras completas, URL con credenciales, cuerpo de HA ni estados
  completos del hogar.

## Alternativas consideradas

| Alternativa | Ventajas | Inconvenientes / coste | Motivo de descarte |
|---|---|---|---|
| **Sin autenticación (solo LAN)** | Cero configuración | Viola REQ-109/REQ-103; cualquier dispositivo de la LAN podría leer el estado del hogar; incumple CA-25 | Descartada por requisitos |
| **HTTP Basic con usuarios** | Estándar simple | Requiere store de usuarios/contraseñas (persistencia o configuración con hash) y gestión de usuarios; no aporta ventaja frente a token estático para un único consumidor | Descartada: más superficie y gestión sin necesidad (Q-2 no requiere usuarios/roles) |
| **OAuth2/OIDC con IdP** | Estándar, roles, caducidad | Añade IdP/servidor de autorización (recursos QNAP), persistencia/sesiones o JWT con claves; sobredimensionado para una API LAN de un consumidor | Descartada por complejidad y recursos (REQ-102) |
| **mTLS (certificado de cliente)** | Autenticación fuerte sin secreto compartido | Gestión de certificados de cliente y su revocación; más fricción para consumidores LAN (curl/scripts); no exigido | Descartada para HEA-001; revisable si el consumidor lo soporta |
| **Token estático por cabecera `X-API-Key` (elegido)** | Simple, sin usuarios/roles/persistencia, alta entropía, comparación en tiempo constante, fácil de rotar | Secreto compartido; hay que gestionarlo y rotarlo con disciplina; sin caducidad automática | Se elige: cubre REQ-109/CA-25 con mínimo coste y recursos |
| **Token en query string** | Fácil para clientes | Se filtra en logs/historial/URLs | Descartada por seguridad |
| **TLS terminado en proxy inverso LAN (p. ej. Nginx/Traefik)** | Descarga TLS y centraliza certificados | Añade un contenedor/servicio (memoria y operación en QNAP 8 GB), más piezas que endurecer; innecesario para una sola aplicación | Descartada para HEA-001 (un solo contenedor); revisable con ADR si ya existe un proxy LAN |
| **TLS en el servidor embebido de la aplicación (elegido)** | Un solo proceso/contenedor, menos recursos, sin sidecar, HTTPS obligatorio | Gestión del keystore/certificado interno y confianza del cliente | Se elige por REQ-102 y simplicidad operativa |
| **HTTP en claro en LAN** | Más simple | Viola REQ-103/REQ-109 («transporte cifrado») | Descartada |
| **Actuator público o con health abierto** | Healthcheck cómodo | Viola REQ-113/CA-23; enumera/expone superficie | Descartada: sin Actuator; healthcheck de proceso/puerto en G7 |
| **Deshabilitar verificación TLS hacia HA** | Evita configurar truststore | Riesgo MITM y violación de buenas prácticas; oculta problemas de certificado | Descartada: truststore externo si el certificado es interno |

## Consecuencias

- **Positivas:**
  - Superficie mínima: un endpoint, un filtro de auth, HTTPS en la propia app, sin Actuator,
    sin usuarios ni persistencia.
  - CA-25 se cumple por construcción: el filtro rechaza antes de negocio y de HA; los
    rechazos no incluyen datos.
  - Secretos separados por capa y fuera del repositorio; rotación documentada.
  - Un solo contenedor en QNAP (sin proxy obligatorio), coherente con REQ-102.
- **Negativas / costes:**
  - Hay que generar y renovar manualmente el certificado interno y configurar la confianza en
    los clientes LAN.
  - El token estático no caduca automáticamente; la seguridad depende de la higiene de
    rotación y del secreto del entorno.
  - TLS en la aplicación acopla la configuración TLS al despliegue de la app (keystore
    montado); un cambio de certificado exige reinicio.
  - El healthcheck de Docker/QNAP no puede usar Actuator; se resuelve en G7 sin endpoints.
- **Riesgos y mitigaciones:**
  - **Fuga de la credencial entrante:** alta entropía, HTTPS, sin logs, rotación documentada,
    fail-fast si falta; 401 sin distinguir causa.
  - **Exposición accidental a Internet (CA-23):** bind a IP LAN, documentación explícita de
    prohibiciones (port forwarding/proxy público/túnel), revisión de configuración y prueba
    manual de conectividad externa en G7.
  - **Certificado interno no confiado por el cliente:** documentar importación/`--cacert`;
    no se desactiva la verificación.
  - **Certificado de HA interno (ADR-0004):** truststore externo; no deshabilitar
    verificación.
  - **Token de HA con permisos de escritura (R-13):** mitigado por cliente GET-only/allowlist
    (ADR-0004) y usuario dedicado no administrador recomendado.
  - **Rendimiento de TLS en QNAP:** TLS en el propio proceso añade coste mínimo por consulta
    (una conexión por petición); aceptable frente al objetivo provisional p95 ≤ 2 s (Q-14).
  - **Sombra de Q-2:** el mecanismo queda adoptado como decisión de diseño; si el usuario
    valida otro mecanismo, se sustituye con ADR nuevo.
- **Impacto en seguridad:** controles REQ-103/109/111/113 cubiertos; sin Actuator; sin
  secretos versionados; sin camino de escritura.
- **Impacto en operación (QNAP 8 GB):** un contenedor con TLS embebido; sin proxy ni IdP;
  keystore/truststore montados como ficheros externos; sin estado.
- **Impacto en pruebas:** pruebas unitarias de `presentation.http` (401 sin invocar negocio,
  comparación de token, cabeceras) e integración (cero llamadas a HA con credencial
  inválida; credencial válida + HA caído → 503) (ADR-0010).

## Implementación y verificación

- **Áreas implicadas (cuando exista build):** `presentation.http` (filtro de autenticación,
  configuración TLS/bind, manejo de 401), `data.config` (truststore/token de HA),
  `application.yml`/propiedades con placeholders de entorno (ADR-0011). Sin dependencias de
  Spring Security obligatorias; si se añadiera, el comportamiento debe permanecer en
  `presentation.http` y respetar este ADR.
- **Estado hoy: NO EJECUTADO.** No hay proyecto Gradle, ni código, ni pruebas, ni Dockerfiles;
  no se ha verificado TLS con HA ni en QNAP.
- **Verificación exigida cuando exista build:**
  - Unitarias de `presentation.http`: sin cabecera / token inválido / token revocado → 401
    con cuerpo `UNAUTHORIZED` y **cero interacciones** con `business.service`; token válido →
    pasa; comparación en tiempo constante (revisión); token nunca en logs (CA-21, CA-25).
  - Integración: petición sin credencial con stub de HA que registra llamadas → 401 y **cero
    llamadas a HA**; credencial válida + HA caído → **503 `UNAVAILABLE`** (nunca 401);
    `Cache-Control: no-store` también en 401 (CA-25, CA-22, CA-24).
  - Revisión de configuración versionada: sin secretos, sin Actuator, bind a LAN, sin
    exposición remota (CA-23); revisión de logs sin secretos (CA-21).
  - Prueba manual de conectividad externa en despliegue (G7, con autorización humana):
    sin respuesta desde fuera de la LAN (CA-23).
  - Evidencia: salida real de `./gradlew test`/`./gradlew integrationTest` y checklist G7.

## Revisión futura

Se reabrirá este ADR, con aprobación humana y ADR nuevo cuando proceda, si:

- el usuario valida o cambia el mecanismo (Q-2): p. ej. mTLS, proxy inverso LAN, OAuth/OIDC
  o usuarios/roles;
- se necesita caducidad automática de credenciales o más de un consumidor con permisos
  distintos;
- se añade una UI o un segundo servicio que exija CORS o autenticación de navegador;
- se expone un endpoint de salud interno/autenticado o se incorpora Actuator restringido;
- cambia el certificado de HA o el modelo de TLS (CA interna, proxy);
- se plantea despliegue fuera de la LAN o multi-vivienda (Q-15) — requeriría revisar D-02.
