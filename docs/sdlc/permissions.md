# Política de permisos — Home Energy AI

Configuración efectiva en `opencode.jsonc` (OpenCode V2.5.1). Esta política implementa
las reglas 4, 5 y 10–14 del harness. En V2 las reglas son una lista ordenada de
`{ action, resource, effect }`: **gana la última regla que coincide**. Las reglas globales se
evalúan primero y las de cada agente se añaden después, por lo que una regla de agente
puede refinar (o ampliar) la global; por eso las restricciones críticas se repiten en los
agentes cuando procede.

`allow` = sin preguntar; `ask` = requiere aprobación humana explícita en el cliente;
`deny` = bloqueado (ni siquiera se puede aprobar en el momento; solo cambiando la política
de forma deliberada).

## Reglas globales (resumen)

| Ámbito | Regla | Efecto | Motivo |
|---|---|---|---|
| Lectura | `read *` | allow | Leer código/documentación |
| Escritura | `edit *` | allow (luego acotada por agente) | Base para que cada agente restrinja |
| Shell | `shell *` | ask | Cualquier comando no allowlisted pide aprobación |
| Shell | `shell ./gradlew *` | allow | Compilar/probar es autonomía permitida (regla 5) |
| Shell | `shell git push *` | **deny** | No publicar sin autorización (regla 12, conservado del repo) |
| Secretos (lectura) | `*.env`, `*.env.*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.jks`, `*.keystore`, `secrets/*`, `*/.ssh/*`, `*/.aws/*`, `*/.config/gcloud/*`, `*/.kube/config`, `*/.docker/config.json`, `*/.local/share/opencode/*`, `*/.config/opencode/*` | **deny** | Regla 14; `.env.example` se permite después |
| Secretos (shell) | comandos que contengan `*.env*`, `*id_rsa*`, `*id_ed25519*`, `*.pem*`, `*.key*`, `*secrets/*`, `*/.ssh/*`, `*/.aws/*`, `*auth.json*`, `*/.docker/config.json*`, `*/.kube/config*`, `*/.local/share/opencode/*`, `*/.config/opencode/*` | **deny** | Evitar exfiltración por shell |
| Home Assistant (MCP) | `homeassistant_*` | ask | Regla 11: cualquier herramienta MCP pide autorización… |
| Home Assistant (MCP) | `homeassistant_homeassistant__GetLiveContext`, `homeassistant_llm__GetDateTime`, `homeassistant_todo__get_items` | allow | …salvo las tres lecturas permitidas |
| HA por shell | comandos con `*8123*`, `*myqnapcloud*`, `*api/mcp/assist*` | ask | Evitar mutaciones directas por HTTP/CLI |
| Publicación/despliegue | `./gradlew *publish*`, `./gradlew publish*`, `gradle *publish*`, `gradle publish*`, `docker push *`, `docker compose up *`, `docker stack deploy *`, `kubectl apply *`, `helm upgrade *`, `helm install *`, `gh pr create *`, `gh pr merge *`, `gh release create *`, `gh repo *`, `npm publish *` | ask | Reglas 10 y 12 |
| Borrado | `rm *`, `del *`, `erase *`, `rmdir *`, `rd *`, `Remove-Item *`, `git clean *`, `git reset --hard *`, `git branch -D *`, `docker system prune *`, `docker volume rm *`, `docker rm *`, `docker rmi *`, `kubectl delete *` | ask | Regla 13 |
| Fuera del workspace | `external_directory *` | ask | Evitar acceso silencioso a rutas externas |

Notas:

- Los nombres de acción MCP en V2 son `<servidor>_<herramienta>` con el nombre real de la
  herramienta MCP. El servidor es `homeassistant` y las herramientas se llaman, por ejemplo,
  `homeassistant__GetLiveContext` o `intent__HassTurnOn`; de ahí acciones como
  `homeassistant_homeassistant__GetLiveContext` y `homeassistant_intent__HassTurnOn`.
  Verificado contra el catálogo real de herramientas (20) y el código de OpenCode v2.5.1.
- `git push *` es `deny` (no `ask`) porque se conservó la configuración previa del
  repositorio y la regla 12 exige autorización. Para publicar, debe hacerlo una persona o
  modificarse la política de forma explícita.
