# Resumen – Fundamentos de Inteligencia Artificial
*Ing. Froylan Alanís · 227 diapositivas*

---

# PARCIAL 1 (diapositivas 1–133)

## 1. ¿Qué es la Inteligencia Artificial?

**Definición:** área de la computación dedicada a desarrollar sistemas capaces de realizar tareas que normalmente requieren inteligencia humana.

**Capacidades asociadas:** percepción, razonamiento, aprendizaje, búsqueda de soluciones, reconocimiento de patrones, toma de decisiones, comprensión/generación de lenguaje y adaptación.

### IA vs. automatización tradicional

Ejemplo de automatización: `SI temperatura > 30 → encender ventilador SINO → apagar ventilador` (reglas fijas).

| Característica | Automatización tradicional | IA |
|---|---|---|
| Reglas | Explícitas | Pueden aprenderse o inferirse |
| Datos | Secundarios | Frecuentemente fundamentales |
| Adaptación | Limitada | Puede existir |
| Decisiones | Predefinidas | Pueden ser inferidas |
| Complejidad | Reglas conocidas | Problemas difíciles de especificar con reglas |
| Ejemplo | Sistema de nómina | Detección de fraude |

### Antecedentes históricos
- **1940–1950:** fundamentos de computación y modelos matemáticos de sistemas neuronales.
- **1950:** Alan Turing plantea si las máquinas pueden pensar → *Test de Turing*.
- **1956:** Conferencia de Dartmouth; se consolida el término *Artificial Intelligence*.
- **1960–1970:** sistemas simbólicos y primeros sistemas expertos. **1980:** auge de los sistemas expertos.
- **1990–2000:** más datos y capacidad computacional.
- **2010–hoy:** aprendizaje automático y profundo; modelos generativos, LLM, visión artificial y sistemas multimodales.

### Conceptos básicos
- **Inteligencia:** capacidad de resolver problemas, aprender, adaptarse y decidir.
- **Agente:** entidad que recibe información del entorno, la procesa y ejecuta acciones.
- **Sistema inteligente:** usa información para producir comportamientos orientados a objetivos.
- **Algoritmo:** conjunto de pasos para resolver un problema.
- **Modelo:** representación matemática/computacional de un fenómeno.
- **Datos:** información para analizar, entrenar, evaluar o decidir.

**Ejemplo – detección de fraude:** Entrada (monto, ubicación, hora, dispositivo, frecuencia, historial) → Procesamiento (análisis de patrones) → Salida (probabilidad de fraude, p. ej. 0.93 → ALTO RIESGO).

## 2. Enfoques de la IA

| Enfoque | Idea | Ejemplo / flujo |
|---|---|---|
| **Simbólico** | Reglas lógicas, símbolos y conocimiento explícito de expertos | `SI temperatura > 38 Y dolor = verdadero ENTONCES recomendar evaluación médica` |
| **Basado en datos** | Aprende patrones de grandes cantidades de datos | Datos históricos → Entrenamiento → Modelo → Predicción (clasificación, regresión, detección de patrones) |
| **Conexionista** | Redes neuronales artificiales (simulan neuronas) | Entrada → Neuronas → Capas → Salida |
| **Evolutivo** | Algoritmos inspirados en evolución: selección, cruzamiento y mutación | Optimizar rutas de distribución mejorando rutas progresivamente |

## 3. Lógica proposicional
- **Proposición:** expresión declarativa que afirma o niega algo y puede ser **Verdadera (V)** o **Falsa (F)**.
  - Verdaderas: "5 es mayor que 3". Falsas: "2 + 2 = 5".
- **NO son proposiciones:** preguntas ("¿Cuál es tu nombre?"), órdenes ("Cierra la puerta"), exclamaciones ("¡Qué calor!"), deseos ("Ojalá llueva mañana"), porque no pueden evaluarse como V/F.

## 4. Ramas de la IA

