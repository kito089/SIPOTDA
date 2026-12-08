# Actualización integral de SIPOTDA (2026-12-08)

Este documento registra la actualización funcional completa realizada sobre la
arquitectura **MLP + A\* + algoritmo genético + FuelManager**. No se cambió la
arquitectura, el lenguaje ni las tecnologías: se corrigieron, conectaron y
documentaron los módulos existentes.

## 1. Alcance de la actualización

- Depuración de código obsoleto y de módulos sin uso.
- Modelo de celdas basado en características del terreno.
- Parámetros centralizados con valores predeterminados y validación.
- Dataset sintético reproducible y MLP entrenable, evaluable y persistente.
- A\* ortogonal con costos por paso basados en el MLP.
- Algoritmo genético conectado a los parámetros y al planificador real.
- FuelManager integrado en la planificación con recargas.
- Interfaz reorganizada (mapa + leyenda a la izquierda, configuración a la
  derecha), diálogo de celda corregido y panel de resultados con mapa,
  métricas y gráficas reales.
- Pruebas automáticas ampliadas a 41 casos.

## 2. Organización del código

| Paquete | Responsabilidad |
|---|---|
| `configuracion/` | Valores predeterminados, combinación y validación de parámetros. |
| `modelos/` | Entidades del dominio (`Escenario`, `Celda`, `Entrega`, `Solucion`), MLP, física de referencia, normalización y FuelManager. Sin Tkinter. |
| `algoritmos/` | A\*, planificador de rutas y algoritmo genético. |
| `experimentos/` | Dataset, entrenamiento/persistencia del MLP, flujo integral y gráficas. |
| `gestion_archivos/` | Carga/guardado JSON, validación, exportación CSV/JSON. |
| `interfaz/` | Tkinter: ventana, editor, visualizador, configuración y resultados. |
| `pruebas/` | Pruebas automáticas de interfaz, modelo, MLP y algoritmos. |

### Módulos nuevos o reescritos

- `modelos/fisica.py`: reglas físicas simplificadas y deterministas usadas para
  generar el dataset, como respaldo del MLP en validaciones y en pruebas.
- `modelos/preprocesamiento.py`: esquema fijo de 8 características, normalizador
  min-max persistente y constructores de vectores.
- `experimentos/datos_mlp.py`: generación y división reproducible del dataset.
- `experimentos/modelo_mlp.py`: entrenamiento, evaluación, guardado, carga y
  estado del modelo (con métricas y normalizadores en un solo JSON).
- `algoritmos/comun.py`: planificador común (A\* + MLP + FuelManager) y
  función objetivo normalizada.
- `algoritmos/astar.py`: A\* con costo y heurística intercambiables.
- `interfaz/visualizador.py`, `editor_escenario.py`, `panel_configuracion.py`,
  `panel_resultados.py` y `ventana_principal.py`: reescritos para el flujo real.

### Código obsoleto eliminado

- Algoritmos fuera de la arquitectura: Hill Climbing, Recocido Simulado,
  teoría de juegos, búsqueda adversaria (Minimax/Alfa-Beta) y Greedy.
- Módulos: `modelos/recurso.py`, `interfaz/panel_rutas.py`,
  `interfaz/panel_acciones.py`, `experimentos/metricas.py`,
  `experimentos/comparaciones.py`, `gestion_archivos/lector_csv.py`.
- Scripts de parcheo (`fix_panel.py`, `remove_obsolete_tabs.py`) y resultados
  de verificación temporales.

## 3. Modelo de celda y escenarios

Cada celda transitable conserva:

- `terreno`: `carretera`, `normal` o `dificil`;
- `factor_resistencia`: número positivo;
- `congestion`: en `[0, 1]`;
- `transitable`: `false` para obstáculos;
- `tipo`/`etiqueta`: solo para dibujo (inicio, destino, entrega, estación).

