---
name: plan-feature
description: planifica funcionalidades, bugs, refactors y chores de Home Energy AI antes de implementarlos; crea planes Markdown aprobables con tareas de 5 a 10 minutos, dependencias, agentes, pruebas y trazabilidad SDLC. usar cuando pidan planificar, desglosar o preparar /plan-feature.
---

# Plan Feature - Home Energy AI

Crear **solo un plan**, nunca implementar, hacer commits, desplegar ni modificar Home Assistant. El plan es el contrato de entrada de la futura skill `feature-executor`. Trabajar en espanol y respetar el harness semiautonomo.

## 1. Identificar el trabajo

Extraer tipo (`feature`, `bugfix`, `refactor`, `chore`), ID de historia/issue (por ejemplo `HEA-001` o `#123`) y slug de 2 a 5 palabras en minusculas ASCII unidas por guiones bajos. Priorizar ID del backlog (`US-001`/`HEA-001`) si existe. Si no existe ID, usar `0` sin bloquear y registrar la ausencia; nunca inventar un issue. No pedir datos que ya consten en el repositorio. Registrar otras ambiguedades en Dudas abiertas; una decision funcional critica sin resolver impide aprobar el plan, no redactar el borrador.

## 2. Investigar con evidencia

- Leer `AGENTS.md`, `docs/sdlc/project-context.md`, `docs/sdlc/quality-gates.md`, la historia en `docs/requirements/`, ADR vigentes, `docs/architecture/`, `entities.yaml` y `docs/ha-entities.md` solo si aplican.
- Inspeccionar con glob/grep/read codigo y pruebas reales: `src/main`, `src/test`, `src/integrationTest`, `build.gradle*`, `settings.gradle*`, `gradle/`, `docs/openapi.yaml` si existe. No asumir estructura de Node (`tests/helpers`, `routes`, `validators`) ni inventar archivos. Buscar patrones de las tres capas si existen.
- Consultar `git status --short` y `git log --oneline -15` **solo si existe repositorio Git** y el permiso shell lo permite. Si no existe, anotar "Git no inicializado". Nunca inicializar Git para planificar.
- Para bugfix, reproducir de forma local y segura si existe un test o fixture y los permisos lo permiten; nunca usar operaciones de escritura contra HA. Si no se puede, dejar evidencia pendiente.
- Distinguir observado, inferido y no verificado; no volcar inventarios completos de HA, URLs privadas, tokens ni datos personales.

## 3. Desglosar

- Respetar G1 superada y ADR/G2 aplicables; si G2 no esta aprobada, el plan queda `BORRADOR - NO EJECUTABLE` hasta su aprobacion.
- Arquitectura estricta: `presentation -> business -> data`; controllers/DTO en presentacion, reglas y calculos en negocio, cliente REST de HA en datos. No permitir saltos, dependencias inversas ni DTO HTTP en dominio. Incluir test ArchUnit cuando corresponda.
- Cada tarea: un resultado verificable, **estimacion de 5 a 10 minutos**, de 1 a 3 archivos preferentemente, verbo inicial, agente responsable, dependencias, archivos reales o `(nuevo)`, criterio de finalizacion y prueba/evidencia. Dividir tareas de mas de 10 min; fusionar microtareas de menos de 5 min. Las estimaciones son aproximaciones, no limites de ejecucion garantizados.
- Ordenar por dependencias, con pruebas cercanas a cada cambio y validacion integral al final. Separar contratos/modelos, data, business, presentation, tests por capa, ArchUnit y OpenAPI si existe o se aprueba crearlo. No introducir rutas o endpoints no aprobados.
- Definir IDs `T001`, `T002`... estables; cada tarea debe referenciar al menos un REQ/CA relevante. No duplicar decisiones aprobadas. No permitir cambios de permisos del harness como parte de una tarea de producto.
- Anotar condiciones de parada: fallo de prueba, permisos deny/ask, cambio de alcance, credenciales ausentes, dependencia sin verificar. La skill ejecutora solo podra continuar con tareas aprobadas y dependencias satisfechas.

## 4. Escribir el artefacto

- Usar la plantilla **`assets/template.md`** de esta skill; conservar orden y titulos, sustituir placeholders y eliminar comentarios HTML.
- Obtener fecha del reloj del entorno si esta disponible; no inventarla. Ruta por defecto del proyecto: `docs/plans/<feature-id>/plan.md` (por ejemplo `docs/plans/HEA-001/plan.md`), para que el executor tenga una ruta estable. Si el harness existente exige `plans/<yyyyMMdd>-<num_issue>-<slug>.md`, seguir esa convencion y documentar la ruta elegida; no generar ambos planes.
- Si el archivo existe, no sobrescribir sin autorizacion; proponer actualizacion versionada o detenerse.
- Todas las casillas comienzan `[ ]`. Estado inicial `BORRADOR - PENDIENTE DE APROBACION`; el usuario debe aprobar explicitamente antes de ejecutar.
- Solo editar el archivo del plan dentro de las rutas autorizadas. Si el agente no puede escribir en `docs/plans/**`, solicitar operacion de mantenimiento autorizada, sin saltarse deny.

## 5. Verificar y comunicar

- Comprobar plantilla completa, sin `{{...}}`, comentarios HTML ni `[x]`; IDs unicos, dependencias existentes sin ciclos, cada estimacion entre 5 y 10 minutos y suma correcta; todas las tareas con agente, archivos, REQ/CA y evidencia. Indicar lo no comprobado.
- Responder con ruta, objetivo, cantidad de tareas, minutos totales, estado G2, bloqueos y dudas numeradas. No afirmar que pruebas del producto pasaron si solo se reviso el plan.
- **No enviar Slack por defecto.** La notificacion al canal `curso-oc2` (`C0CQTTDL5K7`) pertenece al curso de origen, no a Home Energy AI. Solo enviarla si el usuario la solicita expresamente, la herramienta existe y se autoriza el envio; un fallo no bloquea el plan.

## Ejemplo

Entrada: `planifica HEA-001, endpoint GET /api/energy/current`.
Salida: `docs/plans/HEA-001/plan.md` con `T001` contrato y DTO (presentacion, 5 min), `T002` adaptador GET de HA (datos, 10 min), `T003` normalizacion (negocio, 10 min), tareas separadas de pruebas por capa y ArchUnit, referencias a CA-9 y politica `PARTIAL/STALE`. No ejecutar ninguna tarea.
