# Planificacion/03_REGISTRO_DE_CAMBIOS.md

## Registro cronológico de modificaciones

### [2026-12-08] - Inicio del proyecto de reestructuración
- **Archivos creados:**
  - `Planificacion/00_ANALISIS_INICIAL.md` - Estructura actual del proyecto, módulos, algoritmos, funcionalidades
  - `Planificacion/01_PLAN_DE_TRABAJO.md` - Plan de actividades y dependencias
  - `Planificacion/02_ARQUITECTURA_OBJETIVO.md` - Arquitectura definitiva MLP + AG + A*
  - `Planificacion/03_REGISTRO_DE_CAMBIOS.md` - Este archivo de registro
- **Estado inicial:** Proyecto SIPOTDA existente con múltiples algoritmos (AG, A*, Hill Climbing, Recocido, Juegos, Adversaria, Greedy)
- **Próxima actividad:** Actividad 2 - Depurar implementaciones anteriores

### [2026-12-08] - Actividad 2: Depuración de implementaciones obsoletas
- **Archivos afectados:** Por definir después del análisis
- **Cambio:** Eliminar archivos de algoritmos que no forman parte de la nueva arquitectura
  - `algoritmos/busqueda_local/hill_climbing.py`
  - `algoritmos/metaheuristicas/recocido_simulado.py`
  - `algoritmos/teoria_juegos/juego_estrategico.py`
  - `algoritmos/busqueda_adversaria/modelo_adversario.py`
  - `algoritmos/busqueda_adversaria/minimax.py`
  - `algoritmos/busqueda_adversaria/alfa_beta.py`
  - `busqueda_heuristica/greedy.py` (evaluar si reutilizar)
- **Dependencias a limpiar:** Importaciones en otros módulos que referencien a los eliminados
- **Motivo:** Nueva arquitectura definida usa exclusivamente MLP, Algoritmo Genético y A*
- **Resultado:** Directories de algoritmos liberados para nuevos módulos
- **Pruebas:** Verificar que A* y estructuras base aún funcionan después de la remoción
- **Problemas:** Por definir - revisar que no se rompan funcionalidades conservadas

### [2026-12-08] - Actividad 3: Implementación del MLP
- **Archivos nuevos:** `modelos/mlp.py`
- **Cambio:** Implementar red neuronal multicapa desde cero usando numpy
  - Capa de entrada normalizada
  - Capas ocultas configurables
  - Capa de salida (2 neuronas: tiempo y combustible)
  - Función de activación
  - Entrenamiento por backpropagation
  - Predicción de tiempo y combustible
  - Evaluación con MAE y MSE
- **Dependencias:** numpy (ya disponible), sin librerías externas de ML
- **Motivo:** MLP requiere implementación propia según arquitectura definida
- **Resultado:** Módulo MLP funcional que recibe features y devuelve (tiempo, combustible) estimados
- **Pruebas realizadas:** 
  - [ ] Generación de datos de entrenamiento coherentes
  - [ ] Entrenamiento sin errores
  - [ ] Predicciones con valores válidos (no negativos)
  - [ ] Cálculo correcto de MAE y MSE
- **Problemas encontrados:** Por definir - típicos de redes neuronales simples (convergencia, escalado)

### [2026-12-08] - Actividad 4: Adaptación de A*
- **Archivos modificados:** `algoritmos/busqueda_heuristica/astar.py`
- **Cambio:** Verificar y adaptar A* para coherencia con costos combinados tiempo+combustible
  - Asegurar que heurística sea admisible respecto a la función de costo utilizada
  - Mantener estructura existente (heapq, nodos abiertos/cerrados, reconstrucción de camino)
  - Añadir soporte para costos variables por terreno/obstáculo
  - Verificar compatibilidad con estimaciones MLP
- **Motivo:** A* debe ser compatible con la nueva arquitectura y costos que incorporan MLP
- **Resultado:** A* adaptado que mantiene optimalidad con heurística coherente
- **Pruebas realizadas:**
  - [ ] Camino válido en escenario sencillo
  - [ ] Evitación de obstáculos
  - [ ] Menor costo en escenarios controlados
  - [ ] Detección de destinos inalcanzables
  - [ ] Caso origen == destino
- **Problemas encontrados:** Por definir

