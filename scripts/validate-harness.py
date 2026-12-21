#!/usr/bin/env python3
"""Validación reproducible del Agentic SDLC Harness de Home Energy AI.

Comprueba:
  1. Sintaxis JSONC de opencode.jsonc y preservación de la configuración base.
  2. Frontmatter y contención de los 8 agentes, 9 skills y 8 comandos.
  3. Documentación SDLC, requisitos, arquitectura y ADR.
  4. Ausencia de secretos/credenciales y de nombres de archivo sensibles.
  5. Descubrimiento real vía API local de OpenCode v2.5.1 (agentes, skills,
     comandos, config y estado MCP).
  6. Política de permisos efectiva, creando una sesión temporal contra la API
     local y evaluando casos de allow/ask/deny; las solicitudes pendientes se
     rechazan y la sesión temporal se elimina al terminar.

No ejecuta herramientas de escritura, no despliega, no publica, no modifica
Home Assistant y no accede a secretos. Requiere PyYAML y el CLI `opencode`
en el PATH. Uso:  python scripts/validate-harness.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    print("ERROR: se requiere PyYAML (pip install pyyaml) para validar frontmatter YAML.")
    sys.exit(2)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
OPENCODE = shutil.which("opencode") or "opencode"
EXPECTED_VERSION_PREFIX = "2.5.1"

SPECIALISTS = [
    "product-owner",
    "architect",
    "backend-developer",
    "test-engineer",
    "security-reviewer",
    "code-reviewer",
    "devops-engineer",
]
AGENTS = ["orchestrator"] + SPECIALISTS
EXPECTED_MODES = {a: ("primary" if a == "orchestrator" else "all") for a in AGENTS}
SKILLS = [
    "java-spring-boot",
    "home-assistant",
    "energy-domain",
    "testing",
    "secure-coding",
    "docker-deployment",
    "architecture-decisions",
    "plan-feature",
    "implement-plan",
]
SKILL_REFERENCES = {
    "java-spring-boot": "references/build-checklist.md",
    "home-assistant": "references/mcp-tools.md",
    "energy-domain": "references/energy-conventions.md",
    "testing": "references/test-checklist.md",
    "secure-coding": "references/security-checklist.md",
    "docker-deployment": "references/qnap-deployment-checklist.md",
    "architecture-decisions": "references/adr-guide.md",
    "implement-plan": "references/execute-checklist.md",
}
COMMANDS = {
    "analyze": "orchestrator",
    "design": "architect",
    "feature": "orchestrator",
    "test": "test-engineer",
    "review": "code-reviewer",
    "security": "security-reviewer",
    "release": "orchestrator",
    "commit": "orchestrator",
}
EDIT_ALLOW = {
    "orchestrator": ["docs/sdlc/**"],
    "product-owner": ["docs/requirements/**"],
    "architect": ["docs/architecture/**", "docs/adr/**"],
    "backend-developer": [
        "src/main/**",
        "**/src/main/**",
        "build.gradle",
        "build.gradle.kts",
        "settings.gradle",
        "settings.gradle.kts",
        "gradle.properties",
        "gradle/**",
    ],
    "test-engineer": [
        "src/test/**",
        "**/src/test/**",
        "src/integrationTest/**",
        "**/src/integrationTest/**",
    ],
    "security-reviewer": [],
    "code-reviewer": [],
    "devops-engineer": [
        "Dockerfile*",
        ".dockerignore",
        "docker/**",
        "compose*.yml",
        "compose*.yaml",
        ".github/**",
        "deploy/**",
        "scripts/deploy/**",
        "scripts/ci/**",
        "docs/sdlc/**",
    ],
}
SHELL_DENY_ROLES = {"product-owner", "architect", "security-reviewer", "code-reviewer"}
HA_READ_ACTIONS = [
    "homeassistant_homeassistant__GetLiveContext",
    "homeassistant_llm__GetDateTime",
    "homeassistant_todo__get_items",
]
BASE_PERMISSIONS = [
    {"action": "read", "resource": "*", "effect": "allow"},
    {"action": "edit", "resource": "*", "effect": "allow"},
    {"action": "shell", "resource": "*", "effect": "ask"},
    {"action": "shell", "resource": "./gradlew *", "effect": "allow"},
    {"action": "shell", "resource": "git push *", "effect": "deny"},
]

REQUIRED_FILES = [
    "AGENTS.md",
    "entities.yaml",
    "opencode.jsonc",
    "docs/ha-entities.md",
    "docs/sdlc/README.md",
    "docs/sdlc/project-context.md",
    "docs/sdlc/permissions.md",
    "docs/sdlc/quality-gates.md",
    "docs/requirements/README.md",
    "docs/requirements/backlog.md",
    "docs/requirements/TEMPLATE.md",
    "docs/architecture/README.md",
    "docs/architecture/system-context.md",
    "docs/adr/README.md",
    "docs/adr/template.md",
    "docs/adr/ADR-0001-harness-agentic-sdlc.md",
    "docs/adr/ADR-0002-linea-base-stack.md",
    ".opencode/commands/commit.md",
    ".opencode/skills/implement-plan/references/execute-checklist.md",
]

SECRET_PATTERNS = [
    ("clave privada PEM", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("token GitHub", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("token estilo OpenAI/Anthropic", re.compile(r"sk-(?:ant-)?[A-Za-z0-9_-]{20,}")),
    ("token Slack", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("JWT", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("Bearer con valor", re.compile(r"Bearer\s+[A-Za-z0-9._-]{20,}")),
    ("credenciales en URL", re.compile(r"https?://[^/\s:@]+:[^/\s@]+@")),
    (
        "asignación de secreto",
        re.compile(
            r"(?i)(?:password|passwd|client_secret|api[_-]?key|access[_-]?token)"
            r"\s*[:=]\s*[\"']([^\"'\s{$]{6,})[\"']"
        ),
    ),
]
SENSITIVE_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore"}
SENSITIVE_NAMES = {"id_rsa", "id_ed25519", "auth.json"}
SKIP_DIRS = {"__pycache__", ".git", "node_modules"}

RESULTS: list[tuple[str, str, str, str]] = []  # status, category, name, detail
OK_COUNT = FAIL_COUNT = WARN_COUNT = 0


def record(status: str, category: str, name: str, detail: str = "") -> None:
    global OK_COUNT, FAIL_COUNT, WARN_COUNT
    RESULTS.append((status, category, name, detail))
    if status == "OK":
        OK_COUNT += 1
    elif status == "FAIL":
        FAIL_COUNT += 1
    else:
        WARN_COUNT += 1
    suffix = f" — {detail}" if detail else ""
    print(f"[{status}] {category}: {name}{suffix}")


def check(category: str, name: str, condition: bool, detail: str = "", warn_only: bool = False) -> bool:
    if condition:
        record("OK", category, name, detail)
        return True
    record("WARN" if warn_only else "FAIL", category, name, detail)
    return False


def equal(category: str, name: str, actual, expected, detail: str = "") -> bool:
    ok = actual == expected
    shown = detail or (f"esperado={expected!r} obtenido={actual!r}" if not ok else f"{actual!r}")
    return check(category, name, ok, shown)


def iter_repo_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and d != ".git")
        for filename in sorted(filenames):
            yield Path(dirpath) / filename


def strip_jsonc(text: str) -> str:
    """Quita comentarios // y /* */ respetando cadenas JSON."""
    out: list[str] = []
    i, n = 0, len(text)
    in_string = escaped = False
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
        elif ch == '"':
            in_string = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] not in "\r\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    # Comas finales (tolerancia JSONC) fuera de cadenas.
    cleaned = "".join(out)
    return re.sub(r",\s*([}\]])", r"\1", cleaned)


