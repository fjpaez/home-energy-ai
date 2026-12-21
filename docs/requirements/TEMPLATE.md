# Plantilla de historia de usuario

> Copiar a `docs/requirements/US-xxx-slug.md` cuando el requisito esté listo para revisión.

## US-xxx — Título breve

- **Requisito(s):** REQ-xxx
- **Prioridad:** Must | Should | Could | Won't
- **Estado:** Borrador | Lista para diseño | Aprobada
- **Fecha:** AAAA-MM-DD
- **Fuente de energía / periodo (si aplica):** Sistema A (medidor+inversor) | Sistema B
  (plantillas `Energia *`) | No aplica — indicar por qué no se mezclan.

### Historia

Como **\<rol\>**, quiero **\<capacidad\>**, para **\<beneficio\>**.

### Contexto y valor

- Qué problema resuelve y para quién.
- Alcance incluido / excluido.
- Enlaces a `docs/ha-entities.md`, `entities.yaml`, ADR o análisis previo.

### Criterios de aceptación

- [ ] **CA-1** — Given \<contexto\> When \<acción\> Then \<resultado observable\>.
- [ ] **CA-2** — Given \<contexto\> When \<acción\> Then \<resultado observable\>.

Cada criterio debe ser verificable mediante prueba automatizada, revisión documental o
evidencia reproducible.

### Restricciones y reglas de dominio

- Entidades de HA implicadas (nombres exactos de `entities.yaml`, nunca inventados).
- Unidades, signos, redondeo y zona horaria (`Europe/Madrid`).
- ¿Requiere escritura en Home Assistant? Sí/No. Si sí: **requiere autorización humana
  explícita**; describir qué acción y qué riesgos tiene.
- Límites del MCP de HA aplicables (sin `entity_id`, sin servicios genéricos, etc.).

### Requisitos no funcionales aplicables

- Rendimiento/recursos (QNAP TS-251+ con 8 GB).
- Seguridad/privacidad de datos del hogar.
- Fiabilidad, disponibilidad, observabilidad.

### Supuestos y dependencias

- Supuesto 1 (fuente: usuario / documento).

### Preguntas abiertas

1. Pregunta concreta — responsable de responder: usuario.

### Trazabilidad

- Pruebas previstas: `CA-1` → test …; `CA-2` → test …
- ADR relacionado: ADR-NNNN