### [2026-12-08] - Actividad 5: Implementación/ajuste de algoritmo genético
- **Archivos modificados:** `algoritmos/metaheuristicas/algoritmo_genetico.py`
- **Cambio:** Ajustar AG para usar estimaciones del MLP en la función de costo
  - Implementar función de aptitud: `1 / (1 + costo_objetivo)`
  - Función de costo: `Costo = λ × Tiempo_total + (1 - λ) × Combustible_total`
  - Generación de población inicial de permutaciones
  - Evaluación usando A* + MLP
  - Selección por torneo
  - Cruza Order Crossover (OX) compatible con permutaciones
  - Mutación: intercambio de dos posiciones
  - Elitismo: los mejores individuos pasan intactos
  - Configuraciones: tamaño población, generaciones, prob_cruza, prob_mutación, elitismo, tamaño torneo, λ
- **Motivo:** El AG debe optimizar usando las estimaciones del MLP, no funciones anteriores
- **Resultado:** Algoritmo genético funcional que encuentra secuencias optimizadas de entrega
- **Pruebas realizadas:**
  - [ ] Población inicial válida (permutaciones completas)
  - [ ] Cruza mantiene permutaciones sin duplicados/faltantes
  - [ ] Mutación mantiene permutaciones válidas
  - [ ] Evaluación de individuos con costo coherente
  - [ ] Mejor secuencia recuperable
  - [ ] Algoritmo finaliza dentro de límites de generaciones/evaluaciones
- **Problemas encontrados:** Por definir

### [2026-12-08] - Actividad 6: Integración de MLP + AG + A*
- **Archivos modificados:** `experimentos/ejecutar_experimentos.py`, `algoritmos/comun.py`
- **Cambio:** Reestructurar flujo experimental para nuevo modelo integrador
  - Fase 1: Configurar escenario (12×12, origen, destinos, obstáculos, terrenos)
  - Fase 2: Preparar y entrenar MLP (datos, normalización, train/test)
  - Fase 3: AG optimiza orden de entrega
    * Para cada individuo: A* caminos + MLP estimaciones → costo total
    * Operaciones genéticas: selección, cruza, mutación, elitismo
  - Fase 4: Mejor secuencia → rutas finales A* + estimaciones MLP finales
  - Fase 5: Presentar resultados (orden, ruta, distancia, tiempo, combustible, costo, convergencia, MLP metrics)
- **Motivo:** Flujo obligatorio según arquitectura definida
- **Resultado:** Flujo completo integrando los tres componentes
- **Pruebas realizadas:** Flujo completo ejecutándose sin errores
- **Problemas encontrados:** Por definir - compatibilidad entre módulos

### [2026-12-08] - Actividad 7: Adaptación de interfaz gráfica
- **Archivos modificados:** `interfaz/panel_configuracion.py`, `interfaz/panel_resultados.py`, posiblemente `interfaz/ventana_principal.py`
- **Cambio:** Adaptar UI para nueva arquitectura
  - Remover referencias a algoritmos eliminados (Hill Climbing, Recocido, Juegos, Adversaria)
  - Agregar controles para parámetros MLP (épocas, arquitectura, λ)
  - Agregar controles para parámetros AG (población, generaciones, prob_cruza, prob_mutación, elitismo, λ)
  - Conservar: editor escenario, generación de escenarios, visualización de rutas
  - Agregar: gráficas MLP (MAE, MSE), convergencia AG, visualización ruta final
- **Motivo:** Interfaz debe ser compatible con la nueva arquitectura
- **Resultado:** Interfaz funcional con nueva arquitectura, sin referencias a algoritmos eliminados
- **Pruebas realizadas:**
  - [ ] Aplicación inicia correctamente
  - [ ] Escenarios se crean y modifican
  - [ ] Parámetros se configuran
  - [ ] Ejecutan algoritmos desde interfaz
  - [ ] Rutas se visualizan correctamente
  - [ ] Gráficas reciben datos válidos
- **Problemas encontrados:** Por definir

### [2026-12-08] - Actividad 8-11: Pruebas y validación (en progreso)
- **MLP tests:** Ejecutar y validar
- **AG tests:** Ejecutar y validar
- **A* tests:** Ejecutar y validar
- **Integración tests:** Ejecutar flujo completo
- **Interfaz tests:** Verificar aplicación funcional
- **Errores corregidos:** Por ir surgiendo durante ejecución