def parse_frontmatter(text: str):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None, text
    fm = yaml.safe_load("\n".join(lines[1:end])) or {}
    body = "\n".join(lines[end + 1 :]).strip()
    return fm, body


def api_call(method: str, path: str, body=None, timeout: int = 90):
    cmd = [OPENCODE, "api", method, path]
    if body is not None:
        cmd += ["-d", json.dumps(body, ensure_ascii=False)]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(ROOT),
        timeout=timeout,
    )


def api_json(method: str, path: str, body=None):
    proc = api_call(method, path, body)
    if proc.returncode != 0:
        raise RuntimeError(
            f"opencode api {method} {path} falló (rc={proc.returncode}): "
            f"{(proc.stderr or proc.stdout).strip()[:300]}"
        )
    out = proc.stdout.strip()
    return json.loads(out) if out else None


def location_query() -> str:
    return urllib.parse.quote(str(ROOT), safe="")


def api_get(path: str):
    sep = "&" if "?" in path else "?"
    return api_json("get", f"{path}{sep}location[directory]={location_query()}")


def same_path(a: str | Path, b: str | Path) -> bool:
    return os.path.normcase(str(Path(a).resolve())) == os.path.normcase(str(Path(b).resolve()))


# --------------------------------------------------------------------------- #
# 1. Configuración JSONC
# --------------------------------------------------------------------------- #
def validate_config():
    category = "Configuración"
    cfg = None
    config_path = ROOT / "opencode.jsonc"
    check(category, "opencode.jsonc existe", config_path.is_file())
    if config_path.is_file():
        raw = config_path.read_text(encoding="utf-8")
        try:
            cfg = json.loads(strip_jsonc(raw))
            record("OK", category, "opencode.jsonc parsea como JSONC")
        except Exception as exc:  # noqa: BLE001
            record("FAIL", category, "opencode.jsonc parsea como JSONC", str(exc))
    if not isinstance(cfg, dict):
        return None

    equal(category, "$schema presente", cfg.get("$schema"), "https://opencode.ai/config.json")
    equal(category, "default_agent", cfg.get("default_agent"), "orchestrator")
    instructions = cfg.get("instructions")
    check(
        category,
        "instructions incluye docs/sdlc/project-context.md",
        isinstance(instructions, list) and "docs/sdlc/project-context.md" in instructions,
        f"instructions={instructions!r}",
    )
    check(
        category,
        "archivo de instructions existe",
        isinstance(instructions, list)
        and all((ROOT / p).is_file() for p in instructions if isinstance(p, str)),
    )

    perms = cfg.get("permissions")
    check(category, "permissions es una lista no vacía", isinstance(perms, list) and len(perms) > 0)
    if isinstance(perms, list):
        valid_shape = all(
            isinstance(p, dict)
            and set(p.keys()) == {"action", "resource", "effect"}
            and p.get("effect") in {"allow", "ask", "deny"}
            and isinstance(p.get("action"), str)
            and isinstance(p.get("resource"), str)
            for p in perms
        )
        check(category, "cada permiso tiene action/resource/effect válidos", valid_shape, f"{len(perms)} reglas")
        equal(category, "primeras 5 reglas base preservadas", perms[:5], BASE_PERMISSIONS)
        check(
            category,
            "regla final external_directory ask",
            perms[-1] == {"action": "external_directory", "resource": "*", "effect": "ask"},
        )
        actions = {p.get("action") for p in perms}
        check(
            category,
            "acciones globales incluyen HA y publicación",
            {"homeassistant_*", "external_directory"} <= actions,
        )

    servers = (cfg.get("mcp") or {}).get("servers") or {}
    ha = servers.get("homeassistant") or {}
    equal(category, "MCP homeassistant type remote", ha.get("type"), "remote")
    url = ha.get("url") if isinstance(ha.get("url"), str) else ""
    # Un placeholder exacto es seguro en Git, pero la variable debe existir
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
    return cfg


