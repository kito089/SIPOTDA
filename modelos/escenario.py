"""Escenario logístico: cuadrícula, entregas, estaciones y parámetros.

El escenario es la única fuente de verdad del entorno.  Cada celda almacena
características del terreno (no costos fijos) y los parámetros del vehículo,
A* y del algoritmo genético se guardan junto al escenario para poder
reproducir una planificación.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

from configuracion.parametros import combinar_parametros, validar_parametros

from .celda import Celda
from .entrega import Entrega


DIRECCIONES = [(-1, 0), (1, 0), (0, -1), (0, 1)]
ESQUEMA_ACTUAL = "sipotda.escenario/2"


@dataclass
class Escenario:
    """Red logística 12x12 configurable.

    Reglas de movimiento
    --------------------
    - Movimiento exclusivamente ortogonal (sin diagonales).
    - Nunca se atraviesan obstáculos ni se sale de la cuadrícula.
    - El costo de un desplazamiento lo determina el MLP a partir del terreno,
      resistencia, congestión y condiciones del vehículo.  ``Escenario`` solo
      aporta esas características.
    """

    id: str = "escenario"
    nombre: str = "Escenario logístico"
    filas: int = 12
    columnas: int = 12
    celdas: list[list[Celda]] = field(default_factory=list)
    inicio: tuple[int, int] = (0, 0)
    destino: tuple[int, int] = (11, 11)
    entregas: list[Entrega] = field(default_factory=list)
    obstaculos: set[tuple[int, int]] = field(default_factory=set)
    estaciones: list[tuple[int, int]] = field(default_factory=list)
    parametros: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.id = str(self.id)
        self.nombre = str(self.nombre)
        self.filas = int(self.filas)
        self.columnas = int(self.columnas)
        if self.filas <= 0 or self.columnas <= 0:
            raise ValueError("Las dimensiones del escenario deben ser positivas")
        self.inicio = (int(self.inicio[0]), int(self.inicio[1]))
        self.destino = (int(self.destino[0]), int(self.destino[1]))
        self.obstaculos = {(int(f), int(c)) for f, c in self.obstaculos}
        self.estaciones = [(int(f), int(c)) for f, c in self.estaciones]
        self.entregas = list(self.entregas)
        self.parametros = combinar_parametros(self.parametros)
        self.meta = dict(self.meta)
        if not self.celdas:
            self.celdas = [
                [Celda() for _ in range(self.columnas)] for _ in range(self.filas)
            ]
        if len(self.celdas) != self.filas or any(
            len(fila) != self.columnas for fila in self.celdas
        ):
            raise ValueError("La matriz de celdas no coincide con las dimensiones")
        self.sincronizar_obstaculos()
        self.recalcular_tipos()

    # ------------------------------------------------------------------
    # Construcción y copia
    # ------------------------------------------------------------------
    @classmethod
    def crear_vacio(
        cls,
        filas: int = 12,
        columnas: int = 12,
        id_escenario: str = "nuevo_escenario",
        nombre: str = "Nuevo escenario",
    ) -> "Escenario":
        return cls(
            id=id_escenario,
            nombre=nombre,
            filas=filas,
            columnas=columnas,
            celdas=[[Celda() for _ in range(columnas)] for _ in range(filas)],
            inicio=(0, 0),
            destino=(filas - 1, columnas - 1),
            entregas=[
                Entrega(1, "E1", max(1, filas // 3), max(1, columnas // 3), 120.0),
                Entrega(2, "E2", max(1, filas // 2), max(2, (2 * columnas) // 3), 90.0),
                Entrega(3, "E3", max(2, (2 * filas) // 3), max(1, columnas // 4), 60.0),
            ],
            estaciones=[(filas // 2, columnas // 2)],
        )

    def clonar(self) -> "Escenario":
        return Escenario(
            id=self.id,
            nombre=self.nombre,
            filas=self.filas,
            columnas=self.columnas,
            celdas=[[celda.clonar() for celda in fila] for fila in self.celdas],
            inicio=tuple(self.inicio),
            destino=tuple(self.destino),
            entregas=[e.clonar() for e in self.entregas],
            obstaculos=set(self.obstaculos),
            estaciones=list(self.estaciones),
            parametros={k: dict(v) for k, v in self.parametros.items()},
            meta=dict(self.meta),
        )

    # ------------------------------------------------------------------
    # Consultas básicas de la cuadrícula
    # ------------------------------------------------------------------
    def dentro(self, fila: int, columna: int) -> bool:
        return 0 <= fila < self.filas and 0 <= columna < self.columnas

    def obtener_celda(self, fila: int, columna: int) -> Celda:
        if not self.dentro(fila, columna):
            raise IndexError(f"Coordenada fuera de la cuadrícula: ({fila}, {columna})")
        return self.celdas[int(fila)][int(columna)]

    def es_transitable(
        self,
        fila: int,
        columna: int,
        evitar: set[tuple[int, int]] | None = None,
    ) -> bool:
        if not self.dentro(fila, columna):
            return False
        if evitar and (fila, columna) in evitar:
            return False
        return self.celdas[int(fila)][int(columna)].transitable

    def obtener_entrega(self, id_entrega: int) -> Entrega | None:
        for entrega in self.entregas:
            if entrega.id == id_entrega:
                return entrega
        return None

    def posiciones_ocupadas(self) -> set[tuple[int, int]]:
        posiciones = {self.inicio, self.destino}
        posiciones.update(e.posicion for e in self.entregas)
        posiciones.update(self.estaciones)
        return posiciones

    def puntos_obligatorios(self) -> list[tuple[str, tuple[int, int]]]:
        """Inicio, entregas (en su orden actual) y destino."""
        puntos: list[tuple[str, tuple[int, int]]] = [("Inicio", self.inicio)]
        for entrega in self.entregas:
            puntos.append((entrega.nombre, entrega.posicion))
        puntos.append(("Destino", self.destino))
        return puntos

    # ------------------------------------------------------------------
    # Movimientos y heurística (A* sin MLP usa la resistencia de la celda)
    # ------------------------------------------------------------------
    def direcciones(self) -> list[tuple[int, int]]:
        return list(DIRECCIONES)

    def costo_celda(self, fila: int, columna: int) -> float:
        return self.obtener_celda(fila, columna).factor_resistencia

    def costo_minimo_celda(self) -> float:
        """Menor resistencia entre celdas transitables (base de la heurística)."""
        valores = [
            celda.factor_resistencia
            for fila in self.celdas
            for celda in fila
            if celda.transitable and celda.factor_resistencia > 0
        ]
        return min(valores) if valores else float("inf")

    def heuristica(
        self, posicion: tuple[int, int], objetivo: tuple[int, int]
    ) -> float:
        df = abs(int(posicion[0]) - int(objetivo[0]))
        dc = abs(int(posicion[1]) - int(objetivo[1]))
        return (df + dc) * self.costo_minimo_celda()

    def distancia_manhattan(self, a: tuple[int, int], b: tuple[int, int]) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    # ------------------------------------------------------------------
    # Edición de elementos
    # ------------------------------------------------------------------
    def _validar_posicion_elemento(
        self,
        fila: int,
        columna: int,
        ignorar: set[tuple[int, int]] | None = None,
    ) -> None:
        if not self.dentro(fila, columna):
            raise ValueError(
                f"La posición ({fila}, {columna}) está fuera de la cuadrícula"
            )
        ignorar = ignorar or set()
        if (fila, columna) in self.obstaculos:
            raise ValueError("No se puede colocar un elemento sobre un obstáculo")
        for posicion in self.posiciones_ocupadas():
            if posicion not in ignorar and posicion == (fila, columna):
                raise ValueError("La posición ya está ocupada por otro elemento")

    def mover_inicio(self, fila: int, columna: int) -> None:
        self._validar_posicion_elemento(fila, columna, ignorar={self.inicio})
        self.inicio = (int(fila), int(columna))
        self.recalcular_tipos()

    def mover_destino(self, fila: int, columna: int) -> None:
        self._validar_posicion_elemento(fila, columna, ignorar={self.destino})
        self.destino = (int(fila), int(columna))
        self.recalcular_tipos()

    def mover_entrega(self, id_entrega: int, fila: int, columna: int) -> None:
        entrega = self.obtener_entrega(id_entrega)
        if entrega is None:
            raise ValueError(f"No existe la entrega {id_entrega}")
        self._validar_posicion_elemento(fila, columna, ignorar={entrega.posicion})
        entrega.establecer_posicion(fila, columna)
        self.recalcular_tipos()

    def agregar_entrega(
        self,
        fila: int,
        columna: int,
        demanda: float = 3.0,
        nombre: str | None = None,
        id_entrega: int | None = None,
    ) -> Entrega:
        self._validar_posicion_elemento(fila, columna)
        if id_entrega is None:
            id_entrega = max((e.id for e in self.entregas), default=0) + 1
        if self.obtener_entrega(id_entrega) is not None:
            raise ValueError(f"Ya existe una entrega con id {id_entrega}")
        entrega = Entrega(
            id=id_entrega,
            nombre=nombre or f"E{id_entrega}",
            fila=fila,
            columna=columna,
            demanda=demanda,
        )
        self.entregas.append(entrega)
        self.recalcular_tipos()
        return entrega

    def eliminar_entrega(self, id_entrega: int) -> bool:
        antes = len(self.entregas)
        self.entregas = [e for e in self.entregas if e.id != id_entrega]
        self.recalcular_tipos()
        return len(self.entregas) != antes

    def agregar_obstaculo(self, fila: int, columna: int) -> None:
        if not self.dentro(fila, columna):
            raise ValueError("El obstáculo está fuera de la cuadrícula")
        if (fila, columna) in self.posiciones_ocupadas():
            raise ValueError("No se puede colocar un obstáculo sobre un elemento")
        self.obstaculos.add((int(fila), int(columna)))
        self.sincronizar_obstaculos()
        self.recalcular_tipos()

    def quitar_obstaculo(self, fila: int, columna: int) -> bool:
        posicion = (int(fila), int(columna))
        if posicion in self.obstaculos:
            self.obstaculos.remove(posicion)
            self.sincronizar_obstaculos()
            self.recalcular_tipos()
            return True
        return False

    def agregar_estacion(self, fila: int, columna: int) -> None:
        self._validar_posicion_elemento(fila, columna)
        self.estaciones.append((int(fila), int(columna)))
        self.recalcular_tipos()

    def quitar_estacion(self, fila: int, columna: int) -> bool:
        posicion = (int(fila), int(columna))
        if posicion in self.estaciones:
            self.estaciones.remove(posicion)
            self.recalcular_tipos()
            return True
        return False

    def sincronizar_obstaculos(self) -> None:
        for fila in range(self.filas):
            for columna in range(self.columnas):
                self.celdas[fila][columna].transitable = (
                    (fila, columna) not in self.obstaculos
                )

    def recalcular_tipos(self) -> None:
        """Actualiza tipo y etiqueta de las celdas a partir de las posiciones."""
        for fila in range(self.filas):
            for columna in range(self.columnas):
                celda = self.celdas[fila][columna]
                celda.tipo = "obstaculo" if (fila, columna) in self.obstaculos else "normal"
                celda.etiqueta = "#" if celda.tipo == "obstaculo" else ""
        for fila, columna in self.estaciones:
            if self.dentro(fila, columna):
                celda = self.celdas[fila][columna]
                if celda.tipo == "normal":
                    celda.tipo = "estacion"
                    celda.etiqueta = "F"
        if self.dentro(*self.inicio):
            celda = self.celdas[self.inicio[0]][self.inicio[1]]
            celda.tipo = "inicio"
            celda.etiqueta = "S"
        if self.dentro(*self.destino):
            celda = self.celdas[self.destino[0]][self.destino[1]]
            celda.tipo = "destino"
            celda.etiqueta = "G"
        for indice, entrega in enumerate(self.entregas, start=1):
            if self.dentro(*entrega.posicion):
                celda = self.celdas[entrega.fila][entrega.columna]
                celda.tipo = "entrega"
                celda.etiqueta = f"E{indice}"

    # ------------------------------------------------------------------
    # Parámetros y validación
    # ------------------------------------------------------------------
    def configuracion(self) -> dict:
        """Configuración completa (escenario + predeterminados)."""
        return combinar_parametros(self.parametros)

    def validar(self) -> list[str]:
        errores: list[str] = []
        if self.filas < 2 or self.columnas < 2:
            errores.append("La cuadrícula debe tener al menos 2x2 celdas.")
        if not self.dentro(*self.inicio):
            errores.append(f"El inicio {self.inicio} está fuera de la cuadrícula.")
        if not self.dentro(*self.destino):
            errores.append(f"El destino {self.destino} está fuera de la cuadrícula.")
        if not self.entregas:
            errores.append("El escenario debe tener al menos un punto de entrega.")
        if len(self.entregas) < 3:
            errores.append("El escenario debe tener al menos tres puntos de entrega.")

        ids = [e.id for e in self.entregas]
        if len(ids) != len(set(ids)):
            errores.append("Los identificadores de entrega deben ser únicos.")

        posiciones: dict[tuple[int, int], str] = {}
        for nombre, posicion in [("Inicio", self.inicio), ("Destino", self.destino)]:
            if posicion in posiciones:
                errores.append(f"El {nombre.lower()} se superpone con {posiciones[posicion]}.")
            else:
                posiciones[posicion] = nombre
        for entrega in self.entregas:
            if not self.dentro(*entrega.posicion):
                errores.append(
                    f"La entrega {entrega.nombre} está fuera de la cuadrícula: "
                    f"{entrega.posicion}."
                )
                continue
            if entrega.posicion in posiciones:
                errores.append(
                    f"La entrega {entrega.nombre} se superpone con "
                    f"{posiciones[entrega.posicion]}."
                )
            else:
                posiciones[entrega.posicion] = entrega.nombre
            if entrega.demanda < 0:
                errores.append(f"La demanda de {entrega.nombre} es negativa.")
        for estacion in self.estaciones:
            if not self.dentro(*estacion):
                errores.append(f"La estación {estacion} está fuera de la cuadrícula.")
            elif estacion in posiciones:
                errores.append(
                    f"La estación {estacion} se superpone con {posiciones[estacion]}."
                )
            elif estacion in self.obstaculos:
                errores.append(f"La estación {estacion} está sobre un obstáculo.")

        for obstaculo in self.obstaculos:
            if not self.dentro(*obstaculo):
                errores.append(f"El obstáculo {obstaculo} está fuera de la cuadrícula.")
            elif obstaculo in posiciones:
                errores.append(
                    f"El obstáculo {obstaculo} bloquea el elemento {posiciones[obstaculo]}."
                )

        for fila in range(self.filas):
            for columna in range(self.columnas):
                celda = self.celdas[fila][columna]
                if not math.isfinite(celda.factor_resistencia) or celda.factor_resistencia <= 0:
                    errores.append(
                        f"Factor de resistencia inválido en ({fila}, {columna}): "
                        f"{celda.factor_resistencia!r}."
                    )
                if not 0.0 <= celda.congestion <= 1.0:
                    errores.append(
                        f"Congestión inválida en ({fila}, {columna}): "
                        f"{celda.congestion!r}."
                    )
                if not celda.transitable and (fila, columna) in posiciones:
                    errores.append(
                        f"La celda ({fila}, {columna}) no es transitable pero contiene "
                        f"{posiciones[(fila, columna)]}."
                    )

        config = self.configuracion()
        errores.extend(validar_parametros(config))
        capacidad = float(config["vehiculo"]["capacidad_carga"])
        demanda_total = sum(e.demanda for e in self.entregas)
        if demanda_total <= 0:
            errores.append("La demanda total de las entregas debe ser mayor que cero.")
        if demanda_total > capacidad:
            errores.append(
                f"Capacidad insuficiente: {capacidad:g} kg < demanda total "
                f"{demanda_total:g} kg."
            )

        if not errores and self.dentro(*self.inicio) and self.dentro(*self.destino):
            inalcanzables = self._puntos_inalcanzables()
            if inalcanzables:
                errores.append(
                    "No existe una ruta transitable entre los puntos obligatorios; "
                    f"inalcanzables desde el inicio: {', '.join(inalcanzables)}."
                )
        return errores

    def _puntos_inalcanzables(self) -> list[str]:
        """BFS desde el inicio; el movimiento es simétrico."""
        if not self.es_transitable(*self.inicio):
            return ["Inicio"]
        visitados = {self.inicio}
        cola = deque([self.inicio])
        while cola:
            fila, columna = cola.popleft()
            for df, dc in self.direcciones():
                nf, nc = fila + df, columna + dc
                if self.es_transitable(nf, nc) and (nf, nc) not in visitados:
                    visitados.add((nf, nc))
                    cola.append((nf, nc))
        inalcanzables: list[str] = []
        if self.destino not in visitados:
            inalcanzables.append("Destino")
        for entrega in self.entregas:
            if entrega.posicion not in visitados:
                inalcanzables.append(entrega.nombre)
        return inalcanzables

    # ------------------------------------------------------------------
    # Serialización
    # ------------------------------------------------------------------
    def a_dict(self, incluir_matriz: bool = True) -> dict:
        datos = {
            "esquema": ESQUEMA_ACTUAL,
            "id": self.id,
            "nombre": self.nombre,
            "filas": self.filas,
            "columnas": self.columnas,
            "inicio": list(self.inicio),
            "destino": list(self.destino),
            "entregas": [e.a_dict() for e in self.entregas],
            "obstaculos": [list(p) for p in sorted(self.obstaculos)],
            "estaciones": [list(p) for p in self.estaciones],
            "parametros": self.configuracion(),
            "meta": dict(self.meta),
        }
        if incluir_matriz:
            datos["celdas"] = [
                [celda.a_dict() for celda in fila] for fila in self.celdas
            ]
        return datos

    @classmethod
    def desde_dict(cls, datos: dict) -> "Escenario":
        """Carga un escenario, migrando automáticamente el formato anterior."""
        if not isinstance(datos, dict):
            raise ValueError("El escenario debe ser un objeto JSON")
        if "escenario" in datos and isinstance(datos["escenario"], dict):
            datos = datos["escenario"]
        for campo in ("filas", "columnas", "inicio", "destino"):
            if campo not in datos:
                raise ValueError(f"Falta el campo obligatorio del escenario: {campo}")
        filas = int(datos["filas"])
        columnas = int(datos["columnas"])
        if filas <= 0 or columnas <= 0:
            raise ValueError("Las dimensiones del escenario deben ser positivas")

        if "celdas" in datos:
            celdas = [
                [Celda.desde_dict(celda) for celda in fila]
                for fila in datos["celdas"]
            ]
        elif "costos" in datos:
            # Compatibilidad con escenarios anteriores: el costo fijo pasa a ser
            # el factor de resistencia y el tipo de terreno se deduce del valor.
            matriz = datos["costos"]
            if len(matriz) != filas or any(len(fila) != columnas for fila in matriz):
                raise ValueError("La matriz de costos no coincide con filas/columnas")
            celdas = [
                [Celda.desde_costo_legacy(valor) for valor in fila]
                for fila in matriz
            ]
        else:
            raise ValueError("El escenario debe incluir 'celdas' o 'costos'")

        entregas = [Entrega.desde_dict(e) for e in datos.get("entregas", [])]
        obstaculos = {(int(p[0]), int(p[1])) for p in datos.get("obstaculos", [])}
        estaciones = [
            (int(p[0]), int(p[1])) for p in datos.get("estaciones", [])
        ]
        parametros = datos.get("parametros")
        if not isinstance(parametros, dict):
            # Formato antiguo: no había parámetros propios; se usan los
            # predeterminados centralizados.
            parametros = {}

        return cls(
            id=datos.get("id", "escenario"),
            nombre=datos.get("nombre", "Escenario logístico"),
            filas=filas,
            columnas=columnas,
            celdas=celdas,
            inicio=tuple(int(x) for x in datos["inicio"]),
            destino=tuple(int(x) for x in datos["destino"]),
            entregas=entregas,
            obstaculos=obstaculos,
            estaciones=estaciones,
            parametros=parametros,
            meta=dict(datos.get("meta", {})),
        )

    def resumen(self) -> str:
        total = sum(e.demanda for e in self.entregas)
        return (
            f"{self.nombre} ({self.filas}x{self.columnas}) | "
            f"inicio={self.inicio} destino={self.destino} | "
            f"{len(self.entregas)} entregas, demanda={total:g} kg | "
            f"obstáculos={len(self.obstaculos)} | estaciones={len(self.estaciones)}"
        )
