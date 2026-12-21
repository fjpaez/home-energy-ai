# Contexto del sistema — línea base actualizada

> Estado: **actualizado 2026-12-21** con el diseño de **HEA-001** (ADR-0003…ADR-0011). La
> línea base original del usuario (stack y restricciones) se mantiene; lo que HEA-001 decide
> de forma distinta para esta historia se indica expresamente. No hay código ni despliegue
> ejecutados.

## Sistema

**Home Energy AI** integra datos del hogar procedentes de Home Assistant para ofrecer
capacidades energéticas. Para **HEA-001** (consulta del estado energético instantáneo) la
aplicación lee HA por su **API REST** (no por MCP) con un cliente GET-only y allowlist
cerrada, y **no** incorpora Spring AI, MCP ni persistencia (ADR-0004, ADR-0009).

```text
┌──────────────────────────────┐   HTTPS LAN, GET /api/states/<entity_id>   ┌──────────────────────────┐
│ Home Energy AI (HEA-001)     │ ──────────────────────────────────────────► │ Home Assistant 2026.12.2 │
│ Java 25 · Spring Boot 4.x    │   (allowlist 5 primarias, sin redirects)    │ API REST (361 entidades) │
│ Gradle 9.7.1 · Docker (futuro)│                                            └──────────────────────────┘
│ 3 capas: presentación →      │   HTTPS LAN + X-API-Key (entrante)
│ negocio → acceso a datos     │ ◄───────────────────────────────────────────  Cliente LAN autenticado
│ QNAP TS-251+ (8 GB)          │
└──────────────────────────────┘
```

- **OpenCode** (v2.5.1) sigue usando el MCP oficial de HA solo para desarrollo/diagnóstico
  (DT-1); el MCP **no** forma parte de la aplicación.
- **Spring AI** queda excluido de HEA-001 (DT-3); una historia futura con IA exigirá ADR y
  aprobación humana (ADR-0003 R-10, ADR-0009).
- **Persistencia** excluida en HEA-001 (DT-4): sin base de datos ni caché; `data.repository`
  vacío.
- **Arquitectura de tres capas** obligatoria (ADR-0003): `presentation → business → data`,
  paquete base `com.homeenergyai` (ADR-0011).

## Límites y restricciones conocidos

| Área | Restricción | Fuente |
|---|---|---|
| Home Assistant | 361 entidades, 20 herramientas MCP; sin `entity_id` en `GetLiveContext`; sin servicio genérico | `docs/ha-entities.md` (snapshot 2026-12-18) |
| Dominio HA | Sin `climate`, `light`, `cover`, `person`; aire con 18 `switch` + 2 `script`; solo 2 scripts expuestos | `docs/ha-entities.md` |
| Energía | Dos contabilidades no comparables (sistema A y B); estado instantáneo coherente en capa `Energia *`; fuentes primarias D-01/D-06 | `docs/ha-entities.md` §2; ADR-0005 |
| Stack | Java 25 LTS, Spring Boot 4.x, Gradle 9.7.1, Docker; Spring AI **excluido** en HEA-001 | Usuario; ADR-0002, ADR-0009 |
| Despliegue | QNAP TS-251+ con 8 GB de RAM (Container Station); propuesta 1 GB contenedor/heap 512 MB; sin desplegar en HEA-001 (DT-6) | Usuario; ADR-0011 |
| Exposición | API privada solo LAN (D-02); HTTPS + token estático entrante; sin exposición remota | ADR-0008 |
| OpenCode | v2.5.1, configuración V2; sin modelo fijado en el repo | Entorno verificado |

## Decisiones de diseño de HEA-001 (2026-12-21)