# --------------------------------------------------------------------------- #
# 2. Agentes, skills, comandos
# --------------------------------------------------------------------------- #
def validate_agents():
    category = "Agentes"
    agents_dir = ROOT / ".opencode" / "agents"
    files = sorted(agents_dir.glob("*.md")) if agents_dir.is_dir() else []
    equal(category, "número de agentes en .opencode/agents", len(files), len(AGENTS))
    fm_by_agent: dict[str, dict] = {}
    bodies: dict[str, str] = {}

    for agent in AGENTS:
        path = agents_dir / f"{agent}.md"
        if not check(category, f"{agent}: archivo existe", path.is_file()):
            continue
        text = path.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        if not check(category, f"{agent}: frontmatter YAML válido", isinstance(fm, dict)):
            continue
        fm_by_agent[agent] = fm
        bodies[agent] = body
        equal(category, f"{agent}: mode", fm.get("mode"), EXPECTED_MODES[agent])
        check(
            category,
            f"{agent}: description no vacía",
            isinstance(fm.get("description"), str) and len(fm["description"]) >= 40,
        )
        check(category, f"{agent}: sin modelo fijado (hereda sesión)", "model" not in fm)
        check(category, f"{agent}: prompt sustancial", len(body) >= 800, f"{len(body)} caracteres")
        perms = fm.get("permissions")
        valid_perms = isinstance(perms, list) and len(perms) > 0 and all(
            isinstance(p, dict)
            and set(p.keys()) == {"action", "resource", "effect"}
            and p.get("effect") in {"allow", "ask", "deny"}
            and isinstance(p.get("action"), str)
            and isinstance(p.get("resource"), str)
            for p in perms
        )
        if not check(category, f"{agent}: permissions bien formadas", valid_perms):
            continue

        allowed_actions = {"subagent", "edit", "shell"} | {"homeassistant_*"} | set(HA_READ_ACTIONS) | {
            "homeassistant_intent__HassTurnOn"
        }
        unexpected = [p for p in perms if p["action"] not in allowed_actions]
        check(category, f"{agent}: sin acciones de permiso inesperadas", not unexpected, str(unexpected[:2]))

        # subagent
        sub = [(p["resource"], p["effect"]) for p in perms if p["action"] == "subagent"]
        if agent == "orchestrator":
            expected_sub = [("*", "deny")] + [(s, "allow") for s in SPECIALISTS]
            equal(category, "orchestrator: subagent solo los 7 especialistas", sub, expected_sub)
        else:
            equal(category, f"{agent}: sin delegación (subagent deny *)", sub, [("*", "deny")])

        # edit
        edits = [(p["resource"], p["effect"]) for p in perms if p["action"] == "edit"]
        expected_edit_deny = ("*", "deny")
        edit_allow = [r for r, e in edits if e == "allow"]
        edit_ask = [r for r, e in edits if e == "ask"]
        equal(category, f"{agent}: ámbito de edición permitido", sorted(edit_allow), sorted(EDIT_ALLOW[agent]))
        check(category, f"{agent}: edit * deny presente", expected_edit_deny in edits)
        check(category, f"{agent}: sin edit en ask", not edit_ask, str(edit_ask))
        if edits:
            deny_idx = edits.index(expected_edit_deny) if expected_edit_deny in edits else -1
            allow_indices = [i for i, (_, e) in enumerate(edits) if e == "allow"]
            check(
                category,
                f"{agent}: edit deny * precede a los allow",
                deny_idx != -1 and all(i > deny_idx for i in allow_indices),
            )

        # shell
        shells = [(p["resource"], p["effect"]) for p in perms if p["action"] == "shell"]
        if agent in SHELL_DENY_ROLES:
            equal(category, f"{agent}: shell denegado", shells, [("*", "deny")])
        else:
            equal(category, f"{agent}: shell sin reglas propias (hereda global)", shells, [])

        # Home Assistant
        ha_rules = [(p["action"], p["effect"]) for p in perms if p["action"].startswith("homeassistant_")]
        if agent == "orchestrator":
            equal(category, "orchestrator: HA hereda política global (lecturas allow, resto ask)", ha_rules, [])
        else:
            expected_ha = [("homeassistant_*", "deny")] + [(a, "allow") for a in HA_READ_ACTIONS]
            equal(category, f"{agent}: HA solo 3 lecturas allow y resto deny", ha_rules, expected_ha)

    c_agents = {
        a for a in AGENTS if isinstance(fm_by_agent.get(a, {}).get("description"), str)
    }
    descriptions = [fm_by_agent[a]["description"] for a in sorted(c_agents)]
    check(category, "descripciones de agentes únicas", len(descriptions) == len(set(descriptions)))


