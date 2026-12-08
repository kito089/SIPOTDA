# Planificacion/02_ARQUITECTURA_OBJETIVO.md

## Arquitectura definitiva del sistema

La arquitectura del sistema está compuesta exclusivamente por tres técnicas de inteligencia artificial:

1. **Red Neuronal Multicapa (MLP)** - Estimación de tiempo y consumo de combustible
2. **Algoritmo Genético** - Optimización del orden de visita de destinos
3. **Algoritmo A*** - Búsqueda de caminos de menor costo

### Responsabilidades del MLP

- **Entradas (features del trayecto):**
  - Distancia recorrida
  - Tipo de terreno
  - Condiciones de congestión simuladas
  - Velocidad promedio del vehículo
  - Carga transportada

- **Salidas:**
  - Tiempo estimado de desplazamiento
  - Consumo estimado de combustible

- **Funcionamiento:**
  1. Preparar y normalizar los datos de entrada
  2. Generar o cargar conjunto de datos de entrenamiento
  3. Separar datos de entrenamiento y prueba
  4. Entrenar el modelo
  5. Realizar predicciones de tiempo y combustible para nuevos trayectos
  6. Evaluar desempeño mediante MAE y MSE
  7. Permitir reutilizar un modelo entrenado cuando corresponda

- **Requisitos de datos:**
  - Los datos de entrenamiento deben generarse mediante un simulador coherente
  - Debe existir relación lógica entre variables de entrada y resultados esperados
  - No se deben generar datos aleatorios sin relación entre variables

### Responsabilidades del algoritmo genético

- **Representación:** Cada individuo es una permutación de los ids de entrega (un orden de visita)
- **Operaciones:**
  1. Generación de población inicial (vecino más cercano, orden natural, inverso, aleatorio)
  2. Evaluación de individuos (usando A* + MLP)
  3. Selección de padres (torneo)
  4. Cruza (Order Crossover - OX)
  5. Mutación (intercambio de dos posiciones con probabilidad prob_mutacion)
  6. Reemplazo de población (conservación de las mejores soluciones)
  7. Elitismo (los mejores individuos pasan intactos a la siguiente generación)
  8. Criterio de finalización (límite de generaciones o evaluaciones)
  9. Recuperación de la mejor secuencia encontrada

- **Función de evaluación / costo:**
  ```
  Costo = λ × Tiempo_total + (1 - λ) × Combustible_total
  ```
  Donde:
  - `Tiempo_total`: suma del tiempo estimado de todos los trayectos (obtenido del MLP)
  - `Combustible_total`: suma del consumo estimado de todos los trayectos (obtenido del MLP)
  - `λ`: ponderación entre tiempo y combustible (0 ≤ λ ≤ 1), configurable

- **Configuraciones ajustables:**
  - Tamaño de población
  - Número de generaciones
  - Probabilidad de cruza
  - Probabilidad de mutación
  - Tamaño del torneo de selección
  - Elitismo (número de mejores individuos)
  - Ponderación λ

- **Validación de la función de costo:**
  - Verificar que la función sea coherente con las unidades utilizadas
  - Si es necesario, normalizar ambos objetivos o usar factores de escala configurables
  - Evitar que un objetivo domine artificialmente al otro

### Responsabilidades de A*

- **Entorno:** Cuadrícula de 12 × 12 celdas
- **Consideraciones:**
  - Posición inicial y posición de destino
  - Celdas transitables
  - Obstáculos que impiden el desplazamiento
  - Costos asociados a las celdas o movimientos (variables por terreno)
  - Estimaciones de tiempo y consumo proporcionadas por el MLP

- **Función de evaluación:**
  ```
  f(n) = g(n) + h(n)
  ```
  Donde:
  - `g(n)`: costo acumulado desde el origen hasta la celda actual
  - `h(n)`: estimación del costo restante hasta el destino (heurística admisible)
  - `f(n)`: costo estimado de una solución que pasa por la celda actual

- **Propiedad de optimalidad:**
  - La heurística debe ser admisible respecto a la función de costos utilizada
  - Si se combinan tiempo y combustible en los costos, la heurística y los costos de transición deben usar la misma función de evaluación
  - **Restricción crítica:** No se deben usar estimaciones MLP incompatibles que violen la propiedad de optimalidad de A*

- **Cálculo de camino:**
  - Lista/estructura de nodos abiertos (usando heapq)
  - Estructura de nodos cerrados (para evitar re-expansión)
  - Reconstrucción del camino encontrado mediante punteros de padre
  - Detección de destinos inalcanzables