| Rama | Qué es | Aplicaciones |
|---|---|---|
| **Aprendizaje Automático (ML)** | Aprende patrones de datos sin programar cada situación. Pasos: recopilar datos → entrenar → identificar patrones → evaluar precisión → predecir con datos nuevos | Predicción, clasificación (spam, diagnóstico), recomendación (Netflix, Spotify), detección de anomalías (fraude, fallas, ataques) |
| **Redes Neuronales** | Capas de nodos conectados: *entrada* (recibe datos), *ocultas* (procesan), *salida* (resultado) | Clasificación de imágenes, voz, finanzas, diagnóstico, traducción. Ventaja: detectan patrones muy complejos |
| **Visión por Computadora** | Interpretar imágenes y video | Reconocer objetos, clasificar imágenes, detectar rostros, inspección industrial |
| **PLN (Procesamiento de Lenguaje Natural)** | Comprender, analizar y generar lenguaje humano | Chatbots, traducción, análisis de sentimientos, extracción de información, generación de texto |
| **Algoritmos Evolutivos** | Inspirados en Darwin. Etapas: población inicial → evaluar → seleccionar mejores → combinar → mutar → repetir | Rutas, diseño industrial, logística, planificación |
| **Sistemas Difusos** | Valores intermedios entre 0 y 1 (en vez de solo V=1/F=0). Ej.: 29 °C = 30% moderada, 70% caliente | Aires acondicionados, lavadoras, control industrial, vehículos inteligentes |

**Tabla de aplicaciones:** clasificar correos → ML/PLN · reconocer objetos → visión artificial · recomendar → ML · optimizar rutas → búsqueda/optimización · generar texto → modelos de lenguaje · clasificar imágenes → redes neuronales · agrupar clientes → no supervisado · detectar anomalías → ML · control inteligente → sistemas difusos.

## 5. Ética en IA

La ética analiza consecuencias de **diseñar, entrenar, implementar, utilizar, modificar y retirar** sistemas. Un sistema técnicamente funcional puede tener problemas de discriminación, privacidad, seguridad, transparencia, responsabilidad, uso indebido, errores y sesgos.

**Dimensiones éticas:**
- **Privacidad:** recolectar solo la información necesaria para el propósito definido.
- **Seguridad:** proteger datos, modelos, infraestructura, usuarios y resultados (evitar acceso no autorizado, manipulación, robo, interrupción). Se considera desde el diseño.
- **Sesgo algorítmico:** resultados distintos por grupo debido a datos históricos sesgados, representación insuficiente, errores, variables mal elegidas, decisiones de diseño, etc. *Un modelo aprende patrones de los datos aunque no sean apropiados.*
- **Transparencia:** entender qué hace el sistema, su propósito, datos, limitaciones e interpretación de resultados.
- **Explicabilidad:** poder explicar el resultado de forma comprensible y adecuada al usuario.
- **Responsabilidad:** ¿quién responde por un resultado incorrecto? (diseñadores, proveedores de datos, desarrolladores, implementadores, quienes autorizan, interpretan o deciden). Importa documentar.
- **Supervisión humana:** la IA puede ser herramienta de apoyo o no sustituir totalmente al humano, según contexto y riesgo.

**Errores:** *falso positivo* (algo se clasifica en una categoría a la que no pertenece; transacción legítima marcada como fraude) y *falso negativo* (no se detecta algo que sí pertenece; fraude clasificado como legítimo).

**Calidad de los datos:** datos faltantes, duplicados, errores, inconsistencias, valores extremos, desactualizados o con representación insuficiente afectan al modelo. Un modelo sofisticado no arregla datos deficientes.

**Impacto social:** beneficios en educación, salud, industria, transporte, comercio y gobierno. Riesgos: desplazamiento laboral, concentración tecnológica, desigualdad de acceso, dependencia, mal uso de información, discriminación, desinformación y decisiones automatizadas incorrectas (evaluación contextual).

**Ciclo responsable de desarrollo de IA (9 pasos):** 1) Identificar problema → 2) Definir propósito → 3) Identificar datos → 4) Analizar riesgos → 5) Diseñar solución → 6) Implementar → 7) Evaluar → 8) Supervisar → 9) Mejorar. *La ética no debe aparecer solo al final.*

## 6. Casos de uso y LLM

**Caso de uso:** describe cómo una solución de IA resuelve una necesidad. Responde: ¿quién lo usa?, ¿qué problema tiene?, ¿qué información recibe?, ¿qué procesa?, ¿qué resultado produce?, ¿qué decisión apoya?, ¿qué riesgos existen? (La salida del modelo no es necesariamente la decisión final).

**LLM (Large Language Model):** modelo de IA para lenguaje; sirve para generar texto, resumir, clasificar, traducir, extraer información, responder preguntas, transformar texto y asistir en programación.
- **Modelo de lenguaje:** representa patrones del lenguaje (usa deep learning y atención).
- **Tokens:** unidades en que se divide el texto y que se procesan numéricamente.
- **Contexto:** necesario para coherencia (ej. "banco" puede tener varios significados).
- **Transformer:** arquitectura basada en **atención**, que pondera qué partes de la secuencia son relevantes para interpretar otras.
- **Prompt:** instrucción/entrada al modelo (instrucciones, contexto, restricciones, ejemplos, datos, formato esperado).
- **Limitaciones:** puede dar información incorrecta o respuestas plausibles pero falsas, tener sesgos, malinterpretar; *una respuesta bien redactada no garantiza que sea correcta*.
- **Alucinación:** información coherente en apariencia pero que no corresponde a los hechos (ej. referencia bibliográfica inexistente). Requiere verificación, fuentes, validación y supervisión humana.

