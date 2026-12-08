"""Esquema fijo de características y normalización min-max del MLP.

El esquema es deliberadamente estable: cambiar el orden de las características
obligaría a reentrenar el modelo.  El normalizador se guarda junto al modelo
para poder aplicarlo sin volver a calcular estadísticas.
"""

from __future__ import annotations

import numpy as np

from modelos.fisica import codigo_terreno


ESQUEMA_FEATURES: tuple[str, ...] = (
    "distancia",
    "terreno",
    "factor_resistencia",
    "congestion",
    "velocidad_promedio",
    "carga_actual",
    "capacidad_carga",
    "factor_carga",
)

ESQUEMA_SALIDAS: tuple[str, ...] = ("tiempo", "combustible")


class Normalizador:
    """Normalización min-max ajustada con un conjunto de entrenamiento."""

    def __init__(self, minimos, maximos) -> None:
        self.minimos = np.asarray(minimos, dtype=float).ravel()
        self.maximos = np.asarray(maximos, dtype=float).ravel()
        if self.minimos.shape != self.maximos.shape:
            raise ValueError("Los mínimos y máximos deben tener la misma forma")
        rango = self.maximos - self.minimos
        self.rango = np.where(rango > 0, rango, 1.0)

    @classmethod
    def ajustar(cls, datos: np.ndarray) -> "Normalizador":
        datos = np.asarray(datos, dtype=float)
        if datos.ndim != 2 or datos.shape[0] == 0:
            raise ValueError("Se requieren datos 2D no vacíos para ajustar")
        return cls(datos.min(axis=0), datos.max(axis=0))

    def transformar(self, datos: np.ndarray) -> np.ndarray:
        datos = np.asarray(datos, dtype=float)
        return (datos - self.minimos) / self.rango

    def invertir(self, datos: np.ndarray) -> np.ndarray:
        datos = np.asarray(datos, dtype=float)
        return datos * self.rango + self.minimos

    def a_dict(self) -> dict:
        return {
            "minimos": self.minimos.tolist(),
            "maximos": self.maximos.tolist(),
        }

    @classmethod
    def desde_dict(cls, datos: dict) -> "Normalizador":
        return cls(datos["minimos"], datos["maximos"])


def construir_vector(
    distancia: float,
    terreno: str | float,
    factor_resistencia: float,
    congestion: float,
    velocidad_promedio: float,
    carga_actual: float,
    capacidad_carga: float,
) -> list[float]:
    """Construye la lista de 8 características en el orden del esquema."""
    capacidad = max(1e-6, float(capacidad_carga))
    carga = min(max(0.0, float(carga_actual)), capacidad)
    return [
        max(0.0, float(distancia)),
        codigo_terreno(terreno),
        max(0.1, float(factor_resistencia)),
        min(1.0, max(0.0, float(congestion))),
        max(1.0, float(velocidad_promedio)),
        carga,
        capacidad,
        carga / capacidad,
    ]


def vector_desde_tramo(
    distancia: float,
    celda,
    velocidad_promedio: float,
    carga_actual: float,
    capacidad_carga: float,
) -> list[float]:
    """Atajo para construir el vector a partir de una celda del escenario."""
    return construir_vector(
        distancia=distancia,
        terreno=celda.terreno,
        factor_resistencia=celda.factor_resistencia,
        congestion=celda.congestion,
        velocidad_promedio=velocidad_promedio,
        carga_actual=carga_actual,
        capacidad_carga=capacidad_carga,
    )
