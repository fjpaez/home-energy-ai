# Veredicto G2 — HEA-001 (2026-12-21)

## Estado
**G2: SUPERADA CON CONDICIONES DOCUMENTADAS** (diseño aprobable para pasar a planificación/implementación controlada). **No se declara implementación, ejecución ni cierre operativo.**

## Alcance verificado
Documentos revisados (evidencia leída):
- ADRs: `ADR-0003` a `ADR-0011` (`docs/adr/ADR-0003-arquitectura-tres-capas.md` ... `ADR-0011-esqueleto-gradle-y-despliegue-qnap.md`).
- Arquitectura: `docs/architecture/layered-architecture.md`, `docs/architecture/HEA-001-diseno.md`, `docs/architecture/HEA-001-contrato-api.md`, `docs/architecture/HEA-001-dominio-y-fuentes.md`, `docs/architecture/system-context.md`, `docs/architecture/README.md`.
- Requisitos base: `docs/requirements/US-001-consulta-estado-energetico-actual.md` (referencia G1/CA) y contexto SDLC.

No se revisó código porque no existe (`src/` no presente; sin build). No se ejecutaron pruebas.

## Criterios G2 (quality gate) — evaluación

| Criterio G2 | Veredicto | Evidencia |
|---|---|---|
| ADRs necesarios | **CUMPLE** | ADR-0003 (tres capas, aceptada) + ADR-0004..0011 cubren REST/`entity_id`, fuentes/unidades/signos/tolerancias, frescura/timestamps/estados, contrato API, LAN/auth/TLS, alcance sin Spring AI/MCP/persistencia, pruebas sin HA real, esqueleto Gradle/QNAP. |
| Diagrama/estructura | **CUMPLE** | `layered-architecture.md` define diagrama, dirección `presentation -> business -> data`, prohibiciones, matriz de paquetes y ARCH-01..13. `HEA-001-diseno.md` §2-§3 detalla componentes y flujo extremo a extremo. |
| Contratos | **CUMPLE** | `ADR-0007` + `HEA-001-contrato-api.md` definen `GET /api/v1/energy/state`, esquema, 5 claves fijas, estados/códigos, errores tipados, `Cache-Control: no-store`, 401 sin datos, ejemplos sintéticos. |
| Modelo | **CUMPLE** | `HEA-001-dominio-y-fuentes.md` / ADR-0005/0006 definen modelo de dominio (Power W entero, Measurement, estados, Balance, EnergyState), lectura cruda, reglas y precondiciones. |
| Riesgos | **CUMPLE** | Riesgos y mitigaciones en ADR-0004..0011 y §8 de `HEA-001-dominio-y-fuentes.md`; huecos S-9/S-11/S-12/D-5/Q-14/Q-16 explícitos. |
| Plan de pruebas documentado | **CUMPLE** | `ADR-0010` define pirámide (unit negocio, unit datos con stub JDK, unit presentación, ArchUnit, integrationTest separado), matriz CA-1..26, no HA real, comandos previstos. |
| Arquitectura de tres capas | **CUMPLE** | ADR-0003 + `layered-architecture.md` + consistencia en ADR-0004..0011 (responsabilidades por paquete). |
| Contrato REST, autenticación y seguridad | **CUMPLE (diseño)** | ADR-0007 (contrato/errores), ADR-0008 (LAN only, HTTPS embebido, `X-API-Key` tiempo constante, 401 antes de HA, sin Actuator, secretos por capa), ADR-0004 (GET-only allowlist, sin redirects, token HA en data.config). |
| Trazabilidad de los 26 CA | **CUMPLE** | `HEA-001-diseno.md` §7 mapea CA-1..26 a decisión/capa/tipo de prueba/estado; `ADR-0010` matriz completa; `HEA-001-contrato-api.md` cubre contrato/errores. |

## Verificación específica solicitada

### 1) ADR-0003 a ADR-0011
- Presentes y aceptados: 0003,0004,0005,0006,0007,0008,0009,0010,0011. **OK**.
- Coherencia de cadena: 0003 fija capas; 0004-0006 fijan datos/fuentes/frescura; 0007 fija contrato; 0008 fija seguridad; 0009 fija alcance; 0010 fija pruebas; 0011 fija esqueleto/límites. **OK**.
- Sin contradicciones con decisiones D-01..D-07 / DT-1..DT-6. **OK**.

### 2) Fase 2b
- 2b (contrato + auth/TLS + alcance + pruebas + esqueleto) cubierta por ADR-0007/0008/0009/0010/0011 y `HEA-001-contrato-api.md`. **OK**.
- Fase 2a (dominio/fuentes/frescura) coherente y referenciada. **OK**.

### 3) Arquitectura de tres capas
- Dirección única y prohibición de saltos/inversiones: **definida** (ARCH-01..04).
- Reglas energéticas solo en negocio: **definida** (ARCH-05/06/08/09).
- DTO no usado como dominio: **definida** (ARCH-06/07).
- Cliente REST HA solo en datos, sin lógica de negocio: **definida** (ADR-0004/0005, ARCH-04/09).
- ArchUnit ARCH-01..13: **definido** (no ejecutado, no hay build).

