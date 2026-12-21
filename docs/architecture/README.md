# Arquitectura — Home Energy AI

Este directorio contiene la arquitectura del sistema y los contratos técnicos. Lo mantiene
**`architect`** (único agente con permiso de edición aquí, junto con `docs/adr/`).

## Estado actual (2026-12-21)

**Diseño de HEA-001 completo, pendiente de evaluación G2.** Existe la línea base de stack
(`ADR-0002`), el contexto actualizado (`system-context.md`) y la restricción global de tres
capas (`ADR-0003`, con `layered-architecture.md`, que confirma el paquete base
`com.homeenergyai` y sus subpaquetes). El diseño de HEA-001 se documenta en:
`HEA-001-diseno.md` (visión de conjunto y trazabilidad completa), `HEA-001-dominio-y-fuentes.md`
(modelo de dominio, capas, flujo y reglas), `HEA-001-contrato-api.md` (contrato HTTP) y los
ADR-0004…ADR-0011 (acceso REST/`entity_id`, fuentes/unidades/signos/tolerancias,
frescura/estados, contrato de API, exposición LAN/auth/TLS, alcance sin Spring AI/MCP/
persistencia, pruebas sin HA real y esqueleto Gradle/QNAP). No hay proyecto Gradle, código,
pruebas ni despliegue ejecutados; no se ha consultado HA en vivo. Siguiente número de ADR
libre: **ADR-0012**. La evaluación de G2 corresponde al orquestador y a los revisores (no se
declara superada).

## Documentos

| Archivo | Contenido |
|---|---|
| `system-context.md` | Contexto del sistema actualizado: HEA-001 con REST de HA (no MCP/Spring AI), tres capas, sin persistencia, solo LAN |
| `layered-architecture.md` | Arquitectura obligatoria de tres capas: diagrama, paquetes confirmados (`com.homeenergyai`), dependencias permitidas/prohibidas, catálogo ArchUnit ARCH-01…ARCH-13, pruebas por capa, verificación y gobierno |
| `HEA-001-diseno.md` | Visión de conjunto del diseño de HEA-001: componentes por capa, flujo, NFR (REQ-101…113), seguridad, pruebas, despliegue, ADR relacionados y trazabilidad completa REQ-001…013 / CA-1…26 con huecos declarados |
| `HEA-001-dominio-y-fuentes.md` | Dominio y fuentes (fase 2a, coherente con fase 2b): modelo de dominio en Negocio, lectura cruda e interfaz en Datos, reglas, flujo extremo a extremo, trazabilidad REQ-001…013 / CA-1…19 y estado de huecos (§8) |
| `HEA-001-contrato-api.md` | Contrato HTTP de `GET /api/v1/energy/state`: campos exactos, invariantes, códigos HTTP/errores y ejemplos sintéticos (200 `OK`, 200 `PARTIAL`, 503 `UNAVAILABLE`, 401) |
| `ADR-NNNN` | Decisiones en `docs/adr/`, no aquí |

## Qué debe producir el architect al diseñar

1. **Contexto y límites** (C4 nivel 1–2 o equivalente): aplicación, Home Assistant (para
   HEA-001 por API REST, no MCP), proveedor(es) de IA vía Spring AI (excluido en HEA-001),
   persistencia si la hay (excluida en HEA-001), Docker/QNAP.
2. **Componentes y responsabilidades**: separación dominio energético / integración HA /
   orquestación IA (fuera de HEA-001) / API/UI si existe.
3. **Contratos**: entradas, salidas, errores, unidades, invariantes, versionado.
4. **Modelo de datos**: entidades, unidades normalizadas, fuente (sistema A/B), periodo,
   zona horaria, precisión (`BigDecimal`) y migraciones.
5. **Flujos**: consulta de estado, ingesta/agregación, cálculo de costes, tool calling;
   qué herramientas de HA se exponen al modelo y cuáles quedan fuera.
6. **NFR**: rendimiento y memoria en QNAP 8 GB, disponibilidad, seguridad, privacidad,
   observabilidad, backups.
7. **Seguridad**: límites de confianza, secretos, autorización humana para escribir en HA,
   prevención de prompt injection desde datos de HA.
8. **Estrategia de pruebas y despliegue** (coordinando con `testing` y
   `docker-deployment`).
9. **ADRs** para cada decisión relevante y **riesgos/spikes** pendientes.

## Restricciones de referencia

- El repositorio no tiene aún proyecto Gradle: la arquitectura debe indicar el esqueleto
  mínimo de módulos/paquetes cuando se apruebe.
- No se inventan versiones (Spring AI, imagen Docker, etc.); se documentan como decisiones
  o spikes.
- Las dos contabilidades de energía y los límites del MCP de HA están descritos en
  `docs/ha-entities.md` y `entities.yaml`; el diseño no puede asumir capacidades que no
  existen.
