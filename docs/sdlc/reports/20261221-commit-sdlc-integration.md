# Integración /commit en SDLC — informe (2026-12-21)

## Estado
**Parcial**. Integración documentada en archivos bajo `docs/sdlc/**` (permitido). Los cambios en `AGENTS.md`, `.opencode/agents/orchestrator.md`, `.opencode/skills/implement-plan/SKILL.md` y `.opencode/commands/commit.md` están **bloqueados por permisos** (fuera de ámbito / `.opencode/**` sin agente autorizado) y se entregan como parche de mantenimiento autorizado.

## Validación / descubrimiento (evidencia real)

- Descubrimiento `/commit` (OpenCode API, location=workspace): `True`. Comandos descubiertos incluyen `commit` (junto a `analyze, design, feature, release, review, security, test`, etc.).
- `python scripts/validate-harness.py` (2026-12-21): **460 OK / 7 FAIL / 0 WARN / total 467 / exit code 1**. Fallos sin cambios respecto a ejecución anterior: 2 MCP URL placeholder env seguro, 2 conteos (9 skills/8 comandos), 3 needles docs obsoletos. El validador aún no mapea `commit` en `COMMANDS` ni acepta 9/8.
- Permisos Git (política efectiva / evidencia previa del validador): `git push *` = deny; `git status` = ask; `git commit` no tiene deny explícito (cae en `shell *` ask por defecto) => commit local posible solo con aprobación de ejecución shell cuando aplique; push bloqueado.

## Cambios aplicados (autorizados)

- `docs/sdlc/README.md`: añadido `/commit` en tabla de comandos; añadido paso `5b Commit checkpoint` en flujo SDLC.
- `docs/sdlc/quality-gates.md`: G3 exige evidencia de pruebas + 1 commit Conventional Commit por tarea `Tnnn` completada (hash en checkpoint, sin agrupar tareas, sin commit si fallan pruebas, sin secretos/ajenos, sin push/merge/PR). G4 exige historial trazable a tareas.
- `docs/sdlc/project-context.md`: contexto actualizado.

## Parches pendientes (mantenimiento autorizado)

### 1) `.opencode/commands/commit.md` (agregar agent, requerido por validador)
```diff
 ---
 description: Crea commits locales Conventional Commits, trazables al SDLC de Home Energy AI y a las tareas del plan aprobado
+agent: orchestrator
 ---
```

### 2) `.opencode/skills/implement-plan/SKILL.md` (integrar regla de commit por tarea)
Insertar en sección "3. Ejecutar cada tarea con TDD" (paso 6/7 ya lo menciona; reforzar) y en "1. Seleccionar y validar":
- Añadir requisito: "cada tarea `Tnnn` completada genera exactamente 1 commit Conventional Commit local tras evidencia verde; no agrupar tareas; no commit si fallan pruebas".
- Añadir: "registrar hash del commit en checkpoint del plan/informe; incluir código+tests+actualización de estado del plan".
- Añadir: "durante ejecución de plan previamente aprobado no solicitar aprobación del mensaje (pero respetar permisos `ask` de shell/git si el runtime los exige); nunca push/merge/PR".
- Añadir: "si `git commit` queda bloqueado por permiso deny/ask rechazado, registrar bloqueo sin marcar commit como hecho".

Parche sugerido (bloque a añadir tras "7. Commit:" existente, texto mínimo):
```md
   - Regla obligatoria: **1 tarea Tnnn completada = 1 commit** (Conventional Commits). No mezclar tareas.
   - El commit debe incluir solo archivos de la tarea: código + pruebas + actualización de estado del plan/evidencias.
   - No hacer commit si pruebas/ArchUnit relevantes fallan.
   - Registrar hash (`git rev-parse --short HEAD`) en el checkpoint.
   - Plan aprobado: no pedir aprobación del texto del mensaje; sí respetar permisos efectivos de shell/Git.
   - Prohibido: `git push`, merge, PR, rebase destructivo, commit con secretos/datos personales.
```

### 3) `.opencode/agents/orchestrator.md` (añadir /commit y regla)
- En "Comandos/flujo" o sección equivalente, añadir: `/commit` como checkpoint local por tarea completada, gobernado por G3/G4.
- En reglas/flujo: "cuando se ejecute un plan aprobado, exigir 1 commit por tarea `Tnnn` completada con evidencia verde; registrar hash; no push/merge/PR".

Parche sugerido (añadir en mapa de delegación/flujo):
```md
| Commit checkpoint de tarea Tnnn | `orchestrator` (comando `/commit`) | commit local Conventional Commit + hash en checkpoint; sin push/merge/PR |
```

Y en flujo:
```md
5b. **Commit checkpoint** (si hay tarea Tnnn completada y verificada): ejecutar `/commit` con contexto de tarea/plan; confirmar hash y que solo contiene archivos autorizados; registrar en checkpoint.
```

### 4) `AGENTS.md` (integración visible en harness)
- Añadir `/commit` a la lista de comandos.
- Añadir regla operativa: "Cada tarea Tnnn completada en plan aprobado genera exactamente un commit local Conventional Commit con evidencia verificada; hash registrado; sin push/merge/PR." 

Parche sugerido:
```diff
-`/analyze`, `/design`, `/feature`, `/test`, `/review`, `/security`, `/release`.
+`/analyze`, `/design`, `/feature`, `/test`, `/review`, `/security`, `/release`, `/commit`.
```
Y en reglas normativas (nueva regla o subregla de 9/15):
```md
16. Cada tarea `Tnnn` de un plan aprobado completada con pruebas verificadas genera exactamente un commit local Conventional Commit (código+tests+estado del plan+evidencia); se registra el hash; no se agrupan tareas; no se hace commit si fallan pruebas; no se hace push/merge/PR.
```
*(Si se quiere mantener "15 reglas", integrar como 15b dentro de 9/15; decisión de estilo del mantenedor.)*

### 5) `scripts/validate-harness.py` (necesario para PASS)
Además del parche ya propuesto en el informe anterior:
- `COMMANDS["commit"] = "orchestrator"`
- `SKILLS` incluir `plan-feature`, `implement-plan` (9 total)
- `SKILL_REFERENCES` incluir `plan-feature -> assets/template.md`, `implement-plan -> references/execute-checklist.md`
- Aceptar `url == "{env:HOMEASSISTANT_MCP_URL}"` como placeholder seguro (sin credenciales) y tratar path `/api/mcp/assist` como no verificable en ese caso.
- Actualizar needles: `backlog.md` -> `US-001`/`HEA-001`; `requirements/README.md` -> `Lista para diseño`/`G1 SUPERADA`; `architecture/README.md` -> `Diseño de HEA-001 completo, pendiente de evaluación G2`/`ADR-0011`.

### 6) `.opencode/skills/implement-plan/references/execute-checklist.md` (crear)
Ver contenido propuesto en `docs/sdlc/reports/20261221-orchestrator-g2-validator-spike-git.md`.

## Criterios G3/G4 (integración solicitada)
- G3: cada tarea completada con pruebas verificadas + exactamente 1 commit + commit solo con archivos autorizados + sin secretos/cambios ajenos. (documentado en quality-gates).
- G4: historial trazable a tareas + pruebas/ArchUnit superadas + CA verificables. (documentado en quality-gates).

## No realizado (por restricción/permiso)
- No se editaron AGENTS.md, .opencode/**, scripts/validate-harness.py.
- No se crearon commits de prueba.
- No se ejecutó push/merge/PR.
- No se modificó HA ni se desplegó.
- No se desarrolló funcionalidad energética.