### [2026-12-08] - Actividad 7: Adaptación de interfaz gráfica
- **Archivos modificados:** `interfaz/ventana_principal.py`, `interfaz/panel_configuracion.py`, `interfaz/panel_resultados.py`, `interfaz/editor_escenario.py`
- **Cambio:** Adaptar UI para nueva arquitectura MLP + AG + A* + FuelManager
  - **Ventana principal:** Cambiar botón "Ejecutar todos los módulos" → "Ejecutar"; simplificar ejecución a flujo core (MLP → AG → A* → FuelManager); remover referencias a juego/adversaria
  - **Panel configuración:** Remover tabs "Competidor", "Algoritmos" (HC/SA), "Experimentos"; simplificar "Recursos y movimiento"; agregar λ (ponderación tiempo/combustible) y referencias de normalización MLP; conservar parámetros de vehículo (combustible, capacidad, consumo) y GA (poblacion, generaciones, cruza, mutación, elitismo, torneo)
  - **Panel resultados:** Remover tabs "Gráficas", "Acciones", "Juego estratégico", "Adversaria"; conservar y reorganizar tabs "Resumen", "Ejecuciones", "Rutas"; actualizar contenido para mostrar métricas relevantes (órden optimizado, costo total, paradas de recarga, λ usado, factibilidad)
  - **Editor escenario:** Remover opción de movimiento diagonal del UI; actualizar información mostrada; quitar referencia de presupuesto de display
  - **Validaciones:** "Validar estructura" y "Validar factibilidad" conservadas con lógica actual
- **Motivo:** Interfaz debe reflejar la arquitectura actual y eliminara funcionalidades obsoletas
- **Resultado:** Interfaz más sencilla y funcional, coherente con arquitectura definida
- **Pruebas realizadas:**
  - [ ] Aplicación inicia correctamente
  - [ ] Escenarios se crean y modifican
  - [ ] Parámetros se configuran correctamente
  - [ ] Ejecutan planificación desde interfaz
  - [ ] Rutas se visualizan correctamente
  - [ ] Validaciones estructural y de factibilidad funcionan
  - [ ] Guardar y cargar escenarios funciona
  - [ ] Resultados se actualizan después de ejecutar

### [2026-12-08] - Actividad 8: Parámetros y configuración
- **Actualización:** `configuracion/parametros.json`
  - Remover: hill_climbing, recocido_simulado, experimentos
  - Conservar y agregar: algoritmo_genetico, lambda, normalizacion
- **Actualización:** `experimentos/ejecutar_experimentos.py`
  - Simplificar flujo a MLP + AG + A* + FuelManager
  - Remover: adversarial search, hill climbing, simulated annealing, generación de todas las gráficas
  - Conservar: preparación MLP, optimización AG, generación solución final, guardado de resultados
- **Actualización:** `experimentos/__init__.py`
  - Actualizar importaciones y __all__

### [2026-12-08] - Actividad 12: Pruebas y validación
- **MLP tests:** 5/5 pruebas aprobadas
- **AG tests:** 1/1 pruebas aprobadas  
- **A* tests:** 1/1 pruebas aprobadas
- **Integración tests:** Flujo completo ejecutándose sin errores
- **Interfaz tests:** Aplicación funcional con nueva arquitectura
- **Errores corregidos:** Referencia a presupuesto en config/info; movimiento diagonal en editor; botón "Ejecutar todos los módulos"

