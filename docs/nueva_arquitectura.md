# Arquitectura del sistema inteligente de optimización de rutas de entrega

## 1. Descripción general

El proyecto consiste en desarrollar un **sistema inteligente de planificación y optimización de rutas de entrega**, utilizando una combinación de tres técnicas de inteligencia artificial: una red neuronal multicapa (MLP), un algoritmo genético y el algoritmo de búsqueda heurística A*.

El sistema tendrá como objetivo determinar el orden más conveniente para visitar un conjunto de destinos y calcular los trayectos necesarios para llegar a ellos, considerando obstáculos, características del terreno, condiciones de desplazamiento, tiempo estimado y consumo de combustible.

La solución utilizará un entorno representado mediante una cuadrícula de 12 × 12 celdas, donde cada celda representa una unidad de desplazamiento. El mapa podrá contener obstáculos, diferentes tipos de terreno y costos de movimiento variables.

Las tres técnicas tendrán responsabilidades específicas y trabajarán conjuntamente para producir una planificación de entregas optimizada.

## 2. Objetivo general

Diseñar e implementar un sistema inteligente que optimice la planificación de rutas de entrega mediante la integración de aprendizaje supervisado, algoritmos evolutivos y búsqueda heurística, con el propósito de reducir el tiempo de desplazamiento y el consumo estimado de combustible, respetando las condiciones y restricciones del entorno.

## 3. Técnicas de inteligencia artificial utilizadas

### 3.1. Red neuronal multicapa (MLP)

**Paradigma:** aprendizaje automático supervisado.

**Responsabilidad:** estimar el tiempo de desplazamiento y el consumo de combustible a partir de las características de los trayectos.

La red neuronal multicapa será responsable de aprender la relación entre las condiciones de desplazamiento y sus respectivos costos. Para ello, será entrenada mediante un conjunto de datos que contenga ejemplos de trayectos, sus características y los valores correspondientes de tiempo y consumo de combustible.

**Entradas del modelo:**

- Distancia del trayecto.
- Tipo de terreno.
- Condiciones de congestión simuladas.
- Velocidad promedio del vehículo.
- Carga transportada.
- Otras características relevantes del desplazamiento.

**Salidas del modelo:**

- Tiempo estimado de desplazamiento.
- Consumo estimado de combustible.

El MLP utilizará estas predicciones para proporcionar estimaciones de costo que posteriormente serán utilizadas durante la búsqueda y evaluación de las rutas.

El conjunto de datos de entrenamiento podrá generarse mediante un simulador de desplazamiento, utilizando diferentes combinaciones de características y sus respectivos resultados calculados.

### 3.2. Algoritmo genético

**Paradigma:** computación evolutiva.

**Responsabilidad:** encontrar el orden más conveniente para visitar los destinos de entrega.

El algoritmo genético será responsable de optimizar la secuencia de visitas. Cada individuo de la población representará una posible combinación del orden en que deben visitarse los destinos.

Por ejemplo, para cinco entregas, algunas soluciones posibles serían:

- A → B → C → D → E.
- C → A → E → B → D.
- B → E → A → D → C.

Cada secuencia será evaluada mediante una función de aptitud que considerará el tiempo estimado y el consumo de combustible de los trayectos necesarios para completar las entregas.

Para evaluar una secuencia, el sistema utilizará A* para calcular los caminos entre las ubicaciones consecutivas y el MLP para estimar sus costos de desplazamiento.

**Operaciones principales:**

1. Generación de una población inicial de secuencias.
2. Evaluación de cada individuo.
3. Selección de las mejores soluciones.
4. Cruza de individuos para generar nuevas secuencias.
5. Mutación para introducir variaciones.
6. Repetición del proceso durante un número determinado de generaciones.
7. Selección de la mejor secuencia encontrada.

**Función de evaluación:**

Se utilizará una función que combine el tiempo y el consumo estimados:

`Costo = λ × Tiempo_total + (1 - λ) × Combustible_total`

Donde:

- `Tiempo_total`: suma del tiempo estimado de todos los trayectos.
- `Combustible_total`: suma del consumo estimado de todos los trayectos.
- `λ`: parámetro que determina la importancia relativa del tiempo frente al combustible, con un valor entre 0 y 1.

