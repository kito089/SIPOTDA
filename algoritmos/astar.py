"""Algoritmo A* sobre la cuadrícula logística.

Se conserva ``f(n) = g(n) + h(n)``.  ``g`` es el costo real acumulado y ``h``
una heurística geométrica admisible (Manhattan multiplicada por el menor costo
de paso posible).  El movimiento es exclusivamente ortogonal: no se generan
diagonales.

El costo de paso puede ser la resistencia de la celda (búsqueda simple) o una
función basada en las estimaciones del MLP.  En ambos casos A* devuelve el
camino de menor costo para la función recibida.
"""

from __future__ import annotations

import heapq
import itertools
from typing import Callable

from algoritmos.comun import ResultadoBusqueda
from modelos.escenario import Escenario

FuncionCosto = Callable[[int, int], float]
FuncionHeuristica = Callable[[tuple[int, int], tuple[int, int]], float]


def buscar_ruta(
    escenario: Escenario,
    inicio: tuple[int, int],
    objetivo: tuple[int, int],
    evitar: set[tuple[int, int]] | None = None,
    max_pasos: int | None = None,
    costo_paso: FuncionCosto | None = None,
    heuristica: FuncionHeuristica | None = None,
    nombre: str = "A*",
) -> ResultadoBusqueda:
    """Busca el camino de costo mínimo entre dos celdas.

    ``costo_paso(fila, columna)`` debe devolver un costo no negativo de entrar
    en esa celda.  ``heuristica(posicion, objetivo)`` debe ser admisible para
    ese costo.  Si no se proporcionan, se usa la resistencia de la celda y la
    heurística geométrica del escenario.
    """
    evitar = set(evitar or ())
    if costo_paso is None:
        costo_paso = lambda fila, columna: escenario.costo_celda(fila, columna)
    if heuristica is None:
        heuristica = lambda posicion, fin: escenario.heuristica(posicion, fin)

    if not escenario.dentro(*inicio) or not escenario.dentro(*objetivo):
        return ResultadoBusqueda(
            False, mensaje="Coordenada fuera de la cuadrícula", algoritmo=nombre
        )
    if not escenario.es_transitable(*inicio, evitar) or not escenario.es_transitable(
        *objetivo, evitar
    ):
        return ResultadoBusqueda(
            False, mensaje="Inicio u objetivo no transitable", algoritmo=nombre
        )
    if inicio == objetivo:
        return ResultadoBusqueda(
            True, camino=[inicio], costo=0.0, pasos=0, algoritmo=nombre
        )

    contador = itertools.count()
    frontera: list[tuple[float, float, int, tuple[int, int]]] = [
        (heuristica(inicio, objetivo), 0.0, next(contador), inicio)
    ]
    mejor_g: dict[tuple[int, int], float] = {inicio: 0.0}
    padre: dict[tuple[int, int], tuple[int, int] | None] = {inicio: None}
    profundidad: dict[tuple[int, int], int] = {inicio: 0}
    cerrados: set[tuple[int, int]] = set()
    nodos_expandidos = 0
    nodos_generados = 1

    def reconstruir(nodo: tuple[int, int]) -> list[tuple[int, int]]:
        camino = [nodo]
        while padre[camino[-1]] is not None:
            camino.append(padre[camino[-1]])  # type: ignore[arg-type]
        camino.reverse()
        return camino

    while frontera:
        _, g, _, actual = heapq.heappop(frontera)
        if actual in cerrados:
            continue
        if g > mejor_g.get(actual, float("inf")) + 1e-12:
            continue
        cerrados.add(actual)
        nodos_expandidos += 1

        if actual == objetivo:
            camino = reconstruir(actual)
            return ResultadoBusqueda(
                exito=True,
                camino=camino,
                costo=g,
                pasos=max(0, len(camino) - 1),
                nodos_expandidos=nodos_expandidos,
                nodos_generados=nodos_generados,
                iteraciones=nodos_expandidos,
                mensaje="Ruta óptima encontrada",
                algoritmo=nombre,
            )

        if max_pasos is not None and profundidad[actual] >= max_pasos:
            continue

        for df, dc in escenario.direcciones():
            nf, nc = actual[0] + df, actual[1] + dc
            if not escenario.es_transitable(nf, nc, evitar):
                continue
            vecino = (nf, nc)
            nuevo_g = g + max(0.0, float(costo_paso(nf, nc)))
            if nuevo_g + 1e-12 < mejor_g.get(vecino, float("inf")):
                mejor_g[vecino] = nuevo_g
                padre[vecino] = actual
                profundidad[vecino] = profundidad[actual] + 1
                heapq.heappush(
                    frontera,
                    (nuevo_g + heuristica(vecino, objetivo), nuevo_g, next(contador), vecino),
                )
                nodos_generados += 1

    return ResultadoBusqueda(
        exito=False,
        nodos_expandidos=nodos_expandidos,
        nodos_generados=nodos_generados,
        iteraciones=nodos_expandidos,
        mensaje="No existe una ruta transitable",
        algoritmo=nombre,
    )
