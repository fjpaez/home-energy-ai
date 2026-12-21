# Checklist Java / Spring Boot / Gradle

## Antes de implementar

- [ ] Requisito/criterio de aceptación identificado y leído.
- [ ] Contrato y ADR aplicables leídos (o bloqueo declarado si faltan).
- [ ] Estructura de paquetes acordada en `docs/architecture/`.
- [ ] Proyecto Gradle y wrapper `./gradlew` presentes o plan de creación acordado.

## Build y dependencias

- [ ] Java toolchain = 25; Gradle wrapper = 9.7.1.
- [ ] Spring Boot 4.x vía BOM; versiones no fijadas sin justificación.
- [ ] Spring AI con versión verificada y documentada (no inventada).
- [ ] Cada dependencia nueva justificada; sin librerías redundantes.
- [ ] Repositorios de plugins/dependencias estándar y confiables.
- [ ] Sin credenciales ni repositorios privados con secretos en build files.

## Código

- [ ] Inyección por constructor; configuración con `@ConfigurationProperties` validadas.
- [ ] Unidades explícitas; `BigDecimal` en importes/agregados energéticos.
- [ ] Signos de energía normalizados (import ≥ 0, export ≥ 0, net = import − export).
- [ ] Las dos contabilidades de energía no se mezclan en la misma serie.
- [ ] Timeouts/reintentos acotados en llamadas MCP/IA.
- [ ] Errores tipificados y logs sin secretos ni datos completos del hogar.
- [ ] Escrituras en Home Assistant, si existen, detrás de autorización explícita.

## Verificación (pegar salida real)

- [ ] `./gradlew compileJava` → resultado:
- [ ] `./gradlew test` → resultado (o «NO EJECUTADO: sin wrapper/proyecto»):
- [ ] `./gradlew build` → resultado:
