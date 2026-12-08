"""Visualización de la cuadrícula y de las rutas encontradas.

Reglas visuales de la nueva arquitectura:

- El fondo de cada celda transitables depende exclusivamente de su terreno:
  normal = verde claro, carretera = amarillo claro, difícil = rojo.
- Dentro de la celda solo se escribe el factor de resistencia.
- Inicio, destino, entregas, estaciones y obstáculos conservan un indicador.
- Las rutas se dibujan siguiendo el camino real calculado por A*.
"""

from __future__ import annotations

import tkinter as tk
from typing import Iterable

from interfaz.componentes import COLORES, COLORES_TERRENO
from modelos.escenario import Escenario

COLOR_BADGE = {
    "inicio": COLORES["inicio"],
    "destino": COLORES["destino"],
    "entrega": COLORES["entrega"],
    "estacion": COLORES["estacion"],
}


class VisualizadorCuadricula(tk.Canvas):
    """Canvas que dibuja celdas, elementos y superpone rutas."""

    def __init__(
        self,
        master,
        escenario: Escenario,
        tamano_celda: int = 38,
        **kwargs,
    ) -> None:
        self.tamano = int(tamano_celda)
        self.escenario = escenario
        self.rutas: list[tuple[str, str, list[tuple[int, int]]]] = []
        self.seleccion: tuple[int, int] | None = None
        self.resaltados: dict[tuple[int, int], tuple[str, str]] = {}
        ancho = escenario.columnas * self.tamano + 2
        alto = escenario.filas * self.tamano + 2
        super().__init__(
            master,
            width=ancho,
            height=alto,
            background="white",
            highlightthickness=1,
            highlightbackground="#7b8794",
            **kwargs,
        )
        self.bind("<Configure>", lambda _e: self.redibujar())
        self.redibujar()

    def establecer_escenario(self, escenario: Escenario) -> None:
        self.escenario = escenario
        self.rutas = []
        self.seleccion = None
        self.resaltados = {}
        self.config(
            width=escenario.columnas * self.tamano + 2,
            height=escenario.filas * self.tamano + 2,
        )
        self.redibujar()

    def establecer_seleccion(self, posicion: tuple[int, int] | None) -> None:
        self.seleccion = posicion
        self.redibujar()

    def mostrar_rutas(self, rutas: Iterable[tuple[str, str, list[tuple[int, int]]]]) -> None:
        self.rutas = list(rutas)
        self.redibujar()

    def limpiar_rutas(self) -> None:
        self.rutas = []
        self.redibujar()

    def establecer_resaltados(
        self, resaltados: dict[tuple[int, int], tuple[str, str]]
    ) -> None:
        self.resaltados = dict(resaltados)
        self.redibujar()

    def limpiar_resaltados(self) -> None:
        self.resaltados = {}
        self.redibujar()

    def celda_desde_evento(self, evento) -> tuple[int, int] | None:
        x = self.canvasx(evento.x)
        y = self.canvasy(evento.y)
        columna = int(x // self.tamano)
        fila = int(y // self.tamano)
        if self.escenario.dentro(fila, columna):
            return fila, columna
        return None

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def _centro(self, fila: int, columna: int) -> tuple[float, float]:
        return (
            columna * self.tamano + self.tamano / 2,
            fila * self.tamano + self.tamano / 2,
        )

    def _dibujar_indicador(
        self, fila: int, columna: int, clave: str, texto: str
    ) -> None:
        x1 = columna * self.tamano
        y1 = fila * self.tamano
        color = COLOR_BADGE.get(clave, "#374151")
        # Pequeña insignia en la esquina superior izquierda.
        self.create_rectangle(
            x1 + 1,
            y1 + 1,
            x1 + 1 + max(14, 7 * len(texto)),
            y1 + 14,
            fill=color,
            outline=color,
        )
        self.create_text(
            x1 + 4,
            y1 + 7,
            text=texto,
            anchor="w",
            font=("Segoe UI", 7, "bold"),
            fill="white",
        )

    def redibujar(self) -> None:
        self.delete("all")
        escenario = self.escenario
        for fila in range(escenario.filas):
            for columna in range(escenario.columnas):
                celda = escenario.celdas[fila][columna]
                x1 = columna * self.tamano
                y1 = fila * self.tamano
                x2 = x1 + self.tamano
                y2 = y1 + self.tamano

                if not celda.transitable or celda.tipo == "obstaculo":
                    relleno = COLORES["obstaculo"]
                else:
                    relleno = COLORES_TERRENO.get(celda.terreno, COLORES_TERRENO["normal"])
                self.create_rectangle(
                    x1, y1, x2, y2, fill=relleno, outline=COLORES["grid"], width=1
                )

                if not celda.transitable or celda.tipo == "obstaculo":
                    self.create_text(
                        *self._centro(fila, columna),
                        text="#",
                        font=("Segoe UI", 12, "bold"),
                        fill="white",
                    )
                    continue

                # Único texto interno permitido: el factor de resistencia.
                self.create_text(
                    *self._centro(fila, columna),
                    text=f"{celda.factor_resistencia:g}",
                    font=("Segoe UI", 8),
                    fill="#1f2933",
                )

                if celda.tipo == "inicio":
                    self._dibujar_indicador(fila, columna, "inicio", "S")
                elif celda.tipo == "destino":
                    self._dibujar_indicador(fila, columna, "destino", "G")
                elif celda.tipo == "entrega":
                    self._dibujar_indicador(fila, columna, "entrega", celda.etiqueta or "E")
                elif celda.tipo == "estacion":
                    self._dibujar_indicador(fila, columna, "estacion", "F")

        for (fila, columna), (color, etiqueta) in self.resaltados.items():
            if not escenario.dentro(fila, columna):
                continue
            self.create_rectangle(
                columna * self.tamano + 2,
                fila * self.tamano + 2,
                (columna + 1) * self.tamano - 2,
                (fila + 1) * self.tamano - 2,
                outline=color,
                width=3,
            )
            if etiqueta:
                self.create_text(
                    (columna + 1) * self.tamano - 3,
                    fila * self.tamano + 2,
                    text=etiqueta,
                    anchor="ne",
                    font=("Segoe UI", 7, "bold"),
                    fill=color,
                )

        for _nombre, color, camino in self.rutas:
            if not camino:
                continue
            if len(camino) == 1:
                f, c = camino[0]
                self.create_oval(
                    c * self.tamano + self.tamano * 0.35,
                    f * self.tamano + self.tamano * 0.35,
                    c * self.tamano + self.tamano * 0.65,
                    f * self.tamano + self.tamano * 0.65,
                    outline=color,
                    width=3,
                )
                continue
            puntos: list[float] = []
            for f, c in camino:
                puntos.extend(
                    [c * self.tamano + self.tamano / 2, f * self.tamano + self.tamano / 2]
                )
            self.create_line(
                *puntos,
                fill=color,
                width=3,
                arrow=tk.LAST,
                smooth=False,
                capstyle=tk.ROUND,
            )

        if self.seleccion:
            f, c = self.seleccion
            self.create_rectangle(
                c * self.tamano + 2,
                f * self.tamano + 2,
                (c + 1) * self.tamano - 2,
                (f + 1) * self.tamano - 2,
                outline="#111827",
                width=3,
            )
