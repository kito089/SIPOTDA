"""FuelManager: administra la autonomía, las recargas y la trazabilidad del tanque.

Responsabilidades
-----------------
- Mantener el nivel de combustible del vehículo en litros.
- Garantizar que nunca se consume la reserva de seguridad.
- Registrar cada consumo y cada recarga con su nivel antes y después, para que
  la interfaz y los resultados puedan auditar el recorrido completo.
- Rechazar de forma explícita cualquier consumo que exceda la autonomía útil.

El consumo real de cada desplazamiento lo estima el MLP (o el modelo físico de
referencia); este módulo no estima consumos, solo los aplica y los audita.

Unidades: todos los niveles y consumos están en litros (L).
"""

from __future__ import annotations

from dataclasses import dataclass, field

TOLERANCIA = 1e-9


@dataclass
class EstadoCombustible:
    """Estado del tanque en un instante de la simulación."""

    nivel: float
    capacidad: float
    reserva: float

    def __post_init__(self) -> None:
        self.nivel = float(self.nivel)
        self.capacidad = float(self.capacidad)
        self.reserva = float(self.reserva)
        if self.capacidad <= 0:
            raise ValueError("La capacidad del tanque debe ser positiva")
        if self.reserva < 0:
            raise ValueError("La reserva de seguridad no puede ser negativa")
        if self.reserva > self.capacidad + TOLERANCIA:
            raise ValueError("La reserva no puede superar la capacidad del tanque")
        if self.nivel < 0:
            raise ValueError("El combustible no puede ser negativo")
        if self.nivel > self.capacidad + TOLERANCIA:
            raise ValueError(
                "El combustible inicial no puede superar la capacidad del tanque"
            )
        self.nivel = min(self.nivel, self.capacidad)

    @property
    def autonomia(self) -> float:
        """Combustible utilizable sin tocar la reserva de seguridad."""
        return max(0.0, self.nivel - self.reserva)

    @property
    def capacidad_util(self) -> float:
        """Consumo máximo admisible en un solo desplazamiento con el tanque lleno."""
        return max(0.0, self.capacidad - self.reserva)

    @property
    def porcentaje(self) -> float:
        return 100.0 * self.nivel / self.capacidad if self.capacidad else 0.0

    def a_dict(self) -> dict:
        return {
            "nivel": round(self.nivel, 6),
            "capacidad": round(self.capacidad, 6),
            "reserva": round(self.reserva, 6),
            "autonomia": round(self.autonomia, 6),
            "capacidad_util": round(self.capacidad_util, 6),
            "porcentaje": round(self.porcentaje, 2),
        }


@dataclass
class EventoCombustible:
    """Consumo o recarga registrado durante la planificación."""

    tipo: str  # "consumo" | "recarga"
    litros: float
    nivel_antes: float
    nivel_despues: float
    referencia: str = ""

    def a_dict(self) -> dict:
        return {
            "tipo": self.tipo,
            "litros": round(self.litros, 6),
            "nivel_antes": round(self.nivel_antes, 6),
            "nivel_despues": round(self.nivel_despues, 6),
            "referencia": self.referencia,
        }


@dataclass
class FuelManager:
    """Gestiona el combustible disponible durante una planificación."""

    capacidad_tanque: float
    reserva_seguridad: float
    combustible_inicial: float
    state: EstadoCombustible = field(init=False)
    recargas: int = field(init=False, default=0)
    consumido_total: float = field(init=False, default=0.0)
    historial: list[EventoCombustible] = field(init=False, default_factory=list)

    def __post_init__(self) -> None:
        if self.capacidad_tanque <= 0:
            raise ValueError("La capacidad del tanque debe ser positiva")
        self.capacidad = float(self.capacidad_tanque)
        self.reserva = float(self.reserva_seguridad)
        self._inicial = min(float(self.combustible_inicial), self.capacidad)
        self.state = EstadoCombustible(
            nivel=self._inicial,
            capacidad=self.capacidad,
            reserva=self.reserva,
        )

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    @property
    def nivel(self) -> float:
        return self.state.nivel

    @property
    def autonomia(self) -> float:
        return self.state.autonomia

    @property
    def capacidad_util(self) -> float:
        return self.state.capacidad_util

    @property
    def nivel_inicial(self) -> float:
        """Nivel con el que comenzó la planificación (antes de cualquier evento)."""
        return self._inicial

    def puede_completar(self, litros: float) -> bool:
        """True si el desplazamiento cabe en la autonomía sin tocar la reserva."""
        return float(litros) <= self.autonomia + TOLERANCIA

    def necesita_recarga(self, litros: float = 0.0) -> bool:
        return not self.puede_completar(litros)

    # ------------------------------------------------------------------
    # Operaciones
    # ------------------------------------------------------------------
    def consumir(self, litros: float, referencia: str = "") -> float:
        """Consume combustible del tanque y lo registra.

        Es deliberadamente estricto: si el consumo solicitado supera la
        autonomía útil se lanza ``ValueError`` en lugar de recortarlo en
        silencio, porque un recorte silencioso haría que el consumo total del
        plan no coincidiera con la suma de sus tramos.
        """
        litros = float(litros)
        if litros < 0:
            raise ValueError("El consumo de combustible no puede ser negativo")
        if litros == 0.0:
            return 0.0
        if not self.puede_completar(litros):
            raise ValueError(
                f"Consumo de {litros:.6f} L superior a la autonomía útil de "
                f"{self.autonomia:.6f} L (nivel {self.nivel:.6f} L, reserva "
                f"{self.reserva:.6f} L)."
            )
        antes = self.nivel
        self.state.nivel = max(self.reserva, antes - litros)
        self.consumido_total += litros
        self.historial.append(
            EventoCombustible(
                tipo="consumo",
                litros=litros,
                nivel_antes=antes,
                nivel_despues=self.state.nivel,
                referencia=referencia,
            )
        )
        return litros

    def recargar(self, referencia: str = "") -> float:
        """Llena el tanque hasta la capacidad y devuelve los litros añadidos.

        Estrategia única del sistema: recarga completa. Así nunca se supera la
        capacidad y el vehículo siempre tiene el máximo de autonomía para
        continuar. Una recarga sin litros añadidos no cuenta como visita.
        """
        antes = self.nivel
        self.state.nivel = self.capacidad
        agregado = self.state.nivel - antes
        if agregado > TOLERANCIA:
            self.recargas += 1
            self.historial.append(
                EventoCombustible(
                    tipo="recarga",
                    litros=agregado,
                    nivel_antes=antes,
                    nivel_despues=self.state.nivel,
                    referencia=referencia,
                )
            )
        return max(0.0, agregado)

    def estado(self) -> dict:
        return {
            **self.state.a_dict(),
            "combustible_inicial": round(float(self.nivel_inicial), 6),
            "recargas": self.recargas,
            "consumido_total": round(self.consumido_total, 6),
            "eventos": [evento.a_dict() for evento in self.historial],
        }