## 7. Problemas y espacios de búsqueda

Muchos problemas de IA son: **encontrar una secuencia de acciones que lleve de un estado inicial a un estado objetivo** (rutas, laberintos, rompecabezas, planificación, optimización).

### Componentes de un problema de búsqueda
- **Estado:** configuración particular del problema (posición en laberinto, configuración de rompecabezas).
- **Estado inicial** y **estado objetivo** (la búsqueda termina al satisfacerlo; puede ser una condición, ej. `costo < 100`).
- **Acciones:** operaciones disponibles (ARRIBA, ABAJO, IZQUIERDA, DERECHA); no todas están disponibles en todos los estados.
- **Modelo/función de transición:** `Estado actual + Acción → Nuevo estado`.
- **Costo:** permite buscar *la mejor* solución (ej. A→B→D = 10 vs A→C→D = 6).
- **Espacio de estados:** conjunto de estados posibles y sus relaciones (se representa como grafo).
- **Solución:** secuencia de acciones desde el inicial hasta el objetivo.

### Formulación formal
**P = (S, A, T, s₀, G, C)**

| Símbolo | Significado |
|---|---|
| S | Conjunto de estados |
| A | Acciones |
| T | Función de transición |
| s₀ | Estado inicial |
| G | Estados objetivo |
| C | Función de costo |

### Otros conceptos
- **Árbol vs. grafo:** el árbol es jerárquico; el grafo puede tener conexiones entre nodos (estados ya visitados).
- **Factor de ramificación (b):** número de sucesores de un estado (ej. 4 sucesores → b = 4).
- **Estado sucesor:** alcanzable mediante una acción válida.
- **Profundidad:** pasos desde el estado inicial. Con b = 3: nivel 0 → 1 nodo, nivel 1 → 3, nivel 2 → 9…
- **Explosión combinatoria:** el número de estados crece tan rápido que el espacio es difícil de explorar.
- **Estrategia de búsqueda:** decide qué nodo explorar a continuación.
- **Flujo agente–búsqueda:** Problema → Representación → Espacio de estados → Algoritmo de búsqueda → Solución → Acción.
- **Espacio de estados vs. árbol de búsqueda:** el primero son los estados posibles; el segundo es la exploración que hace el algoritmo.
- **Frontera:** nodos generados pero aún no explorados; la estrategia decide cuál se elige.
- **Lista de explorados / ciclos:** se registran estados visitados para no repetir (A→B→C→A→B…).

## 8. Búsqueda ciega (no informada)

Conoce estado inicial, acciones, transiciones, objetivo y quizá costos, **pero no tiene función heurística**.

| Algoritmo | Selección | Estructura | Característica |
|---|---|---|---|
| **BFS** (amplitud) | Menor profundidad | **Cola** (FIFO) | Explora por niveles; encuentra la solución con menos pasos si el costo por paso es igual; consume mucha memoria |
| **DFS** (profundidad) | Mayor profundidad | **Pila** (LIFO) | Explora una rama a fondo; menos memoria; puede encontrar una solución profunda aunque exista una más corta |
| **Costo uniforme** | Menor costo acumulado | Cola de prioridad | Prioriza costo (A→B→D = 2+1 = 3 vs A→C→D = 5+1 = 6) |
| **Profundidad limitada** | Dentro del límite | Pila | DFS con límite máximo (ej. 3) |
| **Profundidad iterativa** | Incrementa el límite | Pila | Repite DFS con límite 0, 1, 2, 3… hasta hallar solución |

**BFS vs DFS:** BFS → por niveles, cola, memoria alta, bueno para soluciones cortas, riesgo de explosión de memoria. DFS → por profundidad, pila, memoria menor, no garantiza solución corta, riesgo de profundidad excesiva.

**Profundidad ≠ costo:** una ruta con menos pasos puede costar más (ruta A→B→G costo 100 vs A→C→D→E→G costo 20). BFS mira profundidad; costo uniforme, costo acumulado.