### 4) Contrato REST, autenticación y seguridad
- Endpoint único `GET /api/v1/energy/state`, 200 OK/PARTIAL, 503 UNAVAILABLE, 401 sin datos, 404/405/500 tipados. **OK**.
- 5 magnitudes siempre presentes; `null` nunca sustituido por `0`; derivadas no evaluables con faltantes/STALE. **OK**.
- `X-API-Key` comparación tiempo constante; auth antes de negocio/HA. **OK**.
- Sin Actuator público, sin secretos en respuestas/logs/errores, sin enumeración de inventario, sin CORS abierto. **OK**.
- TLS embebido obligatorio; truststore HA configurable; no desactivar verificación. **OK**.

### 5) Trazabilidad de 26 CA
Resultado: **26/26 CA trazados** en `HEA-001-diseno.md` §7 y/o ADR-0010. Sin CA huérfano detectado en documentación.

| CA | Cobertura de diseño | Nota |
|---|---|---|
| CA-1 | OK | 5 magnitudes + trazabilidad + resolución declarada |
| CA-2 | OK | nombre exacto / variante no resuelve |
| CA-3 | OK | kW->W exacto, sin conversión W->W |
| CA-4 | OK | regla contraste medidor firmado (fixtures) |
| CA-5 | OK | Consumo actual red prohibido en crudo; net=import-export |
| CA-6 | OK | balance importación + tolerancia + no evaluable |
| CA-7 | OK | balance producción, coherente/incoherente/precondición |
| CA-8 | OK | unknown/unavailable/404 -> UNAVAILABLE+null+PARTIAL |
| CA-9 | OK | 8 escenarios (a)-(h), 200/200/503 según D-07 |
| CA-10 | OK | last_updated + Clock + frontera 60s + fail-closed |
| CA-11 | OK | marcas por magnitud, spread, generatedAt distinto |
| CA-12 | OK | solo 5 primarias, sin A/B ni energía integrada |
| CA-13 | OK | solo GET, sin MCP/Spring AI en app |
| CA-14 | OK | solo W, sin kWh |
| CA-15 | OK | literal exacto (acentos/�??) |
| CA-16 | OK | entity_id mapeado externamente; 404 no fallback |
| CA-17 | OK | sin estado/persistencia/caché; determinismo |
| CA-18 | OK | Europe/Madrid invierno/verano |
| CA-19 | OK | negativo nunca expuesto; 0+anomalía (Q-10 revisable) |
| CA-20 | CONDICIONADO | diseño/límites definidos; medición real en G7 pendiente |
| CA-21 | CONDICIONADO | diseño/rotación/logging definidos; revisión logs reales en G7 pendiente |
| CA-22 | OK | 503 tipado sin fugas; 401/403 HA -> 503 |
| CA-23 | CONDICIONADO | bind LAN/sin Actuator definidos; prueba conectividad externa en G7 pendiente |
| CA-24 | OK | no-store + sin persistencia/caché |
| CA-25 | OK | 401 sin datos y sin llamar a HA; válida+HA caída -> 503 |
| CA-26 | OK | allowlist GET-only, sin redirects, prueba ante petición no permitida |

## Condiciones / limitaciones (no ocultan el veredicto)

1. **No hay código/proyecto Gradle/tests**: las reglas ArchUnit y los comandos `./gradlew *` están **NO EJECUTADOS** (limitación esperada en fase de diseño).
2. **Hipótesis abiertas**: S-9 (valor real Inversor Potencia activa en rango/fixtures), S-11 (campos/semántica REST HA 2026.12.2 y `last_updated`), S-12 (resolución 1W/10W), D-5 (`entity_id` reales no resueltos en repo).
3. **Q-14 provisional**: latencia/timeout/presupuesto definidos como propuesta; validar en implementación/G7.
4. **Q-16 batería**: riesgo abierto (R-11) si existe batería física.
5. **CA-20/21/23** requieren evidencia operativa G7 (autorización humana) para cierre total end-to-end.
6. **Spike MCP realizado hoy** no resolvió `entity_id` ni timestamps (limitación de `GetLiveContext`).

## Veredicto final
- **G2 = SUPERADA CON CONDICIONES DOCUMENTADAS** para HEA-001.
- Justificación: ADRs 0003-0011 completos y coherentes; arquitectura de 3 capas definida y verificable; contrato REST y seguridad/autenticación definidos; 26/26 CA trazados; riesgos y plan de pruebas documentados.
- **No superaría G2 "sin condiciones"** solo si se exigiera evidencia de ejecución (build/tests/medición QNAP/spike REST real), lo cual pertenece a fases G3/G4/G6/G7, no a la definición documental de G2.

## Próximo paso (si se acepta el veredicto)
Proceder a `/plan-feature HEA-001` tras aplicar parche de validador y revalidar (recomendado), con plan basado en ADR-0003..0011 y trazabilidad CA-1..26.