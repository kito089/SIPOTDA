"""Presentación de resultados: métricas, mapa de la ruta y gráficas reales."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk
from typing import Iterable

from interfaz.componentes import COLORES, escribir_texto, texto_solo_lectura
from interfaz.panel_graficas import PanelGraficas
from interfaz.visualizador import VisualizadorCuadricula
from modelos.escenario import Escenario
from modelos.resultados import ResultadoEjecucion


def _fmt(valor, decimales: int = 2) -> str:
    if valor is None:
        return "n/d"
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return str(valor)
    if not math.isfinite(numero):
        return "n/d"
    return f"{numero:.{decimales}f}"


class PanelResultados(ttk.Frame):
    """Muestra factibilidad, métricas, recorrido real y gráficas."""

    def __init__(self, master) -> None:
        super().__init__(master, padding=4)
        self.resultados: list[ResultadoEjecucion] = []
        self.plan: dict | None = None
        self.escenario: Escenario | None = None
        self._indicadores: dict[str, tk.Label] = {}
        self._construir()

    # ------------------------------------------------------------------
    # Construcción
    # ------------------------------------------------------------------
    def _construir(self) -> None:
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        self._tab_resumen()
        self._tab_rutas()
        self._tab_graficas()

    def _crear_tarjeta(self, parent, columna: int, clave: str, titulo: str) -> None:
        fondo = tk.Frame(
            parent,
            background="#ffffff",
            highlightthickness=1,
            highlightbackground="#cbd2d9",
        )
        fondo.grid(row=0, column=columna, sticky="nsew", padx=3, pady=3)
        tk.Label(
            fondo,
            text=titulo,
            background="#ffffff",
            foreground="#52606d",
            font=("Segoe UI", 8),
        ).pack(anchor="w", padx=8, pady=(6, 0))
        valor = tk.Label(
            fondo,
            text="n/d",
            background="#ffffff",
            foreground=COLORES["acento"],
            font=("Segoe UI", 12, "bold"),
            wraplength=170,
            justify="left",
        )
        valor.pack(anchor="w", padx=8, pady=(0, 6))
        self._indicadores[clave] = valor
        parent.columnconfigure(columna, weight=1)

    def _tab_resumen(self) -> None:
        marco = ttk.Frame(self.notebook, padding=4)
        self.notebook.add(marco, text="Resumen")
        tarjetas = ttk.Frame(marco)
        tarjetas.pack(fill="x", pady=(0, 6))
        for columna, (clave, titulo) in enumerate(
            (
                ("factibilidad", "Factibilidad"),
                ("distancia", "Distancia"),
                ("tiempo", "Tiempo"),
                ("combustible", "Combustible consumido"),
                ("restante", "Combustible restante"),
                ("recargas", "Recargas"),
                ("generaciones", "Generaciones"),
                ("aptitud", "Mejor aptitud"),
            )
        ):
            self._crear_tarjeta(tarjetas, columna, clave, titulo)
        self.texto_resumen = texto_solo_lectura(marco, alto=14)
        self.texto_resumen.pack(fill="both", expand=True)

    def _tab_rutas(self) -> None:
        marco = ttk.Frame(self.notebook, padding=4)
        self.notebook.add(marco, text="Rutas")
        marco.columnconfigure(0, weight=0)
        marco.columnconfigure(1, weight=1)
        marco.rowconfigure(0, weight=1)

        self.visualizador = VisualizadorCuadricula(marco, Escenario.crear_vacio(), tamano_celda=34)
        self.visualizador.grid(row=0, column=0, sticky="nw", padx=(0, 8))

        tabla_marco = ttk.Frame(marco)
        tabla_marco.grid(row=0, column=1, sticky="nsew")
        tabla_marco.columnconfigure(0, weight=1)
        tabla_marco.rowconfigure(0, weight=1)
        columnas = (
            "numero",
            "origen",
            "destino",
            "pasos",
            "tiempo",
            "combustible",
            "carga",
            "nivel_antes",
            "nivel_despues",
            "recarga",
            "recarga_litros",
        )
        self.tabla_tramos = ttk.Treeview(
            tabla_marco, columns=columnas, show="headings", height=18
        )
        titulos = {
            "numero": "#",
            "origen": "Origen",
            "destino": "Destino",
            "pasos": "Pasos",
            "tiempo": "Tiempo (min)",
            "combustible": "Consumo (L)",
            "carga": "Carga (kg)",
            "nivel_antes": "Tanque antes (L)",
            "nivel_despues": "Tanque después (L)",
            "recarga": "Recarga",
            "recarga_litros": "Añadido (L)",
        }
        for columna in columnas:
            self.tabla_tramos.heading(columna, text=titulos[columna])
            self.tabla_tramos.column(
                columna,
                width=130 if columna in {"origen", "destino"} else 92,
                anchor="w" if columna in {"origen", "destino"} else "center",
            )
        barra = ttk.Scrollbar(
            tabla_marco, orient="vertical", command=self.tabla_tramos.yview
        )
        self.tabla_tramos.configure(yscrollcommand=barra.set)
        self.tabla_tramos.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        ttk.Label(
            tabla_marco,
            text=(
                "El mapa muestra el recorrido real calculado por A*, incluyendo "
                "estaciones de combustible y desvíos por obstáculos."
            ),
            foreground="#52606d",
            wraplength=520,
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))

    def _tab_graficas(self) -> None:
        marco = ttk.Frame(self.notebook, padding=4)
        self.notebook.add(marco, text="Gráficas")
        self.panel_graficas = PanelGraficas(marco)
        self.panel_graficas.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------
    def establecer_escenario(self, escenario: Escenario | None) -> None:
        self.escenario = escenario
        if escenario is not None:
            self.visualizador.establecer_escenario(escenario)

    def limpiar(self) -> None:
        self.resultados = []
        self.plan = None
        for etiqueta in self._indicadores.values():
            etiqueta.configure(text="n/d", foreground=COLORES["acento"])
        escribir_texto(self.texto_resumen, "")
        for iid in self.tabla_tramos.get_children():
            self.tabla_tramos.delete(iid)
        self.visualizador.limpiar_rutas()
        self.panel_graficas.actualizar([])

    def mostrar_todo(
        self,
        resultados: list[ResultadoEjecucion],
        plan: dict | None = None,
        escenario: Escenario | None = None,
        graficas: Iterable | None = None,
        metricas_mlp: dict | None = None,
    ) -> None:
        self.limpiar()
        if escenario is not None:
            self.establecer_escenario(escenario)
        self.resultados = list(resultados)
        if plan is not None:
            self.mostrar_plan(plan, metricas_mlp=metricas_mlp)
        elif resultados:
            self._mostrar_solo_resultados(resultados)
        self.panel_graficas.actualizar(list(graficas) if graficas is not None else [])

    def _mostrar_solo_resultados(self, resultados: list[ResultadoEjecucion]) -> None:
        resultado = resultados[0]
        solucion = resultado.solucion
        if solucion is None:
            escribir_texto(self.texto_resumen, "La ejecución no devolvió solución.")
            return
        plan = {
            "plan_valido": solucion.valida,
            "pasos": solucion.pasos,
            "tiempo_total": solucion.tiempo_consumido,
            "combustible_consumido": solucion.combustible_consumido,
            "combustible_restante": solucion.combustible_restante,
            "recargas": solucion.recargas,
            "metricas": resultado.metricas,
        }
        self.mostrar_plan(plan)

    def mostrar_plan(self, plan: dict, metricas_mlp: dict | None = None) -> None:
        self.plan = plan
        metricas = plan.get("metricas", {})
        valido = bool(plan.get("plan_valido", metricas.get("factibilidad", False)))
        self._indicadores["factibilidad"].configure(
            text="Sí" if valido else "No",
            foreground=COLORES["exito"] if valido else COLORES["error"],
        )
        self._indicadores["distancia"].configure(
            text=f"{_fmt(plan.get('pasos'))} km"
        )
        self._indicadores["tiempo"].configure(
            text=f"{_fmt(plan.get('tiempo_total'))} min"
        )
        self._indicadores["combustible"].configure(
            text=f"{_fmt(plan.get('combustible_consumido'))} L"
        )
        self._indicadores["restante"].configure(
            text=f"{_fmt(plan.get('combustible_restante'))} L"
        )
        self._indicadores["recargas"].configure(text=str(plan.get("recargas", 0)))
        self._indicadores["generaciones"].configure(
            text=str(metricas.get("generaciones", 0))
        )
        self._indicadores["aptitud"].configure(
            text=_fmt(metricas.get("mejor_aptitud"), 6)
        )

        lineas = [
            f"Plan: {plan.get('id_plan', 'n/d')}",
            f"Escenario: {plan.get('nombre_escenario', 'n/d')}",
            f"Válido: {'sí' if valido else 'no'}",
            f"Orden de entregas: {plan.get('orden_entregas', [])}",
            f"Nombres: {', '.join(plan.get('nombres_entregas', []))}",
            "",
            "Métricas de la ejecución:",
            f"  - Distancia: {_fmt(plan.get('pasos'))} km",
            f"  - Tiempo total: {_fmt(plan.get('tiempo_total'))} min",
            f"  - Combustible consumido: {_fmt(plan.get('combustible_consumido'))} L",
            f"  - Combustible inicial: {_fmt(plan.get('combustible_inicial'))} L",
            f"  - Capacidad del tanque: {_fmt(plan.get('capacidad_tanque'))} L",
            f"  - Reserva de seguridad: {_fmt(plan.get('reserva_seguridad'))} L",
            f"  - Autonomía inicial: {_fmt(plan.get('autonomia_inicial'))} L",
            f"  - Combustible restante: {_fmt(plan.get('combustible_restante'))} L",
            f"  - Recargas: {plan.get('recargas', 0)}",
            f"  - Generaciones: {metricas.get('generaciones', 0)}",
            f"  - Evaluaciones: {metricas.get('evaluaciones', 0)}",
            f"  - Mejor aptitud: {_fmt(metricas.get('mejor_aptitud'), 6)}",
        ]
        motivo = plan.get("motivo_combustible") or (plan.get("detalle") or {}).get(
            "motivo_combustible"
        )
        if not valido and motivo:
            lineas.append(f"  - Restricción de combustible: {motivo}")
        recargas_detalle = plan.get("recargas_detalle") or (plan.get("detalle") or {}).get(
            "recargas_detalle", []
        )
        if recargas_detalle:
            lineas.append("  - Detalle de recargas:")
            for evento in recargas_detalle:
                lineas.append(
                    "      · "
                    f"{_fmt(evento.get('litros'))} L añadidos "
                    f"({_fmt(evento.get('nivel_antes'))} → "
                    f"{_fmt(evento.get('nivel_despues'))} L) "
                    f"{evento.get('referencia', '')}"
                )
        estaciones_visitadas = (plan.get("detalle") or {}).get("estaciones_visitadas", [])
        if estaciones_visitadas:
            lineas.append(
                "  - Estaciones de combustible visitadas: "
                + str(len(estaciones_visitadas))
                + " "
                + str(estaciones_visitadas)
            )
        if metricas.get("violaciones"):
            lineas.append(f"  - Violaciones: {metricas['violaciones']}")

        metricas_modelo = metricas_mlp or plan.get("metricas_mlp") or {}
        prueba = metricas_modelo.get("prueba", metricas_modelo)
        if prueba:
            lineas.extend(
                [
                    "",
                    "Métricas del MLP (conjunto de prueba):",
                    f"  - MAE tiempo: {_fmt(prueba.get('mae_tiempo'), 4)}",
                    f"  - MSE tiempo: {_fmt(prueba.get('mse_tiempo'), 4)}",
                    f"  - MAE combustible: {_fmt(prueba.get('mae_combustible'), 4)}",
                    f"  - MSE combustible: {_fmt(prueba.get('mse_combustible'), 4)}",
                ]
            )

        if plan.get("justificacion"):
            lineas.extend(["", "Justificación:"])
            justificacion = plan["justificacion"]
            if isinstance(justificacion, str):
                justificacion = [justificacion]
            lineas.extend(f"  - {texto}" for texto in justificacion)

        escribir_texto(self.texto_resumen, "\n".join(lineas))
        self._mostrar_rutas(plan)

    def _mostrar_rutas(self, plan: dict) -> None:
        for iid in self.tabla_tramos.get_children():
            self.tabla_tramos.delete(iid)
        camino: list[tuple[int, int]] = []
        for indice, tramo in enumerate(plan.get("rutas", []), start=1):
            self.tabla_tramos.insert(
                "",
                "end",
                values=(
                    indice,
                    tramo.get("origen_nombre"),
                    tramo.get("destino_nombre"),
                    tramo.get("pasos"),
                    _fmt(tramo.get("tiempo")),
                    _fmt(tramo.get("combustible")),
                    _fmt(tramo.get("carga"), 1),
                    _fmt(tramo.get("nivel_antes")),
                    _fmt(tramo.get("nivel_despues")),
                    "Sí" if tramo.get("recarga") else "No",
                    _fmt(tramo.get("recarga_litros")),
                ),
            )
            tramo_camino = [tuple(posicion) for posicion in tramo.get("camino", [])]
            if camino and tramo_camino and camino[-1] == tramo_camino[0]:
                camino.extend(tramo_camino[1:])
            else:
                camino.extend(tramo_camino)
        if camino:
            self.visualizador.mostrar_rutas([("Recorrido final", COLORES["ruta1"], camino)])
        else:
            self.visualizador.limpiar_rutas()