### Propiedades para comparar algoritmos
- **Completitud:** ¿garantiza encontrar solución si existe?
- **Optimalidad:** ¿garantiza la mejor solución?
- **Tiempo:** nodos que debe explorar. **Espacio:** memoria necesaria.
- Parámetros: **b** (factor de ramificación), **d** (profundidad de la solución más superficial), **m** (profundidad máxima).
- Nodos de BFS ≈ **1 + b + b² + b³ + … + bᵈ** → crecimiento exponencial.

## 9. Búsqueda heurística (informada)

- **Heurística:** estrategia/función que da una estimación útil para orientar la búsqueda; no da la solución, la guía.
- Ciega: "exploro según mi estrategia". Informada: "exploro primero lo que parece más prometedor".
- **h(n):** estimación del costo desde el nodo *n* hasta el objetivo (ej. h(A) = 10).
- **Ejemplos de heurísticas:** ruta → distancia al destino; laberinto → distancia Manhattan; rompecabezas → piezas fuera de posición; planificación → costo restante estimado; optimización → diferencia respecto al objetivo.

### Distancia Manhattan
**h(n) = |xₙ − x_g| + |yₙ − y_g|**
Ejemplo: nodo (2,3), objetivo (6,7) → h = |2−6| + |3−7| = 4 + 4 = **8**.

### Greedy Best-First Search
- **f(n) = h(n)**: elige el nodo con **menor h(n)** (ej. A=10, B=7, C=3, D=8 → elige C).
- Ventaja: rápido, intuitivo, útil si no se necesita garantía de óptimo.
- Limitación: puede engañarse por una mala estimación; lo que parece más cercano no siempre es la mejor solución.

### A*
- **g(n):** costo real acumulado desde el inicio hasta *n* (ej. A──2──B──3──C → g(A)=0, g(B)=2, g(C)=5).
- **h(n):** costo estimado restante.
- **f(n) = g(n) + h(n):** costo estimado total. A* selecciona el nodo con **menor f(n)**.
- Greedy pregunta "¿qué parece más cerca?"; A* pregunta "¿qué opción tiene menor costo total estimado, considerando lo recorrido y lo que falta?".
- **Heurística admisible:** no sobreestima el costo real, **h(n) ≤ h\*(n)** (en la diapositiva aparece con "<"). Ej. con h\*(n) = 10: h = 7 y h = 10 no sobreestiman; h = 14 sí. Bajo las condiciones adecuadas preserva la optimalidad de A*.
- **Buena heurística:** relevante, útil, eficiente y apropiada.
- **Cuándo usarla:** espacio grande, evitar exploraciones innecesarias, hay información útil, se puede estimar razonablemente.
- **Errores frecuentes:** creer que h(n) es el costo real; confundir g(n) con h(n); pensar que Greedy = A*; creer que una heurística siempre garantiza lo óptimo; programar A* sin entender el espacio de estados.

| Característica | BFS | DFS | Greedy | A* |
|---|---|---|---|---|
| Tipo | Ciega | Ciega | Informada | Informada |
| Usa h(n) | No | No | Sí | Sí |
| Usa g(n) | No (criterio principal) | No | No | Sí |
| Explora por niveles | Sí | No | No | No |
| Función | — | — | h(n) | g(n)+h(n) |

---

# PARCIAL 2 (diapositivas 134–182)

## BÚSQUEDA LOCAL EN INTELIGENCIA ARTIFICIAL

### ¿Qué es la búsqueda local?
Parte de una **solución candidata** y la mejora mediante modificaciones sucesivas. Trabaja con una solución actual y sus vecinos, evalúa con una **función objetivo**, no necesita conservar todo el camino y puede hallar buenas soluciones sin explorar todo el espacio. (Ej.: distribución de salones que reduzca traslados.)

| Aspecto | Búsqueda heurística | Búsqueda local |
|---|---|---|
| Enfoque | Explora estados guiándose por heurística | Mejora una solución candidata |
| Información | Heurística y costo acumulado | Función objetivo y vecindad |
| Ejemplos | Greedy, A* | Hill Climbing, reinicios |
| Resultado | Ruta o secuencia de acciones | Solución optimizada |
| Memoria | Depende | Generalmente reducida |

### Elementos
- **Solución candidata**, **espacio de soluciones**, **vecindad** (soluciones alcanzables con una modificación permitida), **función objetivo**, **criterio de selección** (qué vecino se acepta) y **criterio de terminación**.
- **Solución inicial:** aleatoria o por regla sencilla; influye en el resultado. Ej.: asignar tareas A, B, C a máquinas M1, M2, M3; un vecino intercambia asignaciones.
- **Vecindad** (ej. mochila): agregar objeto si hay capacidad, retirar, sustituir. Debe evitar modificaciones inválidas.
- **Función objetivo f(s):** **maximización** (mayor valor, ej. ganancias) o **minimización** (menor valor, ej. costo, conflictos, tiempo).

