# AGENTS.md - SIPOTDA

## 📜 Source of Truth & Historical Record

- **`docs/nueva_arquitectura.md` is the absolute source of truth** for all design decisions, AI techniques, execution flow, metrics, and system requirements. Every technical choice must align with this document.
- **`docs/contexto_proyecto_ia.md` is a historical record** from the first delivery. It is for reference/traceability only and must NOT contradict `docs/nueva_arquitectura.md`. If discrepancies arise, `nueva_arquitectura.md` prevails and the change must be noted.

## 🏗️ Current Architecture (from `docs/nueva_arquitectura.md`)

- **Environment**: 12×12 simulated grid with obstacles, terrain types, and variable movement costs. No real maps or real-time traffic.
- **MLP (supervised)**: Estimates travel time and fuel consumption from trip features (distance, terrain type, simulated congestion, average speed, cargo load, etc.).
- **Genetic algorithm**: Optimizes the sequence/order of delivery visits. Evaluates each route using `Costo = λ × Tiempo_total + (1 - λ) × Combustible_total` where `0 ≤ λ ≤ 1`.
- **A***: Computes least-cost paths between consecutive locations on the 12×12 grid, avoiding obstacles and respecting admissible heuristic `f(n) = g(n) + h(n)`. Costs may incorporate MLP estimates.
- **Integrated flow**: Scenario setup (12×12) → Data preparation & MLP training → Genetic optimization (using A* for paths + MLP for time/fuel) → Final route generation → Results presentation/evaluation (MAE, MSE for MLP; time, fuel, distance, constraints, compute time for planning).

## 🛠️ Work Guidelines for Agents & Collaborators

- **Priority hierarchy**: `docs/nueva_arquitectura.md` > current code implementation > `docs/contexto_proyecto_ia.md` (historical).
- **Maintain traceability**, reproducibility in experiments, and clarity in documentation of results, limitations, and ethical implications.
- **If discrepancies found** between `docs/contexto_proyecto_ia.md` and `docs/nueva_arquitectura.md`:
  - `nueva_arquitectura.md` prevails.
  - Signal the change relative to the first delivery if applicable.
- **Never override architecture specs** from `nueva_arquitectura.md` based on assumptions or outdated context.

## 🚀 Developer Commands (non-obvious)

| Command | Description |
|---|---|
| `python -m pip install -r requirements.txt` | Install dependencies (matplotlib>=3.8, numpy>=1.26) |
| `python main.py` | Launch the Tkinter GUI application |
| `python -m unittest discover -s pruebas -v` | Run the full test suite |
| `python -c "from experimentos.ejecutar_experimentos import ejecutar_todo; ..."` | Run experiment flow from Python (see README for full cmd) |

## 📦 Project Structure Highlights

- `main.py` - Entry point; launches `VentanaPrincipal` GUI
- `interfaz/` - Tkinter UI separated from business logic
- `modelos/` - Core entities (scenario, solution, results) and validation
- `algoritmos/` - Search/optimization implementations (A*, genetic, hill climbing, simulated annealing, game theory, adversarial search)
- `experimentos/` - Orchestrates full flow, runs repetitions, generates CSV/figures, builds final plan
- `configuracion/parametros.json` - Experimental parameters (GA, hill climbing, simulated annealing, depths)
- `escenarios/*.json` - 4 official scenario configs (default, alternative, narrow, blocked)
- `resultados/csv/` - Generated experiment results; `historial_ejecuciones.csv` accumulates all runs
- `resultados/planificacion_final.json` - Final plan output with routes, resources, validations, risks, justification

## ⚠️ Gotchas & Conventions

