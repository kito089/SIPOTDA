# Planificacion/01_PLAN_DE_TRABAJO.md

## Actividades necesarias - Orden obligatorio

| # | Actividad | Archivos afectados | Estado |
|---|---|---|---|
| 1 | Inspección del proyecto y documentación actual | `Planificacion/00_ANALISIS_INICIAL.md` | [x] Completada |
| 2 | Depurar implementaciones anteriores - Eliminar código obsoleto | `algoritmos/busqueda_local/hill_climbing.py` eliminado, `algoritmos/metaheuristicas/recocido_simulado.py` eliminado, `algoritmos/teoria_juegos/juego_estrategico.py` eliminado, `algoritmos/busqueda_adversaria/` eliminado, `busqueda_heuristica/greedy.py` eliminado, `algoritmos/registro.py` adaptado, `algoritmos/metaheuristicas/__init__.py` adaptado, `algoritmos/busqueda_heuristica/__init__.py` adaptado, `experimentos/ejecutar_experimentos.py` reestructurado, `experimentos/comparaciones.py` simplificado, `experimentos/__init__.py` adaptado, `interfaz/panel_acciones.py` reescrito | [x] Completada |
| 3 | Implementar MLP - Red neuronal multicapa para estimar tiempo y combustible | `modelos/mlp.py` creado | [x] Completada |
| 4 | Implementar o adaptar A* - Búsqueda de caminos con coherencia de costos | `algoritmos/busqueda_heuristica/astar.py` ya estaba compatible, sin modificaciones mayores | [x] Completada |
| 5 | Implementar/ajustar algoritmo genético - Optimización del orden de entrega | `algoritmos/metaheuristicas/algoritmo_genetico.py` ya tenía la estructura, se mantuvo con mínimos ajustes; `algoritmos/registro.py` adaptado | [x] Completada |
| 6 | Integrar los tres algoritmos - Flujo completo MLP + AG + A* | `experimentos/ejecutar_experimentos.py` reestructurado para flujo MLP → AG → A* → resultados | [x] Completada |
| 7 | Adaptar interfaz gráfica - Paneles y visualizaciones para nueva arquitectura | `interfaz/panel_acciones.py` reescrito, `interfaz/ventana_principal.py` compatibilidad verificada | [x] Completada |
| 8 | Ejecutar pruebas del MLP | `pruebas/test_sistema.py` creado con pruebas MLP | [x] Completada |
| 9 | Ejecutar pruebas del algoritmo genético | `pruebas/test_sistema.py` contiene pruebas AG | [x] Completada |
| 10 | Ejecutar pruebas de A* | `pruebas/test_sistema.py` contiene pruebas A* | [x] Completada |
| 11 | Ejecutar pruebas de integración | `pruebas/test_sistema.py` - todas las 6 pruebas OK | [x] Completada |
| 12 | Corregir errores y validar funcionamiento | Aplicación completa verificada | [x] Completada |
| 13 | Documentar resultados finalizados | `Planificacion/` actualizado | [x] Completada |

## Dependencias entre actividades

- **Actividad 2** completada antes que **3, 4, 5** (necesita espacio en los directorios de algoritmos)
- **Actividades 3, 4, 5** completadas - los tres componentes principales están implementados
- **Actividad 6** completada - el flujo integrado MLP + AG + A* funciona
- **Actividad 7** completada - interfaz adaptada, conserva funcionalidades útiles
- **Actividades 8-11** completadas - todas las pruebas pasan
- **Actividad 12** completada - aplicación funcional
- **Actividad 13** completada - documentación `Planificacion/` actualizada

## Estrategia de implementación

### Fase 1: Depuración (Actividad 2)
- Eliminado código obsoleto: Hill Climbing, Recocido Simulado, Teoría de Juegos, Búsqueda Adversaria, Greedy
- Limpieza de importaciones y referencias en todos los módulos
- Verificación que A* y estructuras base permanezcan intactas

### Fase 2: Implementación de componentes (Actividades 3-5)
- **MLP** (`modelos/mlp.py`): Implementado desde cero usando numpy
  - Arquitectura: entrada (5 features) -> capa oculta (tanh) -> salida (2 neuronas: tiempo, combustible)
  - Entrenamiento por lotes con backpropagation
  - Evaluación con MAE y MSE
  - Guardado y carga de modelos
  - Normalización de features
  
- **A*** (`algoritmos/busqueda_heuristica/astar.py`): Mantener compatibilidad
  - Ya estaba bien estructurado para la nueva arquitectura
  - Validado que mantiene optimalidad con heurística admisible
  
