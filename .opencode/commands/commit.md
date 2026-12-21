---
description: Crea commits locales Conventional Commits, trazables al SDLC de Home Energy AI y a las tareas del plan aprobado
agent: orchestrator
---

# Commit controlado - Home Energy AI

Crea commits locales siguiendo Conventional Commits v1.0.0. No hagas `push`, `merge`, `rebase`, `reset --hard`, `git clean` ni abras PR. Respeta siempre los permisos efectivos del harness: `deny` bloquea; `ask` requiere aprobacion real.

## 1. Contexto y precondiciones

Inspecciona mediante las herramientas permitidas (sin interpolacion automatica `!` que ejecute comandos al cargar este prompt):

- `git rev-parse --is-inside-work-tree`
- `git branch --show-current`
- `git status --short`
- `git diff --stat` y `git diff`
- `git diff --cached --stat` y `git diff --cached`
- `git log --oneline -15` si hay historial

Si no hay repositorio Git, cambios o permisos suficientes, informa y termina sin inventar commits. No inicialices Git automaticamente.

Lee `AGENTS.md`, `docs/sdlc/project-context.md`, el plan aprobado y los Quality Gates aplicables cuando el commit forme parte de `/execute-feature` o `implement-plan`. Si no hay plan, trata el commit como operacion manual y exige confirmacion del usuario.

## 2. Seguridad antes del staging

- Inspecciona cambios rastreados y no rastreados. No uses `git add .` ni `git add -A`.
- Excluye secretos, tokens, URLs privadas, datos personales, `.env`, `entities.yaml`, `docs/ha-entities.md`, archivos locales y binarios de build.
- Si aparece `opencode.jsonc`, verifica que la URL MCP sea `{env:HOMEASSISTANT_MCP_URL}` y no una URL privada literal. No imprimas secretos en el informe.
- Si detectas material sensible, bloquea el commit y pide saneamiento. `.gitignore` no protege archivos ya rastreados.
- Nunca incluyas modificaciones de otros agentes o tareas sin identificarlas y justificarlas. Verifica que los archivos del commit pertenezcan a la tarea o grupo de intencion.

## 3. Unidad de commit

- En ejecucion de plan aprobado: **un commit por tarea `Tnnn` completada y validada**. Incluir test, codigo y checkpoint/casilla del plan; no mezclar tareas. Requerir evidencia de TDD y pruebas, y G2 superada antes de codigo. Si la tarea no pasa, no hacer commit de finalizacion.
- En uso manual: agrupar por intencion y proponer un commit por grupo. No crear commits vacios ni combinar cambios independientes.
- La autorizacion del plan permite preparar mensajes sin volver a preguntar por cada uno, pero no anula permisos `ask` de shell o Git. En uso manual, mostrar el mensaje y solicitar aprobacion antes del commit.

## 4. Formato

`<tipo>(<ambito opcional>): <descripcion>`

Tipos: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.

Ambitos preferidos en el monorepo: `presentation`, `business`, `data`, `energy`, `homeassistant`, `gradle`, `harness`, `sdlc`, `docs`, `ci`, o el nombre real del modulo. Descripcion imperativa, minusculas, sin punto final; **cabecera completa <=72 caracteres**. Cuerpo opcional: que cambia y por que, lineas <=100 caracteres. Si rompe compatibilidad, usar `!` y `BREAKING CHANGE: ...`; incluir `Refs HEA-001`, `Refs #123` o `Closes #123` solo si es correcto y comprobado. Sin atribucion de IA ni `Co-Authored-By` automatico.

Ejemplo:

```text
feat(business): normaliza potencia de sensores a vatios

Evita mezclar kW y W en el calculo del balance energetico.

Refs HEA-001
```

## 5. Staging y commit

1. Selecciona rutas explicitas con `git add -- <ruta1> <ruta2> ...`; para fragmentos independientes usa `git add -p` si esta permitido.
2. Comprueba `git diff --cached --check`, `git diff --cached --stat` y el diff staged completo. Verifica que no hay secretos, archivos ajenos ni cambios fuera de alcance.
3. Comprueba que las pruebas de la tarea se ejecutaron y pasaron; si no, detente o pide autorizacion explicita para un commit documental/WIP (nunca marcar la tarea DONE).
4. Si el shell o `git commit` requiere `ask`, solicita aprobacion. No intentes evadirlo con otra herramienta.
5. Ejecuta `git commit -m "<cabecera>" -m "<cuerpo>" -m "<footer>"` con argumentos disponibles, omitiendo partes vacias. Alternativamente, usa `git commit -F <archivo-temporal>` si el harness permite crear un archivo temporal seguro; no dependas de heredoc Bash en CMD/PowerShell.
6. Comprueba `git log -1 --stat` y `git status --short`. Registra hash, tarea, pruebas y archivos en el checkpoint autorizado.

## 6. Informe

Indica rama, hash(es) reales, mensaje(s), archivos incluidos, tests/gates comprobados y cambios pendientes sin incluir. Si hubo bloqueo, informa de la causa y la aprobacion requerida. No declares un commit creado hasta verificarlo.

No publiques ni despliegues nada. El commit es un checkpoint local del SDLC, no un permiso de release.
