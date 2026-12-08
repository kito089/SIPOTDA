"""Panel derecho de configuración: vehículo y modelos.

Se organiza en dos pestañas:

1. **Parámetros del vehículo**: capacidad, carga, tanque, combustible,
   reserva y velocidad promedio.
2. **Parámetros de los modelos**: A*, algoritmo genético y MLP.  La pestaña
   incluye el estado real del modelo y el botón de entrenamiento/reentrenamiento.

Todos los valores se validan antes de aplicarse y se guardan en el escenario,
por lo que un cambio de escenario no conserva valores obsoletos.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from configuracion.parametros import combinar_parametros, validar_parametros
from interfaz.componentes import MarcoDesplazable
from modelos.escenario import Escenario

from experimentos.modelo_mlp import ETIQUETAS_ESTADO


class PanelConfiguracion(ttk.Frame):
    """Configura el vehículo, A*, el algoritmo genético y el MLP."""

    def __init__(
        self,
        master,
        escenario: Escenario,
        parametros: dict,
        al_aplicar: Callable[[], None] | None = None,
        al_entrenar: Callable[[dict], None] | None = None,
    ) -> None:
        super().__init__(master, padding=6)
        self.escenario = escenario
        self.parametros = combinar_parametros(parametros)
        self.al_aplicar = al_aplicar
        self.al_entrenar = al_entrenar
        self._crear_variables()
        self._construir()
        self.cargar_desde(escenario, self.parametros)

    # ------------------------------------------------------------------
    # Variables
    # ------------------------------------------------------------------
    def _crear_variables(self) -> None:
        self.var_capacidad_carga = tk.StringVar()
        self.var_carga_inicial = tk.StringVar()
        self.var_capacidad_tanque = tk.StringVar()
        self.var_combustible_inicial = tk.StringVar()
        self.var_reserva = tk.StringVar()
        self.var_velocidad = tk.StringVar()

        self.var_lambda = tk.StringVar()
        self.var_tiempo_ref = tk.StringVar()
        self.var_combustible_ref = tk.StringVar()

        self.var_ga_poblacion = tk.StringVar()
        self.var_ga_generaciones = tk.StringVar()
        self.var_ga_cruza = tk.StringVar()
        self.var_ga_mutacion = tk.StringVar()
        self.var_ga_torneo = tk.StringVar()
        self.var_ga_elitismo = tk.StringVar()
        self.var_ga_semilla = tk.StringVar()

        self.var_mensaje = tk.StringVar(value="")
        self.var_mlp_estado = tk.StringVar(value=ETIQUETAS_ESTADO["no_cargado"])
        self.var_mlp_detalle = tk.StringVar(value="")

    # ------------------------------------------------------------------
    # Construcción
    # ------------------------------------------------------------------
    def _construir(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)
        self.notebook = notebook
        self._tab_vehiculo(notebook)
        self._tab_modelos(notebook)

        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(6, 0))
        self.btn_aplicar = ttk.Button(
            barra, text="Aplicar al escenario", command=self._aplicar
        )
        self.btn_aplicar.pack(side="left")
        self.btn_recargar = ttk.Button(
            barra, text="Recargar desde escenario", command=self._recargar
        )
        self.btn_recargar.pack(side="left", padx=6)
        self._botones = [self.btn_aplicar, self.btn_recargar]
        ttk.Label(
            barra,
            textvariable=self.var_mensaje,
            foreground="#b00020",
            wraplength=330,
        ).pack(side="left", padx=(4, 0), fill="x", expand=True)

    def _tab_vehiculo(self, notebook: ttk.Notebook) -> None:
        desplazable = MarcoDesplazable(notebook)
        notebook.add(desplazable, text="Parámetros del vehículo")
        marco = ttk.Frame(desplazable.interior, padding=8)
        marco.pack(fill="both", expand=True)

        ttk.Label(
            marco, text="Vehículo de reparto", font=("Segoe UI", 10, "bold")
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        filas = (
            ("Capacidad de carga (kg)", self.var_capacidad_carga),
            ("Carga inicial (kg)", self.var_carga_inicial),
            ("Capacidad del tanque (L)", self.var_capacidad_tanque),
            ("Combustible inicial (L)", self.var_combustible_inicial),
            ("Reserva de seguridad (L)", self.var_reserva),
            ("Velocidad promedio (km/h)", self.var_velocidad),
        )
        for indice, (texto, variable) in enumerate(filas, start=1):
            ttk.Label(marco, text=texto).grid(
                row=indice, column=0, sticky="w", padx=(0, 8), pady=4
            )
            ttk.Entry(marco, textvariable=variable, width=14).grid(
                row=indice, column=1, sticky="w", pady=4
            )

        ttk.Separator(marco, orient="horizontal").grid(
            row=7, column=0, columnspan=2, sticky="ew", pady=8
        )
        ttk.Label(
            marco,
            text=(
                "La carga inicial debe alcanzar la demanda total del escenario. "
                "El combustible inicial nunca puede superar el tanque y la reserva "
                "se descuenta de la autonomía."
            ),
            wraplength=320,
            foreground="#52606d",
        ).grid(row=8, column=0, columnspan=2, sticky="w")

    def _tab_modelos(self, notebook: ttk.Notebook) -> None:
        desplazable = MarcoDesplazable(notebook)
        notebook.add(desplazable, text="Parámetros de los modelos")
        marco = ttk.Frame(desplazable.interior, padding=8)
        marco.pack(fill="both", expand=True)
        marco.columnconfigure(0, weight=1)

        # -------------------- A* --------------------
        marco_astar = ttk.LabelFrame(marco, text="A* (búsqueda de rutas)", padding=8)
        marco_astar.grid(row=0, column=0, sticky="ew")
        marco_astar.columnconfigure(1, weight=1)
        ttk.Label(marco_astar, text="Ponderación λ (0-1):").grid(
            row=0, column=0, sticky="w", pady=3
        )
        ttk.Entry(marco_astar, textvariable=self.var_lambda, width=12).grid(
            row=0, column=1, sticky="w", pady=3
        )
        ttk.Label(
            marco_astar,
            text="0 = solo combustible; 1 = solo tiempo.",
            foreground="#52606d",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 4))
        ttk.Label(marco_astar, text="Tiempo de referencia (min):").grid(
            row=2, column=0, sticky="w", pady=3
        )
        ttk.Entry(marco_astar, textvariable=self.var_tiempo_ref, width=12).grid(
            row=2, column=1, sticky="w", pady=3
        )
        ttk.Label(marco_astar, text="Combustible de referencia (L):").grid(
            row=3, column=0, sticky="w", pady=3
        )
        ttk.Entry(marco_astar, textvariable=self.var_combustible_ref, width=12).grid(
            row=3, column=1, sticky="w", pady=3
        )
        ttk.Label(
            marco_astar,
            text="A* usa estimaciones del MLP y solo movimiento ortogonal.",
            foreground="#52606d",
            wraplength=300,
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(4, 0))

        # -------------------- Algoritmo genético --------------------
        marco_ga = ttk.LabelFrame(
            marco, text="Algoritmo genético", padding=8
        )
        marco_ga.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        marco_ga.columnconfigure(1, weight=1)
        campos_ga = (
            ("Tamaño de población", self.var_ga_poblacion),
            ("Generaciones", self.var_ga_generaciones),
            ("Probabilidad de cruza", self.var_ga_cruza),
            ("Probabilidad de mutación", self.var_ga_mutacion),
            ("Tamaño del torneo", self.var_ga_torneo),
            ("Elitismo", self.var_ga_elitismo),
            ("Semilla", self.var_ga_semilla),
        )
        for indice, (texto, variable) in enumerate(campos_ga):
            ttk.Label(marco_ga, text=texto + ":").grid(
                row=indice, column=0, sticky="w", pady=2
            )
            ttk.Entry(marco_ga, textvariable=variable, width=12).grid(
                row=indice, column=1, sticky="w", pady=2
            )
        ttk.Label(
            marco_ga,
            text="Las estaciones de combustible no forman parte del cromosoma.",
            foreground="#52606d",
            wraplength=300,
        ).grid(row=len(campos_ga), column=0, columnspan=2, sticky="w", pady=(4, 0))

        # -------------------- MLP --------------------
        marco_mlp = ttk.LabelFrame(marco, text="MLP (estimación)", padding=8)
        marco_mlp.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        marco_mlp.columnconfigure(0, weight=1)
        ttk.Label(
            marco_mlp, text="Estado:", font=("Segoe UI", 9, "bold")
        ).grid(row=0, column=0, sticky="w")
        self.etiqueta_mlp = ttk.Label(
            marco_mlp, textvariable=self.var_mlp_estado, foreground="#1f4e79"
        )
        self.etiqueta_mlp.grid(row=1, column=0, sticky="w", pady=(0, 4))
        ttk.Label(
            marco_mlp,
            textvariable=self.var_mlp_detalle,
            foreground="#52606d",
            wraplength=300,
        ).grid(row=2, column=0, sticky="w", pady=(0, 6))
        self.btn_entrenar = ttk.Button(
            marco_mlp,
            text="Entrenar / Reentrenar modelo",
            command=self._solicitar_entrenamiento,
        )
        self.btn_entrenar.grid(row=3, column=0, sticky="w")
        ttk.Label(
            marco_mlp,
            text=(
                "El entrenamiento genera el dataset, lo divide en entrenamiento, "
                "validación y prueba, y guarda pesos, normalizadores y métricas."
            ),
            foreground="#52606d",
            wraplength=300,
        ).grid(row=4, column=0, sticky="w", pady=(6, 0))

    # ------------------------------------------------------------------
    # Carga y lectura
    # ------------------------------------------------------------------
    def cargar_desde(self, escenario: Escenario, parametros: dict | None = None) -> None:
        self.escenario = escenario
        # Prioridad: parámetros propios del escenario; luego los recibidos.
        base = escenario.configuracion()
        if parametros:
            base = combinar_parametros({**base, **parametros})
        self.parametros = base
        vehiculo = base["vehiculo"]
        self.var_capacidad_carga.set(f"{vehiculo['capacidad_carga']:g}")
        self.var_carga_inicial.set(f"{vehiculo['carga_inicial']:g}")
        self.var_capacidad_tanque.set(f"{vehiculo['capacidad_tanque']:g}")
        self.var_combustible_inicial.set(f"{vehiculo['combustible_inicial']:g}")
        self.var_reserva.set(f"{vehiculo['reserva_seguridad']:g}")
        self.var_velocidad.set(f"{vehiculo['velocidad_promedio']:g}")

        astar = base["astar"]
        self.var_lambda.set(f"{astar['lambda']:g}")
        self.var_tiempo_ref.set(f"{astar['tiempo_referencia']:g}")
        self.var_combustible_ref.set(f"{astar['combustible_referencia']:g}")

        ga = base["algoritmo_genetico"]
        self.var_ga_poblacion.set(str(ga["tamano_poblacion"]))
        self.var_ga_generaciones.set(str(ga["generaciones"]))
        self.var_ga_cruza.set(f"{ga['prob_cruza']:g}")
        self.var_ga_mutacion.set(f"{ga['prob_mutacion']:g}")
        self.var_ga_torneo.set(str(ga["tamano_torneo"]))
        self.var_ga_elitismo.set(str(ga["elitismo"]))
        self.var_ga_semilla.set(str(ga["semilla"]))
        self.var_mensaje.set("")

    def _recargar(self) -> None:
        self.cargar_desde(self.escenario)
        self.var_mensaje.set("Valores recargados desde el escenario.")

    @staticmethod
    def _leer_float(
        variable: tk.StringVar,
        nombre: str,
        errores: list[str],
        minimo: float | None = None,
        maximo: float | None = None,
    ) -> float | None:
        try:
            valor = float(variable.get().strip().replace(",", "."))
        except ValueError:
            errores.append(f"{nombre}: debe ser un número.")
            return None
        if minimo is not None and valor < minimo:
            errores.append(f"{nombre}: debe ser >= {minimo:g}.")
        if maximo is not None and valor > maximo:
            errores.append(f"{nombre}: debe ser <= {maximo:g}.")
        return valor

    @staticmethod
    def _leer_int(
        variable: tk.StringVar,
        nombre: str,
        errores: list[str],
        minimo: int | None = None,
    ) -> int | None:
        texto = variable.get().strip()
        try:
            valor = int(texto)
        except ValueError:
            try:
                numero = float(texto.replace(",", "."))
            except ValueError:
                errores.append(f"{nombre}: debe ser un entero.")
                return None
            if numero != int(numero):
                errores.append(f"{nombre}: debe ser un entero.")
                return None
            valor = int(numero)
        if minimo is not None and valor < minimo:
            errores.append(f"{nombre}: debe ser >= {minimo}.")
        return valor

    def _construir_configuracion(self, errores: list[str]) -> dict:
        vehiculo = {
            "capacidad_carga": self._leer_float(
                self.var_capacidad_carga, "Capacidad de carga", errores, minimo=0.001
            ),
            "carga_inicial": self._leer_float(
                self.var_carga_inicial, "Carga inicial", errores, minimo=0.0
            ),
            "capacidad_tanque": self._leer_float(
                self.var_capacidad_tanque, "Capacidad del tanque", errores, minimo=0.001
            ),
            "combustible_inicial": self._leer_float(
                self.var_combustible_inicial, "Combustible inicial", errores, minimo=0.0
            ),
            "reserva_seguridad": self._leer_float(
                self.var_reserva, "Reserva de seguridad", errores, minimo=0.0
            ),
            "velocidad_promedio": self._leer_float(
                self.var_velocidad, "Velocidad promedio", errores, minimo=0.001
            ),
        }
        astar = {
            "lambda": self._leer_float(
                self.var_lambda, "Ponderación λ", errores, minimo=0.0, maximo=1.0
            ),
            "tiempo_referencia": self._leer_float(
                self.var_tiempo_ref, "Tiempo de referencia", errores, minimo=0.001
            ),
            "combustible_referencia": self._leer_float(
                self.var_combustible_ref,
                "Combustible de referencia",
                errores,
                minimo=0.001,
            ),
        }
        ga = {
            "tamano_poblacion": self._leer_int(
                self.var_ga_poblacion, "Tamaño de población", errores, minimo=2
            ),
            "generaciones": self._leer_int(
                self.var_ga_generaciones, "Generaciones", errores, minimo=1
            ),
            "prob_cruza": self._leer_float(
                self.var_ga_cruza, "Probabilidad de cruza", errores, minimo=0.0, maximo=1.0
            ),
            "prob_mutacion": self._leer_float(
                self.var_ga_mutacion,
                "Probabilidad de mutación",
                errores,
                minimo=0.0,
                maximo=1.0,
            ),
            "tamano_torneo": self._leer_int(
                self.var_ga_torneo, "Tamaño del torneo", errores, minimo=1
            ),
            "elitismo": self._leer_int(
                self.var_ga_elitismo, "Elitismo", errores, minimo=0
            ),
            "semilla": self._leer_int(
                self.var_ga_semilla, "Semilla", errores, minimo=0
            ),
        }
        config = combinar_parametros(
            {
                "vehiculo": vehiculo,
                "astar": astar,
                "algoritmo_genetico": ga,
                "mlp": self.parametros.get("mlp", {}),
            }
        )
        return config

    def validar_parametros(self) -> list[str]:
        errores: list[str] = []
        config = self._construir_configuracion(errores)
        if errores:
            self.var_mensaje.set("Corrija los campos marcados.")
            return errores
        errores = validar_parametros(config)
        if errores:
            self.var_mensaje.set("Configuración inválida.")
        return errores

    def obtener_parametros(self) -> dict:
        errores: list[str] = []
        config = self._construir_configuracion(errores)
        if errores:
            raise ValueError("\n".join(errores))
        errores = validar_parametros(config)
        if errores:
            raise ValueError("\n".join(errores))
        return config

    # ------------------------------------------------------------------
    # Aplicación y estado del MLP
    # ------------------------------------------------------------------
    def aplicar_a_escenario(self) -> list[str]:
        errores = self.validar_parametros()
        if errores:
            return errores
        try:
            config = self.obtener_parametros()
        except ValueError as exc:
            return str(exc).splitlines()
        self.escenario.parametros = config
        self.parametros = config
        errores_escenario = self.escenario.validar()
        if errores_escenario:
            return errores_escenario
        self.var_mensaje.set("Configuración aplicada al escenario.")
        if self.al_aplicar:
            self.al_aplicar()
        return []

    def _aplicar(self) -> None:
        errores = self.aplicar_a_escenario()
        if errores:
            self.var_mensaje.set("Errores: " + " | ".join(errores))
            messagebox.showerror("Configuración inválida", "\n- ".join(errores))

    def _solicitar_entrenamiento(self) -> None:
        try:
            config = self.obtener_parametros()
        except ValueError as exc:
            self.var_mensaje.set("Corrija los parámetros antes de entrenar.")
            messagebox.showerror("Configuración inválida", str(exc))
            return
        if self.al_entrenar is None:
            messagebox.showinfo(
                "Entrenamiento",
                "No hay un manejador de entrenamiento conectado a la interfaz.",
            )
            return
        self.al_entrenar(config)

    def actualizar_mlp(
        self,
        estado: str,
        detalle: str = "",
        metricas: dict | None = None,
    ) -> None:
        etiqueta = ETIQUETAS_ESTADO.get(estado, estado)
        self.var_mlp_estado.set(etiqueta)
        color = {
            "cargado": "#2e7d32",
            "terminado": "#2e7d32",
            "entrenando": "#b26a00",
            "error": "#b00020",
            "no_cargado": "#52606d",
            "no_disponible": "#b00020",
        }.get(estado, "#1f4e79")
        try:
            self.etiqueta_mlp.configure(foreground=color)
        except tk.TclError:
            pass
        texto = detalle
        if metricas:
            prueba = metricas.get("prueba", metricas)
            if prueba:
                texto = (
                    f"MAE tiempo: {prueba.get('mae_tiempo', float('nan')):.4f} | "
                    f"MSE tiempo: {prueba.get('mse_tiempo', float('nan')):.4f}\n"
                    f"MAE combustible: {prueba.get('mae_combustible', float('nan')):.4f} | "
                    f"MSE combustible: {prueba.get('mse_combustible', float('nan')):.4f}"
                )
                if detalle:
                    texto = detalle + "\n" + texto
        self.var_mlp_detalle.set(texto)

    def establecer_habilitado(self, habilitado: bool) -> None:
        estado = "normal" if habilitado else "disabled"
        self._bloquear(self, estado)

    def _bloquear(self, widget, estado: str) -> None:
        for hijo in widget.winfo_children():
            if isinstance(
                hijo,
                (ttk.Entry, ttk.Button, ttk.Checkbutton, ttk.Combobox),
            ):
                try:
                    hijo.configure(state=estado)
                except tk.TclError:
                    pass
            self._bloquear(hijo, estado)
