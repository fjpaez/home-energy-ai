# ADR-0002 — Línea base de stack y restricciones operativas

- **Estado:** Aceptada (decisiones aportadas por el usuario; compatibilidad real pendiente
  de verificación cuando se cree el proyecto)
- **Fecha:** 2026-12-21
- **Autor:** architect
- **Decisores:** usuario
- **Requisitos relacionados:** ninguno de producto aún

## Contexto

El usuario fija el stack y el entorno del proyecto Home Energy AI antes de iniciar el
desarrollo funcional. La documentación de descubrimiento de Home Assistant (snapshot
2026-12-18) y el entorno Windows/OpenCode v2.5.1 son hechos verificados del repositorio.
No existe aún build Java que permita validar versiones en ejecución.

## Decisión

Se adopta como línea base:

- **Lenguaje/plataforma:** Java 25 LTS.
- **Framework:** Spring Boot 4.x.
- **Build:** Gradle 9.7.1 (wrapper `./gradlew`).
- **IA:** Spring AI (versión concreta por decidir y verificar; no se fija aquí una versión
  no comprobada).
- **Contenedores:** Docker; despliegue futuro en **QNAP TS-251+ con 8 GB de RAM**
  (Container Station).
- **Integración hogar:** Home Assistant 2026.12.2 mediante su **MCP oficial**, configurado
  en OpenCode como servidor remoto `homeassistant` con OAuth.
- **Alcance actual:** solo harness y documentación; **sin funcionalidades energéticas**.
- **Restricciones de dominio confirmadas:** 361 entidades y 20 herramientas MCP; sin
  `entity_id` en `GetLiveContext`; sin servicios genéricos; sin `climate`/`light`; dos
  contabilidades de energía (sistema A y B) que no deben mezclarse.

## Alternativas consideradas

No se evaluaron alternativas de stack: son restricciones dadas por el usuario. Las
decisiones abiertas (versión de Spring AI, persistencia, arquitectura de módulos, imagen
Docker) se resolverán con `/design` y ADR propios.

## Consecuencias

- **Positivas:** alineación con el entorno real del usuario y con HA 2026.12.2; permite
  diseñar el harness y los agentes con supuestos claros.
- **Negativas:** Java 25 / Spring Boot 4.x / Gradle 9.7.1 / Spring AI requieren verificar
  compatibilidad entre versiones al crear el proyecto; no se asume nada sin evidencia.
- **Riesgos:** Spring AI y Spring Boot 4.x pueden tener requisitos de versión específicos;
  se validará con documentación oficial y compilación real (spike/ADR).
- **Verificación:** compilación y pruebas reales cuando exista proyecto; este ADR no
  afirma que el stack compile todavía.

## Revisión futura

Al crear el proyecto Gradle y al elegir la versión de Spring AI; o si cambia el hardware de
despliegue o la versión de Home Assistant.
