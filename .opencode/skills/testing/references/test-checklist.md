# Checklist de pruebas

## Diseño

- [ ] Criterios de aceptación leídos; matriz criterio → prueba en preparación.
- [ ] Casos felices, límites, errores, datos inválidos y regresiones cubiertos.
- [ ] Reloj inyectado; sin red; sin HA real; fixtures deterministas.
- [ ] Nombres exactos de `entities.yaml` en fixtures (acentos/comas/fullwidth).
- [ ] Signos de energía normalizados; sistemas A y B no mezclados.
- [ ] Unidades y redondeo comprobados en bordes.
- [ ] Nada de secretos reales en fixtures o logs.

## Ejecución

- [ ] `./gradlew test` ejecutado (o causa de NO EJECUTADO).
- [ ] `./gradlew integrationTest` ejecutado si existe y aplica.
- [ ] Salida real adjunta (resumen y código de salida).
- [ ] Fallos analizados: ¿test incorrecto o defecto de producción?
- [ ] Defectos de producción reportados sin tocar `src/main/**`.

## Informe

- [ ] Archivos de prueba creados/modificados.
- [ ] Comandos exactos y resultados.
- [ ] Criterios cubiertos y huecos/limitaciones.
- [ ] Cambios necesarios en producción o build (si los hay).
