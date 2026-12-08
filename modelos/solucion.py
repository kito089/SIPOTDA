"""Solución logística compartida por los algoritmos."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any


PENALIZACION_BASE = 1_000_000.0


@dataclass
class Tramo:
    """Tramo entre dos puntos obligatorios de la ruta.

    ``nivel_antes`` y ``nivel_despues`` documentan el tanque antes y después de
    consumir el tramo. ``recarga_litros`` indica los litros añadidos al llegar
    a una estación (0 si no hubo recarga). El nivel tras la recarga es
    ``nivel_despues + recarga_litros``.
    """

    origen_nombre: str
    destino_nombre: str
    origen: tuple[int, int]
    destino: tuple[int, int]
    camino: list[tuple[int, int]]
    pasos: int
    tiempo: float = 0.0
    combustible: float = 0.0
    recarga: bool = False
    algoritmo: str = ""
    carga: float = 0.0
    nivel_antes: float = 0.0
    nivel_despues: float = 0.0
    recarga_litros: float = 0.0

    @property
    def longitud(self) -> int:
        return len(self.camino)

    @property
    def nivel_tras_recarga(self) -> float:
        return self.nivel_despues + self.recarga_litros

    def a_dict(self) -> dict:
        return {
            "origen_nombre": self.origen_nombre,
            "destino_nombre": self.destino_nombre,
            "origen": list(self.origen),
            "destino": list(self.destino),
            "camino": [list(p) for p in self.camino],
            "pasos": self.pasos,
            "tiempo": round(self.tiempo, 6),
            "combustible": round(self.combustible, 6),
            "recarga": self.recarga,
            "algoritmo": self.algoritmo,
            "carga": round(self.carga, 6),
            "nivel_antes": round(self.nivel_antes, 6),
            "nivel_despues": round(self.nivel_despues, 6),
            "recarga_litros": round(self.recarga_litros, 6),
        }

    @classmethod
    def desde_dict(cls, datos: dict) -> "Tramo":
        return cls(
            origen_nombre=datos.get("origen_nombre", ""),
            destino_nombre=datos.get("destino_nombre", ""),
            origen=tuple(datos.get("origen", (0, 0))),
            destino=tuple(datos.get("destino", (0, 0))),
            camino=[tuple(p) for p in datos.get("camino", [])],
            pasos=int(datos.get("pasos", 0)),
            tiempo=float(datos.get("tiempo", 0.0)),
            combustible=float(datos.get("combustible", 0.0)),
            recarga=bool(datos.get("recarga", False)),
            algoritmo=datos.get("algoritmo", ""),
            carga=float(datos.get("carga", 0.0)),
            nivel_antes=float(datos.get("nivel_antes", 0.0)),
            nivel_despues=float(datos.get("nivel_despues", 0.0)),
            recarga_litros=float(datos.get("recarga_litros", 0.0)),
        )


@dataclass
class Solucion:
    """Secuencia de entregas y rutas asociadas.

    ``costo_total`` es la función objetivo combinada
    ``λ·(T/Tref) + (1-λ)·(F/Fref)``; ``costo_objetivo`` añade la penalización
    cuando la solución incumple restricciones.
    """

    orden_entregas: list[int] = field(default_factory=list)
    rutas: list[Tramo] = field(default_factory=list)
    costo_total: float = 0.0
    pasos: int = 0
    tiempo_consumido: float = 0.0
    combustible_consumido: float = 0.0
    combustible_restante: float = 0.0
    combustible_inicial: float = 0.0
    capacidad_tanque: float = 0.0
    reserva_seguridad: float = 0.0
    autonomia_inicial: float = 0.0
    recargas: int = 0
    carga_inicial: float = 0.0
    valida: bool = False
    violaciones: list[str] = field(default_factory=list)
    penalizacion: float = 0.0
    detalle: dict[str, Any] = field(default_factory=dict)

    @property
    def longitud_ruta(self) -> int:
        """Número de pasos de la ruta completa (incluye puntos repetidos)."""
        return sum(tramo.pasos for tramo in self.rutas)

    @property
    def costo_objetivo(self) -> float:
        """Valor minimizado por el algoritmo genético."""
        return self.costo_total + self.penalizacion

    @property
    def ruta_coordenadas(self) -> list[tuple[int, int]]:
        """Ruta completa concatenando los tramos sin repetir uniones."""
        resultado: list[tuple[int, int]] = []
        for tramo in self.rutas:
            if resultado and tramo.camino and resultado[-1] == tramo.camino[0]:
                resultado.extend(tramo.camino[1:])
            else:
                resultado.extend(tramo.camino)
        return resultado

    def marcar_invalida(
        self, motivo: str, penalizacion: float = PENALIZACION_BASE
    ) -> None:
        self.valida = False
        if motivo not in self.violaciones:
            self.violaciones.append(motivo)
        self.penalizacion = max(self.penalizacion, penalizacion)

    def clonar(self) -> "Solucion":
        return Solucion(
            orden_entregas=list(self.orden_entregas),
            rutas=[
                Tramo(
                    origen_nombre=t.origen_nombre,
                    destino_nombre=t.destino_nombre,
                    origen=t.origen,
                    destino=t.destino,
                    camino=list(t.camino),
                    pasos=t.pasos,
                    tiempo=t.tiempo,
                    combustible=t.combustible,
                    recarga=t.recarga,
                    algoritmo=t.algoritmo,
                    carga=t.carga,
                    nivel_antes=t.nivel_antes,
                    nivel_despues=t.nivel_despues,
                    recarga_litros=t.recarga_litros,
                )
                for t in self.rutas
            ],
            costo_total=self.costo_total,
            pasos=self.pasos,
            tiempo_consumido=self.tiempo_consumido,
            combustible_consumido=self.combustible_consumido,
            combustible_restante=self.combustible_restante,
            combustible_inicial=self.combustible_inicial,
            capacidad_tanque=self.capacidad_tanque,
            reserva_seguridad=self.reserva_seguridad,
            autonomia_inicial=self.autonomia_inicial,
            recargas=self.recargas,
            carga_inicial=self.carga_inicial,
            valida=self.valida,
            violaciones=list(self.violaciones),
            penalizacion=self.penalizacion,
            detalle=copy.deepcopy(self.detalle),
        )

    def a_dict(self) -> dict:
        return {
            "orden_entregas": list(self.orden_entregas),
            "rutas": [t.a_dict() for t in self.rutas],
            "costo_total": round(self.costo_total, 6),
            "costo_objetivo": round(self.costo_objetivo, 6),
            "pasos": self.pasos,
            "longitud_ruta": self.longitud_ruta,
            "tiempo_consumido": round(self.tiempo_consumido, 6),
            "combustible_consumido": round(self.combustible_consumido, 6),
            "combustible_restante": round(self.combustible_restante, 6),
            "combustible_inicial": round(self.combustible_inicial, 6),
            "capacidad_tanque": round(self.capacidad_tanque, 6),
            "reserva_seguridad": round(self.reserva_seguridad, 6),
            "autonomia_inicial": round(self.autonomia_inicial, 6),
            "recargas": self.recargas,
            "carga_inicial": round(self.carga_inicial, 6),
            "valida": self.valida,
            "violaciones": list(self.violaciones),
            "penalizacion": round(self.penalizacion, 6),
            "detalle": self.detalle,
        }

    @classmethod
    def desde_dict(cls, datos: dict) -> "Solucion":
        return cls(
            orden_entregas=list(datos.get("orden_entregas", [])),
            rutas=[Tramo.desde_dict(t) for t in datos.get("rutas", [])],
            costo_total=float(datos.get("costo_total", 0.0)),
            pasos=int(datos.get("pasos", 0)),
            tiempo_consumido=float(datos.get("tiempo_consumido", 0.0)),
            combustible_consumido=float(datos.get("combustible_consumido", 0.0)),
            combustible_restante=float(datos.get("combustible_restante", 0.0)),
            combustible_inicial=float(datos.get("combustible_inicial", 0.0)),
            capacidad_tanque=float(datos.get("capacidad_tanque", 0.0)),
            reserva_seguridad=float(datos.get("reserva_seguridad", 0.0)),
            autonomia_inicial=float(datos.get("autonomia_inicial", 0.0)),
            recargas=int(datos.get("recargas", 0)),
            carga_inicial=float(datos.get("carga_inicial", 0.0)),
            valida=bool(datos.get("valida", False)),
            violaciones=list(datos.get("violaciones", [])),
            penalizacion=float(datos.get("penalizacion", 0.0)),
            detalle=dict(datos.get("detalle", {})),
        )