- **No external ML/lib optimization libraries**: Core algorithms are hand-implemented. Only matplotlib/numpy for charts/stats.
- **A* admissibility**: If combining time + fuel in costs, heuristics and transition costs must use the same evaluation function to maintain optimality.
- **Genetic algorithm fitness**: `1 / (1 + costo_objetivo)` — higher is better. Fitness caches individuals but `evaluations` count every request, not just new ones.
- **PlanificadorRutas cache**: Key indexed by `(origen, destino)` within a fixed `evitar`/`factor_costo`/`modo` instance. Cache avoids repeat searches across evaluations of the same metaheuristic.
- **CSV columns are stable** but unused columns are left empty (not `0`). `a_fila_csv()` flattens solution serializing `parametros`, `orden_entregas`, `historial_costos`, `metricas_extra`, `solucion_json` as compact JSON strings.
- **Adversarial search**: Minimax and alfa-beta must return identical values; experiments verify equivalence. Poda alfa-beta conserva exactamente el valor minimax pero reduce nodos visitados.
- **Scenario validation**: `validar_factibilidad` uses exhaustive permutations up to 7 deliveries; with more, uses reproducible sampling (seed 12345, max 1500 samples).
- **Diagonal movement**: Default `permitir_diagonal = false`. If enabled, costs and heuristic use `factor_costo_diagonal ≈ 1.414`. Always check this flag before relying on diagonal paths.
- **Resources**: Fuel consumed = `pasos_totales * consumo_por_paso("combustible")`. Time = `pasos_totales * consumo_por_paso("tiempo")`. Capacity vs. total demand (not per-segment load).
- **Risk classification** in final plan: `alto` if riesgo >= 0.16 or bloqueos >= 2; `medio` if riesgo >= 0.08 or bloqueos >= 1; `bajo` otherwise.
- **MLP**: 5 features de entrada (distancia, terreno, congestión, velocidad, carga) → 2 salidas (tiempo, combustible). Entrenable con numpy, sin librerías externas.
- **AG**: Cromosoma = permutación de IDs de entrega. Costo: `λ×Tiempo + (1-λ)×Combustible`. Funciona con A* para caminos y MLP para estimaciones.

## 📁 Planificacion/ Folder (Documentation & Tracking)

The `Planificacion/` directory contains mandatory progress tracking files created during reestructuración:

- **`00_ANALISIS_INICIAL.md`** - Estructura actual, módulos, algoritmos, funcionalidades, problemas, reutilización/eliminación
- **`01_PLAN_DE_TRABAJO.md`** - Actividades ordenadas, dependencias, estados ([x] completadas)
- **`02_ARQUITECTURA_OBJETIVO.md`** - Arquitectura definitiva: responsabilidades MLP, AG, A*, comunicación, flujo, entradas/salidas, costos, restricciones
- **`03_REGISTRO_DE_CAMBIOS.md`** - Registro cronológico: fecha, archivos afectados, descripción, motivo, resultado, pruebas, problemas
- **`04_EVALUACION_ARQUITECTURA.md`** - Evaluación detallada: MLP&A*, AG+fuelManager, normalización, inspección implementación, pruebas, conclusiones

## Estado actual del proyecto (2026-12-08)

- ✅ Arquitectura MLP + AG + A* implementada y funcional
- ✅ 6/6 pruebas unitarias aprobadas
- ✅ Costo óptimo 37.8 con orden [4,2,5,1,3] (coincide con benchmarks)
- ✅ Interfaz gráfica funcional (`python main.py`)
- ✅ Documentación `Planificacion/` actualizada y completa
- ✅ Scripts obsoletos eliminados (Hill Climbing, Recocido, Juegos, Adversaria, Greedy)
- ✅ MLP entrenable con numpy, sin dependencias externas
- ✅ Flujo integrado verificado sin errores

### Pendientes para alineación total:
1. Implementar FuelManager como módulo independiente (`modelos/fuel_manager.py`)
2. Definir valores de referencia de normalización explícitos para tiempo/combustible
3. Refactorizar lógica de fuel management para separación modular
4. Documentar parámetro λ y su valor por defecto

**Criterio de finalización**: El proyecto ejecuta correctamente el flujo completo de planificación y optimización, utilizando MLP para estimar tiempo y combustible, el algoritmo genético para optimizar el orden de entrega y A* para calcular los trayectos, respetando los requisitos establecidos.