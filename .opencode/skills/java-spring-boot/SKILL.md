---
name: Java y Spring Boot
description: Convenciones y flujo para implementar el backend de Home Energy AI con Java 25 LTS, Spring Boot 4.x, Gradle 9.7.1 y Spring AI. Usar al diseñar o modificar código Java, build Gradle, configuración Spring, integración MCP o clientes de IA.
---

# Java 25 + Spring Boot 4.x + Gradle 9.7.1 + Spring AI

Guía para el backend de Home Energy AI. El repositorio todavía **no tiene proyecto
Gradle**; cuando se cree, debe respetar las versiones del stack acordado y registrar en un
ADR cualquier excepción o dependencia relevante.

## Cuándo usar esta skill

- Crear o modificar código en `src/main/**`.
- Tocar `build.gradle(.kts)`, `settings.gradle(.kts)`, `gradle.properties` o `gradle/**`.
- Integrar Spring AI con el MCP de Home Assistant o modelar respuestas de IA.
- Revisar código Java/Spring en `code-reviewer`.

## Reglas del stack

- **Java 25 LTS** (toolchain Gradle 25). No uses APIs de versiones distintas sin
  verificarlas contra la documentación oficial o el JDK instalado.
- **Spring Boot 4.x**: usa el BOM de Spring Boot para versiones de Spring Framework y
  starters. No fijes versiones de dependencias gestionadas por el BOM sin justificarlo.
- **Gradle 9.7.1** mediante wrapper (`./gradlew`). No añadas otro build system. Cualquier
  plugin o repositorio nuevo debe justificarse (repositorio, versión, motivo).
- **Spring AI**: la versión no está fijada en el repositorio. No la inventes: elige una
  versión estable compatible con Spring Boot 4.x, verifícala en la documentación oficial y
  déjala documentada en un ADR o en el build con justificación. Prefiere las abstracciones
  de Spring AI (ChatClient, advisors, tool calling) frente a clientes HTTP propios.
- **Docker**: la app debe ser un jar ejecutable y configurable por entorno; el empaquetado
  pertenece a `devops-engineer` (skill `docker-deployment`).

## Convenciones de código

- Paquete base y estructura: definir en `docs/architecture/` antes de crear código; si no
  existe, propón una estructura por capas (dominio, aplicación/servicios, integración HA,
  configuración) y pide aprobación al orquestador.
- Java moderno: `record` para DTOs/valores inmutables, `sealed` cuando aporte exhaustividad,
  `switch` con pattern matching, `Optional` en APIs internas, `var` con moderación.
- Inmutabilidad y dependencias por constructor; sin estado mutable compartido sin
  sincronización; `@ConfigurationProperties` validadas para configuración.
- Unidades y moneda: usa tipos con unidad explícita (nombres `energyKwh`, `powerKw`,
  `priceEurPerKwh`) y `BigDecimal` para importes y agregados; no mezcles kWh con Wh.
- Errores: no tragues excepciones; mapea fallos de integración a errores tipificados y
  mensajes sin secretos ni datos personales del hogar.
- Timeouts y reintentos acotados en llamadas externas (MCP/IA); sin reintentos infinitos.
- Logs con `SLF4J`; nunca registres tokens, cabeceras de autorización, contenido de `.env`
  ni volcados completos de estado del hogar.

## Integración con Home Assistant y Spring AI

- El MCP de HA es una herramienta remota con OAuth configurada en OpenCode; la aplicación
  futura necesitará su propia configuración segura (variables de entorno/gestor de
  secretos). No copies tokens a archivos del repo.
- `GetLiveContext` devuelve `friendly_name` y estados, no `entity_id`. Cualquier mapeo a
  `entities.yaml` debe resolver/almacenar el mapeo de forma explícita y tolerar nombres
  exactos con acentos/comas/fullwidth.
- No asumas llamada genérica a servicios de HA ni escritura libre; consulta
  `docs/ha-entities.md` y la skill `home-assistant`.
- Si usas tool calling de Spring AI, limita las herramientas expuestas al modelo y aplica
  autorización humana para las que escriben (coincide con la política del harness).
- Respeta las dos contabilidades de energía: no las mezcles en un mismo modelo/serie.

## Flujo de trabajo al implementar

1. Lee requisitos, arquitectura, ADR y skills relacionadas. Sin contrato aprobado, no
   inventes comportamiento.
2. Verifica que el proyecto Gradle existe y que `./gradlew` funciona. Si no existe, coordina
   con el orquestador la creación del esqueleto mínimo (settings, build, wrapper).
3. Implementa en pasos pequeños dentro de `src/main/**` y build files permitidos.
4. Añade dependencias solo si son necesarias; anota versión y motivo; avisa a seguridad.
5. Ejecuta `./gradlew compileJava`, `./gradlew test` o la tarea adecuada y corrige errores.
   No edites `src/test/**` (pertenece a `test-engineer`).
6. Entrega evidencias: archivos cambiados, comandos y salida real, pendientes y riesgos.

## Errores frecuentes a evitar

- Inventar versiones de Spring AI/Boot o añadir starters no justificados.
- Mezclar `import`/`export` con signos crudos de HA sin normalizar.
- Exponer configuración sensible o URLs privadas en `application.yml` versionado.
- Bloquear el event loop o usar hilos sin límite en tareas de integración.
- Escribir tests dentro de `src/main` o tocar `src/test` desde backend.

Checklist de apoyo: `references/build-checklist.md`.
