"""Entrenamiento, persistencia y carga del modelo MLP logístico.

El archivo guardado contiene, en un único JSON:

- la arquitectura y los pesos del MLP;
- el normalizador de entradas y el de salidas;
- el esquema de características;
- las métricas de validación y prueba;
- metadatos de reproducibilidad (semilla, fecha, muestras).

Así el modelo puede cargarse para planificar sin volver a entrenar y sin
depender de los datos originales.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Callable

import numpy as np

from configuracion.parametros import combinar_parametros
from experimentos.datos_mlp import dividir_dataset, generar_dataset
from modelos.mlp import MLP
from modelos.preprocesamiento import (
    ESQUEMA_FEATURES,
    ESQUEMA_SALIDAS,
    Normalizador,
    construir_vector,
)

RAIZ = Path(__file__).resolve().parent.parent
RUTA_MODELO = RAIZ / "resultados" / "modelo_mlp.json"

# Estados que la interfaz muestra al usuario.
ESTADO_NO_DISPONIBLE = "no_disponible"
ESTADO_NO_CARGADO = "no_cargado"
ESTADO_CARGADO = "cargado"
ESTADO_ENTRENANDO = "entrenando"
ESTADO_TERMINADO = "terminado"
ESTADO_ERROR = "error"

ETIQUETAS_ESTADO = {
    ESTADO_NO_DISPONIBLE: "MLP no disponible",
    ESTADO_NO_CARGADO: "MLP disponible, no cargado",
    ESTADO_CARGADO: "MLP cargado",
    ESTADO_ENTRENANDO: "MLP entrenándose...",
    ESTADO_TERMINADO: "MLP entrenado y guardado",
    ESTADO_ERROR: "Error del MLP",
}


class ModeloMLP:
    """MLP entrenado junto con sus normalizadores y métricas."""

    def __init__(
        self,
        mlp: MLP,
        normalizador_x: Normalizador,
        normalizador_y: Normalizador,
        metricas: dict,
        historial: dict | None = None,
        fecha: str | None = None,
        semilla: int = 42,
        transformacion_salida: str = "log1p",
    ) -> None:
        self.mlp = mlp
        self.normalizador_x = normalizador_x
        self.normalizador_y = normalizador_y
        self.metricas = dict(metricas)
        self.historial = dict(historial or {})
        self.fecha = fecha or datetime.now().isoformat(timespec="seconds")
        self.semilla = int(semilla)
        self.transformacion_salida = str(transformacion_salida)

    # ------------------------------------------------------------------
    # Transformación de las salidas
    # ------------------------------------------------------------------
    def _transformar_salidas(self, y: np.ndarray) -> np.ndarray:
        y = np.asarray(y, dtype=float)
        if self.transformacion_salida == "log1p":
            return np.log1p(np.clip(y, 0.0, None))
        return y

    def _invertir_salidas(self, y: np.ndarray) -> np.ndarray:
        y = np.asarray(y, dtype=float)
        if self.transformacion_salida == "log1p":
            return np.expm1(np.clip(y, 0.0, 50.0))
        return y

    # ------------------------------------------------------------------
    # Predicción
    # ------------------------------------------------------------------
    def predecir_caracteristicas(self, X: np.ndarray) -> np.ndarray:
        """Predice sobre una matriz de características sin normalizar."""
        X = np.atleast_2d(np.asarray(X, dtype=float))
        if X.shape[1] != len(ESQUEMA_FEATURES):
            raise ValueError(
                f"Se esperaban {len(ESQUEMA_FEATURES)} características y llegaron "
                f"{X.shape[1]}."
            )
        normalizado = self.normalizador_x.transformar(X)
        predicho = self.mlp.predecir(normalizado)
        return self._invertir_salidas(self.normalizador_y.invertir(predicho))

    def predecir_tramo(
        self,
        distancia: float,
        terreno: str | float,
        factor_resistencia: float,
        congestion: float,
        velocidad_promedio: float,
        carga_actual: float,
        capacidad_carga: float,
    ) -> tuple[float, float]:
        """Estima ``(tiempo_min, combustible_L)`` para un tramo concreto."""
        vector = construir_vector(
            distancia=distancia,
            terreno=terreno,
            factor_resistencia=factor_resistencia,
            congestion=congestion,
            velocidad_promedio=velocidad_promedio,
            carga_actual=carga_actual,
            capacidad_carga=capacidad_carga,
        )
        prediccion = self.predecir_caracteristicas([vector])[0]
        tiempo = max(0.0, float(prediccion[0]))
        combustible = max(0.0, float(prediccion[1]))
        return tiempo, combustible

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------
    def a_dict(self) -> dict:
        return {
            "version": 1,
            "fecha": self.fecha,
            "semilla": self.semilla,
            "esquema_features": list(ESQUEMA_FEATURES),
            "esquema_salidas": list(ESQUEMA_SALIDAS),
            "mlp": self.mlp.a_dict(),
            "normalizador_x": self.normalizador_x.a_dict(),
            "normalizador_y": self.normalizador_y.a_dict(),
            "metricas": self.metricas,
            "historial": self.historial,
            "transformacion_salida": self.transformacion_salida,
        }

    @classmethod
    def desde_dict(cls, datos: dict) -> "ModeloMLP":
        esquema = tuple(datos.get("esquema_features", ()))
        if esquema and esquema != ESQUEMA_FEATURES:
            raise ValueError(
                "El modelo guardado usa un esquema de características distinto; "
                "vuelva a entrenarlo."
            )
        return cls(
            mlp=MLP.desde_dict(datos["mlp"]),
            normalizador_x=Normalizador.desde_dict(datos["normalizador_x"]),
            normalizador_y=Normalizador.desde_dict(datos["normalizador_y"]),
            metricas=datos.get("metricas", {}),
            historial=datos.get("historial", {}),
            fecha=datos.get("fecha"),
            semilla=int(datos.get("semilla", 42)),
            transformacion_salida=datos.get("transformacion_salida", "lineal"),
        )

    def guardar(self, ruta: str | Path | None = None) -> Path:
        path = Path(ruta or RUTA_MODELO)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as archivo:
            json.dump(self.a_dict(), archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")
        return path

    @classmethod
    def cargar(cls, ruta: str | Path | None = None) -> "ModeloMLP":
        path = Path(ruta or RUTA_MODELO)
        with path.open("r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        return cls.desde_dict(datos)


def estado_modelo(ruta: str | Path | None = None) -> dict:
    """Inspecciona el modelo en disco y devuelve su estado y métricas."""
    path = Path(ruta or RUTA_MODELO)
    if not path.exists():
        return {
            "estado": ESTADO_NO_CARGADO,
            "etiqueta": ETIQUETAS_ESTADO[ESTADO_NO_CARGADO],
            "metricas": {},
            "fecha": None,
            "ruta": str(path),
        }
    try:
        modelo = ModeloMLP.cargar(path)
    except Exception as exc:  # archivo corrupto o incompatible
        return {
            "estado": ESTADO_ERROR,
            "etiqueta": f"{ETIQUETAS_ESTADO[ESTADO_ERROR]}: {exc}",
            "metricas": {},
            "fecha": None,
            "ruta": str(path),
        }
    return {
        "estado": ESTADO_CARGADO,
        "etiqueta": ETIQUETAS_ESTADO[ESTADO_CARGADO],
        "metricas": modelo.metricas,
        "fecha": modelo.fecha,
        "ruta": str(path),
    }


def entrenar_modelo(
    parametros: dict | None = None,
    ruta: str | Path | None = None,
    al_estado: Callable[[str, str], None] | None = None,
) -> ModeloMLP:
    """Genera el dataset, entrena, evalúa y guarda el modelo.

    ``al_estado(estado, detalle)`` permite a la interfaz mostrar el avance sin
    acoplarse a Tkinter.
    """
    config = combinar_parametros(parametros or {})
    mlp_cfg = config["mlp"]

    def notificar(estado: str, detalle: str = "") -> None:
        if al_estado is not None:
            al_estado(estado, detalle)

    try:
        notificar(ESTADO_ENTRENANDO, "Generando dataset sintético...")
        semilla = int(mlp_cfg["semilla"])
        X, y = generar_dataset(muestras=int(mlp_cfg["muestras"]), semilla=semilla)
        Xtr, Xva, Xte, ytr, yva, yte = dividir_dataset(X, y, semilla=semilla)

        notificar(ESTADO_ENTRENANDO, "Ajustando normalizadores y entrenando...")
        normalizador_x = Normalizador.ajustar(Xtr)
        ytr_log = np.log1p(np.clip(ytr, 0.0, None))
        yva_log = np.log1p(np.clip(yva, 0.0, None))
        normalizador_y = Normalizador.ajustar(ytr_log)
        mlp = MLP(
            n_entrada=len(ESQUEMA_FEATURES),
            n_oculto=int(mlp_cfg["n_oculto"]),
            n_salida=len(ESQUEMA_SALIDAS),
            learning_rate=float(mlp_cfg["learning_rate"]),
            semilla=semilla,
        )
        historial = mlp.entrenar(
            normalizador_x.transformar(Xtr),
            normalizador_y.transformar(ytr_log),
            epocas=int(mlp_cfg["epocas"]),
            lote_tamanio=int(mlp_cfg["lote_tamanio"]),
            validacion_x=normalizador_x.transformar(Xva),
            validacion_y=normalizador_y.transformar(yva_log),
        )

        notificar(ESTADO_ENTRENANDO, "Evaluando con el conjunto de prueba...")
        modelo = ModeloMLP(
            mlp=mlp,
            normalizador_x=normalizador_x,
            normalizador_y=normalizador_y,
            metricas={},
            historial=historial,
            semilla=semilla,
            transformacion_salida="log1p",
        )
        metricas_validacion = _evaluar_normalizado(modelo, Xva, yva)
        metricas_prueba = _evaluar_normalizado(modelo, Xte, yte)
        modelo.metricas = {
            "validacion": metricas_validacion,
            "prueba": metricas_prueba,
            "muestras": {
                "total": int(X.shape[0]),
                "entrenamiento": int(Xtr.shape[0]),
                "validacion": int(Xva.shape[0]),
                "prueba": int(Xte.shape[0]),
            },
            "epocas_ejecutadas": int(historial.get("epocas_ejecutadas", 0)),
            "semilla": semilla,
        }
        modelo.guardar(ruta)
        notificar(ESTADO_TERMINADO, "Modelo guardado correctamente.")
        return modelo
    except Exception as exc:  # se propaga para que la interfaz muestre el error
        notificar(ESTADO_ERROR, str(exc))
        raise


def _evaluar_normalizado(
    modelo: ModeloMLP, X: np.ndarray, y: np.ndarray
) -> dict[str, float]:
    """MAE y MSE por salida, calculados en unidades reales."""
    prediccion = modelo.predecir_caracteristicas(X)
    y = np.asarray(y, dtype=float)
    mae = np.mean(np.abs(prediccion - y), axis=0)
    mse = np.mean((prediccion - y) ** 2, axis=0)
    return {
        "mae_tiempo": float(mae[0]),
        "mse_tiempo": float(mse[0]),
        "mae_combustible": float(mae[1]),
        "mse_combustible": float(mse[1]),
    }


def cargar_modelo(ruta: str | Path | None = None) -> ModeloMLP:
    return ModeloMLP.cargar(ruta)