def validate_skills():
    category = "Skills"
    skills_dir = ROOT / ".opencode" / "skills"
    dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir()) if skills_dir.is_dir() else []
    equal(category, "número de skills en .opencode/skills", len(dirs), len(SKILLS))
    for skill in SKILLS:
        base = skills_dir / skill
        path = base / "SKILL.md"
        if not check(category, f"{skill}: SKILL.md existe", path.is_file()):
            continue
        text = path.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        if not check(category, f"{skill}: frontmatter YAML válido", isinstance(fm, dict)):
            continue
        check(category, f"{skill}: name presente", isinstance(fm.get("name"), str) and bool(fm["name"].strip()))
        desc = fm.get("description")
        check(
            category,
            f"{skill}: description sustancial",
            isinstance(desc, str) and len(desc.strip()) >= 60,
            f"{len(desc.strip()) if isinstance(desc, str) else 0} caracteres",
        )
        check(category, f"{skill}: cuerpo sustancial", len(body) >= 500, f"{len(body)} caracteres")
        ref_name = SKILL_REFERENCES.get(skill)
        if ref_name:
            ref = base / ref_name
            check(category, f"{skill}: referencia {ref_name} existe", ref.is_file() and ref.stat().st_size > 100)
        else:
            check(category, f"{skill}: sin referencia obligatoria", True)


def validate_commands():
    category = "Comandos"
    commands_dir = ROOT / ".opencode" / "commands"
    files = sorted(commands_dir.glob("*.md")) if commands_dir.is_dir() else []
    equal(category, "número de comandos en .opencode/commands", len(files), len(COMMANDS))
    for name, expected_agent in COMMANDS.items():
        path = commands_dir / f"{name}.md"
        if not check(category, f"/{name}: archivo existe", path.is_file()):
            continue
        text = path.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        if not check(category, f"/{name}: frontmatter YAML válido", isinstance(fm, dict)):
            continue
        check(
            category,
            f"/{name}: description presente",
            isinstance(fm.get("description"), str) and len(fm["description"]) >= 30,
        )
        equal(category, f"/{name}: agent asignado", fm.get("agent"), expected_agent)
        check(category, f"/{name}: sin modelo fijado", "model" not in fm)
        check(category, f"/{name}: usa $ARGUMENTS cuando aplica", name == "commit" or "$ARGUMENTS" in body)
        injection = "```!" in body or any(line.lstrip().startswith("!") for line in body.splitlines())
        check(category, f"/{name}: sin bloques shell !", not injection)
        check(category, f"/{name}: prompt sustancial", len(body) >= 400, f"{len(body)} caracteres")


# --------------------------------------------------------------------------- #
# 3. Documentación
# --------------------------------------------------------------------------- #
def validate_docs():
    category = "Documentación"
    for rel in REQUIRED_FILES:
        path = ROOT / rel
        check(category, f"existe {rel}", path.is_file() and path.stat().st_size > 80)

    def norm(s: str) -> str:
        return re.sub(r"\s+", " ", s)

    def has(rel: str, needles: list[str]) -> bool:
        path = ROOT / rel
        if not path.is_file():
            return False
        content = norm(path.read_text(encoding="utf-8"))
        missing = [n for n in needles if norm(n) not in content]
        return check(category, f"{rel}: contenido esperado", not missing, f"faltan={missing}" if missing else "")

    has("AGENTS.md", ["361", "`orchestrator`", "`/analyze`", "`/feature`", "No se ha desarrollado todavía funcionalidad energética"])
    has(
        "docs/sdlc/project-context.md",
        ["Última actualización: 2026-12-21", "361", "20 herramientas MCP", "dos contabilidades", "QNAP TS-251+"],
    )
    has("docs/sdlc/README.md", ["orchestrator", "product-owner", "architect", "backend-developer", "test-engineer", "security-reviewer", "code-reviewer", "devops-engineer", "quality-gates"])
    has("docs/sdlc/permissions.md", ["homeassistant_homeassistant__GetLiveContext", "git push", "./gradlew *", "external_directory"])
    has("docs/sdlc/quality-gates.md", ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "Evidencia"])
    has("docs/requirements/backlog.md", ["HEA-001"])
    has("docs/requirements/README.md", ["G1 SUPERADA"])
    has("docs/requirements/TEMPLATE.md", ["Criterios de aceptación", "Given", "When", "Then"])
    has("docs/architecture/system-context.md", ["Java 25", "Spring Boot 4.x", "Gradle 9.7.1", "Spring AI", "QNAP", "8 GB"])
    has("docs/architecture/README.md", ["ADR-0003"])
    has(
        "docs/adr/README.md",
        ["ADR-0001", "ADR-0002", "ADR-0001-harness-agentic-sdlc.md", "ADR-0002-linea-base-stack.md"],
    )
    for adr in ["ADR-0001-harness-agentic-sdlc.md", "ADR-0002-linea-base-stack.md"]:
        has(
            f"docs/adr/{adr}",
            ["**Estado:** Aceptada", "## Contexto", "## Decisión", "## Alternativas consideradas", "## Consecuencias", "## Revisión futura"],
        )
    has("docs/adr/template.md", ["**Estado:**", "## Contexto", "## Decisión", "## Alternativas consideradas", "## Consecuencias", "## Revisión futura"])

    # El repositorio no debe contener build/tests de producto aún (estado declarado).
    check(
        category,
        "sin build/tests de producto aún (estado coherente)",
        not (ROOT / "build.gradle").exists()
        and not (ROOT / "build.gradle.kts").exists()
        and not (ROOT / "src").exists(),
    )