- `./gradlew *` permite también tareas que no son `publish`; las variantes `publish` se
  reconducen a `ask` con reglas posteriores.
- La política de permisos es una barrera de *herramientas*, no un sandbox del sistema
  operativo. El shell se ejecuta con la autoridad del usuario; por eso las allowlists son
  estrechas y el uso de shell es `ask` por defecto.

## Permisos por agente

Todos los especialistas añaden al final:

```yaml
- action: subagent
  resource: "*"
  effect: deny            # no delegación en cascada
- action: homeassistant_*
  resource: "*"
  effect: deny            # sin escrituras HA
- action: homeassistant_homeassistant__GetLiveContext
  resource: "*"
  effect: allow
- action: homeassistant_llm__GetDateTime
  resource: "*"
  effect: allow
- action: homeassistant_todo__get_items
  resource: "*"
  effect: allow
```

| Agente | Edición | Shell | Subagentes | HA |
|---|---|---|---|---|
| `orchestrator` | `deny *` → `allow docs/sdlc/**` | hereda global | `deny *` → allow solo los 7 especialistas por ID | hereda global (lecturas allow; resto ask) |
| `product-owner` | `deny *` → `allow docs/requirements/**` | deny | deny | solo las 3 lecturas |
| `architect` | `deny *` → `allow docs/architecture/**`, `docs/adr/**` | deny | deny | solo las 3 lecturas |
| `backend-developer` | `deny *` → `allow src/main/**`, `**/src/main/**`, build files (`build.gradle*`, `settings.gradle*`, `gradle.properties`, `gradle/**`) | hereda global (`./gradlew *` allow, resto ask) | deny | solo las 3 lecturas |
| `test-engineer` | `deny *` → `allow src/test/**`, `**/src/test/**`, `src/integrationTest/**`, `**/src/integrationTest/**` | hereda global | deny | solo las 3 lecturas |
| `security-reviewer` | deny | deny | deny | solo las 3 lecturas |
| `code-reviewer` | deny | deny | deny | solo las 3 lecturas |
| `devops-engineer` | `deny *` → `allow Dockerfile*`, `.dockerignore`, `docker/**`, `compose*.yml`, `compose*.yaml`, `.github/**`, `deploy/**`, `scripts/deploy/**`, `scripts/ci/**`, `docs/sdlc/**` | hereda global (docker/deploy ask) | deny | solo las 3 lecturas |

Consecuencias de diseño:

- Los revisores (`security-reviewer`, `code-reviewer`) no pueden editar ni ejecutar shell;
  reciben los archivos/diff del orquestador o del usuario.
- `product-owner` y `architect` no necesitan shell y lo tienen denegado.
- Solo `orchestrator` mantiene las escrituras HA en `ask` (autorización humana explícita);
  cualquier especialista tiene denegada toda escritura HA.
- El orquestador no toca código, requisitos, arquitectura ni ADR: delega.
- `default_agent` es `orchestrator`, de modo que una sesión nueva arranca en modo
  coordinación.

## Cómo se concede una autorización

- Ante un `ask`, el usuario puede elegir **Allow once**, **Allow always** (guarda una regla
  de proyecto para ese patrón) o **Reject**. Las aprobaciones guardadas nunca anulan un
  `deny` configurado.
- Para **despliegue**, **publicación**, **mutación de HA** o **borrado**, el agente debe
  además pedir confirmación explícita en su respuesta y explicar qué comando/acción va a
  ejecutar, sobre qué entorno y con qué impacto. La aprobación de la herramienta no
  sustituye a esa confirmación.
- Los secretos (`.env`, claves, credenciales) están denegados: si una tarea los necesita,
  el agente debe detenerse y pedir al usuario que los gestione fuera del repositorio.

## Secretos y credenciales

- No se almacenan credenciales en `opencode.jsonc`, agentes, skills, comandos ni docs.
  Para credenciales MCP se usa OAuth gestionado por OpenCode (fuera del repo); para
  configuración de la app se usarán variables de entorno o gestor de secretos.
- En configuraciones JSONC se usa `{env:VARIABLE}` o `{file:...}` fuera de paths versionados,
  nunca valores literales.
- `opencode.jsonc` conserva la URL del servidor MCP de Home Assistant ya existente; no es
  una credencial, pero es una URL privada: no debe copiarse a otros documentos ni logs.