El algoritmo genético buscará minimizar el costo total de la secuencia.

De esta manera, será posible priorizar entregas rápidas, reducir el consumo de combustible o buscar un equilibrio entre ambos objetivos.

### 3.3. Algoritmo A*

**Paradigma:** búsqueda heurística informada.

**Responsabilidad:** encontrar los caminos de menor costo entre las ubicaciones, evitando obstáculos y considerando las condiciones del entorno.

A* será utilizado para determinar cómo debe desplazarse el vehículo entre cada par de ubicaciones consecutivas de la secuencia propuesta por el algoritmo genético.

El algoritmo trabajará sobre la cuadrícula de 12 × 12 y considerará:

- Posición inicial y posición de destino.
- Celdas transitables.
- Obstáculos que impiden el desplazamiento.
- Costos asociados a las celdas o movimientos.
- Estimaciones de tiempo y consumo proporcionadas por el MLP.

La búsqueda utilizará una función de evaluación:

`f(n) = g(n) + h(n)`

Donde:

- `g(n)`: costo acumulado desde el origen hasta la celda actual.
- `h(n)`: estimación del costo restante hasta el destino.
- `f(n)`: costo estimado de una solución que pasa por la celda actual.

Los costos de desplazamiento podrán incorporar las estimaciones del MLP, permitiendo que A* considere las condiciones de movimiento al seleccionar los caminos.

**Resultado:** una secuencia de celdas que conecta el origen con el destino, evitando obstáculos y minimizando el costo definido.

Para mantener la propiedad de optimalidad de A*, la heurística deberá ser admisible respecto a la función de costos utilizada. Si se combinan tiempo y combustible, los costos de las transiciones y la heurística deberán utilizar la misma función de evaluación.

## 4. Integración de las tres técnicas

Las técnicas trabajarán de manera coordinada mediante el siguiente flujo:

### Fase 1. Configuración del escenario

El usuario establecerá las condiciones del entorno:

- Dimensiones de la cuadrícula: 12 × 12.
- Posición inicial del vehículo.
- Ubicaciones de los destinos.
- Obstáculos.
- Tipos de terreno y costos de desplazamiento.
- Características del vehículo.
- Condiciones de operación.

### Fase 2. Entrenamiento del MLP

Se preparará un conjunto de datos con ejemplos de desplazamiento y sus características.

El MLP será entrenado para estimar el tiempo y el consumo de combustible asociados a diferentes condiciones.

Una vez entrenado, podrá realizar predicciones para los trayectos evaluados durante la planificación.

### Fase 3. Optimización del orden de entrega

El algoritmo genético generará diferentes secuencias de destinos.

Para evaluar cada secuencia:

1. Se identificarán las ubicaciones consecutivas que deben conectarse.
2. A* calculará el camino de menor costo entre cada par de ubicaciones.
3. El MLP estimará el tiempo y el consumo de combustible de los trayectos obtenidos.
4. Se sumarán los costos de todos los desplazamientos.
5. El algoritmo genético utilizará el costo total para evaluar la calidad de la secuencia.

Este procedimiento se repetirá durante las generaciones del algoritmo genético hasta obtener una secuencia de entregas de menor costo estimado.

### Fase 4. Generación de la ruta final

Una vez seleccionada la mejor secuencia, A* proporcionará los caminos correspondientes entre las ubicaciones.

El sistema concatenará los trayectos para generar una ruta completa que conecte el origen con todos los destinos en el orden establecido.

El MLP proporcionará las estimaciones finales de tiempo y consumo de combustible.

### Fase 5. Presentación de resultados

El sistema mostrará:

- Representación visual del mapa.
- Ubicación del origen y los destinos.
- Orden optimizado de las entregas.
- Ruta completa calculada.
- Distancia total recorrida.
- Tiempo total estimado.
- Consumo total estimado de combustible.
- Costo combinado de la solución.

## 5. Flujo general de procesamiento

