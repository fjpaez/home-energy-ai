# Requisitos — Home Energy AI

Este directorio contiene los requisitos de producto, historias de usuario y criterios de
aceptación. Lo mantiene **`product-owner`** (único agente con permiso de edición aquí).

## Estado actual (2026-12-21)

**G1 SUPERADA (2026-12-21): `US-001` está en estado «Lista para diseño»** y el siguiente paso es
**`/design HEA-001`**. Existe **una historia**: `US-001` (alias `HEA-001`), consulta del estado
energético actual, actualizada el 2026-12-21 con las **decisiones aprobadas por el usuario**
(incluida **D-07**, que cierra **Q-4b**). Los requisitos de US-001 están **Ready** (G1); aún
**no hay diseño (G2) ni implementación (G3)** ni funcionalidad energética implementada.

- 13 requisitos funcionales (REQ-001…REQ-013), 13 no funcionales (REQ-101…REQ-113) y
  **26 criterios de aceptación, los 26 verificables** (CA-9 desbloqueada por D-07).
- Decisiones de producto aprobadas: producción = **salida AC del inversor**
  (`Inversor Potencia activa`, W); API **solo LAN**; frescura **60 s**; **timestamps reales de
  HA**; tolerancia **`max(50 W, 2 % del consumo)`**; **sensores existentes de HA** sin cálculo
  propio como fuente primaria; **política de respuesta parcial** (`200 + OK` / `200 + PARTIAL` /
  `503 + UNAVAILABLE`, valores `STALE`/`UNAVAILABLE` = `null`, sin ceros sustitutivos, sin
  derivadas con faltantes ni balances con lecturas obsoletas — **D-07**, cierra Q-4b).
- Decisiones técnicas aprobadas: la aplicación usa la **API REST de HA** (no MCP; el MCP solo
  se usa en desarrollo con OpenCode); **sin Spring AI**; **sin persistencia**; **no** se
  modifica HA; **no** se despliega ni publica nada.
- **Evidencia y límites (revisión 2026-12-21):** `entities.yaml` solo declara unidades, no
  resoluciones; la resolución de **1 W** para sensores en W es una **hipótesis de trabajo (S-12)**
  y los fixtures declaran su propia resolución. Seguridad explícita en REQ-109…REQ-113 con
  **CA-25** (petición sin credencial válida → 401/403 sin datos) y **CA-26** (cliente REST solo
  GET con allowlist, sin redirects). El mecanismo de autenticación/TLS queda al ADR de `/design`.
- **No se ha ejecutado ninguna prueba ni consulta a HA** en esta reevaluación: el veredicto de
  G1 es documental (como exige la definición de G1).

### Resultado de G1 (Definición de Ready): **SUPERADA** (2026-12-21)

| Criterio G1 | Veredicto | Evidencia (síntesis) |
|---|---|---|
| Requisitos funcionales verificables | **CUMPLE** | REQ-001…013 con columna de verificación por CA; REQ-009 y REQ-105 contienen la política completa de D-07 (estados globales, códigos HTTP, `null`, prohibiciones, distinción 401/403) |
| Criterios de aceptación definidos y verificables | **CUMPLE** | 26/26 verificables; CA-9 con 8 escenarios (a)…(h) (fixtures deterministas) |
| Fuentes energéticas identificadas | **CUMPLE** | US-001 §5.1/§5.2/§5.4; D-01, D-06; resolución en W como hipótesis (S-12) |
| Convención de signos documentada | **CUMPLE** | US-001 «Convención de signos y unidades»; `entities.yaml` `sign_convention`; CA-4, CA-5 |
| Política de datos obsoletos definida | **CUMPLE** | D-03 (60 s), D-04 (timestamps reales), D-07 (`STALE` → `null` + `PARTIAL`/`UNAVAILABLE`); REQ-010, CA-9/CA-10 |
| Seguridad y alcance establecidos | **CUMPLE** | D-02 (solo LAN), REQ-103/104, REQ-109…113, DT-1…DT-6, CA-13/21/23/24/25/26 |
| Sin decisiones críticas pendientes | **CUMPLE** | **Q-4b Resuelta (D-07)**; 9 resueltas, 8 diferidas con valor por defecto explícito o asignadas a `/design`, Q-12 obsoleta |

**Sin bloqueos de G1.** Q-4b (política de respuesta parcial vs error total) quedó decidida por el
usuario en **D-07** (2026-12-21) y reflejada en REQ-009, REQ-105 y CA-9. Resto de preguntas: 9
resueltas, 8 diferidas (con valor por defecto explícito o asignadas a `/design`; la de mayor
impacto residual es Q-16, batería física, cubierta por el supuesto S-6 y el riesgo R-11) y Q-12
obsoleta por la decisión REST. Detalle: `US-001` → «Evaluación formal de G1».

**Recomendación: iniciar `/design HEA-001`** (G2), donde `architect` creará los ADR pendientes
(lista en `US-001` → «Recomendación para iniciar `/design`» y en `backlog.md`).

El repositorio, además, contiene el harness SDLC y la documentación de descubrimiento de Home
Assistant. Cualquier funcionalidad energética debe empezar por `/analyze` y pasar la puerta G1.

## Archivos

| Archivo | Contenido |
|---|---|
| `backlog.md` | Índice de requisitos e historias, con estado, prioridad, decisiones aprobadas y preguntas clasificadas |
| `TEMPLATE.md` | Plantilla de historia de usuario y criterios de aceptación |
| `US-001-consulta-estado-energetico-actual.md` | Historia HEA-001 (Lista para diseño, G1 SUPERADA 2026-12-21): decisiones aprobadas (D-01…D-07), inventario de sensores, signos, REQ-001…013 y REQ-101…113, 26 CA, supuestos (incl. S-12 resolución), riesgos, preguntas clasificadas (Q-4b resuelta), evaluación G1 y trazabilidad |
| `US-xxx-*.md` | Una historia detallada cuando exista |

## Convenciones

- `REQ-xxx`: requisito (funcional o no funcional).
- `US-xxx`: historia de usuario; referencia uno o varios `REQ-xxx`.
- Criterios de aceptación en Given/When/Then, observables y verificables.
- Toda historia debe indicar: fuente de energía/periodo si aplica (sistemas A/B de
  `docs/ha-entities.md` §2, sin mezclarlos), y si implica escribir en Home Assistant
  (requiere autorización humana explícita, regla 11).
- Los nombres de entidad se citan exactamente como en `entities.yaml`.
- No se inventan respuestas del usuario: las dudas van a «Preguntas abiertas» y se clasifican
  como Resuelta / Diferida / Bloqueante.
- No se mezcla diseño técnico en requisitos; las restricciones técnicas van como
  restricciones o NFR.
- Los valores de prueba que no proceden del snapshot se marcan como **sintéticos**.

## Definición de Ready

Ver `docs/sdlc/quality-gates.md` (G1). Un requisito sin criterios verificables o con
preguntas críticas abiertas permanece como **borrador**, no como aprobado.

## Plantilla

Usa `TEMPLATE.md`. La skill de apoyo es `energy-domain` (y `home-assistant` para entidades).
