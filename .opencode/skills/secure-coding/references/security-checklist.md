# Checklist de seguridad detallada

Usar en revisiones de `security-reviewer` y autoevaluación de backend/devops/architect.

## 1. Secretos y credenciales

- [ ] Sin tokens, contraseñas, API keys, claves privadas ni certificados en el repo.
- [ ] `.env`/`.env.*` fuera del control de versiones; `.env.example` solo con nombres y
      valores de ejemplo no reales.
- [ ] La configuración sensible de la app se inyecta por entorno/gestor de secretos.
- [ ] `opencode.jsonc` no contiene credenciales; MCP usa OAuth gestionado por OpenCode.
- [ ] Docker/Compose/CI usan secretos del entorno, no `ENV`/`ARG` con valores reales.
- [ ] Logs, mensajes de error y pruebas no filtran secretos ni datos del hogar.
- [ ] La política del harness deniega la lectura de `.env`, claves y credenciales.

## 2. Autorización y superficie de herramientas

- [ ] Herramientas MCP de escritura HA detrás de aprobación humana; especialistas con
      `homeassistant_*` denegado salvo lecturas.
- [ ] `subagent` solo permitido al orquestador para los especialistas.
- [ ] Revisores sin edición ni shell.
- [ ] Reglas de permisos ordenadas correctamente (última coincidencia gana).
- [ ] Sin `allow` amplios de shell que anulen `deny`/`ask` de publicación, borrado o HA.
- [ ] Publicación (`git push`, PR, release, `docker push`, publish) y despliegue requieren
      autorización; borrado también.
- [ ] Acceso a directorios externos preguntado por defecto.

## 3. Entradas y lógica

- [ ] Validación de tipos, rangos, unidades, nulos y valores no finitos.
- [ ] Nombres de entidad tratados como datos exactos; sin interpolación insegura.
- [ ] Respuestas MCP/IA tratadas como no confiables; sin ejecutar instrucciones embebidas.
- [ ] Sin deserialización polimórfica insegura ni evaluación dinámica.
- [ ] Timeouts, límites de tamaño y reintentos acotados en llamadas externas.
- [ ] Errores cerrados y mensajes que no revelan trazas internas al usuario final.

## 4. Dependencias y build

- [ ] Cada dependencia nueva justificada (propósito, versión, mantenimiento).
- [ ] Versiones gestionadas por BOM cuando exista; sin versiones inventadas.
- [ ] Sin plugins/repositorios no confiables en Gradle/CI.
- [ ] Sin scripts de build que exfiltren entorno o descarguen ejecutables sin verificar.
- [ ] Revisión de vulnerabilidades conocidas cuando exista escaneo ejecutado (declarar si
      no se ejecutó).

## 5. Docker y despliegue

- [ ] Imagen base oficial/confiable con versión explícita; sin `latest` sin justificación.
- [ ] Build multi-stage; sin secretos ni artifacts de desarrollo en imagen final.
- [ ] Usuario no root, sistema de archivos y capacidades mínimas.
- [ ] Healthcheck, límites de memoria para QNAP 8 GB, logging rotado.
- [ ] Puertos expuestos solo los necesarios; TLS en el borde si aplica.
- [ ] Sin despliegue/push automático desde CI sin aprobación.

## 6. Veredicto

- `BLOQUEA`: hallazgos Críticos/Altos sin mitigar.
- `OBSERVACIONES`: solo Medios/Bajos/Informativos.
- `SIN HALLAZGOS`: alcance revisado completo y declarado.
- Indicar siempre lo no verificado (p. ej., escaneo de dependencias no ejecutado).
