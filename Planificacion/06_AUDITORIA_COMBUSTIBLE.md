# Planificacion/06_AUDITORIA_COMBUSTIBLE.md

## Auditoría del cálculo de combustible, recargas y reserva

Fecha: 2026-12-08. Alcance: pipeline completo del dato de combustible (MLP →
A* → FuelManager → Solución → plan JSON → gráficas → interfaz) y la
verificación de que ninguna ruta se declara inválida sin identificar la
restricción exacta que la bloquea.

## 1. Problema original reportado

Con `combustible_inicial = 3 L` una ruta que consumía ~2.15 L era declarada
inválida. Diagnóstico con el escenario oficial (sin estaciones) y variando
únicamente el combustible inicial:

- Con la reserva por defecto (5 L), cualquier combustible inicial ≤ 5 L deja
  `autonomia = max(0, nivel - reserva) = 0`: la ruta se invalidaba en el
  primer tramo con un mensaje genérico que no mencionaba la reserva.
- Con reserva 0.5 L, 3 L fallaba a mitad de ruta porque `_planificar_tramo`
  solo verificaba el tramo directo y nunca comprobaba que tras la entrega el
  vehículo pudiera llegar a una estación (quedaba varado).

## 2. Causas raíz encontradas

1. `FuelManager.consumir()` recortaba el consumo en silencio hasta la
   autonomía: el total del plan dejaba de coincidir con la suma de los tramos
   y los sobregastos eran invisibles.
2. `FuelManager.recargar()` llenaba siempre el tanque y contaba la visita
   aunque añadiese 0 L (recargas fantasma).
3. `_mejor_estacion()` rankeaba estaciones por distancia Manhattan al destino,
   ignorando el consumo real estimado por A*/MLP.
4. `_planificar_tramo()` no tenía *lookahead*: aceptaba un tramo directo
   alcanzable aunque al llegar no quedara autonomía para alcanzar ninguna
   estación, y no consideraba desvíos a estación **antes** de la entrega.
