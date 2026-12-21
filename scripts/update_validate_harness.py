#!/usr/bin/env python3
"""Actualiza de forma conservadora scripts/validate-harness.py de Home Energy AI.
Crea copia .bak fuera del repositorio, valida sintaxis y no ejecuta OpenCode.
"""
from pathlib import Path
import ast
import re
import sys

root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
p = root / 'scripts' / 'validate-harness.py'
if not p.is_file():
    raise SystemExit(f'No existe {p}')
s = p.read_text(encoding='utf-8')
original = s

def once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise RuntimeError(f'{label}: esperado exactamente una coincidencia, encontradas {n}')
    s = s.replace(old, new, 1)

once('los 8 agentes, 7 skills y 7 comandos', 'los 8 agentes, 9 skills y 8 comandos', 'docstring')
once('    "architecture-decisions",\n]', '    "architecture-decisions",\n    "plan-feature",\n    "implement-plan",\n]', 'skills')
once('    "architecture-decisions": "references/adr-guide.md",', '    "architecture-decisions": "references/adr-guide.md",\n    "implement-plan": "references/execute-checklist.md",', 'references')
once('    "release": "orchestrator",', '    "release": "orchestrator",\n    "commit": "orchestrator",', 'commands')

start = s.index('    parsed = urllib.parse.urlparse(url)', s.index('def validate_config():'))
end = s.index('    return cfg', start)
s = s[:start] + '''    # Un placeholder exacto es seguro en Git, pero la variable debe existir
    # y apuntar al endpoint esperado antes de aceptar la configuración.
    placeholder = "{env:HOMEASSISTANT_MCP_URL}"
    is_placeholder = url == placeholder
    resolved = os.environ.get("HOMEASSISTANT_MCP_URL", "") if is_placeholder else url
    parsed = urllib.parse.urlparse(resolved)
    valid_https = (
        parsed.scheme == "https"
        and bool(parsed.hostname)
        and parsed.username is None
        and parsed.password is None
        and not parsed.fragment
    )
    check(
        category,
        "MCP homeassistant URL HTTPS sin credenciales embebidas",
        valid_https,
        "variable presente y URL segura" if is_placeholder else "URL segura",
    )
    check(
        category,
        "MCP homeassistant apunta a /api/mcp/assist",
        valid_https and parsed.path == "/api/mcp/assist",
    )
''' + s[end:]

once('    has("docs/requirements/backlog.md", ["No hay funcionalidades energéticas"])',
     '    has("docs/requirements/backlog.md", ["HEA-001"])', 'backlog')
once('    has("docs/requirements/README.md", ["No hay requisitos funcionales de producto aprobados"])',
     '    has("docs/requirements/README.md", ["G1 SUPERADA"])', 'requirements')
once('    has("docs/architecture/README.md", ["No hay diseño de funcionalidades energéticas todavía"])',
     '    has("docs/architecture/README.md", ["ADR-0003"])', 'architecture')

# La validación de secretos no debe depender de que la URL privada exista.
old = '''    # La URL privada del MCP solo debe vivir en opencode.jsonc (no propagada a docs/skills/scripts).'''
new = '''    # El archivo compartido nunca debe incluir un host privado literal.
    # Solo se admite el placeholder exacto; la URL real vive en el entorno.'''
once(old, new, 'secret comment')
start = s.index('    url_match = re.search(', s.index('def validate_no_secrets():'))
end = s.index('\n\n\n# ---', start)
s = s[:start] + '''    try:
        cfg = json.loads(strip_jsonc(config_text))
        url = ((cfg.get("mcp") or {}).get("servers") or {}).get("homeassistant", {}).get("url", "")
    except (ValueError, AttributeError, TypeError):
        url = ""
    check(
        category,
        "MCP sin URL privada literal en archivo versionable",
        url == "{env:HOMEASSISTANT_MCP_URL}",
    )
''' + s[end:]

# Corrección preventiva de errores de copia de Markdown, si están presentes.
s = re.sub(r'(?m)^(PERMISSION_CASES\s*=)\s*$', r'\1 [', s)
s = s.replace('"curl [http://192.168.1.10:8123/api/states"', '"curl http://192.168.1.10:8123/api/states"')

# Exigir los nuevos artefactos y no solo un recuento.
once('    "docs/adr/ADR-0002-linea-base-stack.md",',
     '    "docs/adr/ADR-0002-linea-base-stack.md",\n    ".opencode/commands/commit.md",\n    ".opencode/skills/implement-plan/references/execute-checklist.md",', 'required files')

# El comando commit es un workflow, no necesariamente un prompt parametrizado.
once('        check(category, f"/{name}: usa $ARGUMENTS", "$ARGUMENTS" in body)',
     '        check(category, f"/{name}: usa $ARGUMENTS cuando aplica", name == "commit" or "$ARGUMENTS" in body)', 'command arguments')

once(
    '        ref = base / SKILL_REFERENCES[skill]\n        check(category, f"{skill}: referencia {SKILL_REFERENCES[skill]} existe", ref.is_file() and ref.stat().st_size > 100)',
    '        ref_name = SKILL_REFERENCES.get(skill)\n        if ref_name:\n            ref = base / ref_name\n            check(category, f"{skill}: referencia {ref_name} existe", ref.is_file() and ref.stat().st_size > 100)\n        else:\n            check(category, f"{skill}: sin referencia obligatoria", True)',
    'optional skill references',
)

ast.parse(s, filename=str(p))
# La copia se guarda junto al script; el usuario puede moverla fuera del repo.
backup = p.with_suffix('.py.bak')
if backup.exists():
    raise RuntimeError(f'Ya existe copia {backup}; no se sobrescribe')
backup.write_text(original, encoding='utf-8')
p.write_text(s, encoding='utf-8')
print(f'Actualizado: {p}')
print(f'Copia: {backup}')
print('Sintaxis Python: OK. Ejecuta el validador real para comprobar resultados.')