El tiempo y el combustible **no** se almacenan en la celda: los estima el MLP a
partir del tránsito y del contexto del vehículo (distancia, terreno,
resistencia, congestión, velocidad, carga y capacidad). Al cambiar el terreno o
la resistencia, cambian las estimaciones y el costo de la ruta (probado en
`test_19`).

Los cuatro escenarios oficiales se migraron al formato nuevo (`celdas`,
`estaciones`, `parametros`). El cargador acepta escenarios antiguos con
`costos` y convierte cada costo en terreno/resistencia; también ignora campos
heredados como `recursos` o `competidor`. El escenario `bloqueado` se conserva
como demostración de infactibilidad: se puede abrir y guardar, pero la
ejecución se rechaza con un mensaje claro.

## 4. Parámetros y valores predeterminados

Fuente única: `configuracion/parametros.py` y `configuracion/parametros.json`.
Los campos ausentes se completan; un `0` explícito se respeta y no se considera
vacío.

| Sección | Parámetro | Predeterminado |
|---|---|---|
| vehículo | capacidad de carga | 1000 kg |
| vehículo | carga inicial | 500 kg |
| vehículo | capacidad del tanque | 60 L |
| vehículo | combustible inicial | 45 L |
| vehículo | reserva de seguridad | 5 L |
| vehículo | velocidad promedio | 40 km/h |
| A\* | λ | 0.5 |
| A\* | tiempo de referencia | 100 min |
| A\* | combustible de referencia | 10 L |
| AG | población | 50 |
| AG | generaciones | 100 |
| AG | probabilidad de cruza | 0.80 |
| AG | probabilidad de mutación | 0.10 |
| AG | tamaño de torneo | 3 |
| AG | elitismo | 2 |
| AG | semilla | 42 |
| AG | máximo de evaluaciones | 20000 |
| MLP | neuronas ocultas | 12 |
| MLP | tasa de aprendizaje | 0.05 |
| MLP | épocas | 400 |
| MLP | tamaño de lote | 32 |
| MLP | semilla | 42 |
| MLP | muestras | 4000 |

### Validaciones

- Vehículo: capacidad > 0, carga ≥ 0 y ≤ capacidad, tanque > 0, combustible
  ≥ 0 y ≤ tanque, reserva ≥ 0 y ≤ tanque, velocidad > 0.
- A\*: λ en `[0, 1]`; tiempo y combustible de referencia positivos.
- AG: población ≥ 2, generaciones ≥ 1, probabilidades en `[0, 1]`,
  torneo ≥ 1 y ≤ población, elitismo ≥ 0 y < población, semilla entera ≥ 0.
- Escenario: dimensiones, posiciones dentro de la cuadrícula, ausencia de
  solapamientos, demandas no negativas, demanda total > 0 y ≤ capacidad,
  resistencia positiva, congestión en `[0, 1]`, conectividad de los puntos
  obligatorios.
- La interfaz muestra los mensajes por campo y no aplica una configuración
  inválida; la lógica de negocio repite la validación antes de planificar.

## 5. Dataset y MLP

### Generación del dataset

`experimentos/datos_mlp.py` genera miles de ejemplos con las reglas
documentadas de `modelos/fisica.py`:

- 1 celda = 1 km; tiempo base = `60 / velocidad` minutos/km;
- consumo base = `0.06 L/km` ajustado por velocidad;
- la resistencia multiplica tiempo y combustible;
- la congestión incrementa ambos consumos (hasta +60 % tiempo y +50 % combustible);
- la carga incrementa ambos consumos (hasta +25 % tiempo y +55 % combustible);
- ruido multiplicativo log-normal pequeño (σ = 0.03) para evitar memorización.

Las 8 entradas son fijas y documentadas: distancia, terreno, factor de
resistencia, congestión, velocidad promedio, carga actual, capacidad de carga y
factor de carga. Las salidas son tiempo (min) y combustible (L). El generador
garantiza valores finitos y positivos.

### Entrenamiento y evaluación

- División reproducible 70/15/15 (entrenamiento/validación/prueba); el conjunto
  de prueba nunca participa en el ajuste de pesos.