| Tema | Decisión | ADR |
|---|---|---|
| Arquitectura | Tres capas obligatorias, sin capas nuevas | ADR-0003 |
| Acceso a HA | API REST `GET /api/states/<entity_id>`, allowlist de 5 primarias, sin redirects/reintentos; mapeo explícito `friendly_name → entity_id` externo | ADR-0004 |
| Dominio | 5 fuentes primarias en W entero; signos normalizados; tolerancia `max(50 W, 2 % consumo)`; prohibido mezclar A/B y `0` sustitutivo | ADR-0005 |
| Frescura/estados | `last_updated`, `Clock` inyectado, umbral 60 s, `Europe/Madrid` al formatear; `OK`/`PARTIAL`/`UNAVAILABLE` + `null` | ADR-0006 |
| Contrato API | `GET /api/v1/energy/state`; JSON tipado; 200/503/401; `Cache-Control: no-store`; Q-3/Q-7 revisables | ADR-0007 |
| Exposición/seguridad | LAN-only, HTTPS embebido, `X-API-Key` en tiempo constante antes de negocio/HA, sin Actuator, secretos por entorno | ADR-0008 |
| Alcance técnico | Sin Spring AI, sin MCP, sin persistencia, sin escritura en HA | ADR-0009 |
| Pruebas | Unitarias por capa + ArchUnit + integración; stub HTTP JDK; fixtures sintéticos; nunca HA real | ADR-0010 |
| Esqueleto | Gradle 9.7.1 único, Java 25 toolchain, Spring Boot 4.x BOM, `com.homeenergyai`; límites QNAP propuestos | ADR-0011 |

## Decisiones pendientes / diferidas

- **Preguntas diferidas en requisitos** con valor por defecto de diseño revisable: Q-2
  (mecanismo adoptado en ADR-0008, formalmente diferida), Q-3 (formato: W entero), Q-7
  (`net` como objeto nullable), Q-9 (incoherencia se marca sin ocultar valores), Q-10 (`0`
  recortado + anomalía declarada), Q-14 (p95 ≤ 2 s provisional), Q-15 (multi-vivienda), Q-16
  (batería física).
- **Hipótesis a verificar con spike de solo lectura (con autorización humana):** campos y
  formato de la API REST de HA y semántica de `last_updated` (S-11), resolución 1 W/10 W
  (S-12), valor de `Inversor Potencia activa` (S-9), `entity_id` reales (D-5).
- **Despliegue/medición en QNAP (G7):** límite de memoria y latencia reales, conectividad
  externa (CA-23), healthcheck sin Actuator, rotación de secretos.
- **Versiones exactas:** Spring Boot 4.x patch, ArchUnit, JUnit, plugins de Gradle y APIs
  exactas se fijan en implementación verificando documentación oficial (ADR-0011).

## Riesgos iniciales (actualizados)

- **Mezclar las dos contabilidades de energía** → catálogo cerrado y reglas en Negocio
  (ADR-0005); pruebas CA-12.
- **Cambios de nombres/entidades en HA** → mapeo explícito configurado y verificación de
  nombre exacto/unidad (ADR-0004, ADR-0005); 404 → `UNAVAILABLE`.
- **Prompt injection desde datos de HA** → no aplica en HEA-001 (sin LLM/MCP en la app,
  ADR-0009); los datos de HA se tratan como no confiables en el cliente REST.
- **Recursos limitados en QNAP (8 GB)** → un solo contenedor sin sidecar, límite propuesto
  1 GB, sin estado ni caché (ADR-0011); medir en G7.
- **Token de HA con permisos de escritura (R-13)** → cliente GET-only/allowlist, usuario
  dedicado no admin recomendado, rotación documentada (ADR-0004, ADR-0008).
- **Exposición accidental a Internet** → bind LAN, prohibiciones de despliegue, prueba manual
  en G7 (ADR-0008, CA-23).
- **Deriva de versiones** (Spring Boot 4.x/ArchUnit) → verificar documentación oficial y
  registrar ADR; no inventar APIs ni versiones (ADR-0011).
- **Brecha AC/DC** entre `Inversor Potencia activa` y `Autoconsumo actual` → puede marcar
  anomalía de coherencia sin ocultar valores; vigilar tras el spike (ADR-0005).
- **Batería física (Q-16/R-11)** → fuera de alcance en HEA-001; confirmar antes de congelar
  el contrato.

## Fuera de alcance de HEA-001

- Funcionalidades energéticas distintas de la consulta instantánea (histórico, costes,
  predicción, IA).
- Código de producción, tests, Dockerfiles y despliegue (no existen todavía; el diseño está
  en `docs/architecture/` y `docs/adr/`).
- Cualquier escritura en Home Assistant o exposición remota.
