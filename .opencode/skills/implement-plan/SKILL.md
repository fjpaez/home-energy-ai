---
name: implement-plan
description: implementa o reanuda un plan aprobado de home energy ai creado por plan-feature, tarea por tarea con tdd, checkpoints, pruebas gradle y archunit, agentes especializados y control de permisos. usar cuando pidan ejecutar, implementar o continuar un plan existente.
---

# Implement Plan - Home Energy AI

Ejecutar un plan aprobado sin ampliar alcance. Mantener la arquitectura de tres capas, el harness semiautonomo y la trazabilidad de cada tarea. No desplegar, publicar ni modificar Home Assistant sin autorizacion separada. No utilizar esta skill para crear planes: corresponde a `plan-feature`.

## 1. Seleccionar y validar

- Exigir referencia explicita del usuario a una ruta o ID de plan. Resolverla sin ambiguedad en `docs/plans/<id>/plan.md` o en `plans/<fecha>-<issue>-<slug>.md` si el proyecto conserva ese formato. Si falta o hay multiples coincidencias, preguntar y detenerse; no elegir el ultimo.
- Leer el plan completo, `AGENTS.md`, `docs/sdlc/project-context.md`, `docs/sdlc/quality-gates.md`, ADR y archivos citados.
- Comprobar aprobacion humana explicita del plan, G1/G2 superadas, tareas con IDs, dependencias, estimaciones 5-10 minutos, criterios verificables y dudas criticas resueltas. Si falta alguna condicion, detenerse; no interpretar una casilla de aprobacion vacia como autorizacion.
- Verificar permisos efectivos de agentes y herramientas antes de ejecutar. Las instrucciones no pueden anular un `deny`; los `ask` requieren aprobacion real. Nunca editar `.opencode/**`, `AGENTS.md` ni politicas por conveniencia.

## 2. Preparar el repositorio

- Inspeccionar `git rev-parse --is-inside-work-tree` y `git status --short` si el shell esta autorizado. Si no hay Git, **no inicializarlo automaticamente**: solicitar decision del usuario; puede autorizar ejecucion local con checkpoints documentales, sin commits, o preparar Git primero.
- Si hay cambios rastreados sin commit, detenerse y preguntar como proceder; no hacer stash ni descartar automaticamente. Respetar archivos no rastreados ajenos.
- Si existe Git y se autorizo el flujo de ramas, crear **una rama por plan**, desde `development` existente. Si no existe, pedir autorizacion para crearla desde `main` o `master`; si ambas existen, preguntar cual. No crear ramas mediante comandos no autorizados.
- Nombre de rama: ID y slug del plan sin fecha, por ejemplo `HEA-001_estado_energetico`; validar con `git check-ref-format --branch`. Si ya existe, solicitar reanudacion o cancelacion. Registrar rama y commit base.
- El plan aprobado autoriza edicion y pruebas dentro del workspace, **no** despliegues, push, merge, PR, acciones MCP de escritura ni acceso a secretos.

## 3. Ejecutar cada tarea con TDD

Procesar solo tareas `[ ]` cuyas dependencias esten `[x]`; no marcar tareas sin evidencia. Usar `orchestrator` para delegar en `backend-developer`, `test-engineer`, `architect`, `code-reviewer`, `security-reviewer` o `devops-engineer` segun el alcance y permisos. No atribuir a un agente trabajo que no ejecuto.

