"""Modelos de datos compartidos por todos los módulos del sistema.

La representación central es :class:`Escenario`, utilizada por los algoritmos,
la interfaz gráfica y los módulos de persistencia.  Ninguno de estos modelos
depende de Tkinter ni de matplotlib.
"""

from .celda import Celda
from .entrega import Entrega
from .escenario import Escenario
from .fuel_manager import EstadoCombustible, FuelManager
from .mlp import MLP
from .preprocesamiento import ESQUEMA_FEATURES, Normalizador
from .resultados import ResultadoEjecucion
from .solucion import Solucion, Tramo

__all__ = [
    "Celda",
    "Entrega",
    "Escenario",
    "EstadoCombustible",
    "FuelManager",
    "MLP",
    "ESQUEMA_FEATURES",
    "Normalizador",
    "Solucion",
    "Tramo",
    "ResultadoEjecucion",
]
