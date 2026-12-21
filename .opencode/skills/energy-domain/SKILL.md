---
name: Dominio energético
description: "Convenciones del dominio de energía del hogar en Home Energy AI: normalización de signos, unidades, las dos contabilidades no comparables, tarifas y trazabilidad a entidades de Home Assistant. Usar al escribir requisitos, diseñar modelos/contratos, implementar cálculos o revisar código y pruebas de energía."
---

# Dominio energético — Home Energy AI

Evita los errores de interpretación que ya se detectaron en el snapshot de Home Assistant.
Las cifras concretas son del 2026-12-18; los nombres, unidades y convenciones son estables.

## Cuándo usar esta skill

- Redactar requisitos o criterios de aceptación sobre consumo, importación, exportación,
  autoconsumo, batería, tarifas o costes.
- Diseñar el modelo de datos o contratos de dominio.
- Implementar cálculos/agregaciones o escribir pruebas de dominio.

## Regla 1 — Normalizar signos antes de calcular

Home Assistant mezcla convenciones. La capa propia debe normalizar **siempre**:

```text
import >= 0
export >= 0
net = import - export
```

- `Medidor de energía Potencia activa` es firmado (negativo = importación).
- Las plantillas `Energia actual *` invierten el signo (importación positiva).
- `Consumo actual red` lo vuelve a invertir (negativo = importación).
- No consumas valores crudos con signo sin pasar por un adaptador que aplique y documente
  la convención. Cualquier excepción debe ser explícita y testeada.

## Regla 2 — Dos contabilidades que NO se mezclan

Conviven dos sistemas que cuadran por separado pero no entre sí:

| Sistema | Qué es | Uso correcto |
|---|---|---|
| **A — medidor + inversor** | Totales de por vida (`Inversor Rendimiento total`, `Energia total exportada`, `Medidor de energía Consumo`, `house_consumption_energy_total`, …) | Totales históricos y comparaciones de largo plazo |
| **B — plantillas `Energia *`** | Valores integrados desde que se creó la plantilla (`Energia importada integrada`, `Energia Consumida casa`, `Autoconsumo diario`, …) | Periodos cortos (día/mes) donde coinciden; estado instantáneo actual |

- Sistema A cuadra: `producción − exportación = autoconsumo` y
  `autoconsumo + importación = consumo casa`.
- Sistema B cuadra aproximado: `importación + autoconsumo ≈ consumo casa`; el mes ya
  diverge frente a A (455,05 vs 593,24 kWh en el snapshot).
- `Energia Consumida casa` (B) y `house_consumption_energy_total` (A) **no son
  comparables**: distinto punto de inicio.
- El **balance instantáneo** sí es coherente usando la capa `Energia *` en español
  (importación 4,94 kW + autoconsumo 0,36 kW = consumo casa 5,30 kW).
- Todo modelo/consulta debe fijar **una fuente por periodo** y documentarla; prohibido
  restar o sumar valores de A y B como si midieran lo mismo.

## Regla 3 — Entidades: nombres exactos, sin `entity_id` desde MCP

- `entities.yaml` es el mapa canónico (`primary` / `alternates` / `unit` /
  `unit_canonical` / `device_class` / `note`). Usa `primary` salvo justificación.
- Los nombres son exactos: acentos, comas, `、` fullwidth, guiones, mayúsculas.
- `GetLiveContext` no devuelve `entity_id`; hay que resolverlo antes de usar plantillas o
  automatizaciones. No inventes `entity_id` a partir del nombre.
- Respeta exclusiones y límites conocidos del informe (`docs/ha-entities.md`).

## Regla 4 — Unidades, precisión y tiempo

- Nombra magnitudes con unidad (`energyKwh`, `powerKw`, `priceEurPerKwh`) y convierte en
  los bordes (Wh↔kWh, W↔kW) con funciones explícitas y probadas.
- Usa `BigDecimal` para importes monetarios y agregados energéticos; define escala y
  redondeo (por ejemplo, `HALF_UP`) y no redondees en pasos intermedios.
- No sumes potencias instantáneas como si fueran energía: integra o usa contadores kWh.
- Zona horaria de referencia: `Europe/Madrid` (los snapshot/periodos lo usan). Día/mes
  deben definirse con zona horaria explícita.
- Distingue valores instantáneos (kW), energía acumulada (kWh) y precio (€/kWh).

## Regla 5 — Tarifas y costes

- Los precios y potencias contratadas están en `input_number` y **no se pueden escribir**
  vía MCP (no hay llamada genérica a servicios). Trátalos como configuración de solo
  lectura proveniente de HA o configuración propia, según se decida en requisitos.
- No inventes fórmulas tarifarias: si un requisito necesita tarifa indexada, periodos,
  excedentes o compensación, debe describirla y tener pruebas con casos límite.
- No mezcles el coste calculado con la capa de plantillas `… (€)` sin justificar la fuente.

## Regla 6 — Alcance

No implementes funcionalidades energéticas aún: esta skill sirve para requisitos, diseño,
implementación y pruebas futuras. Cualquier decisión de fuente/periodo debe quedar en un
ADR o en la documentación de requisitos.

Referencia ampliada: `references/energy-conventions.md`.
