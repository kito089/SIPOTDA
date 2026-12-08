"""Celda individual de la cuadrícula logística.

El desplazamiento ya no depende de un costo fijo: cada celda describe las
características del entorno (terreno, resistencia, congestión y obstáculo) que
el MLP utiliza para estimar tiempo y combustible.
"""

from __future__ import annotations

from dataclasses import dataclass


TERRENOS_VALIDOS = ("carretera", "normal", "dificil")

TIPOS_CELDA = {
    "normal",
    "inicio",
    "destino",
    "entrega",
    "estacion",
    "obstaculo",
}

# Resistencia sugerida por tipo de terreno (se usa como valor inicial al
# cambiar el terreno desde el editor; el usuario puede ajustarla).
RESISTENCIA_POR_TERRENO = {
    "carretera": 0.7,
    "normal": 1.0,
    "dificil": 1.5,
}


@dataclass
class Celda:
    """Una celda de la red logística.

    Atributos
    ---------
    terreno:
        ``carretera``, ``normal`` o ``dificil``.  Determina el color del mapa y
        el código numérico que recibe el MLP.
    factor_resistencia:
        Multiplicador de dificultad de la celda (positivo).  ``0.7`` para
        carretera, ``1.0`` para terreno normal y ``1.5`` para terreno difícil.
    congestion:
        Congestión simulada en el rango ``[0, 1]``.
    transitable:
        ``False`` para obstáculos.
    tipo / etiqueta:
        Metadatos que el escenario recalcula para dibujar la cuadrícula.
    """

    terreno: str = "normal"
    factor_resistencia: float = 1.0
    congestion: float = 0.0
    transitable: bool = True
    tipo: str = "normal"
    etiqueta: str = ""

    def __post_init__(self) -> None:
        self.terreno = str(self.terreno).strip().lower()
        if self.terreno not in TERRENOS_VALIDOS:
            raise ValueError(
                f"Tipo de terreno no válido: {self.terreno!r}. "
                f"Use uno de {TERRENOS_VALIDOS}."
            )
        self.factor_resistencia = float(self.factor_resistencia)
        if not (self.factor_resistencia > 0):
            raise ValueError("El factor de resistencia debe ser positivo")
        self.congestion = float(self.congestion)
        if not 0.0 <= self.congestion <= 1.0:
            raise ValueError("La congestión debe estar en el rango [0, 1]")
        self.transitable = bool(self.transitable)
        if self.tipo not in TIPOS_CELDA:
            raise ValueError(f"Tipo de celda no válido: {self.tipo!r}")
        self.etiqueta = str(self.etiqueta)

    def clonar(self) -> "Celda":
        return Celda(
            terreno=self.terreno,
            factor_resistencia=self.factor_resistencia,
            congestion=self.congestion,
            transitable=self.transitable,
            tipo=self.tipo,
            etiqueta=self.etiqueta,
        )

    def a_dict(self) -> dict:
        return {
            "terreno": self.terreno,
            "factor_resistencia": round(self.factor_resistencia, 6),
            "congestion": round(self.congestion, 6),
            "transitable": self.transitable,
            "tipo": self.tipo,
            "etiqueta": self.etiqueta,
        }

    @classmethod
    def desde_dict(cls, datos: dict) -> "Celda":
        if not isinstance(datos, dict):
            raise ValueError("La celda debe ser un objeto JSON")
        return cls(
            terreno=datos.get("terreno", "normal"),
            factor_resistencia=datos.get("factor_resistencia", 1.0),
            congestion=datos.get("congestion", 0.0),
            transitable=datos.get("transitable", True),
            tipo=datos.get("tipo", "normal"),
            etiqueta=datos.get("etiqueta", ""),
        )

    @classmethod
    def desde_legacy(cls, datos: dict) -> "Celda":
        """Convierte una celda del formato anterior (con ``costo`` fijo)."""
        costo = float(datos.get("costo", 1.0))
        if costo <= 0:
            raise ValueError(f"Costo heredado inválido: {costo!r}")
        if costo <= 0.8:
            terreno = "carretera"
        elif costo >= 1.5:
            terreno = "dificil"
        else:
            terreno = "normal"
        return cls(
            terreno=terreno,
            factor_resistencia=costo,
            congestion=0.0,
            transitable=datos.get("transitable", True),
            tipo=datos.get("tipo", "normal"),
            etiqueta=datos.get("etiqueta", ""),
        )

    @classmethod
    def desde_costo_legacy(cls, costo: float) -> "Celda":
        return cls.desde_legacy({"costo": costo})