### Flujo general de la búsqueda local
Inicio → Generar solución inicial → Evaluar solución actual → Generar vecinas → Evaluar vecinos → ¿Existe mejora aceptable?
- **Sí:** actualizar solución actual y repetir.
- **No:** terminar o aplicar otra estrategia → Entregar mejor solución encontrada.

Se detiene al no hallar mejora, alcanzar un límite de iteraciones o cumplir un criterio de calidad.

### Hill Climbing (ascenso de colina)
Selecciona el vecino con mejor valor de la función objetivo. Sencillo y de poca memoria, pero puede detenerse antes del óptimo global.

```python
def hill_climbing(solucion_inicial):
    actual = solucion_inicial
    while True:
        vecinos = generar_vecinos(actual)
        mejor_vecino = seleccionar_mejor(vecinos)
        if not mejora(mejor_vecino, actual):
            return actual
        actual = mejor_vecino
```

**Problemas:** **óptimo local** (mejor que sus vecinos, no necesariamente global), **meseta** (varias soluciones con el mismo valor), **cresta** (mejoras que requieren movimientos no considerados) y **dependencia de la solución inicial**.
**Óptimo global:** ninguna solución del espacio completo lo supera. Analogía: subir a la cima más cercana aunque haya una montaña más alta lejos.

### Búsqueda local con reinicios aleatorios
Ejecuta Hill Climbing desde distintas soluciones iniciales y se queda con la mejor.

```python
def hill_climbing_reinicios(k):
    mejor_global = ninguna
    for _ in range(k):
        inicial = generar_solucion_aleatoria()
        resultado = hill_climbing(inicial)
        if mejor_global es ninguna: mejor_global = resultado
        elif resultado es mejor que mejor_global: mejor_global = resultado
    return mejor_global
```

| Característica | Hill Climbing básico | Con reinicios |
|---|---|---|
| Soluciones iniciales | Una | Varias |
| Tiempo | Menor | Mayor |
| Sensibilidad al inicio | Alta | Menor |
| Garantiza óptimo global | No | No (con reinicios finitos) |

**Cuándo usar búsqueda local:** espacio grande, buena solución en tiempo razonable, fácil evaluar pero difícil explorar todo, importa más la solución que el camino (calendarización, asignación de recursos, rutas, producción).

**Diseño de experimentos:** variar solución inicial, número de reinicios, iteraciones máximas, vecindad. Métricas: mejor valor objetivo, iteraciones, evaluaciones de la función, tiempo, variación entre ejecuciones. Mantener constante la función objetivo al comparar.

## BÚSQUEDA LOCAL AVANZADA

### Recocido simulado (Simulated Annealing)
Metaheurística inspirada en el enfriamiento de materiales. **Puede aceptar una solución peor** con cierta probabilidad para escapar de óptimos locales. La **temperatura** controla esa probabilidad: alta → acepta más movimientos desfavorables; baja → más selectivo. (Es un parámetro, no una medida de calidad.)

**Probabilidad de aceptar una solución peor (minimización):**

**P = exp(−ΔE / T)**

- ΔE = costo nuevo − costo actual (incremento del costo), T = temperatura actual.
- Ejemplo: ΔE = 4, T = 10 → P = e^(−4/10) ≈ **0.6703 (67 %)**.
- Con T = 1 → P = e^(−4) ≈ **0.0183 (1.83 %)**.
- Se usa un número aleatorio para decidir si se acepta el movimiento.

### Algoritmos genéticos
Optimización inspirada en la evolución; trabajan con una **población** de soluciones (no una sola).
- **Individuo** (solución), **cromosoma** (representación), **gen** (componente), **población**, **aptitud/fitness** (calidad), **generación** (iteración).
- **Operadores:** *selección* (elige progenitores), *cruza/crossover* (combina partes de dos progenitores), *mutación* (modifica componentes al azar), *reemplazo* (quién pasa a la siguiente generación).
- Ejemplo de cruza binaria: A = 110010, B = 001101 → hijos 110101 y 001010.
- **Flujo:** Inicializar población → Evaluar aptitud → ¿Criterio de parada? (Sí: entregar mejor individuo) / (No: seleccionar progenitores → cruza → mutación → nueva población → evaluar nueva generación → repetir).
- Criterios de parada: máximo de generaciones, aptitud objetivo o falta de mejoras.