- Normalización min-max ajustada **solo** con el conjunto de entrenamiento.
- Salidas transformadas con `log1p` antes de normalizar e invertidas con
  `expm1`; esto evita que valores pequeños se colapsen a cero y mejora la
  coherencia de las estimaciones.
- Una capa oculta `tanh`, salida lineal de dos neuronas, descenso por mini-lotes
  con momento y parada temprana según validación.
- Métricas MAE y MSE por salida para validación y prueba, guardadas en el JSON
  del modelo junto con los normalizadores, el esquema y la semilla.
- El modelo puede cargarse sin reentrenar (`ModeloMLP.cargar`).

Métricas del modelo predeterminado incluido en `resultados/modelo_mlp.json`
(4000 muestras, semilla 42):

| Métrica | Tiempo | Combustible |
|---|---|---|
| MAE (prueba) | 1.017 min | 0.0345 L |
| MSE (prueba) | 3.042 | 0.00244 |

## 6. Integración A\* + AG + FuelManager

1. Se valida la configuración, el escenario y la existencia de un MLP cargado.
2. El planificador calcula cada paso con el MLP (`predecir_tramo`). Si no hay
   MLP (validaciones y pruebas internas), usa la física de referencia.
3. El costo de paso se normaliza:
   `λ · tiempo/tiempo_ref + (1-λ) · combustible/combustible_ref`.
4. A\* usa exactamente ese costo y una heurística Manhattan multiplicada por el
   menor costo de paso posible (admisible), solo con movimiento ortogonal.
5. La caché de tramos se indexa por `(origen, destino, carga redondeada)` para
   no mezclar estimaciones de distinta carga.
6. El AG optimiza permutaciones de entregas con cruza OX, mutación por
   intercambio, torneo y elitismo. La aptitud es `1 / (1 + costo_objetivo)`.
7. FuelManager descuenta el combustible de cada tramo y, si el trayecto no cabe
   sin tocar la reserva, inserta una estación de combustible alcanzable y
   recarga el tanque.
8. La carga se descuenta en cada entrega; la capacidad y la demanda total se
   validan antes de planificar.
9. Solo se presenta como éxito una solución factible. Si no hay solución o el
   MLP no está cargado, se muestra un error explícito.

## 7. Interfaz

- Pestaña **Escenario**: mapa 12x12 a la izquierda y configuración a la derecha.
  La leyenda está debajo del mapa; no existe panel de "Información" ni
  controles de configuración debajo del mapa.
- Colores exactos de terreno: normal `#b7f0b1` (verde claro), carretera
  `#ffe699` (amarillo claro), difícil `#ff6666` (rojo).
- Dentro de cada celda solo se dibuja el **factor de resistencia**. Inicio,
  destino, entregas, estaciones y obstáculos conservan sus indicadores.
- Diálogo de celda: 430x330, campos de terreno/resistencia/congestión y botones
  "Aceptar" y "Cancelar" completos y separados. Cancelar cierra sin guardar y
  la celda conserva sus valores previos.
- Panel derecho con dos pestañas: **Parámetros del vehículo** y **Parámetros de
  los modelos** (A\*, AG y MLP). Conserva valores al cambiar de pestaña y usa
  desplazamiento vertical cuando hace falta.
- Estado real del MLP: no disponible, disponible no cargado, cargado,
  entrenándose, terminó o error, con métricas de prueba y botón
  "Entrenar / Reentrenar modelo". El entrenamiento corre en segundo plano.
- **Ejecutar** valida configuración y escenario, exige el MLP, ejecuta todo en
  un hilo aparte y muestra los resultados sin congelar la ventana.
- **Resultados**: resumen con factibilidad, distancia, tiempo, combustible
  consumido/restante, recargas, generaciones y mejor aptitud; mapa del
  recorrido real con estaciones y desvíos; tabla de tramos; gráficas de mejor
  aptitud por generación, evolución acumulada y tiempo/combustible por tramo.

## 8. Pruebas

Comando:

