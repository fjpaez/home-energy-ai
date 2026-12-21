---
name: Decisiones de arquitectura
description: Flujo para decidir, documentar y mantener Architecture Decision Records (ADR) en docs/adr, con alternativas, consecuencias, estado y trazabilidad. Usar al tomar decisiones técnicas relevantes, crear o actualizar ADRs, revisar arquitectura o resolver decisiones que afecten al stack, contratos, seguridad o despliegue.
---

# Architecture Decision Records — Home Energy AI

Las decisiones importantes deben quedar registradas de forma que alguien que llegue
después entienda **qué** se decidió, **por qué**, **qué alternativas** había y **qué
consecuencias** tiene. Un ADR es memoria del proyecto, no burocracia.

## Cuándo crear un ADR

Sí:

- Adoptar/cambiar versiones o tecnologías del stack (Java, Spring Boot, Gradle, Spring AI,
  librerías relevantes, imagen base Docker).
- Definir arquitectura (monolito modular, capas, integración con HA/MCP, persistencia,
  mensajería, configuración, observabilidad).
- Elegir fuente de verdad o convenciones de dominio con impacto duradero (por ejemplo, qué
  sistema de contabilidad energética se usa por periodo).
- Decisiones de seguridad, exposición de herramientas al modelo, autorización, secretos.
- Estrategia de pruebas, CI/CD, empaquetado o despliegue en QNAP.
- Cualquier decisión costosa de revertir o que contradiga un ADR anterior.

No: cambios locales triviales, nombres de variables, refactors sin impacto arquitectónico,
correcciones de bugs sin cambio de diseño.

## Flujo de trabajo

1. Revisa `docs/adr/README.md` y los ADR existentes relacionados. Si uno ya cubre el tema,
   actualízalo (o créalo como sustituto y marca el anterior como `Sustituida por ADR-NNNN`).
2. Identifica el requisito/criterio y las restricciones (dominio HA, energía, QNAP 8 GB,
   seguridad, stack).
3. Formula al menos dos alternativas reales con ventajas, inconvenientes y coste.
4. Decide y documenta consecuencias positivas, negativas, riesgos y seguimiento.
5. Crea el archivo `docs/adr/ADR-NNNN-slug-corto.md` con el siguiente número libre, usando
   `docs/adr/template.md` (referencia: `references/adr-guide.md`).
6. Estado:
   - `Propuesta`: necesita aprobación humana o aún no validada.
   - `Aceptada`: decidida y vigente.
   - `Rechazada`: evaluada y descartada (se conserva para memoria).
   - `Sustituida por ADR-NNNN` / `Obsoleta`: se conserva, nunca se borra.
7. Actualiza el índice `docs/adr/README.md` si añades un ADR.
8. Enlaza el ADR desde arquitectura/requisitos y avisa al orquestador.

## Calidad mínima de un ADR

- Título claro, fecha, estado, autor (agente/persona) y decisores.
- **Contexto**: problema, fuerzas, restricciones y requisitos implicados.
- **Decisión**: una frase directa + detalle suficiente para implementar.
- **Alternativas**: al menos una descartada, con motivo.
- **Consecuencias**: positivas, negativas, riesgos, costes y mitigaciones.
- **Seguimiento**: cuándo se revisa, qué evidencia la valida o qué la sustituiría.
- Sin decisiones inventadas como aceptadas si requieren aprobación humana.

## Relación con el resto del harness

- Solo `architect` edita `docs/adr/**`.
- Los ADR no eliminan información: se sustituyen o marcan obsoletos.
- Las decisiones de stack que el usuario ya fijó (Java 25, Spring Boot 4.x, Gradle 9.7.1,
  Spring AI, Docker, HA 2026.12.2, MCP oficial, QNAP 8 GB) se registran como línea base en
  ADR-0002; las elecciones abiertas (versión de Spring AI, imagen base, persistencia…)
  siguen el flujo normal.
- No inventes versiones ni APIs para «cerrar» un ADR; usa spikes/verificación documentada.

Referencia: `references/adr-guide.md` y plantilla `docs/adr/template.md`.
