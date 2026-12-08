# Planificacion/00_ANALISIS_INICIAL.md

## Estructura actual del proyecto

El proyecto SIPOTDA está organizado en los siguientes directorios principales:

- `main.py` - Punto de entrada; lanza `VentanaPrincipal` GUI
- `interfaz/` - UI Tkinter separada de la lógica de negocio
- `modelos/` - Entidades core (escenario, solución, resultados) y validación
- `algoritmos/` - Implementaciones de búsqueda y optimización (A*, genético, hill climbing, recocido, teoría de juegos, búsqueda adversaria)
- `experimentos/` - Orquesta el flujo completo, ejecuta repeticiones, genera CSV/figuras, construye plan final
- `configuracion/parametros.json` - Parámetros experimentales (GA, hill climbing, recocido, profundidades)
- `escenarios/*.json` - 4 configuraciones oficiales de escenarios (default, alternativa, estrecha, bloqueado)
- `gestion_archivos/` - Persistencia y manejo de errores
- `pruebas/` - Pruebas unitarias e integración
- `resultados/csv/` - Resultados generados; `historial_ejecuciones.csv` acumula todas las ejecuciones
- `resultados/planificacion_final.json` - Plan final con rutas, recursos, validaciones, riesgos, justificación
- `README.md` - Documentación del proyecto
- `requirements.txt` - Dependencias (matplotlib>=3.8, numpy>=1.26)

## Módulos existentes

### Modelos (`modelos/`)
- `celda.py` - Representación de celdas con costo, transitabilidad, tipo y etiqueta visual
- `recurso.py` - Recursos obligatorios: combustible, capacidad, tiempo, presupuesto
- `entrega.py` - Entregas con id, nombre, fila, columna, demanda, tarifa, prioridad
- `escenario.py` - Cuadrícula, vecinos, heurística, validación, serialización
- `solucion.py` - `Tramo`, `Solucion`, costo objetivo y penalización
- `resultados.py` - `ResultadoEjecucion`, formato CSV y columnas estables

### Algoritmos (`algoritmos/`)
- `comun.py` - Normalización, evaluación, planificación y caché de tramos
- `registro.py` - Registro de algoritmos y despacho unificado
- `busqueda_heuristica/astar.py` - A* sobre la cuadrícula
- `busqueda_heuristica/greedy.py` - Greedy Best-First guiado solo por `h(n)`
- `busqueda_local/hill_climbing.py` - Hill Climbing 2-swap y reinicios
- `metaheuristicas/recocido_simulado.py` - Recocido con enfriamiento geométrico
- `metaheuristicas/algoritmo_genetico.py` - GA con OX, torneo, mutación y elitismo
- `teoria_juegos/juego_estrategico.py` - Matriz de pagos, Nash y dominancia
- `busqueda_adversaria/modelo_adversario.py` - Estado, acciones, transiciones y utilidad
- `busqueda_adversaria/minimax.py` - Minimax sin poda
- `busqueda_adversaria/alfa_beta.py` - Minimax con poda alfa-beta

### Experimentos (`experimentos/`)
- `ejecutar_experimentos.py` - Flujo completo, artefactos y plan final
- `metricas.py` - Estadísticas y resúmenes desde objetos o CSV
- `graficas.py` - Gráficas generadas exclusivamente desde CSV
- `comparaciones.py` - Comparación y equivalencia Minimax/alfa-beta

### Interfaz (`interfaz/`)
- `ventana_principal.py` - Menú, toolbar, ejecución asíncrona y estado
- `editor_escenario.py` - Edición visual de la cuadrícula
- `panel_configuracion.py` - Recursos, competidor, algoritmos y experimentos
- `panel_resultados.py` - Pestañas de resultados
- `panel_rutas.py` - Visualización de una solución por vez
- `panel_acciones.py` - Secuencia de acciones del juego y del adversario
- `visualizador.py` - Visualizador general

