---
name: Docker y despliegue
description: Prepara Dockerfiles, Compose, pipelines y runbooks para Home Energy AI en un QNAP TS-251+ con 8 GB de RAM, sin desplegar ni publicar sin autorización. Usar al crear o revisar empaquetado Docker, CI/CD, configuración de despliegue o documentación operativa.
---

# Docker y despliegue — QNAP TS-251+ (8 GB)

Guía para `devops-engineer` y para revisiones. El despliegue es **futuro** y siempre es una
puerta humana: preparar artefactos no es desplegar.

## Cuándo usar esta skill

- Crear/modificar `Dockerfile*`, `.dockerignore`, `docker/**`, `compose*.yml`.
- Diseñar pipelines en `.github/workflows/**`.
- Escribir runbooks de despliegue, rollback y operación en `docs/sdlc/**` o `deploy/**`.
- Revisar seguridad/operabilidad del despliegue.

## Reglas no negociables

- No ejecutar `docker compose up`, `docker push`, `docker stack deploy`, `kubectl apply`,
  `helm install/upgrade`, `git push` ni publishing sin **autorización humana explícita**.
  En el harness esas acciones están en `ask` (o `deny` para `git push`).
- No modificar Home Assistant ni su configuración desde contenedores/scripts.
- Sin secretos en Dockerfile, Compose, CI, imagen o repo: usar variables de entorno,
  secretos de CI o archivos externos referenciados en el host.
- No inventar tags de imagen ni versiones; documenta y verifica la imagen base elegida.

## Contenedor de la aplicación Java

- Build **multi-stage**: etapa de compilación con JDK 25 + Gradle wrapper 9.7.1; etapa final
  con JRE 25 mínimo (o imagen distroless/equivalente verificada). Copia solo el jar y lo
  necesario.
- Ejecuta como usuario **no root**; sistema de archivos de solo lectura cuando sea posible,
  con `tmp` acotado; sin shell innecesaria en la imagen final si es viable.
- `JAVA_OPTS`/`JAVA_TOOL_OPTIONS` para memoria: en QNAP con 8 GB compartidos, fija límite
  de contenedor y usa `-XX:MaxRAMPercentage` (p. ej. 60–75 %) y `-XX:+UseContainerSupport`.
  Ajusta con medición real, no a ciegas. Deja headroom para QTS, Container Station y HA si
  comparte host.
- Healthcheck HTTP (Spring Boot Actuator si se aprueba) o comprobación de proceso; expón
  solo el puerto necesario.
- Configuración por entorno (`SPRING_*`, variables propias); logs a stdout/stderr con
  rotación gestionada por Docker (`json-file` con `max-size`/`max-file`).
- Sin USER root, sin `ADD` remoto sin verificar, sin `apt-get upgrade` innecesario, sin
  secretos en `ARG`/`ENV`.

## Compose / QNAP Container Station

- Servicio con `image` (o `build` para local), `restart: unless-stopped`, `mem_limit` /
  `deploy.resources.limits.memory`, healthcheck, `read_only` si se puede, `tmpfs`,
  volúmenes de datos persistentes, red bridge, puertos explícitos.
- Secretos: variables de entorno desde `.env` **no versionado** o secretos del entorno;
  documenta qué variables existen en `.env.example` (sin valores reales).
- Zona horaria `Europe/Madrid` (`TZ`) si aplica.
- No uses `privileged`, `network_mode: host` ni acceso al socket Docker sin justificación
  y ADR.
- QNAP TS-251+ es un NAS modesto (8 GB): evita sidecars innecesarios, bases de datos
  pesadas o JVM con heaps fijos grandes; preferencia por jar único + volumen de datos.

## CI/CD

- Pipeline mínimo: checkout → configurar JDK 25 → `./gradlew build`/`test` → construir
  imagen → publicar artefacto solo con autorización/etiqueta aprobada.
- Caché de Gradle y dependencias; permisos mínimos del token de CI; `permissions:` explícito
  en GitHub Actions.
- No despliegue automático a QNAP desde push; como mucho, dejar el artefacto listo y un job
  manual protegido (environment con aprobación) si se decide.
- Verifica versiones de acciones antes de usarlas; no inventes SHAs/tags.

## Runbook de despliegue (plantilla)

1. Prerrequisitos: imagen publicada/etiquetada, variables definidas fuera del repo (sin
   mostrar valores), puerto libre, backup del volumen de datos.
2. Autorización humana explícita registrada.
3. `docker compose pull` / `up -d` (manual o job aprobado).
4. Verificación: contenedor `healthy`, logs sin errores, endpoint de salud, consumo de
   memoria dentro del límite, conectividad MCP/IA si aplica.
5. Rollback: volver a la etiqueta anterior, restaurar backup si se migraron datos.
6. Evidencia: comandos ejecutados y salida real; si no se ejecutó, estado **NO EJECUTADO**.

## Señales de alarma en revisión

- Secretos en Compose/Dockerfile/CI; `latest` sin justificación; contenedor root.
- Límites de memoria ausentes en un host de 8 GB; JVM con `-Xmx` mayor que el límite.
- Automatización que despliega o publica sin aprobación; sockets/privilegios innecesarios.
- Documentación que afirma despliegue/benchmark sin evidencia.

Checklist: `references/qnap-deployment-checklist.md`.
