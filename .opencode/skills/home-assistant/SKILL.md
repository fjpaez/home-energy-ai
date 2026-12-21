---
name: Home Assistant
description: Cómo consultar y relacionarse con Home Assistant 2026.12.2 a través de su MCP oficial sin romper entidades ni escribir sin autorización. Usar al analizar entidades, diseñar integraciones, interpretar estados, citar herramientas MCP o revisar cambios que afecten a Home Assistant.
---

# Home Assistant 2026.12.2 y su MCP oficial

Esta skill fija los hechos verificados del entorno y las reglas de uso seguro. La foto de
entidades es del **2026-12-18** (361 entidades, 20 herramientas MCP). Si se consulta HA de
nuevo, actualiza el snapshot y revalida recuentos en `docs/ha-entities.md` y `entities.yaml`.

## Cuándo usar esta skill

- Interpretar o citar entidades/estados de Home Assistant.
- Diseñar integración con el MCP `homeassistant` (remoto, OAuth).
- Revisar seguridad/permisos de herramientas HA.
- Escribir requisitos o documentación que mencione entidades o herramientas de HA.

## Regla de oro: lectura libre, escritura con autorización

- **Lectura permitida** por política: `GetLiveContext`, `llm__GetDateTime` y
  `todo__get_items` (acciones de permiso `homeassistant_homeassistant__GetLiveContext`,
  `homeassistant_llm__GetDateTime`, `homeassistant_todo__get_items`).
- **Cualquier otra herramienta MCP escribe** en Home Assistant (encender/apagar, media,
  timers, broadcast, listas, scripts). Requiere **autorización humana explícita**; en el
  harness el orquestador las tiene en `ask` y los especialistas las tienen **denegadas**.
- No llames a herramientas de escritura para «probar», «ver si funciona» o durante tests.
  Los tests nunca deben usar HA real.
- La URL remota del MCP y sus credenciales OAuth no se copian a documentos, código,
  logs ni archivos versionados.

## Qué devuelve `GetLiveContext`

- Devuelve nombre (`friendly_name`) y estado de las entidades; **no devuelve `entity_id` ni
  área**. Para plantillas/automatizaciones hay que resolver el `entity_id` real (por
  ejemplo contra `/api/states` o la UI) antes de usarlo.
- Acepta filtros `name`, `domain`, `area`: úsalos para no volcar las 361 entidades y evitar
  ruido/datos innecesarios del hogar.
- Los nombres en `entities.yaml` son **exactos** (acentos, comas, caracteres fullwidth,
  guiones). No los normalices ni los «corrijas» al citarlos.

## Mapa real del dominio (snapshot 2026-12-18)

- Dominios: `sensor` (282), `switch` (46), `input_number` (10), `todo` (9),
  `media_player` (7), `number` (3), `binary_sensor` (3), `sun` (1).
- **No existen** `light`, `climate`, `cover`, `camera`, `person`, `device_tracker`,
  `select`, `button`, `fan`, `humidifier`, `vacuum`.
- No hay termostato ni consigna de temperatura: el aire se controla con 18 `switch`
  (`cool_*`, `dry_*`, `hot_*`, `rec_*`, `ventilacion_max`) y 2 `script`.
- No hay iluminación (solo 3 enchufes del growbox); la cámara está `unavailable`.
- Solo 2 scripts expuestos; no hay llamada genérica a servicios: no se puede escribir en
  `input_number` (precios de tarifa), `number` (límite del inversor) ni crear un `climate`.

## Las 20 herramientas MCP (catálogo real)

Detalle en `references/mcp-tools.md`. Grupos:

- **Lectura (3)**: `homeassistant__GetLiveContext`, `llm__GetDateTime`, `todo__get_items`.
- **Escritura (17)**: 2 intents on/off, 8 media player, 1 cancelar timers, 1 broadcast,
  3 de listas todo y 2 scripts de aire.

## Fallos y límites que debes declarar

- No se puede asumir que una entidad existe: verifica en `entities.yaml` /
  `docs/ha-entities.md` o consulta `GetLiveContext` con filtro.
- No se puede escribir sin autorización; si un requisito lo exige, indícalo como requisito
  con puerta humana.
- Los valores numéricos del snapshot son una foto fija; para cifras actuales consulta HA.
- Si el MCP aparece desconectado o sin autenticar, no intentes autenticarlo por shell:
  repórtalo al usuario/orquestador.

## Referencia

- `references/mcp-tools.md` — las 20 herramientas exactas, si escriben o no.
- `docs/ha-entities.md`, `entities.yaml` — inventario y mapa canónico.
