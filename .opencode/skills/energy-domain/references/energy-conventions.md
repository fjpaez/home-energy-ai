# Convenciones energéticas — detalle

Fuente: `docs/ha-entities.md` §2 y `entities.yaml` (snapshot HA 2026-12-18).

## Cifras de referencia del snapshot (solo ilustrativas, no actuales)

Sistema A (vida útil):

```text
producción 40 633,07 − exportación 21 925,32 = autoconsumo 18 707,75 kWh
autoconsumo 18 707,75 + importación 29 369,26 = consumo casa 48 077,01 kWh
```

Sistema B (plantillas, desde reinicio):

```text
importación integrada 4 284,43 + autoconsumo 3 421,00 ≈ consumo casa 7 705,88 kWh
exportación integrada 3 197,77 − importación 4 284,43 ≈ −1 078,13 kWh ("Consumo red")
```

Divergencia mensual ya visible: B `Consumo mensual casa` 455,05 vs A
`house_consumption_energy_monthly` 593,24 kWh.

## Preguntas que todo requisito debe responder

1. ¿Qué magnitud y unidad? (potencia kW / energía kWh / precio €/kWh / coste €)
2. ¿Qué fuente (sistema A o B, o estado instantáneo) y por qué?
3. ¿Qué periodo y zona horaria? ¿Cómo se tratan huecos y reinicios?
4. ¿Cómo se normalizan signos import/export y qué pasa con valores anómalos o `unavailable`?
5. ¿Qué redondeo/precisión se exige y en qué paso?
6. ¿Cómo se verifica (casos de prueba, invariantes, datos de ejemplo)?

## Invariantes candidatas para pruebas

- `normalizeImport(raw) >= 0`, `normalizeExport(raw) >= 0`, `net = import - export`.
- `autoconsumo = producción - exportación` (dentro de tolerancia) para agregados A.
- `consumo_casa = autoconsumo + importación` (dentro de tolerancia) para agregados A.
- Nunca se combinan en una misma serie valores A y B.
- Conversión de unidades reversible dentro de tolerancia definida.
- Redondeo monetario a 2 decimales solo al presentar/persistir importe final.