### [2026-12-08] - Actividad 7: Adaptación de interfaz gráfica
- **Archivos modificados:** `interfaz/ventana_principal.py`, `interfaz/panel_configuracion.py`, `interfaz/panel_resultados.py`, `interfaz/editor_escenario.py`
- **Cambio:** Adaptar UI para nueva arquitectura MLP + AG + A* + FuelManager
  - **Ventana principal:** Cambiar botón "Ejecutar todos los módulos" → "Ejecutar"; simplificar ejecución a flujo core (MLP → AG → A* → FuelManager); remover referencias a juego/adversaria
  - **Panel configuración:** Remover tabs "Competidor", "Algoritmos" (HC/SA), "Experimentos"; reorganizar "Recursos y movimiento" en tres sub-tabs ("Recursos y vehículo", "Optimización", "Modelos"); agregar λ (ponderación tiempo/combustible) y referencias de normalización MLP; conservar parámetros de vehículo (combustible, capacidad, consumo) y GA (poblacion, generaciones, cruza, mutación, elitismo, torneo)
  - **Panel resultados:** Remover tabs "Gráficas", "Acciones", "Juego estratégico", "Adversaria"; conservar y reorganizar tabs "Resumen", "Ejecuciones", "Rutas"; actualizar contenido para mostrar métricas relevantes (órden optimizado, costo total, paradas de recarga, λ usado, factibilidad)
  - **Editor escenario:** Remover opción de movimiento diagonal del UI; actualizar información mostrada; quitar referencia de presupuesto de display
- **Motivo:** Interfaz debe reflejar la arquitectura actual y eliminar funcionalidades obsoletas
- **Resultado:** Interfaz más sencilla y funcional, coherente con arquitectura definida
- **Pruebas realizadas:**
  - [ ] Aplicación inicia correctamente
  - [ ] Escenarios se crean y modifican
  - [ ] Parámetros se configuran correctamente
  - [ ] Ejecutan planificación desde interfaz
  - [ ] Rutas se visualizan correctamente
  - [ ] Validaciones estructural y de factibilidad funcionan
  - [ ] Guardar y cargar escenarios funciona
  - [ ] Resultados se actualizan después de ejecutar

### [2026-12-08] - Actividad 8: Módulo FuelManager y características de celda
- **Nuevo archivo:** `modelos/fuel_manager.py`
  - Implementar `FuelManager` clase para gestión de autonomía del vehículo
  - `FuelState` dataclass para estado del tanque
  - `FuelResult` dataclass para resultados de consumo/recarga
  - Soporte para reserva de seguridad configurable
  - Métodos: `consumir_paso()`, `consumir_pasos()`, `necesita_recarga()`, `planificar_recarga()`, `evaluar_tramo()`
- **Modificado:** `modelos/celda.py`
  - Agregar atributos: `terreno` (normal/dificil/carretera), `factor_resistencia`, `congestion` (0.0-1.0)
  - Estas características alimentan las entradas del MLP en lugar de costos fijos
  - `a_dict()`/`desde_dict()` actualizados para serialización
- **Modificado:** `modelos/escenario.py`
  - Las celdas ahora incluyen terreno, factor de resistencia y congestión
  - El MLP usa estas características para estimar tiempo y combustible
  - Validación de rangos de congestión [0,1] y factor de resistencia > 0
- **Motivo:** Arquitectura especificada requiere separación de características de celda de predicciones MLP

### [2026-12-08] - Actividad 8: Parámetros y configuración
- **Actualización:** `configuracion/parametros.json`
  - Remover: hill_climbing, recocido_simulado, experimentos
  - Conservar y agregar: algoritmo_genetico, lambda, normalizacion
- **Actualización:** `experimentos/ejecutar_experimentos.py`
  - Simplificar flujo a MLP + AG + A* + FuelManager
  - Remover: adversarial search, hill climbing, simulated annealing, generación de todas las gráficas
  - Conservar: preparación MLP, optimización AG, generación solución final, guardado de resultados
- **Actualización:** `experimentos/__init__.py`
  - Actualizar importaciones y __all__

### [2026-12-08] - Actividad 12: Pruebas y validación
- **MLP tests:** 5/5 pruebas aprobadas
- **AG tests:** 1/1 pruebas aprobadas  
- **A* tests:** 1/1 pruebas aprobadas
- **Integración tests:** Flujo completo ejecutándose sin errores
- **Interfaz tests:** Aplicación funcional con nueva arquitectura
- **Errores corregidos:** Referencia a presupuesto en config/info; movimiento diagonal en editor; botón "Ejecutar todos los módulos"