### Comparación

| Técnica | Cómo explora | Ventaja | Limitación |
|---|---|---|---|
| Hill Climbing | Mejora una solución con sus vecinos | Sencillo y eficiente | Óptimos locales |
| Recocido simulado | Vecinos + acepta peores | Escapa de ciertos óptimos locales | Sensible al enfriamiento y parámetros |
| Algoritmo genético | Evoluciona una población | Explora múltiples candidatos | Requiere diseñar representación, operadores y aptitud |

Ninguno garantiza el óptimo global siempre. Aplicaciones: horarios, asignación de tareas, recursos, rutas y logística, ajuste de parámetros.

## TEORÍA DE JUEGOS Y DECISIONES ADVERSARIAS

- **Teoría de juegos:** resultado de cada participante depende de las decisiones de varios agentes. Elementos: **jugadores, acciones/estrategias, resultados, utilidad/recompensa, reglas**.
- **Cooperativos** (acuerdos vinculantes) vs. **no cooperativos**. **Suma cero** (ganancia de uno = pérdida del otro) vs. **suma no cero**. La unidad usa dos jugadores, por turnos, suma cero.
- **Matriz de recompensas** (utilidad de A):

| | B mantiene | B reduce |
|---|---|---|
| A mantiene | 3 | 1 |
| A reduce | 4 | 2 |

- **Mejor respuesta:** fijar la acción del oponente, comparar resultados y elegir la de mayor utilidad.
- **Estrategia dominante:** al menos tan buena como las alternativas frente a todas las del oponente (estrictamente dominante: mejor en todos los casos).
- **Equilibrio de Nash:** combinación de estrategias donde ningún jugador mejora cambiando unilateralmente. No todo juego tiene estrategia dominante y un Nash no es necesariamente lo socialmente mejor.
- **Modelar un juego:** estado actual, jugador en turno, acciones legales, función de siguiente estado, condición de victoria/derrota/empate y función de recompensa/evaluación.
- **Conexión con la búsqueda:** árbol de estados, alternar decisiones de jugadores, propagar valores finales y elegir considerando la respuesta del oponente (no solo el beneficio inmediato).

## BÚSQUEDA ADVERSARIA

- Estrategia para entornos donde las decisiones del agente interactúan con las de un oponente (tres en raya, ajedrez, damas).
- **Árbol de juego:** *raíz* (estado actual), *nodos* (estados), *aristas* (movimientos legales), *hojas* (estados terminales o evaluados en profundidad límite), *profundidad* (movimientos desde la raíz).
- **MAX** maximiza la utilidad; **MIN** la minimiza (para MAX). Valores comunes en hojas: victoria de MAX **+1**, empate **0**, victoria de MIN **−1**.

### Minimax
Propaga valores de las hojas a la raíz: en nodo **MAX** elige el **mayor** valor de sus hijos; en nodo **MIN** el **menor**. Supone que MIN juega óptimamente.

**Ejemplo:** MIN A tiene hojas (3, 5) → mínimo = 3; MIN B tiene (2, 9) → mínimo = 2; MAX elige max(3, 2) = **3** (primera rama).

**Limitación:** crece como **O(bᵈ)** (b = factor de ramificación, d = profundidad); se usan poda alfa-beta y funciones de evaluación para estados no terminales.

### Poda alfa-beta
Evita explorar ramas que no pueden cambiar la decisión final.
- **α:** mejor valor que MAX puede garantizar hasta el momento. **β:** mejor valor que MIN puede garantizar.
- **Se poda cuando α ≥ β.**
- No cambia el valor minimax; su beneficio depende del orden de exploración.

| Aspecto | Minimax | Alfa-beta |
|---|---|---|
| Resultado óptimo del árbol explorado | Sí | Sí |
| Explora todas las ramas | Sí (versión básica) | Puede omitir ramas irrelevantes |
| Mantiene α y β | No | Sí |
| Peor caso | O(bᵈ) | O(bᵈ) |

Con orden favorable de movimientos, alfa-beta puede acercarse a **O(b^(d/2))**.

---

# PARCIAL 3 (diapositivas 183–227)

## APRENDIZAJE SUPERVISADO: KNN, SVM Y REDES NEURONALES

**Aprendizaje supervisado:** se conocen ejemplos de entrada **X** y su etiqueta/valor objetivo **y**. *Clasificación* predice categorías; *regresión* predice valores numéricos. Meta: **generalizar**, no memorizar.

