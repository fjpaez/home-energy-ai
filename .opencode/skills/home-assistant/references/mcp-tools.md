# Catálogo MCP de Home Assistant (20 herramientas)

Servidor OpenCode: `homeassistant` (remoto, OAuth, `https://.../api/mcp/assist`).
Snapshot: 2026-12-18. El nombre de herramienta MCP incluye el prefijo de dominio; la acción
de permiso de OpenCode V2 es `<servidor>_<herramienta>`.

## Solo lectura (permitidas)

| Herramienta MCP | Acción de permiso | Uso |
|---|---|---|
| `homeassistant__GetLiveContext` | `homeassistant_homeassistant__GetLiveContext` | Estado actual de entidades (filtros `name`/`domain`/`area`) |
| `llm__GetDateTime` | `homeassistant_llm__GetDateTime` | Fecha/hora actual |
| `todo__get_items` | `homeassistant_todo__get_items` | Leer listas de tareas |

## Escritura (requieren autorización humana explícita)

| Grupo | Herramienta MCP |
|---|---|
| Encendido/apagado | `intent__HassTurnOn`, `intent__HassTurnOff` |
| Media | `media_player__HassMediaNext`, `media_player__HassMediaPause`, `media_player__HassMediaPrevious`, `media_player__HassMediaUnpause`, `media_player__HassSetVolume`, `media_player__HassSetVolumeRelative`, `media_player__HassMediaPlayerMute`, `media_player__HassMediaPlayerUnmute` |
| Timers | `intent__HassCancelAllTimers` |
| Voz | `assist_satellite__broadcast` |
| Listas | `todo__HassListAddItem`, `todo__HassListCompleteItem`, `todo__HassListRemoveItem` |
| Scripts | `script__encender_aire_frio_24_auto`, `script__encender_aire_frio_25_min` |

Ejemplos de acciones con prefijo de servidor:
`homeassistant_intent__HassTurnOn`, `homeassistant_script__encender_aire_frio_24_auto`,
`homeassistant_todo__HassListRemoveItem`.

## Comprobación de permisos

La política global (`opencode.jsonc`) pone `homeassistant_*` en `ask`, permite las tres
lecturas y los agentes especialistas añaden `homeassistant_*` en `deny` (conservando solo
las lecturas). Si añades o quitas herramientas MCP, revisa `docs/sdlc/permissions.md` y
`scripts/validate-harness.py`.
