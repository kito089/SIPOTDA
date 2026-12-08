"""Modelo físico simplificado usado como referencia del MLP.

Reglas documentadas (unidades del sistema):

- La cuadrícula es de 12x12 y cada celda recorrida equivale a 1 km.
- ``tiempo_base`` = ``60 / velocidad`` minutos por km.
- ``combustible_base`` = ``0.06 L/km`` ajustado por la velocidad: a menor
  velocidad el vehículo consume algo más por km.
- La resistencia del terreno multiplica ambos consumos.
- La congestión incrementa tiempo y combustible.
- La carga transportada (``carga / capacidad``) incrementa ambos consumos.

Estas fórmulas son deterministas y no incluyen ruido.  El generador de
dataset añade un ruido multiplicativo pequeño para que el MLP aprenda una
relación realista sin memorizar exactamente la fórmula.
"""

from __future__ import annotations

TERRENO_CODIGO = {"carretera": 0.0, "normal": 0.5, "dificil": 1.0}
TERRENO_NOMBRE = {valor: clave for clave, valor in TERRENO_CODIGO.items()}

VELOCIDAD_REFERENCIA = 40.0
CONSUMO_BASE_L_POR_KM = 0.06


def codigo_terreno(terreno: str | float | int) -> float:
    """Convierte un nombre de terreno o un código numérico a su código."""
    if isinstance(terreno, (int, float)):
        return float(terreno)
    return TERRENO_CODIGO.get(str(terreno).strip().lower(), TERRENO_CODIGO["normal"])


def nombre_terreno(codigo: float) -> str:
    """Devuelve el nombre del terreno más cercano a un código numérico."""
    return min(TERRENO_CODIGO, key=lambda nombre: abs(TERRENO_CODIGO[nombre] - codigo))


def estimar_tramo(
    distancia: float,
    terreno: str | float,
    factor_resistencia: float,
    congestion: float,
    velocidad_promedio: float,
    carga_actual: float,
    capacidad_carga: float,
) -> tuple[float, float]:
    """Estima ``(tiempo_min, combustible_L)`` para un tramo.

    Todos los valores de entrada se sanean para que la salida sea siempre
    finita y positiva cuando la distancia es positiva.
    """
    distancia = max(0.0, float(distancia))
    if distancia == 0.0:
        return 0.0, 0.0

    velocidad = min(120.0, max(5.0, float(velocidad_promedio)))
    capacidad = max(1e-6, float(capacidad_carga))
    carga = min(max(0.0, float(carga_actual)), capacidad)
    factor_carga = carga / capacidad
    resistencia = max(0.1, float(factor_resistencia))
    congestion = min(1.0, max(0.0, float(congestion)))
    codigo = codigo_terreno(terreno)

    # El terreno modula ligeramente la resistencia efectiva; se mantiene
    # pequeño para que el factor de resistencia siga siendo el factor
    # dominante y ambas variables aporten información al MLP.
    resistencia_efectiva = resistencia * (1.0 + 0.05 * codigo)

    minutos_por_km = 60.0 / velocidad
    litros_por_km = CONSUMO_BASE_L_POR_KM * (
        1.0 + 0.15 * (VELOCIDAD_REFERENCIA - velocidad) / VELOCIDAD_REFERENCIA
    )
    litros_por_km = max(0.01, litros_por_km)

    tiempo = (
        distancia
        * minutos_por_km
        * resistencia_efectiva
        * (1.0 + 0.60 * congestion)
        * (1.0 + 0.25 * factor_carga)
    )
    combustible = (
        distancia
        * litros_por_km
        * resistencia_efectiva
        * (1.0 + 0.50 * congestion)
        * (1.0 + 0.55 * factor_carga)
    )
    return tiempo, combustible
