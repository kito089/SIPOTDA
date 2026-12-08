"""Red Neuronal Multicapa (MLP) para estimar tiempo y consumo de combustible.

Implementación propia con NumPy (sin bibliotecas de aprendizaje).  Una capa
oculta con activación ``tanh`` y salida lineal con dos neuronas
``[tiempo, combustible]``.  Entrena con descenso de gradiente por mini-lotes y
momento, guardando los mejores pesos según la pérdida de validación.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import numpy as np


class MLP:
    """Perceptrón multicapa con una capa oculta."""

    def __init__(
        self,
        n_entrada: int = 8,
        n_oculto: int = 12,
        n_salida: int = 2,
        learning_rate: float = 0.05,
        semilla: int = 42,
    ) -> None:
        self.n_entrada = int(n_entrada)
        self.n_oculto = int(n_oculto)
        self.n_salida = int(n_salida)
        self.learning_rate = float(learning_rate)
        self.semilla = int(semilla)
        rng = np.random.default_rng(self.semilla)
        self.pesos_entrada_oculto = rng.normal(0.0, 0.3, (n_entrada, n_oculto))
        self.sesgo_oculto = np.zeros((1, n_oculto))
        self.pesos_oculto_salida = rng.normal(0.0, 0.3, (n_oculto, n_salida))
        self.sesgo_salida = np.zeros((1, n_salida))
        # Velocidades para el término de momento.
        self._v_entrada = np.zeros_like(self.pesos_entrada_oculto)
        self._v_sesgo_oculto = np.zeros_like(self.sesgo_oculto)
        self._v_salida = np.zeros_like(self.pesos_oculto_salida)
        self._v_sesgo_salida = np.zeros_like(self.sesgo_salida)

    # ------------------------------------------------------------------
    # Propagación
    # ------------------------------------------------------------------
    def _oculto(self, X: np.ndarray) -> np.ndarray:
        return np.tanh(X @ self.pesos_entrada_oculto + self.sesgo_oculto)

    def forward(self, X: np.ndarray) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, dtype=float))
        return self._oculto(X) @ self.pesos_oculto_salida + self.sesgo_salida

    # ------------------------------------------------------------------
    # Entrenamiento
    # ------------------------------------------------------------------
    def entrenar(
        self,
        X: np.ndarray,
        y: np.ndarray,
        epocas: int = 400,
        lote_tamanio: int = 32,
        validacion_x: Optional[np.ndarray] = None,
        validacion_y: Optional[np.ndarray] = None,
        paciencia: int = 40,
    ) -> dict:
        """Entrena y devuelve el historial de pérdidas.

        Si se proporciona validación, se conservan los pesos de la época con
        menor pérdida de validación (parada temprana sencilla).
        """
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        if X.ndim != 2 or y.ndim != 2 or X.shape[0] != y.shape[0]:
            raise ValueError("X e y deben ser matrices con el mismo número de filas")
        if X.shape[1] != self.n_entrada or y.shape[1] != self.n_salida:
            raise ValueError("Las dimensiones de X o y no coinciden con la red")
        n = X.shape[0]
        if n == 0:
            raise ValueError("No hay datos para entrenar")
        lote_tamanio = max(1, int(lote_tamanio))
        momento = 0.9
        mejor_pesos: dict[str, np.ndarray] | None = None
        mejor_val = float("inf")
        sin_mejora = 0
        historial = {"loss": [], "val_loss": []}
        rng = np.random.default_rng(self.semilla)

        for epoca in range(1, int(epocas) + 1):
            indices = rng.permutation(n)
            perdida_epoca = 0.0
            lotes = 0
            for inicio in range(0, n, lote_tamanio):
                idx = indices[inicio : inicio + lote_tamanio]
                Xb = X[idx]
                yb = y[idx]
                oculto = self._oculto(Xb)
                pred = oculto @ self.pesos_oculto_salida + self.sesgo_salida
                error = pred - yb
                perdida_epoca += float(np.mean(error**2))
                lotes += 1

                d_salida = 2.0 * error / error.shape[0]
                grad_salida = oculto.T @ d_salida
                grad_sesgo_salida = d_salida.sum(axis=0, keepdims=True)
                d_oculto = (d_salida @ self.pesos_oculto_salida.T) * (
                    1.0 - oculto**2
                )
                grad_entrada = Xb.T @ d_oculto
                grad_sesgo_oculto = d_oculto.sum(axis=0, keepdims=True)

                self._v_entrada = momento * self._v_entrada - self.learning_rate * grad_entrada
                self._v_sesgo_oculto = (
                    momento * self._v_sesgo_oculto - self.learning_rate * grad_sesgo_oculto
                )
                self._v_salida = momento * self._v_salida - self.learning_rate * grad_salida
                self._v_sesgo_salida = (
                    momento * self._v_sesgo_salida - self.learning_rate * grad_sesgo_salida
                )

                self.pesos_entrada_oculto += self._v_entrada
                self.sesgo_oculto += self._v_sesgo_oculto
                self.pesos_oculto_salida += self._v_salida
                self.sesgo_salida += self._v_sesgo_salida

            historial["loss"].append(perdida_epoca / max(1, lotes))

            if validacion_x is not None and validacion_y is not None:
                pred_val = self.forward(validacion_x)
                val_loss = float(np.mean((pred_val - validacion_y) ** 2))
                historial["val_loss"].append(val_loss)
                if val_loss < mejor_val - 1e-9:
                    mejor_val = val_loss
                    mejor_pesos = {
                        "entrada": self.pesos_entrada_oculto.copy(),
                        "sesgo_oculto": self.sesgo_oculto.copy(),
                        "salida": self.pesos_oculto_salida.copy(),
                        "sesgo_salida": self.sesgo_salida.copy(),
                    }
                    sin_mejora = 0
                else:
                    sin_mejora += 1
                    if sin_mejora >= paciencia:
                        break

        if mejor_pesos is not None:
            self.pesos_entrada_oculto = mejor_pesos["entrada"]
            self.sesgo_oculto = mejor_pesos["sesgo_oculto"]
            self.pesos_oculto_salida = mejor_pesos["salida"]
            self.sesgo_salida = mejor_pesos["sesgo_salida"]

        return {
            "loss": historial["loss"],
            "val_loss": historial["val_loss"],
            "epocas_ejecutadas": len(historial["loss"]),
            "mejor_val_loss": None if mejor_val == float("inf") else mejor_val,
        }

    # ------------------------------------------------------------------
    # Predicción y evaluación
    # ------------------------------------------------------------------
    def predecir(self, X: np.ndarray) -> np.ndarray:
        return self.forward(X)

    def evaluar(self, X: np.ndarray, y: np.ndarray) -> dict[str, float]:
        pred = self.forward(X)
        y = np.asarray(y, dtype=float)
        mae = np.mean(np.abs(pred - y), axis=0)
        mse = np.mean((pred - y) ** 2, axis=0)
        return {
            "mae_tiempo": float(mae[0]),
            "mse_tiempo": float(mse[0]),
            "mae_combustible": float(mae[1]),
            "mse_combustible": float(mse[1]),
        }

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------
    def a_dict(self) -> dict:
        return {
            "n_entrada": self.n_entrada,
            "n_oculto": self.n_oculto,
            "n_salida": self.n_salida,
            "learning_rate": self.learning_rate,
            "semilla": self.semilla,
            "pesos_entrada_oculto": self.pesos_entrada_oculto.tolist(),
            "sesgo_oculto": self.sesgo_oculto.tolist(),
            "pesos_oculto_salida": self.pesos_oculto_salida.tolist(),
            "sesgo_salida": self.sesgo_salida.tolist(),
        }

    @classmethod
    def desde_dict(cls, datos: dict) -> "MLP":
        mlp = cls(
            n_entrada=int(datos["n_entrada"]),
            n_oculto=int(datos["n_oculto"]),
            n_salida=int(datos["n_salida"]),
            learning_rate=float(datos.get("learning_rate", 0.05)),
            semilla=int(datos.get("semilla", 42)),
        )
        mlp.pesos_entrada_oculto = np.asarray(datos["pesos_entrada_oculto"], dtype=float)
        mlp.sesgo_oculto = np.asarray(datos["sesgo_oculto"], dtype=float).reshape(1, -1)
        mlp.pesos_oculto_salida = np.asarray(datos["pesos_oculto_salida"], dtype=float)
        mlp.sesgo_salida = np.asarray(datos["sesgo_salida"], dtype=float).reshape(1, -1)
        return mlp

    def guardar(self, ruta: str | Path) -> Path:
        path = Path(ruta)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as archivo:
            json.dump(self.a_dict(), archivo, ensure_ascii=False)
        return path

    @classmethod
    def cargar(cls, ruta: str | Path) -> "MLP":
        with Path(ruta).open("r", encoding="utf-8") as archivo:
            return cls.desde_dict(json.load(archivo))