- **Heurística:**
  - Debe ser admisible (nunca sobreestimar el costo restante)
  - Distancia Manhattan cuando no hay movimiento diagonal
  - Distancia octile cuando está habilitado el movimiento diagonal
  - Multiplicada por el costo mínimo transitable de la cuadrícula
  - Si se usan costos combinados (tiempo + combustible), la heurística debe expresarse en la misma escala

### Comunicación entre componentes

```
┌─────────────────────────────────────────────────────────────────┐
│                   FASE 1: Configuración del escenario          │
│  Usuario define: cuadrícula 12×12, origen, destinos, obstáculos │
│  terrenos, costos, cargas, parámetros λ                         │
└─────────────────────────────────────────────────────────────────┘
                              |
                              v
┌─────────────────────────────────────────────────────────────────┐
│                   FASE 2: MLP - Preparación y entrenamiento    │
│  1. Generar/datos de entrenamiento                               │
│  2. Normalizar features                                          │
│  3. Separar train/test                                           │
│  4. Entrenar modelo                                              │
│  5. Guardar modelo entrenado para reutilización                 │
└─────────────────────────────────────────────────────────────────┘
                              |
                              v
┌─────────────────────────────────────────────────────────────────┐
│                   FASE 3: AG - Optimización del orden           │
│  Para cada individuo (secuencia de destinos):                    │
│   1. Obtener origen y secuencia de destinos                      │
│   2. Usar A* para calcular caminos entre ubicaciones consecutivas│
│   3. Obtener características de cada trayecto                     │
│   4. Consultar MLP para estimar tiempo y combustible              │
│   5. Calcular costo total: λ×Tiempo + (1-λ)×Combustible         │
│   6. Devolver resultado al algoritmo genético                    │
│  Repetir durante generaciones configuradas                       │
│  Recuperar mejor secuencia encontrada                            │
└─────────────────────────────────────────────────────────────────┘
                              |
                              v
┌─────────────────────────────────────────────────────────────────┐
│                   FASE 4: Solución final                       │
│  1. Recuperar orden de entrega                                   │
│  2. Calcular nuevamente los trayectos mediante A*                │
│  3. Concatena los caminos                                        │
│  4. Obtener estimaciones finales mediante MLP                     │
│  5. Calcular métricas generales (distancia, tiempo, combustible) │
│  6. Presentar resultados                                         │
└─────────────────────────────────────────────────────────────────┘
                              |
                              v
┌─────────────────────────────────────────────────────────────────┐
│                   FASE 5: Presentación de resultados           │
│  - Orden optimizado de las entregas                             │
│  - Ruta completa sobre la cuadrícula                            │
│  - Distancia total recorrida                                     │
│  - Tiempo estimado total                                         │
│  - Consumo estimado de combustible total                          │
│  - Costo combinado de la solución                                │
│  - Convergencia del algoritmo genético (evolución del mejor costo)│
│  - Métricas de evaluación del MLP (MAE, MSE)                     │
└─────────────────────────────────────────────────────────────────┘
```

### Flujo de procesamiento completo

```
1. CONFIGURACIÓN DEL ESCENARIO
   └── Cuadrícula 12×12, origen, destinos, obstáculos, terrenos, costos
   └── Parámetros: λ, tamaño población, generaciones, prob_cruza, prob_mutación, elitismo

2. PREPARACIÓN Y ENTRENAMIENTO MLP
   └── Generar datos de entrenamiento coherentes
   └── Normalizar features (distancia, terreno, congestión, velocidad, carga)
   └── Separar train/test
   └── Entrenar red neuronal
   └── Guardar modelo entrenado

3. OPTIMIZACIÓN CON ALGORITMO GENÉTICO
   └── Generar población inicial de permutaciones de destinos
   └── Para cada individuo evaluar:
       • A*: calcular caminos entre ubicaciones consecutivas
       • MLP: estimar tiempo y combustible por trayecto
       • Calcular: Costo = λ × Tiempo_total + (1-λ) × Combustible_total
   └── Aplicar operaciones genéticas: selección, cruza, mutación, elitismo
   └── Repetir durante N generaciones
   └── Seleccionar mejor secuencia encontrada

4. GENERACIÓN DE SOLUCIÓN FINAL
   └── Recuperar mejor secuencia de entregas
   └── Calcular trayectos definitivos con A*
   └── Obtener estimaciones finales con MLP
   └── Calcular métricas: distancia, tiempo, combustible, costo

5. PRESENTACIÓN DE RESULTADOS
   └── Mostrar orden optimizado de entregas
   └── Visualizar ruta sobre la cuadrícula
   └── Mostrar distancia total, tiempo estimado, consumo combustible
   └── Mostrar costo combinado de la solución
   └── Mostrar convergencia del AG (evolución por generación)
   └── Mostrar métricas MLP (MAE, MSE si hay datos reales)
```