**Flujo de trabajo:**
1. Definir problema, variables predictoras y objetivo.
2. Explorar, limpiar y preparar datos (faltantes, desbalance).
3. Separar entrenamiento y prueba *antes* de ajustar transformaciones.
4. Entrenar y ajustar hiperparámetros con validación.
5. Evaluar **una sola vez** con datos de prueba y analizar errores.

**Entrenamiento / validación / prueba:** entrenamiento estima parámetros; validación compara modelos e hiperparámetros; prueba estima el desempeño en datos no usados. La estandarización se ajusta con entrenamiento (un *pipeline* evita fuga de información). División de ejemplo: 75 % entrenamiento / 25 % prueba.

### KNN (K vecinos más cercanos)
- Calcula la distancia entre una observación nueva y los ejemplos conocidos; toma los **k** más cercanos y **vota**.
- k pequeño: sensible al ruido; k grande: suaviza demasiado la frontera.
- La escala de variables afecta distancias → suele requerir estandarización.
- **Distancia euclidiana** entre (1,2) y (4,6) = √(3² + 4²) = **5**.

### SVM (máquinas de soporte vectorial)
- Busca una frontera que separa clases **maximizando el margen**.
- **Vectores de soporte:** ejemplos que determinan la frontera.
- **C:** compromiso entre margen y errores de entrenamiento.
- **Kernels** lineal y RBF (fronteras lineales y no lineales). El escalamiento es importante, sobre todo con RBF.

### Redes neuronales MLP
- Una neurona combina entradas ponderadas, sesgo y función de activación.
- MLP: capa de entrada, capas ocultas, capa de salida. Entrenar = ajustar pesos para minimizar una función de pérdida.
- Más capas no garantizan mejor desempeño (riesgo de sobreajuste). `MLPClassifier` para clasificación.

### Evaluación de clasificadores
Matriz de confusión: **VP, FP, VN, FN**.

| Métrica | Fórmula | Interpretación |
|---|---|---|
| Accuracy | (VP + VN) / total | Proporción de aciertos (puede engañar con clases desbalanceadas) |
| Precision | VP / (VP + FP) | Confiabilidad de predicciones positivas |
| Recall | VP / (VP + FN) | Positivos reales detectados |
| F1 | 2·(precision·recall) / (precision + recall) | Balance precision–recall |

**Ejemplo:** VP = 36, FP = 9, VN = 45, FN = 10 (total 100) → Accuracy = 0.81; Precision = 36/45 = 0.80; Recall = 36/46 ≈ 0.783; F1 ≈ 0.791. El modelo omite ≈ 21.7 % de positivos reales.

## APRENDIZAJE NO SUPERVISADO: CLUSTERING, K-MEANS Y SOM

- Hay características **X** pero **no etiqueta** conocida; el algoritmo busca regularidades, grupos o representaciones.
- **Clustering:** agrupa observaciones similares (grupos compactos y distinguibles). Depende de variables, escala, distancia y parámetros; puede crear grupos aunque no haya estructura natural. Los grupos requieren interpretación.

### K-Means
- Divide los datos en **K** grupos (K se define previamente); cada grupo se representa por un **centroide** (media de sus observaciones).
- **Pasos:** 1) inicializar K centroides (ej. k-means++) → 2) asignar cada observación al centroide más cercano → 3) actualizar centroides con la media → 4) repetir hasta estabilizar → 5) evaluar sensibilidad a K e inicialización.
- **Función objetivo:** minimizar la suma de cuadrados dentro de los grupos (**inercia**). La inercia baja al aumentar K, por lo que no basta para elegirlo. Favorece grupos compactos y esféricos; sensible a atípicos e inicialización; requiere escalar variables.
- **Método del codo:** entrenar con varios K, graficar K vs. inercia y buscar el punto donde agregar otro grupo reduce mucho menos la inercia (heurística visual, no prueba definitiva).
- **Coeficiente de silueta:** compara cercanía al propio grupo vs. al grupo vecino más próximo; va de **−1 a 1** (cerca de 1: bien asignada; cerca de 0: en la frontera; negativo: podría estar mejor en otro grupo).

### SOM (mapas autoorganizados)
- Red neuronal no supervisada en una **cuadrícula de neuronas**; cada una tiene un vector de pesos del tamaño de los datos.
- Para cada observación se identifica la neurona ganadora (**BMU**) y se actualizan la ganadora y sus vecinas; observaciones similares caen en regiones cercanas.
- **Entrenamiento:** inicializar pesos, tasa de aprendizaje y radio de vecindad → encontrar BMU (distancia euclidiana) → actualizar pesos de BMU y vecinas, reduciendo tasa y radio gradualmente → visualizar mapa de distancias/componentes. No asigna etiquetas semánticas automáticamente.