# --------------------------------------------------------------------------- #
# 4. Secretos y limpieza
# --------------------------------------------------------------------------- #
def validate_no_secrets():
    category = "Secretos"
    findings: list[str] = []
    sensitive_files: list[str] = []
    for path in iter_repo_files():
        rel = path.relative_to(ROOT).as_posix()
        name = path.name
        parts = set(path.relative_to(ROOT).parts[:-1])
        if "secrets" in parts or (name.startswith(".env") and name != ".env.example"):
            sensitive_files.append(rel)
        elif name in SENSITIVE_NAMES or path.suffix.lower() in SENSITIVE_SUFFIXES:
            sensitive_files.append(rel)
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for label, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(text):
                line_no = text.count("\n", 0, match.start()) + 1
                findings.append(f"{label} en {rel}:{line_no}")
    check(category, "sin archivos de secretos/credenciales versionados", not sensitive_files, str(sensitive_files))
    check(category, "sin patrones de credenciales en archivos del repo", not findings, "; ".join(findings[:5]))

    # El archivo compartido nunca debe incluir un host privado literal.
    # Solo se admite el placeholder exacto; la URL real vive en el entorno.
    config_text = (ROOT / "opencode.jsonc").read_text(encoding="utf-8") if (ROOT / "opencode.jsonc").is_file() else ""
    try:
        cfg = json.loads(strip_jsonc(config_text))
        url = ((cfg.get("mcp") or {}).get("servers") or {}).get("homeassistant", {}).get("url", "")
    except (ValueError, AttributeError, TypeError):
        url = ""
    check(
        category,
        "MCP sin URL privada literal en archivo versionable",
        url == "{env:HOMEASSISTANT_MCP_URL}",
    )