1. **Leer:** releer tarea, archivos, REQ/CA y checkpoint anterior. Limitar cambios a 1-3 archivos por tarea cuando sea viable; si exige mas o supera los 10 minutos previstos, detenerse, dividir mediante revision aprobada del plan o registrar desviacion autorizada.
2. **Rojo:** crear primero un test minimo que falle por el comportamiento ausente; ejecutar prueba especifica con Gradle Wrapper, por ejemplo `gradlew.bat test --tests "*EnergyServiceTest"` en Windows, o `./gradlew test --tests '*EnergyServiceTest'` en Unix. Verificar causa esperada, no error de compilacion accidental. Si no existe wrapper, usar Gradle 9.7.1 instalado solo si el proyecto lo permite; registrar la diferencia.
3. **Verde:** implementar el minimo cambio en la capa correcta: `presentation` controllers/DTO; `business` servicios, calculos y estados; `data` cliente REST GET y adaptadores de Home Assistant. No permitir controller -> data, reglas energeticas en data ni modelos HTTP en dominio. Java 25, Spring Boot 4.x, inyeccion por constructor.
4. **Refactor:** limpiar sin alterar comportamiento; ejecutar test focalizado y suite completa relevante (`gradlew.bat test`, o `./gradlew test`). Si falla, reparar dentro del alcance o bloquear; nunca marcar verde sin ejecucion real.
5. **Arquitectura:** ejecutar ArchUnit cuando cambien dependencias entre capas. En integracion HA usar fixtures/mocks, no invocar servicios reales por defecto; respetar null frente a 0, STALE > 60 s, PARTIAL/503 y tolerancias del plan.
6. **Checkpoint:** registrar ID, estado, archivos, pruebas/comandos, salida resumida, fecha, duracion real, commit si existe y bloqueo si lo hay en el plan o informe de ejecucion autorizado. Marcar `[x]` solo despues de verificar. Guardar de forma atomica y reanudar desde el ultimo checkpoint valido.
7. **Commit:** si Git existe y los permisos permiten `git add`/`git commit`, un commit por tarea completada, incluyendo tests, codigo y casilla del plan. Usar Conventional Commits, titulo <=72 caracteres, sin atribucion de IA; no pedir mensaje de commit. Preparar solo archivos de la tarea. Si `git commit` requiere `ask`, solicitarlo; si se deniega, registrar checkpoint sin afirmar commit.

Para tareas de configuracion/documentacion, sustituir rojo por comprobacion objetiva inicialmente fallida y despues satisfactoria. Para refactor puro o verificaciones, partir de suite verde y volver a ejecutarla; no forzar un test rojo ficticio.

## 4. Bloqueos y reanudacion

- Detenerse ante tests fallidos no recuperables, cambios de requisitos/ADR, permisos insuficientes, ausencia de secretos o necesidad de escribir en HA. No marcar ni commitear una tarea incompleta; dejar estado coherente y reportar siguiente accion concreta.
- En reanudacion, contrastar plan, checkpoints, estado Git, archivos y pruebas; no asumir que `[x]` basta. Revalidar cambios afectados antes de continuar. No repetir tareas ya verificadas salvo que una dependencia cambie.
- No corregir fuera del alcance sin autorizacion. No ejecutar comandos destructivos, `git push`, `merge`, PR, Docker deploy o escritura MCP automaticamente.

## 5. Cierre y gates

- Ejecutar verificacion completa aplicable: `gradlew.bat clean test build` (Windows) o `./gradlew clean test build` (Unix), mas ArchUnit, pruebas de integracion y chequeos de seguridad configurados; si no existen, declarar `NO EJECUTADO`, no sustituir por afirmaciones.
- Comprobar **cada** CA con prueba/comando y resultado, marcar `[x]` solo si pasa. Si falla, escribir prueba de regresion, corregir y repetir; si no puede, dejar pendiente y estado `BLOCKED`.
- Completar estado del plan solo con todas las tareas y CA verificadas y Quality Gates aplicables superados. Si Git y permisos lo permiten, commit final documental de criterios; no inventar hash.
- Informar: plan, rama/base (o Git no disponible), tareas realizadas/total, commits, pruebas ejecutadas con resultados, CA cumplidos/total, ArchUnit, desviaciones, bloqueos y siguientes aprobaciones. Nunca declarar despliegue realizado.
- **Slack no es obligatorio:** el canal `curso-oc2` del material original no pertenece al flujo Home Energy AI. Enviar notificacion solo a solicitud expresa del usuario y si hay herramienta y autorizacion; no bloquear cierre por ausencia.

## Ejemplo

Solicitud: `implementa docs/plans/HEA-001/plan.md`. Verificar aprobacion y G2; ejecutar T001 (DTO y prueba de contrato), T002 (cliente REST GET con mock), T003 (normalizacion de W/kW), cada una con rojo-verde-refactor, checkpoint y commit autorizado; cerrar solo despues de `gradlew.bat clean test build`, ArchUnit y CA-9 de respuesta parcial. No consultar ni modificar Home Assistant real por defecto.