```text
ENTRADAS
  |
  v
Configuración del escenario
  |
  v
Preparación del conjunto de datos
  |
  v
Entrenamiento del MLP
  |
  v
Predicción de tiempo y combustible
  |
  v
Algoritmo genético
  |
  +---- Genera una secuencia de destinos
  |
  v
Evaluación de la secuencia
  |
  +---- A*: calcula los caminos entre destinos
  |
  +---- MLP: estima tiempo y combustible
  |
  v
Cálculo del costo total
  |
  v
Selección, cruza y mutación
  |
  +---- ¿Se alcanzó el criterio de finalización?
  |          |
  |          +---- No: generar nuevas soluciones
  |          |
  |          +---- Sí
  |
  v
Secuencia de entregas optimizada
  |
  v
Generación de los trayectos finales mediante A*
  |
  v
RESULTADOS
```

## 6. Entradas y salidas del sistema

### Entradas

| Categoría | Datos |
|---|---|
| Entorno | Dimensiones de la cuadrícula y distribución de celdas |
| Ubicaciones | Origen y coordenadas de los destinos |
| Obstáculos | Celdas no transitables |
| Terreno | Tipo y costo de desplazamiento |
| Vehículo | Velocidad, capacidad y características de consumo |
| Condiciones | Congestión y condiciones simuladas de operación |
| MLP | Datos de entrenamiento y parámetros de aprendizaje |
| Algoritmo genético | Población, generaciones, selección, cruza y mutación |
| A* | Heurística y función de costos |

### Salidas

| Categoría | Resultado |
|---|---|
| Planificación | Orden optimizado de las entregas |
| Navegación | Trayectos calculados entre ubicaciones |
| Tiempo | Tiempo total estimado |
| Combustible | Consumo total estimado |
| Distancia | Distancia total recorrida |
| Optimización | Costo combinado de la solución |
| Visualización | Representación gráfica de la ruta final |

## 7. Evaluación del sistema

La evaluación deberá considerar tanto el aprendizaje del MLP como el desempeño del sistema completo.

**Evaluación del MLP:**

- Error absoluto medio (MAE).
- Error cuadrático medio (MSE).
- Comparación entre valores estimados y valores reales o generados por el simulador.
- Desempeño con datos que no participaron en el entrenamiento.

**Evaluación de la planificación:**

- Tiempo total estimado de entrega.
- Consumo total estimado de combustible.
- Distancia recorrida.
- Cantidad de entregas completadas.
- Cumplimiento de las restricciones del escenario.
- Tiempo necesario para generar la planificación.

También se podrán utilizar diferentes escenarios para comprobar el comportamiento del sistema, modificando la cantidad de destinos, los obstáculos, los costos del terreno y las condiciones de desplazamiento.

## 8. Alcance y consideraciones

El sistema funcionará inicialmente en un entorno simulado mediante una cuadrícula de 12 × 12 celdas. No dependerá de mapas geográficos reales ni de información de tráfico obtenida en tiempo real.

Los valores de tiempo y consumo serán estimaciones generadas por el MLP a partir de los datos utilizados durante su entrenamiento. Por lo tanto, la precisión de las predicciones dependerá de la calidad y representatividad del conjunto de datos.

La optimización del algoritmo genético dependerá de la función de aptitud y de los parámetros seleccionados. Al tratarse de un método evolutivo, no se garantiza encontrar siempre la solución globalmente óptima.

A* se encargará de calcular los caminos de menor costo según la función de costos y la heurística definidas. La calidad de sus resultados dependerá de que dichas funciones representen correctamente las condiciones del entorno.

## 9. Justificación de la arquitectura

La integración de MLP, algoritmo genético y A* permite abordar el problema de optimización de entregas desde tres perspectivas complementarias.

El MLP incorpora aprendizaje supervisado para estimar cómo las características del desplazamiento afectan el tiempo y el consumo de combustible. El algoritmo genético utiliza estas estimaciones para determinar el orden más conveniente de las entregas. Finalmente, A* calcula los caminos necesarios para conectar las ubicaciones, considerando los obstáculos y los costos del entorno.

La combinación permite desarrollar un sistema en el que las predicciones del modelo neuronal intervienen directamente en la evaluación de las alternativas de planificación, mientras que los algoritmos de optimización y búsqueda transforman esas estimaciones en una solución concreta.

Por lo tanto, el resultado no será únicamente una ruta calculada, sino un **plan de entregas optimizado que considera tanto el orden de visita como las condiciones de desplazamiento, el tiempo estimado y el consumo de combustible**.