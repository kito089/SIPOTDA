# Definición del Proyecto y Requisitos

## Descripción general

El proyecto consiste en desarrollar un **sistema inteligente de planificación y optimización de rutas de entrega**, utilizando una combinación de tres técnicas de inteligencia artificial: una red neuronal multicapa (MLP), un algoritmo genético y el algoritmo de búsqueda heurística A*.

El sistema tendrá como objetivo determinar el orden más conveniente para visitar un conjunto de destinos y calcular los trayectos necesarios para llegar a ellos, considerando obstáculos, características del terreno, condiciones de desplazamiento, tiempo estimado y consumo de combustible.

La solución utilizará un entorno representado mediante una cuadrícula de **12 × 12 celdas**, donde cada celda representa una unidad de desplazamiento. El mapa podrá contener obstáculos, diferentes tipos de terreno y costos de movimiento variables.

Las tres técnicas tendrán responsabilidades específicas y trabajarán conjuntamente para producir una planificación de entregas optimizada:

- **Red Neuronal Multicapa (MLP):** estima el tiempo de desplazamiento y el consumo de combustible a partir de las características de los trayectos.
- **Algoritmo Genético:** determina el orden más conveniente para visitar los destinos evaluando rutas mediante una función de costo ponderada por tiempo y combustible.
- **Algoritmo A*:** calcula los caminos de menor costo entre ubicaciones consecutivas evitando obstáculos y respetando los costos del entorno.

---

## Objetivo general

Diseñar e implementar un sistema inteligente que optimice la planificación de rutas de entrega mediante la integración de aprendizaje supervisado, algoritmos evolutivos y búsqueda heurística, con el propósito de reducir el tiempo de desplazamiento y el consumo estimado de combustible, respetando las condiciones y restricciones del entorno.

---

## Requisitos del sistema

### 1. Entorno y mapa
- **Cuadrícula de 12 × 12:** representar el espacio de operación mediante una matriz de `12 × 12` celdas con soporte para obstáculos, tipos de terreno y costos de desplazamiento variables.

### 2. Gestión de puntos, entregas y recargas
- **Agregar y modificar elementos del escenario:** permitir agregar o modificar puntos de entrega, pesos o cargas asociadas a cada entrega, punto de salida (origen) del vehículo y estaciones o lugares para recargar gasolina.

### 3. Parámetros de ejecución y del vehículo
- **Configuración de parámetros:** permitir modificar los parámetros de ejecución de los algoritmos (por ejemplo, tamaño de población, generaciones, tasas de cruza/mutación, ponderación `λ` entre tiempo y combustible, y heurística) así como los parámetros del vehículo (por ejemplo, cantidad de combustible disponible, capacidad de carga y velocidad promedio).

### 4. Generación de escenarios
- **Generación automática de escenarios:** contar con mecanismos para generar escenarios de prueba de forma automática (variando destinos, cargas, obstáculos, terrenos y puntos de recarga) para facilitar la experimentación y validación.

### 5. Visualización y análisis
- **Generación de gráficas:** producir gráficas que entreguen información relevante sobre la planificación y el desempeño del sistema (por ejemplo, rutas sobre la cuadrícula de `12 × 12`, convergencia del algoritmo genético, métricas de error del MLP como MAE/MSE y consumo o tiempo por ruta).

### 6. Reutilización y calidad del código
- **Aprovechar código existente:** reutilizar e integrar el código desarrollado previamente en el proyecto siempre que sea compatible con la arquitectura vigente.
- **Pruebas y corrección de errores:** ejecutar pruebas que verifiquen el funcionamiento correcto de los módulos y del flujo completo, corrigiendo cualquier error o falla detectada durante las pruebas.