5. Los motivos de inviabilidad eran genéricos ("respetando el combustible y
   la reserva"), sin identificar tramo, consumo requerido, autonomía ni
   reserva.
6. `validar_parametros()` aceptaba `combustible_inicial < reserva_seguridad`
   (autonomía útil 0 L) y el fallo aparecía después como error de ruta.
7. `Solucion.clonar()` compartía estructuras internas de `detalle` (copia
   superficial) entre evaluaciones del algoritmo genético.

## 3. Diseño definitivo

### Unidades

- 1 celda = 1 km; tiempo en minutos; combustible en litros.
- `capacidad_tanque`, `combustible_inicial`, `reserva_seguridad` en litros.
- `autonomia = max(0, nivel - reserva)`: la reserva nunca se consume.

### Consumo por transición (MLP)

`PlanificadorRutas._estimar_paso()` estima cada desplazamiento de 1 km con el
MLP a partir de (distancia, terreno, factor_resistencia, congestión,
velocidad_promedio, carga_actual, capacidad_carga, factor_carga). El consumo
de un tramo es la suma de sus transiciones; el total del plan es la suma de
los tramos (verificado en pruebas: `suma(tramos) == consumido_total`).
El modelo físico de referencia (`modelos/fisica.py`) es determinista y usa las
mismas unidades.

### FuelManager (`modelos/fuel_manager.py`)

- `consumir(litros)`: rechaza con `ValueError` todo consumo que exceda la
  autonomía (nunca lo recorta); registra evento con nivel antes/después.
- `recargar()`: llena hasta la capacidad; solo cuenta como recarga si añadió
  litros > 0; nunca supera la capacidad.
- `estado()`: nivel, capacidad, reserva, autonomía, capacidad útil, inicial,
  recargas, consumido_total y el historial completo de eventos.

### Estrategia de recarga (`PlanificadorRutas._planificar_tramo`)

Para cada trayecto entre puntos obligatorios:

1. Si el tramo directo cabe en la autonomía, se comprueba además que al llegar
   quede autonomía para alcanzar una estación
   (`nivel - reserva >= consumo_hasta_estación`, condición conservadora
   exigida por la arquitectura). Esa comprobación solo aplica si el escenario
   declara estaciones, el tramo no es el destino final y el destino no es una
   estación: sin estaciones no existe alternativa de recarga y exigirla
   invalidaría rutas factibles.
2. Si la comprobación falla, se intenta un desvío **antes** de la entrega hacia
   la estación de menor consumo total estimado (ida + vuelta con A*/MLP).
3. Si el tramo directo no cabe, se reposta en la estación de menor consumo
   total que permita continuar.
4. Las estaciones visitadas dentro de un mismo trayecto no se repiten (evita
   ciclos) y hay un límite de intentos.
5. Si nada funciona, se devuelve el motivo exacto: tramo, consumo requerido,
   autonomía útil, nivel y reserva (o la imposibilidad de alcanzar una estación
   tras la entrega).

GA y planificación final comparten exactamente la misma lógica: ambos usan
`PlanificadorRutas.evaluar()`, que crea un `FuelManager` nuevo por individuo
(estado fresco, sin contaminación entre cromosomas).

### Validación de configuración

`validar_parametros()` rechaza `combustible_inicial < reserva_seguridad` con
mensaje por campo ("la autonomía útil sería 0 L..."). Justificación: la
reserva es un margen que nunca se consume, así que iniciar por debajo de ella
deja 0 L útiles; repostar exige desplazarse, por lo que no existe estrategia
de recarga posible. `PlanificadorRutas.evaluar()` mantiene un guard
equivalente con mensaje explícito para llamadas directas al planificador.

### Trazabilidad en resultados

- `Tramo`: `carga`, `nivel_antes`, `nivel_despues`, `recarga_litros`,
  `nivel_tras_recarga` (= nivel_despues + recarga_litros).
- `Solucion`: `combustible_inicial`, `capacidad_tanque`, `reserva_seguridad`,
  `autonomia_inicial`; `detalle` incluye `combustible` (estado e eventos),
  `recargas_detalle`, `estaciones_visitadas`, `carga_final` y
  `motivo_combustible`.
- Plan JSON: campos por tramo + `eventos_combustible` + `motivo_combustible`.
- Gráfica `evolucion_combustible.png`: nivel real del tanque tras cada
  desplazamiento (T) y recarga (R), con líneas de referencia de reserva y
  capacidad; construida solo con datos de la simulación.
- Interfaz: tabla de 11 columnas (#, origen, destino, pasos, tiempo, consumo,
  carga, tanque antes, tanque después, recarga, litros añadidos) y resumen con
  inicial/capacidad/reserva/autonomía, detalle de recargas y motivo de
  inviabilidad.

## 4. Resultados del barrido (escenario oficial + 7 estaciones, reserva 0.5 L)

| Inicial | Válida | Recargas | Consumido (L) | Restante (L) |
|--------:|:------:|:--------:|--------------:|-------------:|
| 2.0     | sí     | 1        | 3.539         | 57.753 (tanque 60) |
| 2.15    | sí     | 1        | 3.539         | 57.753 |
| 2.5     | sí     | 1        | 3.718         | 58.388 |
| 3.0     | sí     | 1        | 3.718         | 58.388 |
| 5.0     | sí     | 0        | 3.693         | 1.307 |

Sin estaciones (escenario oficial puro, reserva 0.5 L): 2.0/2.15/2.5/3.0 L son
inviables con motivo explícito que nombra el tramo, el consumo requerido
(p. ej. "Zona Industrial -> Puerto Este requiere 0.87 L"), la autonomía útil y
la reserva; 5.0 L es válida. Con reserva por defecto 5.0 L, combustibles
iniciales menores se rechazan en la validación de configuración con mensaje
por campo.

Con el modelo físico (base de las pruebas automatizadas): 2.0 L → 3 recargas,
2.5 L → 2, 5.0 L → 1; sin estaciones todos los tanques pequeños fallan con
motivo explícito y 45 L es válido sin recargas.

## 5. Pruebas

`python -m unittest discover -s pruebas -v` → **54/54 aprobadas** (41 previas +
13 nuevas en `PruebasCombustible`): combustible suficiente sin recargas;
barrido 2/2.15/2.5/3/5 L con estaciones (y equivalente con MLP); sin estaciones
con motivo explícito; visita de estación con detección → desvío → recarga →
continuación; capacidad de tanque limitante; reserva sin doble descuento y
niveles encadenados; varias recargas sin repetir estaciones; terreno modifica
el consumo por transición; carga modifica el consumo y se actualiza tras cada
entrega; aislamiento y determinismo entre cromosomas + clonación profunda;
selección de estación por consumo y no por distancia; validación por campo.
Además: flujo `ejecutar_todo` verificado end-to-end (niveles encadenados,
suma exacta, 4 gráficas) y arranque de `VentanaPrincipal` con la tabla
ampliada.

## 6. Archivos modificados

- `modelos/fuel_manager.py` (reescrito), `modelos/solucion.py`.
- `algoritmos/comun.py`, `configuracion/parametros.py`.
- `experimentos/ejecutar_experimentos.py`, `experimentos/graficas.py`.
- `interfaz/panel_resultados.py`, `pruebas/test_sistema.py`.
- `Planificacion/03_REGISTRO_DE_CAMBIOS.md` (esta auditoría).

## 7. Limitaciones

- La estrategia de recarga es conservadora: si tras una entrega no hay estación
  alcanzable (aunque el resto de la ruta quepa en el tanque) y hay estaciones
  declaradas, se exige desvío previo; si no existe, se invalida con motivo.
- El umbral de factibilidad depende de la exactitud del MLP cargado; con el
  modelo de producción (MAE 1 km ≈ 0.02 L) los umbrales del barrido son los de
  la sección 4.
- Las recargas son siempre "llenar hasta la capacidad"; no hay recargas
  parciales planificadas.
