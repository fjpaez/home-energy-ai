# Architecture Decision Records — índice

Registro de decisiones arquitectónicas de **Home Energy AI**. Los ADR son inmutables en su
decisión: si una decisión cambia, se crea otro ADR y el anterior pasa a `Sustituida por
ADR-NNNN` (nunca se borra).

- Responsable: `architect` (skill `architecture-decisions`).
- Plantilla: `template.md`.
- Nomenclatura: `ADR-NNNN-slug-corto.md`.

## Índice

| ADR | Título | Estado | Fecha | Decisión resumida |
|---|---|---|---|---|
| [ADR-0001](ADR-0001-harness-agentic-sdlc.md) | Harness SDLC agéntico sobre OpenCode V2 | Aceptada | 2026-12-21 | Agentes, skills, comandos y permisos nativos de OpenCode v2.5.1 con orquestación centralizada y puertas humanas |
| [ADR-0002](ADR-0002-linea-base-stack.md) | Línea base de stack y restricciones operativas | Aceptada | 2026-12-21 | Java 25 LTS, Spring Boot 4.x, Gradle 9.7.1, Spring AI, Docker; HA 2026.12.2 MCP; QNAP 8 GB; sin funcionalidad energética aún |
| [ADR-0003](ADR-0003-arquitectura-tres-capas.md) | Arquitectura obligatoria de tres capas | Aceptada | 2026-12-21 | Capas Presentación → Negocio → Acceso a datos (flujo único, sin dependencias inversas); prohibiciones R-05/R-06; inyección por constructor; pruebas unitarias por capa y ArchUnit; sin capas adicionales sin aprobación humana |
| [ADR-0004](ADR-0004-acceso-rest-ha-y-resolucion-entity-id.md) | Acceso a Home Assistant por API REST y resolución de `entity_id` | Aceptada | 2026-12-21 | Solo `GET /api/states/<entity_id>` sobre HTTPS LAN; allowlist cerrada a las 5 primarias; sin `/api/states` completo, sin servicios, sin redirects, sin reintentos; mapeo explícito `friendly_name` → `entity_id` configurado fuera de la ruta; 404/`unknown` → `UNAVAILABLE`; 401/403/5xx/timeout → fallo ascendente → 503 |
| [ADR-0005](ADR-0005-fuentes-unidades-signos-y-tolerancias.md) | Fuentes canónicas, unidades, signos y tolerancias | Aceptada | 2026-12-21 | Cinco fuentes primarias (D-01/D-06) en W entero; normalización `import ≥ 0`, `export ≥ 0`, `net = import − export`; tolerancia `max(50 W, 2 % consumo)`; prohibido mezclar sistemas A/B, `0` sustitutivo y derivadas con faltantes; todas las reglas energéticas en Negocio; S-12 (1 W / 10 W) como hipótesis |
| [ADR-0006](ADR-0006-frescura-timestamps-y-estados.md) | Frescura, timestamps reales y estados | Aceptada | 2026-12-21 | Marca de frescura `last_updated` (resuelve R-15; `last_changed` se conserva cruda); antigüedad con `Clock` inyectado en `Instant`, frontera ≤ 60 s actualizado / > 60 s `STALE`; `Europe/Madrid` solo al formatear; `OK`/`PARTIAL`/`UNAVAILABLE` + `null` sin `0`; marcas por magnitud, dispersión y marca de generación |
| [ADR-0007](ADR-0007-contrato-de-la-api-de-estado-energetico.md) | Contrato de la API de estado energético | Aceptada | 2026-12-21 | `GET /api/v1/energy/state`; JSON con `status`, 5 magnitudes con `value`/`unit`/`sourceUnit`/`resolutionW`/`status`/`reason`/`anomalies`/`sourceEntity`/`entityId`/marcas, `balances`, `net`, `error` tipado; 200 `OK`/`PARTIAL`, 503 `UNAVAILABLE`, 401 sin datos; `Cache-Control: no-store`; Q-3/Q-7 como valores por defecto revisables |
| [ADR-0008](ADR-0008-exposicion-lan-autenticacion-y-tls.md) | Exposición solo LAN, autenticación entrante y TLS | Aceptada | 2026-12-21 | Bind a IP LAN, HTTPS en el servidor embebido (keystore externo), `X-API-Key` estática en tiempo constante en `presentation.http` antes de negocio/HA (401 sin datos), sin usuarios/roles/Actuator, TLS hacia HA verificado (truststore externo si es interno), secretos por entorno y rotación documentada |
| [ADR-0009](ADR-0009-alcance-tecnico-sin-spring-ai-persistencia-ni-mcp.md) | Alcance técnico sin Spring AI, sin MCP, sin persistencia y sin escritura | Aceptada | 2026-12-21 | Fija DT-1…DT-6: sin Spring AI/LLM, sin cliente MCP, sin BD/JPA/caché/persistencia, sin Actuator público, sin escritura en HA; dependencias permitidas y prohibidas explícitas; verificación por revisión y pruebas de ausencia |
| [ADR-0010](ADR-0010-estrategia-de-pruebas-sin-ha-real.md) | Estrategia de pruebas sin Home Assistant real y ArchUnit | Aceptada | 2026-12-21 | Pirámide: unitarias puras de Negocio (`Clock.fixed`), Datos con stub HTTP JDK (`HttpServer`), Presentación con negocio simulado, ArchUnit ARCH-01…ARCH-13, integración en `src/integrationTest`; fixtures sintéticos etiquetados; matriz CA-1…CA-26; nunca HA real; `./gradlew test`/`integrationTest` |
| [ADR-0011](ADR-0011-esqueleto-gradle-y-despliegue-qnap.md) | Esqueleto Gradle y límites operativos en QNAP | Aceptada | 2026-12-21 | Proyecto Gradle 9.7.1 único (Kotlin DSL, wrapper), Java 25 LTS toolchain, Spring Boot 4.x por BOM; paquete base `com.homeenergyai` confirmado; `src/main`, `src/test`, `src/integrationTest`; configuración `@ConfigurationProperties` sin secretos; propuesta 1 GB contenedor/heap 512 MB; versiones exactas a confirmar en implementación |

> **Numeración:** siguiente número libre **ADR-0012** (no reservado; los ADR-0004…0011 cubren
> el diseño completo de HEA-001: fase 2a —acceso REST y `entity_id`, fuentes/unidades/signos/
> tolerancias, frescura/estados— y fase 2b —contrato HTTP, exposición/auth/TLS en LAN, alcance
> técnico, pruebas sin HA real y esqueleto Gradle/QNAP—). Se apoyan en ADR-0003.

## Estados

- **Propuesta** — en evaluación o pendiente de aprobación humana.
- **Aceptada** — vigente.
- **Rechazada** — evaluada y descartada (se conserva).
- **Sustituida por ADR-NNNN** — reemplazada.
- **Obsoleta** — ya no aplica.

## Cuándo crear un ADR

Ver la skill `architecture-decisions` (`.opencode/skills/architecture-decisions/SKILL.md`):
decisiones de stack, arquitectura, contratos, dominio con impacto duradero, seguridad,
pruebas, CI/CD o despliegue. Los detalles triviales no requieren ADR.