### Gestión de archivos (`gestion_archivos/`)
- `lector_json.py` - Carga y validación de escenarios y parámetros
- `guardar_escenario.py` - Guardado JSON atómico
- `validar_escenario.py` - Validación de factibilidad por órdenes
- `exportar_resultados.py` - CSV, plan JSON y matriz de juego
- `lector_csv.py` - Importación/exportación de cuadrículas CSV
- `errores.py` - `ErrorArchivo`, `ErrorSobrescritura`, `ErrorValidacion`

## Algoritmos y técnicas de IA actualmente implementados

### Implementados:
1. **MLP (Red Neuronal Multicapa)** - Implementación parcial/simulada en experimentos
2. **Algoritmo Genético** - `algoritmos/metaheuristicas/algoritmo_genetico.py` con OX cruza, torneo, mutación, elitismo
3. **A*** - `algoritmos/busqueda_heuristica/astar.py` búsqueda heurística informada
4. **Hill Climbing** - `algoritmos/busqueda_local/hill_climbing.py`
5. **Recocido Simulado** - `algoritmos/metaheuristicas/recocido_simulado.py`
6. **Teoría de Juegos** - `algoritmos/teoria_juegos/juego_estrategico.py`
7. **Búsqueda Adversaria** - Minimax y alfa-beta con poda

### Técnicas identificadas como OBOSLETAS para la nueva arquitectura:
- Hill Climbing
- Recocido Simulado
- Teoría de Juegos / Matriz de pagos
- Búsqueda Adversaria (Minimax/alfa-beta)
- Greedy Best-First

## Funcionalidades existentes

### Funcionalidades POR CONSERVAR (compatibles con la nueva arquitectura):
- **Generación de escenarios** - 4 escenarios oficiales + editor visual
- **Representación de la cuadrícula** - 12×12 con obstáculos, tipos de terreno, costos
- **Gestión de obstáculos** - Añadir/quitar, posiciones bloqueadas
- **Configuración del vehículo** - Combustible, capacidad, tiempo, presupuesto
- **Gestión de entregas** - Id, nombre, posición, demanda, tarifa, prioridad
- **Visualización de rutas** - Mostrar sobre la cuadrícula
- **Gráficas y métricas** - MAE, MSE, evolución de costos
- **Interfaz gráfica Tkinter** - Ventana principal, paneles, configuración
- **Carga y almacenamiento de escenarios** - JSON, CSV
- **Validación de factibilidad** - `validar_factibilidad` con permutaciones hasta 7 entregas
- **Exportación de resultados** - CSV, planificación final JSON
- **Experimentos reproducibles** - Semillas, repeticiones, parámetros configurables

### Funcionalidades A ELIMINAR o Adaptar:
- Algoritmos Hill Climbing (no forman parte de la arquitectura MLP + AG + A*)
- Algoritmo de Recocido Simulado (no forman parte de la arquitectura)
- Teoría de Juegos y matriz de pagos (no forman parte de la arquitectura)
- Búsqueda Adversaria Minimax/alfa-beta (no forman parte de la arquitectura)
- Greedy Best-First (no forma parte de la arquitectura)
- Algunos archivos auxiliares que solo daban soporte a los algoritmos eliminados

## Dependencias y bibliotecas utilizadas

- **Python 3.10+** - Lenguaje de implementación
- **Tkinter 8.6** - Interfaz de escritorio (incluida en Python oficial)
- **matplotlib >= 3.8** - Gráficas con backend `Agg`, sin necesidad de pantalla
- **numpy >= 1.26** - Dependencia para cálculo auxiliar
- **Biblioteca estándar** - `heapq`, `itertools`, `random`, `statistics`, `csv`, `json`, `threading`, `queue`, `tempfile`, `dataclasses`

**No se usan bibliotecas externas de optimización** (OR-Tools, SciPy) ni frameworks de ML. Los notebooks de `ejemplos/` son material de referencia.

## Problemas, errores y limitaciones identificados