```powershell
python -m unittest discover -s pruebas -v
```

Resultado: **41 pruebas aprobadas** (0 fallos, 0 errores, 0 omitidas) en el
entorno con pantalla disponible.

Cobertura por área:

- Parámetros: valores predeterminados completos, `0` respetado, validación por
  campo.
- Escenarios: carga de los cuatro archivos, ida y vuelta, compatibilidad con
  formato antiguo, guardado/carga de celdas y estaciones, escenario bloqueado.
- Dataset/MLP: generación válida, relaciones físicas coherentes, división
  70/15/15 disjunta, entrenamiento con MAE/MSE, carga sin reentrenar, archivo
  corrupto, inferencia sensible a terreno/carga.
- Algoritmos: A\* ortogonal y con obstáculos, AG con permutación válida y
  métricas, FuelManager con reserva y recarga, planificador con MLP, efecto del
  terreno en estimación/costo, efecto de λ y velocidad en la planificación.
- Integración: flujo completo, rechazo sin MLP, rechazo de escenario
  infactible, recargas reales, gráficas reales.
- Interfaz: arranque y bucle de eventos, mapa 12x12, leyenda debajo, mapa a la
  izquierda/configuración a la derecha, dos pestañas, botón Cancelar visible,
  cancelar sin guardar, colores por terreno, solo resistencia en celdas,
  edición de celda, parámetros aplicados, configuración inválida rechazada,
  cambio de escenario sin valores obsoletos, panel de resultados con métricas,
  ruta, tabla y gráficas, estado del MLP y entrenamiento real desde el botón en
  segundo plano.

### Verificación visual manual

Se abrió la aplicación real (`VentanaPrincipal`) y se ejecutó la planificación
desde el botón **Ejecutar** con el modelo predeterminado:

- título y pestañas correctos;
- modelo MLP cargado;
- plan válido, 5 generaciones, 6 tramos, 3 gráficas;
- cambio automático a la pestaña Resultados;
- capturas revisadas de la ventana principal, de la pestaña de modelos y del
  diálogo de celda (Cancelar completamente visible).

## 9. Problemas encontrados y soluciones

| Problema | Solución |
|---|---|
| Importaciones a módulos eliminados y referencias a campos inexistentes (`celda.costo`, `presupuesto`, diagonales). | Reescritura de `algoritmos/comun.py`, `astar.py` y del flujo integral. |
| MLP con salidas min-max lineales que colapsaban tiempos pequeños a cero. | Transformación `log1p`/`expm1` de las salidas y normalización sobre la transformación. |
| Panel de configuración con pestañas y métodos duplicados, `NameError: poblacion`. | Panel reescrito con variables explícitas y dos pestañas. |
| Diálogo de celda con Cancelar cortado. | Diálogo con tamaño mínimo 430x330, botones en cuadrícula y prueba de visibilidad. |
| Panel de resultados llamaba a un panel de gráficas no creado y a módulos borrados. | Integración directa de `PanelGraficas` y formato de plan unificado. |
| La interfaz llamaba a `ejecutar_todo` con argumentos obsoletos. | Firma única `ejecutar_todo(escenario, parametros, modelo, ...)` y llamada actualizada. |
| El guardado rechazaba escenarios de demostración sin solución. | El guardado persiste el escenario; la validación bloquea la planificación. |
| Etiquetas explicativas de A\* se superponían a los campos. | Reorganización de filas con `columnspan`, sin solapamientos. |

## 10. Limitaciones pendientes

- La inserción de recargas usa una heurística voraz (estación alcanzable más
  cercana al destino). Puede declarar infactible un trayecto que requeriría una
  combinación de estaciones; no genera rutas que violen la reserva.
- El MLP es una aproximación entrenada con física simplificada; su MAE de
  tiempo es cercano a 1 min. No sustituye una medición real.
- El escenario `bloqueado` es infactible por diseño y así se informa.
- No se usan mapas reales, tráfico en tiempo real ni bibliotecas externas de ML
  u optimización.
