"""Generación del dataset sintético reproducible para el MLP.

El dataset se obtiene de las reglas físicas documentadas en
:mod:`modelos.fisica`.  Las entradas cubren todo el dominio de operación
(distancia, terreno, resistencia, congestión, velocidad, carga y capacidad) y
las salidas son tiempo (min) y combustible (L).  El ruido multiplicativo es
pequeño y siempre positivo, de modo que ninguna muestra queda inválida.
"""

from __future__ import annotations

import numpy as np

from modelos.fisica import TERRENO_CODIGO, estimar_tramo


def _terreno_y_resistencia(
    rng: np.random.Generator, n: int
) -> tuple[np.ndarray, np.ndarray]:
    opciones = np.array([TERRENO_CODIGO["carretera"], TERRENO_CODIGO["normal"], TERRENO_CODIGO["dificil"]])
    probabilidades = np.array([0.35, 0.45, 0.20])
    terreno = rng.choice(opciones, size=n, p=probabilidades)
    resistencia = np.empty(n, dtype=float)
    carretera = terreno == TERRENO_CODIGO["carretera"]
    dificil = terreno == TERRENO_CODIGO["dificil"]
    normal = ~(carretera | dificil)
    resistencia[carretera] = rng.normal(0.7, 0.06, size=int(carretera.sum()))
    resistencia[normal] = rng.normal(1.0, 0.08, size=int(normal.sum()))
    resistencia[dificil] = rng.normal(1.5, 0.12, size=int(dificil.sum()))
    return terreno, np.clip(resistencia, 0.25, 3.0)


def generar_dataset(
    muestras: int = 4000,
    semilla: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """Devuelve ``(X, y)`` con ``X`` de forma ``(n, 8)`` e ``y`` ``(n, 2)``."""
    muestras = int(muestras)
    if muestras <= 0:
        raise ValueError("El número de muestras debe ser positivo")
    rng = np.random.default_rng(int(semilla))

    distancia = rng.uniform(1.0, 25.0, size=muestras)
    terreno, resistencia = _terreno_y_resistencia(rng, muestras)
    congestion = rng.uniform(0.0, 1.0, size=muestras)
    velocidad = rng.uniform(15.0, 80.0, size=muestras)
    capacidad = rng.uniform(500.0, 2000.0, size=muestras)
    carga = rng.uniform(0.0, 1.0, size=muestras) * capacidad
    factor_carga = carga / capacidad

    X = np.column_stack(
        [
            distancia,
            terreno,
            resistencia,
            congestion,
            velocidad,
            carga,
            capacidad,
            factor_carga,
        ]
    )

    y = np.empty((muestras, 2), dtype=float)
    for indice in range(muestras):
        tiempo, combustible = estimar_tramo(
            distancia=distancia[indice],
            terreno=terreno[indice],
            factor_resistencia=resistencia[indice],
            congestion=congestion[indice],
            velocidad_promedio=velocidad[indice],
            carga_actual=carga[indice],
            capacidad_carga=capacidad[indice],
        )
        ruido = rng.lognormal(mean=0.0, sigma=0.03, size=2)
        y[indice] = [tiempo * ruido[0], combustible * ruido[1]]

    # Saneamiento final: sin NaN, sin infinitos y sin valores negativos.
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
    y = np.nan_to_num(y, nan=1e-6, posinf=1e6, neginf=1e-6)
    y = np.clip(y, 1e-6, None)
    return X, y


def dividir_dataset(
    X: np.ndarray,
    y: np.ndarray,
    semilla: int = 42,
    fraccion_entrenamiento: float = 0.70,
    fraccion_validacion: float = 0.15,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Divide en entrenamiento/validación/prueba con mezcla reproducible.

    El conjunto de prueba nunca se usa para entrenar ni para elegir pesos.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    if X.shape[0] != y.shape[0]:
        raise ValueError("X e y deben tener el mismo número de filas")
    if not 0.0 < fraccion_entrenamiento < 1.0:
        raise ValueError("La fracción de entrenamiento debe estar en (0, 1)")
    if not 0.0 <= fraccion_validacion < 1.0 - fraccion_entrenamiento:
        raise ValueError("Fracción de validación inválida")

    n = X.shape[0]
    rng = np.random.default_rng(int(semilla))
    indices = rng.permutation(n)
    corte_entrenamiento = int(n * fraccion_entrenamiento)
    corte_validacion = corte_entrenamiento + int(n * fraccion_validacion)
    idx_entrenamiento = indices[:corte_entrenamiento]
    idx_validacion = indices[corte_entrenamiento:corte_validacion]
    idx_prueba = indices[corte_validacion:]
    if len(idx_validacion) == 0 or len(idx_prueba) == 0:
        raise ValueError("El dataset es demasiado pequeño para dividirlo en tres partes")
    return (
        X[idx_entrenamiento],
        X[idx_validacion],
        X[idx_prueba],
        y[idx_entrenamiento],
        y[idx_validacion],
        y[idx_prueba],
    )