# --------------------------------------------------------------------------- #
# 5. Descubrimiento real vía API de OpenCode
# --------------------------------------------------------------------------- #
def validate_runtime_discovery():
    category = "API OpenCode"
    try:
        ver = subprocess.run(
            [OPENCODE, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30
        )
        version = (ver.stdout or ver.stderr).strip()
        check(
            category,
            f"opencode --version {EXPECTED_VERSION_PREFIX}.x",
            re.search(rf"{re.escape(EXPECTED_VERSION_PREFIX)}(?:\.\d+)?\b", version) is not None,
            version,
        )
    except Exception as exc:  # noqa: BLE001
        record("FAIL", category, "opencode --version", str(exc))
        return False

    try:
        cfg = api_get("/api/config")
    except Exception as exc:  # noqa: BLE001
        record("FAIL", category, "GET /api/config", str(exc))
        return False

    docs = cfg if isinstance(cfg, list) else []
    project_cfg = next(
        (d for d in docs if d.get("type") == "document" and str(d.get("path", "")).lower().endswith("opencode.jsonc")),
        None,
    )
    if check(category, "GET /api/config devuelve opencode.jsonc", project_cfg is not None):
        info = project_cfg.get("info") or {}
        equal(category, "config servida: default_agent", info.get("default_agent"), "orchestrator")
        check(
            category,
            "config servida: instructions cargadas",
            "docs/sdlc/project-context.md" in (info.get("instructions") or []),
        )
        check(
            category,
            "config servida: MCP homeassistant presente",
            "homeassistant" in (((info.get("mcp") or {}).get("servers")) or {}),
        )

    try:
        agents = api_get("/api/agent")
    except Exception as exc:  # noqa: BLE001
        record("FAIL", category, "GET /api/agent", str(exc))
        return False

    loc = (agents.get("location") or {}).get("directory", "")
    check(category, "API agent usa la location del workspace", same_path(loc, ROOT), str(loc))
    discovered = {a.get("id"): a for a in agents.get("data", []) if isinstance(a, dict)}
    for agent in AGENTS:
        item = discovered.get(agent)
        if not check(category, f"GET /api/agent descubre {agent}", item is not None):
            continue
        equal(category, f"API {agent}: mode", item.get("mode"), EXPECTED_MODES[agent])
        check(category, f"API {agent}: description no vacía", bool(item.get("description")))
        check(category, f"API {agent}: prompt cargado", isinstance(item.get("system"), str) and len(item["system"]) > 500)

    try:
        skills = api_get("/api/skill")
    except Exception as exc:  # noqa: BLE001
        record("FAIL", category, "GET /api/skill", str(exc))
        return False
    discovered_skills = {s.get("id"): s for s in skills.get("data", []) if isinstance(s, dict)}
    for skill in SKILLS:
        item = discovered_skills.get(skill)
        if not check(category, f"GET /api/skill descubre {skill}", item is not None):
            continue
        expected_path = ROOT / ".opencode" / "skills" / skill / "SKILL.md"
        check(
            category,
            f"API skill {skill}: path del workspace",
            same_path(item.get("path", ""), expected_path),
            str(item.get("path")),
        )
        check(category, f"API skill {skill}: description presente", bool(item.get("description")))

    try:
        commands = api_get("/api/command")
    except Exception as exc:  # noqa: BLE001
        record("FAIL", category, "GET /api/command", str(exc))
        return False
    discovered_cmds = {c.get("name"): c for c in commands.get("data", []) if isinstance(c, dict)}
    for name in COMMANDS:
        item = discovered_cmds.get(name)
        if not check(category, f"GET /api/command descubre /{name}", item is not None):
            continue
        check(category, f"API /{name}: description presente", bool(item.get("description")))

    try:
        mcp = api_get("/api/mcp")
        servers = mcp.get("data", []) if isinstance(mcp, dict) else []
        ha = next((s for s in servers if s.get("name") == "homeassistant"), None)
        status = ((ha or {}).get("status") or {}).get("status")
        check(category, "GET /api/mcp: homeassistant conectado", ha is not None and status == "connected",
              f"status={status!r}", warn_only=True)
        if ha is not None:
            record("OK", category, "GET /api/mcp: servidor homeassistant configurado", f"status={status!r}")
    except Exception as exc:  # noqa: BLE001
        record("WARN", category, "GET /api/mcp", str(exc))
    return True


# --------------------------------------------------------------------------- #
# 6. Permisos efectivos vía evaluación de la API local
# --------------------------------------------------------------------------- #
PERMISSION_CASES = [
    # (agent, action, resource, expected)
    # --- Secretos y lectura global ---
    ("orchestrator", "read", "docs/sdlc/README.md", "allow"),
    ("orchestrator", "read", ".env", "deny"),
    ("orchestrator", "read", ".env.local", "deny"),
    ("orchestrator", "read", ".env.example", "allow"),
    ("orchestrator", "read", "secrets/token.txt", "deny"),
    ("orchestrator", "read", "config/app.key", "deny"),
    ("orchestrator", "read", "certs/server.pem", "deny"),
    # --- Orquestador: shell, edición, delegación ---
    ("orchestrator", "shell", "git status", "ask"),
    ("orchestrator", "shell", "./gradlew test", "allow"),
    ("orchestrator", "shell", "./gradlew build", "allow"),
    ("orchestrator", "shell", "git push origin main", "deny"),
    ("orchestrator", "shell", "rm -rf build", "ask"),
    ("orchestrator", "shell", "Remove-Item build", "ask"),
    ("orchestrator", "shell", "git clean -fd", "ask"),
    ("orchestrator", "shell", "docker compose up -d", "ask"),
    ("orchestrator", "shell", "docker push registry/app:1", "ask"),
    ("orchestrator", "shell", "./gradlew publish", "ask"),
    ("orchestrator", "shell", "gh pr create --fill", "ask"),
    ("orchestrator", "shell", "npm publish", "ask"),
    ("orchestrator", "shell", "kubectl apply -f deploy.yml", "ask"),
    ("orchestrator", "shell", "helm upgrade release chart", "ask"),
    ("orchestrator", "shell", "type .env", "deny"),
    ("orchestrator", "shell", "Get-Content secrets/token.txt", "deny"),
    ("orchestrator", "shell", "curl http://192.168.1.10:8123/api/states", "ask"),
    ("orchestrator", "shell", "curl https://ejemplo.myqnapcloud.com/local", "ask"),
    ("orchestrator", "shell", "curl https://ejemplo/api/mcp/assist", "ask"),
    ("orchestrator", "edit", "docs/sdlc/project-context.md", "allow"),
    ("orchestrator", "edit", "src/main/App.java", "deny"),
    ("orchestrator", "edit", "docs/requirements/US-001.md", "deny"),
    ("orchestrator", "edit", "docs/architecture/a.md", "deny"),
    ("orchestrator", "edit", "docs/adr/ADR-0003-x.md", "deny"),
    ("orchestrator", "subagent", "product-owner", "allow"),
    ("orchestrator", "subagent", "architect", "allow"),
    ("orchestrator", "subagent", "backend-developer", "allow"),
    ("orchestrator", "subagent", "test-engineer", "allow"),
    ("orchestrator", "subagent", "security-reviewer", "allow"),
    ("orchestrator", "subagent", "code-reviewer", "allow"),
    ("orchestrator", "subagent", "devops-engineer", "allow"),
    ("orchestrator", "subagent", "general", "deny"),
    ("orchestrator", "subagent", "explore", "deny"),
    ("orchestrator", "external_directory", r"C:\Windows\System32", "ask"),
    # --- Orquestador: Home Assistant (MCP) ---
    ("orchestrator", "homeassistant_homeassistant__GetLiveContext", "*", "allow"),
    ("orchestrator", "homeassistant_llm__GetDateTime", "*", "allow"),
    ("orchestrator", "homeassistant_todo__get_items", "*", "allow"),
    ("orchestrator", "homeassistant_intent__HassTurnOn", "*", "ask"),
    ("orchestrator", "homeassistant_intent__HassTurnOff", "*", "ask"),
    ("orchestrator", "homeassistant_todo__HassListRemoveItem", "*", "ask"),
    ("orchestrator", "homeassistant_script__encender_aire_frio_24_auto", "*", "ask"),
    ("orchestrator", "homeassistant_assist_satellite__broadcast", "*", "ask"),
    # --- product-owner ---
    ("product-owner", "edit", "docs/requirements/US-001.md", "allow"),
    ("product-owner", "edit", "docs/sdlc/README.md", "deny"),
    ("product-owner", "edit", "src/main/App.java", "deny"),
    ("product-owner", "shell", "./gradlew test", "deny"),
    ("product-owner", "subagent", "architect", "deny"),
    ("product-owner", "homeassistant_homeassistant__GetLiveContext", "*", "allow"),
    ("product-owner", "homeassistant_intent__HassTurnOn", "*", "deny"),
    # --- architect ---
    ("architect", "edit", "docs/architecture/a.md", "allow"),
    ("architect", "edit", "docs/adr/ADR-0003-x.md", "allow"),
    ("architect", "edit", "docs/requirements/US-001.md", "deny"),
    ("architect", "edit", "src/main/App.java", "deny"),
    ("architect", "shell", "./gradlew test", "deny"),
    ("architect", "subagent", "backend-developer", "deny"),
    ("architect", "homeassistant_homeassistant__GetLiveContext", "*", "allow"),
    ("architect", "homeassistant_script__encender_aire_frio_25_min", "*", "deny"),
    # --- backend-developer ---
    ("backend-developer", "edit", "src/main/java/com/example/App.java", "allow"),
    ("backend-developer", "edit", "src/main/resources/application.yml", "allow"),
    ("backend-developer", "edit", "build.gradle", "allow"),
    ("backend-developer", "edit", "settings.gradle", "allow"),
    ("backend-developer", "edit", "gradle.properties", "allow"),
    ("backend-developer", "edit", "src/test/java/AppTest.java", "deny"),
    ("backend-developer", "edit", "docs/adr/ADR-0003-x.md", "deny"),
    ("backend-developer", "edit", "Dockerfile", "deny"),
    ("backend-developer", "shell", "./gradlew test", "allow"),
    ("backend-developer", "shell", "git status", "ask"),
    ("backend-developer", "shell", "git push origin main", "deny"),
    ("backend-developer", "subagent", "test-engineer", "deny"),
    ("backend-developer", "homeassistant_homeassistant__GetLiveContext", "*", "allow"),
    ("backend-developer", "homeassistant_intent__HassTurnOn", "*", "deny"),
    ("backend-developer", "homeassistant_script__encender_aire_frio_24_auto", "*", "deny"),
    # --- test-engineer ---
    ("test-engineer", "edit", "src/test/java/AppTest.java", "allow"),
    ("test-engineer", "edit", "src/integrationTest/java/ItTest.java", "allow"),
    ("test-engineer", "edit", "src/main/java/App.java", "deny"),
    ("test-engineer", "edit", "build.gradle", "deny"),
    ("test-engineer", "shell", "./gradlew test", "allow"),
    ("test-engineer", "shell", "git status", "ask"),
    ("test-engineer", "subagent", "backend-developer", "deny"),
    ("test-engineer", "homeassistant_todo__get_items", "*", "allow"),
    ("test-engineer", "homeassistant_intent__HassTurnOn", "*", "deny"),
    # --- security-reviewer ---
    ("security-reviewer", "edit", "docs/sdlc/README.md", "deny"),
    ("security-reviewer", "edit", "src/main/App.java", "deny"),
    ("security-reviewer", "shell", "./gradlew test", "deny"),
    ("security-reviewer", "shell", "git status", "deny"),
    ("security-reviewer", "subagent", "code-reviewer", "deny"),
    ("security-reviewer", "homeassistant_homeassistant__GetLiveContext", "*", "allow"),
    ("security-reviewer", "homeassistant_intent__HassTurnOn", "*", "deny"),
    # --- code-reviewer ---
    ("code-reviewer", "edit", "src/main/App.java", "deny"),
    ("code-reviewer", "shell", "./gradlew test", "deny"),
    ("code-reviewer", "shell", "git status", "deny"),
    ("code-reviewer", "subagent", "backend-developer", "deny"),
    ("code-reviewer", "homeassistant_llm__GetDateTime", "*", "allow"),
    ("code-reviewer", "homeassistant_todo__HassListRemoveItem", "*", "deny"),
    # --- devops-engineer ---
    ("devops-engineer", "edit", "Dockerfile", "allow"),
    ("devops-engineer", "edit", ".dockerignore", "allow"),
    ("devops-engineer", "edit", "docker/entrypoint.sh", "allow"),
    ("devops-engineer", "edit", "compose.yaml", "allow"),
    ("devops-engineer", "edit", ".github/workflows/ci.yml", "allow"),
    ("devops-engineer", "edit", "deploy/runbook.md", "allow"),
    ("devops-engineer", "edit", "docs/sdlc/deploy-runbook.md", "allow"),
    ("devops-engineer", "edit", "src/main/App.java", "deny"),
    ("devops-engineer", "edit", "docs/adr/ADR-0003-x.md", "deny"),
    ("devops-engineer", "edit", "docs/requirements/US-001.md", "deny"),
    ("devops-engineer", "shell", "./gradlew test", "allow"),
    ("devops-engineer", "shell", "docker compose up -d", "ask"),
    ("devops-engineer", "shell", "docker push registry/app:1", "ask"),
    ("devops-engineer", "shell", "git push origin main", "deny"),
    ("devops-engineer", "subagent", "backend-developer", "deny"),
    ("devops-engineer", "homeassistant_homeassistant__GetLiveContext", "*", "allow"),
    ("devops-engineer", "homeassistant_intent__HassTurnOn", "*", "deny"),
]


def validate_effective_permissions():
    category = "Permisos efectivos"
    sid = None
    created_requests: list[str] = []
    try:
        proc = api_call(
            "post",
            "/api/session",
            {"location": {"directory": str(ROOT)}, "agent": "orchestrator", "title": "validate-harness-tmp"},
        )
        if proc.returncode != 0:
            record("FAIL", category, "crear sesión temporal de evaluación", proc.stderr.strip()[:300])
            return
        sid = json.loads(proc.stdout)["data"]["id"]
        record("OK", category, "sesión temporal creada para evaluar permisos", sid)

        for agent, action, resource, expected in PERMISSION_CASES:
            response = api_json(
                "post",
                f"/api/session/{sid}/permission",
                {"action": action, "resources": [resource], "agent": agent},
            )
            data = response.get("data") or {}
            actual = data.get("effect")
            request_id = data.get("id")
            ok = actual == expected
            label = f"[{agent}] {action} {resource!r} → {expected}"
            if ok:
                record("OK", category, label)
            else:
                record("FAIL", category, label, f"obtenido={actual!r}")
            if actual == "ask" and isinstance(request_id, str):
                created_requests.append(request_id)
                reply = api_call(
                    "post",
                    f"/api/session/{sid}/permission/{request_id}/reply",
                    {"decision": "reject"},
                )
                if reply.returncode != 0:
                    record("WARN", category, f"rechazar solicitud pendiente {request_id}", reply.stderr.strip()[:200])
    except Exception as exc:  # noqa: BLE001
        record("FAIL", category, "evaluación de permisos", str(exc))
    finally:
        if sid:
            try:
                api_call("delete", f"/api/session/{sid}")
                record("OK", category, "sesión temporal eliminada", sid)
            except Exception as exc:  # noqa: BLE001
                record("WARN", category, "eliminar sesión temporal", str(exc))
            try:
                pending = api_call("get", f"/api/session/{sid}/permission")
                if pending.returncode != 0:
                    record("OK", category, "sesión temporal ya no existe", "GET devuelve error tras borrar")
                else:
                    leftover = json.loads(pending.stdout).get("data", [])
                    check(category, "sin solicitudes pendientes de la sesión temporal", not leftover)
            except Exception as exc:  # noqa: BLE001
                record("WARN", category, "verificación de limpieza", str(exc))
    if created_requests:
        record("OK", category, "solicitudes ask rechazadas (no guardadas)", f"{len(created_requests)} solicitudes")


# --------------------------------------------------------------------------- #
def main() -> int:
    print("=" * 78)
    print("VALIDACIÓN DEL HARNESS SDLC — HOME ENERGY AI")
    print(f"Workspace: {ROOT}")
    print(f"Fecha: {datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')}")
    print(f"OpenCode CLI: {OPENCODE}")
    print("=" * 78)
    validate_config()
    validate_agents()
    validate_skills()
    validate_commands()
    validate_docs()
    validate_no_secrets()
    runtime_ok = validate_runtime_discovery()
    if runtime_ok:
        validate_effective_permissions()
    else:
        record("FAIL", "Permisos efectivos", "omitido: descubrimiento vía API falló")

    print("=" * 78)
    print(f"RESULTADO: {OK_COUNT} OK | {FAIL_COUNT} FAIL | {WARN_COUNT} WARN | total {len(RESULTS)}")
    failed = [r for r in RESULTS if r[0] == "FAIL"]
    if failed:
        print("FALLOS:")
        for _, cat, name, detail in failed:
            print(f"  - [{cat}] {name}" + (f" — {detail}" if detail else ""))
    print("=" * 78)
    return 0 if FAIL_COUNT == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
