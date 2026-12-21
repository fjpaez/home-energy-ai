# Guía ADR (referencia)

## Nomenclatura

- Archivo: `docs/adr/ADR-NNNN-slug-corto.md` (NNNN con ceros, p. ej. `ADR-0003-persistencia.md`).
- Número siguiente: el menor entero positivo no usado en `docs/adr/ADR-*.md`.
- Título del documento: `# ADR-NNNN — Título corto`.

## Estados canónicos

| Estado | Significado |
|---|---|
| `Propuesta` | En discusión; requiere aprobación humana o validación |
| `Aceptada` | Vigente y aplicable |
| `Rechazada` | Se evaluó y no se adopta; se conserva la memoria |
| `Sustituida por ADR-NNNN` | Reemplazada por otra decisión |
| `Obsoleta` | Ya no aplica por cambio de contexto |

## Estructura recomendada

1. **Metadatos**: fecha, estado, autores, decisores, requisitos relacionados.
2. **Contexto**: hechos, restricciones, fuerzas y riesgos que motivan la decisión.
3. **Decisión**: qué se decide, en afirmativo y comprobable.
4. **Alternativas consideradas**: opciones reales con pros/contras y por qué se descartan.
5. **Consecuencias**: positivas, negativas, costes, impacto en seguridad/operación.
6. **Implementación y verificación**: qué cubre, cómo se comprueba, evidencias esperadas.
7. **Revisión futura**: condiciones que reabrirían la decisión.

## Errores comunes

- Escribir una solución sin alternativas ni consecuencias.
- Declarar `Aceptada` una decisión que requiere autorización humana.
- Inventar compatibilidades o versiones sin fuente.
- Editar silenciosamente un ADR aceptado para cambiar su decisión (crear sustituto).
- Borrar ADRs rechazadas u obsoletas (se conservan).
- Duplicar el mismo tema en dos ADR sin referenciarse.
