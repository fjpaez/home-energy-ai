# Checklist Docker / QNAP

## Artefactos

- [ ] `Dockerfile` multi-stage (build JDK 25 + Gradle 9.7.1; runtime JRE 25 mínimo).
- [ ] Imagen base con versión/tag verificado y documentado (no `latest` sin justificación).
- [ ] Usuario no root; solo puertos necesarios; sin `privileged`/socket Docker sin ADR.
- [ ] `.dockerignore` excluye `.git`, `build`, `.env*`, secretos, docs innecesarios.
- [ ] Healthcheck definido; logs a stdout; rotación configurada en Compose.
- [ ] `JAVA_OPTS` con `MaxRAMPercentage` coherente con límite de contenedor para 8 GB.
- [ ] Compose con límite de memoria, `restart`, volúmenes y variables sin valores reales.
- [ ] CI con permisos mínimos y sin despliegue/publicación automática.

## Seguridad

- [ ] Sin secretos en capas, `ARG`, `ENV`, Compose, CI o repo.
- [ ] Sin `latest`/imágenes no confiables; sin descargas sin verificar.
- [ ] Sin acceso a Home Assistant para mutarlo desde scripts de despliegue.
- [ ] Sin `docker compose up`, `docker push`, `kubectl apply`, `helm install/upgrade`
      ejecutados sin autorización humana explícita.

## Evidencias

- [ ] Comandos de build/verificación ejecutados y su salida real (o NO EJECUTADO + causa).
- [ ] Runbook con prerrequisitos, autorización, verificación y rollback.
- [ ] Estado declarado: preparado / ejecutado / bloqueado. No confundir preparado con
      desplegado.