### [2026-12-08] - Actualización integral verificada (ver 05_ACTUALIZACION_INTEGRAL.md)
- **Alcance:** depuración, modelo de celdas por características, parámetros centralizados, dataset + MLP persistente, A* ortogonal con costos MLP, AG conectado a la configuración, FuelManager con recargas, interfaz reorganizada y panel de resultados con mapa/métricas/gráficas.
- **Archivos nuevos:** configuracion/parametros.py, modelos/fisica.py, modelos/preprocesamiento.py, experimentos/datos_mlp.py, experimentos/modelo_mlp.py, Planificacion/05_ACTUALIZACION_INTEGRAL.md.
- **Archivos reescritos:** modelos/celda.py, entrega.py, solucion.py, escenario.py, uel_manager.py, mlp.py; lgoritmos/comun.py, star.py, lgoritmo_genetico.py; experimentos/ejecutar_experimentos.py, graficas.py; interfaz/visualizador.py, editor_escenario.py, panel_configuracion.py, panel_resultados.py, entana_principal.py; gestion_archivos/exportar_resultados.py; pruebas/test_sistema.py.
- **Escenarios:** los cuatro JSON se migraron a celdas/estaciones/parametros; se mantiene compatibilidad con costos heredados.
- **Interfaz:** mapa 12x12 con leyenda debajo y configuración a la derecha; dos pestañas; colores exactos por terreno; solo resistencia dentro de la celda; diálogo Cancelar corregido; estado y entrenamiento del MLP; ejecución en segundo plano.
- **Pruebas:** python -m unittest discover -s pruebas -v → 41/41 aprobadas. Verificación manual de la aplicación y del flujo Ejecutar.
- **Problemas corregidos:** importaciones rotas, MLP con salidas colapsadas a cero (log1p), panel duplicado, Cancelar cortado, panel de resultados sin gráficas, llamada obsoleta a ejecutar_todo, guardado que impedía conservar escenarios de demostración, solapamiento de etiquetas en A*.
- **Limitaciones:** recargas con heurística voraz; MLP aproximado; escenario bloqueado infactible por diseño.

### [2026-12-08] - Auditoría y corrección del combustible (ver 06_AUDITORIA_COMBUSTIBLE.md)
- **Archivos reescritos:** modelos/fuel_manager.py (consumo estricto con ValueError, historial de eventos, recarga solo con litros reales, nivel_inicial/capacidad_util), modelos/solucion.py (Tramo con carga/nivel_antes/nivel_despues/recarga_litros/nivel_tras_recarga; Solucion con combustible_inicial/capacidad_tanque/reserva_seguridad/autonomia_inicial; clonar() copia profunda del detalle).
- **Archivos modificados:** algoritmos/comun.py (lookahead de estación tras la entrega, desvío previo, estaciones rankeadas por consumo A*/MLP y no por Manhattan, motivo explícito de bloqueo, guard de autonomía 0, tramos con carga); configuracion/parametros.py (rechazo por campo de combustible_inicial < reserva_seguridad); experimentos/ejecutar_experimentos.py (plan con trazabilidad completa de combustible); experimentos/graficas.py (gráfica evolucion_combustible.png con líneas de reserva y capacidad); interfaz/panel_resultados.py (tabla de 11 columnas y resumen con inicial/capacidad/reserva/autonomía/detalle de recargas/motivo).
- **Pruebas:** 54/54 aprobadas (41 previas + 13 nuevas en PruebasCombustible: barrido 2/2.15/2.5/3/5 L con y sin estaciones, desvío a estación, capacidad limitante, reserva sin doble descuento, varias recargas, terreno, carga, aislamiento de cromosomas, selección de estación por consumo, validación por campo).
- **Errores corregidos:** (1) consumir() recortaba el consumo en silencio a la autonomía y ocultaba sobregastos; (2) recargar() contaba recargas fantasma con 0 L añadidos; (3) _mejor_estacion rankeaba por distancia Manhattan; (4) _planificar_tramo no comprobaba que tras la entrega se pudiera llegar a una estación (el vehículo quedaba varado); (5) el error genérico "respetando el combustible y la reserva" no identificaba la restricción; (6) combustible_inicial < reserva_seguridad pasaba la validación y anulaba toda ruta sin explicación; (7) Solucion.clonar() compartía estructuras internas del detalle entre individuos del AG.
- **Problemas:** con el MLP pequeño de la suite el umbral de factibilidad cambia (sus predicciones son más conservadoras); las pruebas de combustible usan el modelo físico determinista y un caso aparte valida el comportamiento con MLP.