## APRENDIZAJE POR REFUERZO: MDP Y Q-LEARNING

- Un **agente** toma acciones en un **entorno** y recibe **recompensas**; aprende por prueba y error y busca maximizar la recompensa acumulada a largo plazo (sin etiquetas dadas).
- **Elementos:** agente, entorno, estado (s), acción (a), recompensa (r), política (π).
- **MDP = (S, A, P, R, γ):** estados, acciones, probabilidades de transición, recompensas y factor de descuento γ (entre 0 y 1). Propiedad de Markov: el estado actual resume la información relevante.
- **Retorno:** **Gₜ = rₜ₊₁ + γ·rₜ₊₂ + γ²·rₜ₊₃ + …** (γ cercano a 0 → prioriza lo inmediato; cercano a 1 → valora el futuro).
- **Exploración vs. explotación:** explorar = probar acciones; explotar = elegir la que parece mejor. **ε-greedy** explora con probabilidad ε y explota con 1 − ε. Poca exploración → políticas subóptimas.
- **Q-Learning:** aprende **Q(s,a)** (valor estimado de ejecutar *a* en *s*); es **libre de modelo** (no necesita conocer P); la política greedy elige la acción de mayor Q.
- **Ejemplo:** robot en línea de 6 posiciones, inicia en 0 y busca llegar a 5; acciones izquierda/derecha; meta = +10, cada paso = −1.

## APRENDIZAJE PROFUNDO

- Redes con múltiples capas aprenden **representaciones jerárquicas** y reducen el diseño manual de características; requieren más datos y cómputo, y no siempre superan a modelos simples.
- **Arquitectura:** entrada (características) → capas ocultas (transformaciones) → salida (predicción); conexiones con pesos, neuronas con sesgos.
- **Neurona artificial:** **z = Σ(wᵢxᵢ) + b**, salida = activación(z). Sin no linealidad, apilar capas lineales equivale a una sola transformación lineal.
- **Funciones de activación:** **ReLU = max(0, z)** (capas ocultas), **sigmoide** (salida 0–1, clasificación binaria), **softmax** (distribución de probabilidades multiclase).
- **Propagación y pérdida:** *forward pass* produce la predicción; la pérdida la compara con la etiqueta (**entropía cruzada** en clasificación, **MSE** en regresión).
- **Retropropagación y optimización:** la **regla de la cadena** calcula gradientes; el **descenso de gradiente** ajusta parámetros; **Adam** adapta las actualizaciones; una tasa de aprendizaje muy alta puede impedir convergencia.
- **Épocas, lotes y sobreajuste:** época = una pasada por el entrenamiento; batch = subconjunto por actualización. Sobreajuste: entrenamiento mejora y validación empeora; se controla con **dropout, regularización y early stopping**.
- **Evaluación:** prueba fuera del ajuste; accuracy y matriz de confusión por clase; registrar arquitectura, épocas, batch, optimizador y resultados; comparar curvas de entrenamiento y validación.

## REDES CONVOLUCIONALES (CNN)

- Las imágenes tienen estructura espacial; las CNN detectan **patrones locales reutilizables mediante filtros**; capas profundas combinan bordes/texturas en patrones complejos.
- **Convolución:** un **kernel** se desplaza sobre la imagen y calcula combinaciones ponderadas → **mapa de características**; los filtros se aprenden.
- **Stride** (tamaño del desplazamiento), **padding** (controla dimensiones), **canales** (RGB = 3; una capa produce muchos mapas). La salida depende de entrada, kernel, stride y padding.
- **Pooling:** MaxPooling resume regiones y reduce dimensión. Arquitectura típica: convolución + pooling alternados → capas densas finales para clasificar (Dropout opcional).
- **Flujo de clasificación de imágenes:** cargar y normalizar → separar entrenamiento/validación/prueba → entrenar CNN, evaluar y revisar errores → documentar sesgos, calidad y límites.
- **Evaluación de visión:** usar matriz de confusión y F1 por clase; inspeccionar mal clasificados; considerar balance, iluminación, escala y calidad; evitar fuga entre entrenamiento y prueba.
- **Transfer learning:** reutiliza una red preentrenada; se puede congelar la base y entrenar una nueva cabeza; *fine-tuning* ajusta algunas capas con tasa baja; verificar licencia y compatibilidad de dominio.