### Entradas y salidas de cada módulo

#### MLP - Entradas
- Distancia del trayecto (float o normalizado)
- Tipo de terreno (categorical, encoded)
- Condiciones de congestión simulada (float, 0-1 o categórica)
- Velocidad promedio del vehículo (float)
- Carga transportada (float o peso normalizado)

#### MLP - Salidas
- Tiempo estimado de desplazamiento (float, en pasos o unidades de tiempo)
- Consumo estimado de combustible (float, en unidades de combustible)

#### Algoritmo Genético - Entradas
- Secuencia de ids de entrega (permutación)
- Modelo MLP entrenado (para estimaciones)
- Parámetros: λ, tamaño población, generaciones, etc.
- Escenario actual (para A* y características de trayecto)

#### Algoritmo Genético - Salidas
- Mejor secuencia de ids de entrega encontrada
- Mejor costo encontrado
- Historial de evolución (mejor costo por generación)
- Estadísticas de la población

#### A* - Entradas
- Posición origen (fila, columna)
- Posición destino (fila, columna)
- Escenario/grid actual (con obstáculos, terrenos, costos)
- Parámetros: permitir_diagonal, factor_costo_diagonal

#### A* - Salidas
- Camino encontrado (lista de coordenadas (fila, columna))
- Costo total del camino
- Número de pasos (pasos totales)
- Métricas: nodos expandidos, nodos generados
- Bandera de alcanzabilidad (éxito/fallo)

#### Experimento/Integración - Entradas
- Configuración completa del escenario
- Datos del MLP (modelo entrenado, escaladores)
- Parámetros del AG y configuración λ
- Tipo de terreno y costos del escenario

#### Experimento/Integración - Salidas
- Mejor secuencia de entrega encontrada
- Rutas completas calculadas con A*
- Estimaciones de tiempo y combustible (del MLP)
- Costo combinado total
- Métricas de convergencia
- Resultados para exportación (CSV, JSON de planificación final)

### Funciones de evaluación y costos

#### Función de costo del algoritmo genético
```
Costo = λ × Tiempo_total + (1 - λ) × Combustible_total
```

Donde:
- `Tiempo_total` = suma de tiempo_estimado de cada trayecto (del MLP)
- `Combustible_total` = suma de consumo_estimado de cada trayecto (del MLP)
- `λ` = ponderación configurable (0 ≤ λ ≤ 1)

**Consideraciones importantes:**
1. Verificar coherencia de unidades: tiempo y combustible deben tener escalas compatibles
2. Si es necesario, normalizar ambos objetivos o usar factores de escala configurables
3. El valor de λ determina el equilibrio: 
   - λ = 1: solo importa el tiempo minimizado
   - λ = 0: solo importa el combustible minimizado
   - 0 < λ < 1: equilibrio entre ambos

#### Función de A*
```
f(n) = g(n) + h(n)
```

**Restricciones críticas para coherencia:**
1. Si los costos de transición incorporan estimaciones del MLP, la heurística h(n) debe ser admisible respecto a esa misma función de costo
2. No se pueden usar estimaciones MLP incompatibles que violen la optimalidad de A*
3. La heurística nunca debe sobreestimar el costo restante respecto a la función de costo real

### Restricciones del sistema

1. **Entorno simulado:** 12 × 12 celdas, sin mapas reales ni tráfico en tiempo real
2. **MLP dependency:** Las estimaciones de tiempo y combustible dependen de la calidad de los datos de entrenamiento
3. **AG convergence:** El algoritmo genético busca soluciones de menor costo, sin garantizar encontrar siempre el óptimo global
4. **A* optimalidad:** A* encuentra caminos óptimos respecto a la función de costos y heurística implementadas
5. **Coherencia de costos:** Si se combinan tiempo y combustible, heurística y transiciones deben usar la misma escala
6. **Parámetro λ:** Debe configurarse en el rango [0, 1] y determinar el trade-off tiempo/combustible
7. **Estaciones de recarga:** Deben gestionarse como ubicaciones intermedias, no como entregas en la secuencia AG
8. **Sin dependencias externas:** No se usan librerías de ML externas; implementación propia con numpy
