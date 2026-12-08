"""Utilidades compartidas por A*, el algoritmo genético y la integración.

Aquí viven la evaluación de soluciones, la planificación de rutas entre puntos
obligatorios, la administración del combustible y la construcción del formato
común :class:`Solucion`.  Todos los algoritmos usan exactamente las mismas
reglas para que sus resultados sean comparables.

El costo de un desplazamiento se obtiene con el MLP (o con el modelo físico de
referencia cuando no hay MLP) y se normaliza antes de combinarlo:

``costo = λ · tiempo / tiempo_referencia + (1 - λ) · combustible / combustible_referencia``
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Callable, Iterable

from configuracion.parametros import combinar_parametros
from modelos.escenario import Escenario
from modelos.fisica import estimar_tramo
from modelos.fuel_manager import FuelManager
from modelos.solucion import PENALIZACION_BASE, Solucion, Tramo


@dataclass
class ResultadoBusqueda:
    """Resultado interno de la búsqueda de un tramo (A*)."""

    exito: bool
    camino: list[tuple[int, int]] = field(default_factory=list)
    costo: float = float("inf")
    pasos: int = 0
    nodos_expandidos: int = 0
    nodos_generados: int = 0
    iteraciones: int = 0
    mensaje: str = ""
    algoritmo: str = ""

    def a_dict(self) -> dict:
        return {
            "exito": self.exito,
            "costo": None if self.costo == float("inf") else round(self.costo, 6),
            "pasos": self.pasos,
            "nodos_expandidos": self.nodos_expandidos,
            "nodos_generados": self.nodos_generados,
            "iteraciones": self.iteraciones,
            "mensaje": self.mensaje,
            "algoritmo": self.algoritmo,
        }


# ----------------------------------------------------------------------
# Utilidades de órdenes
# ----------------------------------------------------------------------
def normalizar_orden(escenario: Escenario, orden: Iterable[int] | None) -> list[int]:
    """Devuelve una permutación válida de todos los ids de entrega."""
    ids = [e.id for e in escenario.entregas]
    if orden is None:
        return ids
    orden = [int(x) for x in orden]
    if len(orden) != len(ids) or set(orden) != set(ids):
        raise ValueError(
            "El orden de entregas debe ser una permutación exacta de los ids "
            f"{ids}; se recibió {orden}."
        )
    return orden


def orden_aleatorio(rng: random.Random, escenario: Escenario) -> list[int]:
    ids = [e.id for e in escenario.entregas]
    rng.shuffle(ids)
    return ids


def orden_vecino_mas_cercano(
    escenario: Escenario, posicion_inicial: tuple[int, int] | None = None
) -> list[int]:
    """Heurística constructiva basada en distancia Manhattan."""
    pendientes = {e.id: e for e in escenario.entregas}
    posicion = posicion_inicial or escenario.inicio
    orden: list[int] = []
    while pendientes:
        siguiente = min(
            pendientes.values(),
            key=lambda e: (escenario.distancia_manhattan(posicion, e.posicion), e.id),
        )
        orden.append(siguiente.id)
        posicion = siguiente.posicion
        del pendientes[siguiente.id]
    return orden


def generar_vecino_intercambio(
    orden: list[int], rng: random.Random
) -> tuple[list[int], tuple[int, int] | None]:
    """Intercambia dos posiciones distintas (vecindad de búsqueda local)."""
    if len(orden) < 2:
        return list(orden), None
    i, j = rng.sample(range(len(orden)), 2)
    vecino = list(orden)
    vecino[i], vecino[j] = vecino[j], vecino[i]
    return vecino, (i, j)


# ----------------------------------------------------------------------
# Planificador de rutas
# ----------------------------------------------------------------------
class PlanificadorRutas:
    """Planifica y evalúa rutas con A* + MLP + FuelManager.

    - A* calcula el camino de menor costo entre dos puntos obligatorios.
    - El MLP estima tiempo y combustible por paso; si no hay MLP se usa el
      modelo físico documentado.
    - FuelManager controla el tanque, la reserva y las recargas.
    - La caché de tramos se indexa por ``(origen, destino, carga)`` para no
      mezclar estimaciones de distintos niveles de carga.
    """

    def __init__(
        self,
        escenario: Escenario,
        modelo=None,
        config: dict | None = None,
        evitar: set[tuple[int, int]] | None = None,
    ) -> None:
        self.escenario = escenario
        self.modelo = modelo
        self.config = combinar_parametros(config or escenario.configuracion())
        self.vehiculo = self.config["vehiculo"]
        self.astar_cfg = self.config["astar"]
        self.evitar = set(evitar or ())
        self._cache: dict[tuple, tuple | None] = {}
        self._paso_cache: dict[tuple[int, int, float], tuple[float, float, float]] = {}
        self._min_paso_cache: dict[float, float] = {}
        self.nodos_expandidos = 0
        self.nodos_generados = 0
        self.consultas_busqueda = 0

    # ------------------------------------------------------------------
    # Estimaciones por paso
    # ------------------------------------------------------------------
    @property
    def _lambda(self) -> float:
        return float(self.astar_cfg["lambda"])

    @property
    def _tiempo_ref(self) -> float:
        return max(1e-9, float(self.astar_cfg["tiempo_referencia"]))

    @property
    def _combustible_ref(self) -> float:
        return max(1e-9, float(self.astar_cfg["combustible_referencia"]))

    def _estimar(
        self,
        distancia: float,
        celda,
        carga: float,
    ) -> tuple[float, float]:
        velocidad = float(self.vehiculo["velocidad_promedio"])
        capacidad = float(self.vehiculo["capacidad_carga"])
        if self.modelo is not None:
            return self.modelo.predecir_tramo(
                distancia=distancia,
                terreno=celda.terreno,
                factor_resistencia=celda.factor_resistencia,
                congestion=celda.congestion,
                velocidad_promedio=velocidad,
                carga_actual=carga,
                capacidad_carga=capacidad,
            )
        return estimar_tramo(
            distancia=distancia,
            terreno=celda.terreno,
            factor_resistencia=celda.factor_resistencia,
            congestion=celda.congestion,
            velocidad_promedio=velocidad,
            carga_actual=carga,
            capacidad_carga=capacidad,
        )

    def _costo_normalizado(self, tiempo: float, combustible: float) -> float:
        return self._lambda * (tiempo / self._tiempo_ref) + (
            1.0 - self._lambda
        ) * (combustible / self._combustible_ref)

    def _estimar_paso(
        self, fila: int, columna: int, carga: float
    ) -> tuple[float, float, float]:
        clave = (int(fila), int(columna), round(float(carga), 3))
        if clave not in self._paso_cache:
            celda = self.escenario.obtener_celda(fila, columna)
            tiempo, combustible = self._estimar(1.0, celda, carga)
            self._paso_cache[clave] = (
                tiempo,
                combustible,
                self._costo_normalizado(tiempo, combustible),
            )
        return self._paso_cache[clave]

    def _min_paso(self, carga: float) -> float:
        clave = round(float(carga), 3)
        if clave not in self._min_paso_cache:
            minimo = float("inf")
            for fila in range(self.escenario.filas):
                for columna in range(self.escenario.columnas):
                    if not self.escenario.es_transitable(fila, columna):
                        continue
                    minimo = min(minimo, self._estimar_paso(fila, columna, carga)[2])
            self._min_paso_cache[clave] = minimo if minimo != float("inf") else 1.0
        return self._min_paso_cache[clave]

    # ------------------------------------------------------------------
    # Búsqueda de tramos
    # ------------------------------------------------------------------
    def _tramo(
        self,
        origen: tuple[int, int],
        destino: tuple[int, int],
        nombre_o: str,
        nombre_d: str,
        carga: float,
    ) -> Tramo | None:
        clave = (origen, destino, round(float(carga), 3))
        if clave not in self._cache:
            minimo = self._min_paso(carga)
            resultado = self._buscar_astar(
                origen,
                destino,
                carga=carga,
                costo_paso=lambda f, c: self._estimar_paso(f, c, carga)[2],
                heuristica=lambda pos, fin: (
                    abs(pos[0] - fin[0]) + abs(pos[1] - fin[1])
                )
                * minimo,
            )
            self.nodos_expandidos += resultado.nodos_expandidos
            self.nodos_generados += resultado.nodos_generados
            self.consultas_busqueda += 1
            if not resultado.exito:
                self._cache[clave] = None
            else:
                tiempo = 0.0
                combustible = 0.0
                for f, c in resultado.camino[1:]:
                    t, comb, _ = self._estimar_paso(f, c, carga)
                    tiempo += t
                    combustible += comb
                self._cache[clave] = (
                    list(resultado.camino),
                    max(0, len(resultado.camino) - 1),
                    tiempo,
                    combustible,
                    resultado.algoritmo,
                )
        datos = self._cache[clave]
        if datos is None:
            return None
        camino, pasos, tiempo, combustible, algoritmo = datos
        return Tramo(
            origen_nombre=nombre_o,
            destino_nombre=nombre_d,
            origen=origen,
            destino=destino,
            camino=list(camino),
            pasos=pasos,
            tiempo=tiempo,
            combustible=combustible,
            algoritmo=algoritmo or "A*",
            carga=float(carga),
        )

    def _buscar_astar(self, origen, destino, carga, costo_paso, heuristica):
        from algoritmos.astar import buscar_ruta

        return buscar_ruta(
            self.escenario,
            origen,
            destino,
            evitar=self.evitar,
            costo_paso=costo_paso,
            heuristica=heuristica,
            nombre="A* + MLP" if self.modelo is not None else "A* físico",
        )

    def _ranking_estaciones(
        self,
        desde: tuple[int, int],
        destino: tuple[int, int],
        carga: float,
        fuel: FuelManager,
        evitar: set[tuple[int, int]],
    ) -> list[tuple[float, float, tuple[int, int]]]:
        """Estaciones ordenadas por consumo total estimado (A* + MLP).

        El criterio es el combustible que costaría ir a la estación y desde
        ella al destino, no la distancia geométrica. Solo se consideran
        estaciones alcanzables con la autonomía actual que además permiten
        llegar al destino con el tanque lleno (capacidad útil = capacidad -
        reserva). El resultado es determinista.
        """
        candidatas: list[tuple[float, float, tuple[int, int]]] = []
        for estacion in self.escenario.estaciones:
            if estacion == desde or estacion in evitar:
                continue
            ida = self._tramo(desde, estacion, "Actual", "Estación", carga)
            if ida is None or ida.combustible > fuel.autonomia + 1e-9:
                continue
            vuelta = self._tramo(estacion, destino, "Estación", "Destino", carga)
            if vuelta is None or vuelta.combustible > fuel.capacidad_util + 1e-9:
                continue
            candidatas.append(
                (
                    round(ida.combustible + vuelta.combustible, 9),
                    round(ida.combustible, 9),
                    estacion,
                )
            )
        candidatas.sort(key=lambda item: (item[0], item[1], item[2]))
        return candidatas

    def _estacion_salida(
        self,
        desde: tuple[int, int],
        carga: float,
        autonomia: float,
        evitar: set[tuple[int, int]],
    ) -> tuple[int, int] | None:
        """Estación más barata alcanzable desde ``desde`` con ``autonomia`` L.

        Se usa para comprobar, antes de comprometer un tramo, que tras la
        entrega el vehículo podrá repostar sin tocar la reserva.
        """
        candidatas: list[tuple[float, tuple[int, int]]] = []
        for estacion in self.escenario.estaciones:
            if estacion == desde or estacion in evitar:
                continue
            tramo = self._tramo(desde, estacion, "Entrega", "Estación", carga)
            if tramo is None or tramo.combustible > autonomia + 1e-9:
                continue
            candidatas.append((round(tramo.combustible, 9), estacion))
        if not candidatas:
            return None
        candidatas.sort(key=lambda item: (item[0], item[1]))
        return candidatas[0][1]

    def _registrar_tramo(
        self,
        tramos: list[Tramo],
        tramo: Tramo,
        fuel: FuelManager,
        *,
        recargar: bool = False,
    ) -> None:
        """Consume el tramo una sola vez y registra el nivel del tanque."""
        tramo.nivel_antes = fuel.nivel
        fuel.consumir(
            tramo.combustible,
            referencia=f"{tramo.origen_nombre} -> {tramo.destino_nombre}",
        )
        tramo.nivel_despues = fuel.nivel
        if recargar:
            tramo.recarga = True
            tramo.recarga_litros = fuel.recargar(
                referencia=f"Estación {tramo.destino}"
            )
        tramos.append(tramo)

    def _planificar_tramo(
        self,
        fuel: FuelManager,
        origen: tuple[int, int],
        destino: tuple[int, int],
        nombre_o: str,
        nombre_d: str,
        carga: float,
        *,
        es_final: bool = False,
    ) -> tuple[list[Tramo], str]:
        """Planifica un trayecto entre dos puntos obligatorios.

        Devuelve ``(tramos, motivo)``. Si ``motivo`` está vacío el trayecto se
        completó; en caso contrario ``tramos`` contiene lo recorrido hasta el
        bloqueo y ``motivo`` identifica la restricción exacta que lo impidió.

        Estrategia de combustible
        -------------------------
        1. Si el tramo directo cabe en la autonomía, se comprueba además que al
           llegar al destino quede autonomía para alcanzar una estación
           (``nivel - reserva >= consumo_hasta_estación``).  Esa comprobación
           solo aplica si el escenario declara estaciones, si el tramo no es el
           destino final y si el propio destino no es una estación: sin
           estaciones no existe alternativa de recarga y exigirla invalidaría
           rutas factibles.
        2. Si esa comprobación falla, se intenta un desvío *antes* de la entrega
           hacia la estación de menor consumo total estimado.
        3. Si el tramo directo no cabe, se reposta en la estación de menor
           consumo total que permita continuar hacia el destino.
        Las estaciones visitadas dentro de un mismo trayecto no se repiten, lo
        que evita ciclos.
        """
        tramos: list[Tramo] = []
        posicion = origen
        nombre_actual = nombre_o
        visitadas: set[tuple[int, int]] = set()
        limite = len(self.escenario.estaciones) + 2
        for _ in range(limite):
            directo = self._tramo(posicion, destino, nombre_actual, nombre_d, carga)
            if directo is None:
                return (
                    tramos,
                    f"No existe un camino transitable de {nombre_actual} a "
                    f"{nombre_d}.",
                )
            if fuel.puede_completar(directo.combustible):
                autonomia_llegada = fuel.autonomia - directo.combustible
                # La comprobación conservadora de "poder llegar a una estación
                # tras la entrega" solo tiene sentido si el escenario declara
                # estaciones.  Sin estaciones la única política aplicable es
                # la autonomía del tanque: exigir una recarga imposible
                # invalidaría rutas perfectamente factibles.
                if (
                    es_final
                    or not self.escenario.estaciones
                    or destino in self.escenario.estaciones
                ):
                    self._registrar_tramo(tramos, directo, fuel)
                    return tramos, ""
                estacion_post = self._estacion_salida(
                    destino, carga, autonomia_llegada, visitadas
                )
                if estacion_post is not None:
                    self._registrar_tramo(tramos, directo, fuel)
                    return tramos, ""
                desvio = self._ranking_estaciones(
                    posicion, destino, carga, fuel, visitadas
                )
                if desvio:
                    estacion = desvio[0][2]
                    leg = self._tramo(
                        posicion, estacion, nombre_actual, "Estación", carga
                    )
                    if leg is not None and fuel.puede_completar(leg.combustible):
                        self._registrar_tramo(tramos, leg, fuel, recargar=True)
                        visitadas.add(estacion)
                        posicion, nombre_actual = estacion, "Estación"
                        continue
                return (
                    tramos,
                    f"Al llegar a {nombre_d} quedarían "
                    f"{fuel.nivel - directo.combustible:.2f} L (autonomía "
                    f"{max(0.0, autonomia_llegada):.2f} L tras la reserva de "
                    f"{fuel.reserva:.2f} L), insuficiente para alcanzar una "
                    "estación desde la entrega, y no existe un desvío previo "
                    "alcanzable.",
                )
            ranking = self._ranking_estaciones(
                posicion, destino, carga, fuel, visitadas
            )
            if not ranking:
                return (
                    tramos,
                    f"El trayecto directo {nombre_actual} -> {nombre_d} requiere "
                    f"{directo.combustible:.2f} L y la autonomía útil es "
                    f"{fuel.autonomia:.2f} L (nivel {fuel.nivel:.2f} L - reserva "
                    f"{fuel.reserva:.2f} L); no hay estación alcanzable desde "
                    f"{nombre_actual} que permita continuar.",
                )
            estacion = ranking[0][2]
            leg = self._tramo(posicion, estacion, nombre_actual, "Estación", carga)
            if leg is None or not fuel.puede_completar(leg.combustible):
                return (
                    tramos,
                    f"La estación {estacion} no es alcanzable desde "
                    f"{nombre_actual} con {fuel.autonomia:.2f} L de autonomía útil.",
                )
            self._registrar_tramo(tramos, leg, fuel, recargar=True)
            visitadas.add(estacion)
            posicion, nombre_actual = estacion, "Estación"
        return (
            tramos,
            f"No se pudo completar {nombre_o} -> {nombre_d} tras visitar "
            f"{len(visitadas)} estación(es) sin encontrar un tramo alcanzable.",
        )

    # ------------------------------------------------------------------
    # Evaluación de una secuencia completa
    # ------------------------------------------------------------------
    def evaluar(self, orden: Iterable[int] | None, algoritmo: str = "") -> Solucion:
        try:
            orden = normalizar_orden(self.escenario, orden)
        except ValueError as exc:
            solucion = Solucion(orden_entregas=[], valida=False)
            solucion.marcar_invalida(str(exc))
            return solucion

        vehiculo = self.vehiculo
        capacidad = float(vehiculo["capacidad_carga"])
        carga_inicial = float(vehiculo["carga_inicial"])
        demanda_total = sum(e.demanda for e in self.escenario.entregas)

        solucion = Solucion(
            orden_entregas=list(orden),
            carga_inicial=carga_inicial,
            valida=True,
        )
        solucion.detalle.update(
            {
                "orden_nombres": [],
                "secuencia": [],
                "algoritmo": algoritmo,
                "lambda": self._lambda,
                "tiempo_referencia": self._tiempo_ref,
                "combustible_referencia": self._combustible_ref,
            }
        )
        if carga_inicial > capacidad + 1e-9:
            solucion.marcar_invalida(
                f"Carga inicial {carga_inicial:g} kg > capacidad {capacidad:g} kg."
            )
        if demanda_total > capacidad + 1e-9:
            solucion.marcar_invalida(
                f"Demanda total {demanda_total:g} kg > capacidad {capacidad:g} kg."
            )
        if carga_inicial + 1e-9 < demanda_total:
            solucion.marcar_invalida(
                f"Carga inicial {carga_inicial:g} kg < demanda total "
                f"{demanda_total:g} kg."
            )

        fuel = FuelManager(
            capacidad_tanque=float(vehiculo["capacidad_tanque"]),
            reserva_seguridad=float(vehiculo["reserva_seguridad"]),
            combustible_inicial=float(vehiculo["combustible_inicial"]),
        )
        solucion.combustible_inicial = fuel.nivel_inicial
        solucion.capacidad_tanque = fuel.capacidad
        solucion.reserva_seguridad = fuel.reserva
        solucion.autonomia_inicial = fuel.autonomia
        if fuel.autonomia <= 1e-9:
            solucion.marcar_invalida(
                f"El combustible inicial ({fuel.nivel:.2f} L) no supera la "
                f"reserva de seguridad ({fuel.reserva:.2f} L); la autonomía útil "
                "es 0 L y no se puede iniciar el recorrido."
            )
            solucion.detalle["motivo_combustible"] = solucion.violaciones[-1]
            solucion.detalle["combustible"] = fuel.estado()
            solucion.penalizacion = max(
                solucion.penalizacion,
                PENALIZACION_BASE + 1000.0 * len(solucion.violaciones),
            )
            return solucion

        puntos: list[tuple[str, tuple[int, int], object | None]] = [
            ("Inicio", self.escenario.inicio, None)
        ]
        for id_entrega in orden:
            entrega = self.escenario.obtener_entrega(id_entrega)
            if entrega is None:
                solucion.marcar_invalida(f"No existe la entrega {id_entrega}.")
                return solucion
            puntos.append((entrega.nombre, entrega.posicion, entrega))
        puntos.append(("Destino", self.escenario.destino, None))

        carga_actual = carga_inicial
        tramos: list[Tramo] = []
        secuencia = ["Inicio"]
        motivo_bloqueo = ""
        for indice, ((nombre_o, origen, _), (nombre_d, destino, entrega)) in enumerate(
            zip(puntos, puntos[1:])
        ):
            es_final = indice == len(puntos) - 2
            tramos_trayecto, motivo = self._planificar_tramo(
                fuel,
                origen,
                destino,
                nombre_o,
                nombre_d,
                carga_actual,
                es_final=es_final,
            )
            for tramo in tramos_trayecto:
                tramos.append(tramo)
                if tramo.recarga:
                    secuencia.append("Estación")
            if motivo:
                motivo_bloqueo = (
                    f"No se pudo completar {nombre_o} -> {nombre_d}: {motivo}"
                )
                solucion.marcar_invalida(motivo_bloqueo)
                break
            secuencia.append(nombre_d)
            if entrega is not None:
                carga_actual = max(0.0, carga_actual - float(entrega.demanda))
                solucion.detalle["orden_nombres"].append(entrega.nombre)

        solucion.rutas = tramos
        solucion.pasos = sum(t.pasos for t in tramos)
        solucion.tiempo_consumido = sum(t.tiempo for t in tramos)
        solucion.combustible_consumido = fuel.consumido_total
        solucion.combustible_restante = fuel.nivel
        solucion.recargas = fuel.recargas
        solucion.costo_total = self._costo_normalizado(
            solucion.tiempo_consumido, solucion.combustible_consumido
        )
        solucion.detalle.update(
            {
                "secuencia": secuencia,
                "tramos": len(tramos),
                "carga_transportada": min(carga_inicial, demanda_total),
                "demanda_total": demanda_total,
                "carga_final": carga_actual,
                "estaciones_visitadas": [
                    list(t.destino) for t in tramos if t.recarga
                ],
                "recargas_detalle": [
                    evento.a_dict()
                    for evento in fuel.historial
                    if evento.tipo == "recarga"
                ],
                "combustible": fuel.estado(),
                "motivo_combustible": motivo_bloqueo,
            }
        )
        if len(tramos) == 0 and solucion.valida:
            solucion.marcar_invalida("La planificación no generó tramos.")
        if not solucion.valida:
            solucion.penalizacion = max(
                solucion.penalizacion,
                PENALIZACION_BASE + 1000.0 * len(solucion.violaciones),
            )
        return solucion

    # ------------------------------------------------------------------
    # Compatibilidad y métricas
    # ------------------------------------------------------------------
    def distancia(self, origen: tuple[int, int], destino: tuple[int, int]) -> float:
        tramo = self._tramo(origen, destino, "A", "B", 0.0)
        if tramo is None:
            return float("inf")
        return self._costo_normalizado(tramo.tiempo, tramo.combustible)

    def metricas_cache(self) -> dict:
        return {
            "nodos_expandidos_planificador": self.nodos_expandidos,
            "nodos_generados_planificador": self.nodos_generados,
            "busquedas_realizadas": self.consultas_busqueda,
            "tramos_en_cache": len(self._cache),
        }


def medir_tiempo(funcion: Callable, *args, **kwargs) -> tuple[object, float]:
    inicio = time.perf_counter()
    resultado = funcion(*args, **kwargs)
    return resultado, time.perf_counter() - inicio