### Limitaciones actuales:
1. **MLP implementación incompleta** - Referenciado en docs pero no hay una implementación robusta de red neuronal entrenable
2. **Algoritmos obsoletos** - Hill Climbing, Recocido, Juegos y Adversaria ocupan espacio pero no forman parte de la arquitectura definida
3. **Código disperso** - Múltiples algoritmos en directorios separados con interfaces variables
4. **Dependencias sin usar** - Algunos módulos importados solo para experimentos específicos
5. **CSV columns estables** pero con columnas sin usar dejadas vacías (no en 0)
6. **Validación exhaustiva** solo hasta 7 entregas; con más usa muestreo reproducible (seed 12345, max 1500 samples)

### Posibles errores:
- Referencias a algoritmos eliminados en documentación o código
- Importaciones circulares potenciales entre módulos
- Parámetros de configuración desactualizados

## Componentes que pueden reutilizarse

### Reutilizables directamente:
- **`modelos/escenario.py`** - Estructura de cuadrícula, validación, serialización - base sobre la cual construir
- **`modelos/solucion.py`** - Estructura de solución, cálculo de costo, validación de recursos
- **`modelos/resultados.py`** - Formato CSV, columnas estáticas, formateo de resultados
- **`modelos/entrega.py`** - Representación de entregas con demanda/tarifa
- **`modelos/recurso.py`** - Gestión de recursos (combustible, capacidad, tiempo, presupuesto)
- **`algoritmos/comun.py`** - Caché de PlanificadorRutas, normalización, algunas utilidades
- **`interfaz/`** - Ventana principal, editor de escenario, paneles de configuración y resultados - UI que se adaptará
- **`escenarios/*.json`** - Cuatro escenarios oficiales que servirán como base
- **`configuracion/parametros.json`** - Parámetros que pueden reutilizarse o ajustarse
- **`gestion_archivos/`** - Persistencia, validación de escenarios, manejo de errores
- **`pruebas/`** - Estructura de pruebas que servirá de base
- **`README.md`** - Documentación general que se actualizará

### Reutilizables con modificaciones:
- Algunos componentes de `algoritmos/` que pueden adaptarse (A* sí, genético sí, pero necesidad de reescribir fitness/aptitud)

### Que deben modificarse sustancialmente:
- Cualquier código que atualmente implemente Hill Climbing, Recocido, Juegos o Búsqueda Adversaria

### Que deben eliminarse:
- Implementaciones completas de Hill Climbing, Recocido Simulado
- Teoría de Juegos y matriz de pagos
- Búsqueda Adversaria Minimax/alfa-beta
- Algoritmo Greedy Best-First (si no reutilizable como base)

## Componentes que necesitan modificaciones

- **MLP** - Requiere implementación completa: preparación de datos, entrenamiento, predicción, evaluación con MAE/MSE
- **Algoritmo Genético** - Requiere ajuste de función de costo para usar estimaciones del MLP
- **A*** - Requiere verificación de coherencia con función de costos combinados (tiempo + combustible)
- **Interfaz** - Adaptar paneles para nuevos algoritmos y remover referencias a eliminados
- **Experimentos** - Reestructurar `ejecutar_experimentos.py` para nuevo flujo MLP + AG + A*
- **PlanificadorRutas** - Verificar compatibilidad con costos que incorporan estimaciones MLP

## Componentes que deben eliminarse

Módulos y archivos asociados únicamente a algoritmos obsoletos:
- `algoritmos/busqueda_local/hill_climbing.py`
- `algoritmos/metaheuristicas/recocido_simulado.py`
- `algoritmos/teoria_juegos/juego_estrategico.py`
- `algoritmos/busqueda_adversaria/` (modelo_adversario.py, minimax.py, alfa_beta.py)
- `busqueda_heuristica/greedy.py` (si no reutilizable)
- Archivos de experimentos/gráficas específicos de algoritmos eliminados
- Cualquier importación o referencia a los algoritmos eliminados

## Dependencias y bibliotecas

Las dependencias principales que se mantendrán:
- `matplotlib>=3.8` - Para gráficas
- `numpy>=1.26` - Para cálculos numéricos

No se añadirán nuevas dependencias de librerías de ML externas. La red neuronal será implementada desde cero usando numpy.