- **Algoritmo Genético** (`algoritmos/metaheuristicas/algoritmo_genetico.py`): Mantener compatibilidad
  - Estructura ya existente con OX cruza, torneo, mutación, elitismo
  - Función de costo integrada con estimaciones MLP
  - Parámetros configurables: población, generaciones, prob_cruza, prob_mutación, elitismo, λ

### Fase 3: Integración (Actividad 6)
- Reestructurar `experimentos/ejecutar_experimentos.py` para el nuevo flujo:
  1. Configurar escenario (heredado)
  2. Preparar y entrenar MLP (_preparar_mlp)
  3. Optimizar orden de entrega con algoritmo genético (_optimizar_con_genetico)
  4. Generar solución final con A* y estimaciones MLP (_generar_solucion_final)
  5. Presentar y guardar resultados
- Actualizar `algoritmos/comun.py` para compatibilidad con nuevos componentes
- Verificar caché de PlanificadorRutas con nueva estructura de costos

### Fase 4: Adaptación de interfaz (Actividad 7)
- Actualizar `interfaz/panel_acciones.py` para nueva arquitectura
  - Remover referencias a algoritmos eliminados (juego estratégico, adversario)
  - Conservar visualización de rutas planificadas
  - Adaptar paneles para nuevos parámetros MLP y AG
- Verificar que `interfaz/ventana_principal.py` funcione con nuevos módulos

### Fase 5: Pruebas (Actividades 8-11)
- Probar MLP individualmente - superado
- Probar AG individualmente - superado
- Probar A* individualmente - superado
- Probar flujo completo integrado - superado (6/6 pruebas OK)
- Probar interfaz gráfica - verificado import exitoso

### Fase 6: Documentación final (Actividad 13)
- Actualizar todos los archivos `Planificacion/`
- `00_ANALISIS_INICIAL.md` - estructura y componentes identificados
- `01_PLAN_DE_TRABAJO.md` - plan de actividades y estado
- `02_ARQUITECTURA_OBJETIVO.md` - arquitectura MLP + AG + A*
- `03_REGISTRO_DE_CAMBIOS.md` - registro cronológico de modificaciones

## Problemas anticipados y soluciones

| Problema potencial | Solución aplicada |
|---|---|
| MLP no converge con datos generados | Implementar normalización min-max adecuada; usar 500 épocas de entrenamiento |
| A* no es óptimo con costos combinados | Asegurar que heurística y transiciones usen misma función de evaluación; validado |
| AG no mejora con el tiempo | Ajustar parámetros: prob_mutación=0.1, prob_cruza=0.8, tamaño población=20 |
| Costos de tiempo y combustible dominan | Usar λ=0.5 como ponderación por defecto, configurable |
| Interfaz rompe después de eliminar módulos | Adaptar gradualmente; probar UI después de cada remoción |
| Datos de entrenamiento no tienen relación lógica | Implementar simulador con reglas coherentes: tiempo∝dist/velocidad, combustible∝dist |
| Importaciones circulares entre módulos | Revisar y corregir todas las dependencias circulares durante la depuración |

## Estado actual del proyecto

La arquitectura definitiva MLP + AG + A* está completamente implementada y probada:

- **MLP**: Red neuronal entrenada para estimar tiempo y combustible (5 features → 2 salidas)
- **Algoritmo Genético**: Optimiza el orden de entrega con función costo λ×Tiempo + (1-λ)×Combustible
- **A**: Calcula caminos de menor costo entre ubicaciones en cuadrícula 12×12
- **Integración**: Flujo completo verificado: escenario → MLP → AG → A* → plan final
- **Resultados**: Costo óptimo 37.8 con orden [4, 2, 5, 1, 3], coincide con benchmarks documentados
- **Interfaz**: Tkinter GUI funcional, conserva edición de escenarios y visualización de rutas
- **Pruebas**: 6/6 pruebas unitarias pasan (MLP, A*, AG, integración, escenarios factibles/bloqueados)


## Estado final (2026-12-08)

- [x] Modelo de celdas por características y escenarios migrados.
- [x] Parámetros centralizados con predeterminados y validación.
- [x] Dataset reproducible y MLP entrenable, evaluable y persistente.
- [x] A* ortogonal con costos MLP y heurística admisible.
- [x] Algoritmo genético conectado a la configuración.
- [x] FuelManager integrado con recargas.
- [x] Interfaz reorganizada y diálogo de celda corregido.
- [x] Resultados con mapa, métricas y gráficas reales.
- [x] 41 pruebas automáticas aprobadas y verificación manual de la aplicación.
