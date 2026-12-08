"""Editor interactivo de escenarios sobre la cuadrícula.

La zona de edición ocupa la parte izquierda de la ventana.  Debajo del mapa se
muestra la leyenda; no existe ningún panel de "Información" adicional.  Cada
celda se colorea según su terreno y solo muestra su factor de resistencia.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Callable

from gestion_archivos.validar_escenario import validar_factibilidad
from interfaz.componentes import (
    COLORES,
    COLORES_TERRENO,
    ETIQUETAS_TERRENO,
    escribir_texto,
)
from interfaz.visualizador import VisualizadorCuadricula
from modelos.celda import RESISTENCIA_POR_TERRENO, TERRENOS_VALIDOS
from modelos.escenario import Escenario


MODOS = {
    "seleccionar": "Seleccionar / mover",
    "inicio": "Colocar inicio",
    "destino": "Colocar destino",
    "entrega": "Añadir / quitar entrega",
    "estacion": "Añadir / quitar estación",
    "obstaculo": "Añadir / quitar obstáculo",
}


def aplicar_caracteristicas_celda(
    escenario: Escenario,
    fila: int,
    columna: int,
    terreno: str,
    factor_resistencia: float,
    congestion: float,
    es_obstaculo: bool,
) -> None:
    """Aplica cambios validados a una celda (usado por el diálogo y las pruebas)."""
    terreno = str(terreno).strip().lower()
    if terreno not in TERRENOS_VALIDOS:
        raise ValueError(f"Terreno no válido: {terreno!r}")
    factor = float(factor_resistencia)
    if factor <= 0:
        raise ValueError("El factor de resistencia debe ser positivo.")
    congestion = float(congestion)
    if not 0.0 <= congestion <= 1.0:
        raise ValueError("La congestión debe estar entre 0 y 1.")

    celda = escenario.obtener_celda(fila, columna)
    if es_obstaculo:
        if (fila, columna) not in escenario.obstaculos:
            escenario.agregar_obstaculo(fila, columna)
        return
    if (fila, columna) in escenario.obstaculos:
        escenario.quitar_obstaculo(fila, columna)
    celda.terreno = terreno
    celda.factor_resistencia = factor
    celda.congestion = congestion
    escenario.recalcular_tipos()


class EditorEscenario(ttk.Frame):
    """Cuadrícula interactiva con edición de terreno, elementos y entregas."""

    def __init__(
        self,
        master,
        escenario: Escenario,
        al_cambiar: Callable[[], None] | None = None,
        al_estado: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(master, padding=6)
        self.escenario = escenario
        self.al_cambiar = al_cambiar
        self.al_estado = al_estado
        self.modo = tk.StringVar(value="seleccionar")
        self.seleccion: tuple[int, int] | None = None
        self._arrastre: tuple[str, int | None, tuple[int, int]] | None = None
        self._presionada: tuple[int, int] | None = None
        self._habilitado = True
        self._construir()
        self._redibujar()

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _construir(self) -> None:
        self.columnconfigure(0, weight=1)

        marco_herramientas = ttk.LabelFrame(
            self, text="Herramientas de edición", padding=6
        )
        marco_herramientas.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        fila_modos = ttk.Frame(marco_herramientas)
        fila_modos.pack(fill="x")
        for clave, texto in MODOS.items():
            ttk.Radiobutton(
                fila_modos,
                text=texto,
                value=clave,
                variable=self.modo,
                command=self._cambiar_modo,
            ).pack(side="left", padx=(0, 10), pady=1)

        fila_acciones = ttk.Frame(marco_herramientas)
        fila_acciones.pack(fill="x", pady=(6, 0))
        ttk.Label(
            fila_acciones,
            text="Doble clic sobre una celda: editar terreno, resistencia y congestión.",
        ).pack(side="left")
        ttk.Button(
            fila_acciones, text="Validar factibilidad", command=self.validar_completa
        ).pack(side="right", padx=(6, 0))
        ttk.Button(
            fila_acciones, text="Validar estructura", command=self.validar_estructura
        ).pack(side="right")

        marco_cuadricula = ttk.LabelFrame(self, text="Cuadrícula logística", padding=4)
        marco_cuadricula.grid(row=1, column=0, sticky="nsew")
        self.visualizador = VisualizadorCuadricula(
            marco_cuadricula, self.escenario, tamano_celda=38
        )
        self.visualizador.pack(anchor="w")
        self.visualizador.bind("<ButtonPress-1>", self._presionar)
        self.visualizador.bind("<B1-Motion>", self._mover)
        self.visualizador.bind("<ButtonRelease-1>", self._soltar)
        self.visualizador.bind("<Double-Button-1>", self._doble_clic)
        self.visualizador.bind("<Motion>", self._mover_raton)

        self.var_coord = tk.StringVar(value="Celda: -")
        ttk.Label(marco_cuadricula, textvariable=self.var_coord).pack(
            anchor="w", pady=(4, 0)
        )

        self._crear_leyenda()

        self.var_resumen = tk.StringVar()
        ttk.Label(
            self, textvariable=self.var_resumen, foreground="#52606d", wraplength=720
        ).grid(row=3, column=0, sticky="w", pady=(6, 0))
        self._actualizar_resumen()

    def _crear_leyenda(self) -> None:
        leyenda = ttk.LabelFrame(self, text="Leyenda", padding=6)
        leyenda.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        for columna in range(3):
            leyenda.columnconfigure(columna, weight=1)

        elementos = [
            ("normal", ETIQUETAS_TERRENO["normal"], COLORES_TERRENO["normal"]),
            ("carretera", ETIQUETAS_TERRENO["carretera"], COLORES_TERRENO["carretera"]),
            ("dificil", ETIQUETAS_TERRENO["dificil"], COLORES_TERRENO["dificil"]),
            ("inicio", "Inicio (S)", COLORES["inicio"]),
            ("destino", "Destino (G)", COLORES["destino"]),
            ("entrega", "Entrega (E)", COLORES["entrega"]),
            ("estacion", "Estación de combustible (F)", COLORES["estacion"]),
            ("obstaculo", "Obstáculo (#)", COLORES["obstaculo"]),
        ]
        for indice, (_clave, texto, color) in enumerate(elementos):
            fila, columna = divmod(indice, 3)
            marco = ttk.Frame(leyenda)
            marco.grid(row=fila, column=columna, sticky="w", padx=4, pady=2)
            tk.Label(
                marco,
                text="  ",
                background=color,
                width=3,
                relief="solid",
                borderwidth=1,
            ).pack(side="left", padx=(0, 4))
            ttk.Label(marco, text=texto).pack(side="left")

    # ------------------------------------------------------------------
    # Estado y dibujo
    # ------------------------------------------------------------------
    def establecer_escenario(self, escenario: Escenario) -> None:
        self.escenario = escenario
        self.seleccion = None
        self._arrastre = None
        self.visualizador.establecer_escenario(escenario)
        self._actualizar_resumen()
        self._redibujar()

    def obtener_escenario(self) -> Escenario:
        return self.escenario

    def establecer_habilitado(self, habilitado: bool) -> None:
        """Bloquea la edición mientras se ejecuta una tarea."""
        self._habilitado = bool(habilitado)
        estado = "normal" if habilitado else "disabled"
        self._aplicar_estado(self, estado)

    def _aplicar_estado(self, widget, estado: str) -> None:
        for hijo in widget.winfo_children():
            if isinstance(
                hijo,
                (
                    ttk.Button,
                    ttk.Radiobutton,
                    ttk.Checkbutton,
                    ttk.Entry,
                    ttk.Combobox,
                ),
            ):
                try:
                    hijo.configure(state=estado)
                except tk.TclError:
                    pass
            self._aplicar_estado(hijo, estado)

    def mostrar_rutas(self, rutas) -> None:
        self.visualizador.mostrar_rutas(rutas)

    def limpiar_rutas(self) -> None:
        self.visualizador.limpiar_rutas()

    def _redibujar(self) -> None:
        self.visualizador.seleccion = self.seleccion
        self.visualizador.redibujar()

    def _actualizar_resumen(self) -> None:
        escenario = self.escenario
        demanda = sum(entrega.demanda for entrega in escenario.entregas)
        self.var_resumen.set(
            f"{escenario.resumen()} | demanda total={demanda:g} kg"
        )

    def _notificar_cambio(self) -> None:
        self._actualizar_resumen()
        self._redibujar()
        if self.al_cambiar:
            self.al_cambiar()

    def _estado(self, mensaje: str) -> None:
        if self.al_estado:
            self.al_estado(mensaje)

    def _cambiar_modo(self) -> None:
        self._estado(f"Modo: {MODOS.get(self.modo.get(), self.modo.get())}")

    # ------------------------------------------------------------------
    # Eventos del ratón
    # ------------------------------------------------------------------
    def _mover_raton(self, evento) -> None:
        celda = self.visualizador.celda_desde_evento(evento)
        self.var_coord.set(f"Celda: {celda}" if celda else "Celda: -")

    def _presionar(self, evento) -> None:
        if not self._habilitado:
            return
        celda = self.visualizador.celda_desde_evento(evento)
        if celda is None:
            return
        modo = self.modo.get()
        self._presionada = celda
        self.seleccion = celda
        self._redibujar()

        if modo == "inicio":
            self._mover_inicio(*celda)
            return
        if modo == "destino":
            self._mover_destino(*celda)
            return
        if modo == "entrega":
            self._alternar_entrega(*celda)
            return
        if modo == "estacion":
            self._alternar_estacion(*celda)
            return
        if modo == "obstaculo":
            self._alternar_obstaculo(*celda)
            return

        tipo, id_elemento = self._elemento_en(*celda)
        self._arrastre = (tipo, id_elemento, celda) if tipo != "vacio" else None
        self._redibujar()

    def _mover(self, evento) -> None:
        celda = self.visualizador.celda_desde_evento(evento)
        if celda:
            self.var_coord.set(f"Celda: {celda}")

    def _soltar(self, evento) -> None:
        if not self._habilitado or self.modo.get() != "seleccionar":
            self._arrastre = None
            return
        if not self._arrastre:
            return
        destino = self.visualizador.celda_desde_evento(evento)
        tipo, id_elemento, origen = self._arrastre
        self._arrastre = None
        if destino is None or destino == origen:
            return
        try:
            if tipo == "inicio":
                self.escenario.mover_inicio(*destino)
            elif tipo == "destino":
                self.escenario.mover_destino(*destino)
            elif tipo == "entrega" and id_elemento is not None:
                self.escenario.mover_entrega(id_elemento, *destino)
            elif tipo == "estacion":
                self.escenario.quitar_estacion(*origen)
                self.escenario.agregar_estacion(*destino)
            elif tipo == "obstaculo":
                self._mover_obstaculo(origen, destino)
            else:
                return
        except (ValueError, IndexError) as exc:
            self._estado(f"Movimiento inválido: {exc}")
            messagebox.showwarning("Movimiento inválido", str(exc))
            self.seleccion = origen
            self._redibujar()
            return
        self.seleccion = destino
        self._estado(f"Elemento movido a {destino}.")
        self._notificar_cambio()

    def _doble_clic(self, evento) -> None:
        if not self._habilitado:
            return
        celda = self.visualizador.celda_desde_evento(evento)
        if celda is None:
            return
        tipo, id_elemento = self._elemento_en(*celda)
        if tipo == "entrega" and id_elemento is not None:
            self._editar_entrega(id_elemento)
        elif tipo == "obstaculo":
            self._estado("Un obstáculo no tiene terreno editable; retírelo primero.")
        else:
            self._editar_caracteristicas_celda(celda)

    # ------------------------------------------------------------------
    # Acciones de edición
    # ------------------------------------------------------------------
    def _elemento_en(self, fila: int, columna: int) -> tuple[str, int | None]:
        if (fila, columna) == self.escenario.inicio:
            return "inicio", None
        if (fila, columna) == self.escenario.destino:
            return "destino", None
        for entrega in self.escenario.entregas:
            if entrega.posicion == (fila, columna):
                return "entrega", entrega.id
        if (fila, columna) in self.escenario.estaciones:
            return "estacion", None
        if (fila, columna) in self.escenario.obstaculos:
            return "obstaculo", None
        return "vacio", None

    def _mover_inicio(self, fila: int, columna: int) -> None:
        try:
            self.escenario.mover_inicio(fila, columna)
        except (ValueError, IndexError) as exc:
            self._estado(str(exc))
            messagebox.showwarning("Posición inválida", str(exc))
            return
        self._notificar_cambio()

    def _mover_destino(self, fila: int, columna: int) -> None:
        try:
            self.escenario.mover_destino(fila, columna)
        except (ValueError, IndexError) as exc:
            self._estado(str(exc))
            messagebox.showwarning("Posición inválida", str(exc))
            return
        self._notificar_cambio()

    def _alternar_entrega(self, fila: int, columna: int) -> None:
        tipo, id_elemento = self._elemento_en(fila, columna)
        if tipo == "entrega" and id_elemento is not None:
            entrega = self.escenario.obtener_entrega(id_elemento)
            self.escenario.eliminar_entrega(id_elemento)
            nombre = entrega.nombre if entrega else id_elemento
            self._estado(f"Entrega {nombre} eliminada de ({fila}, {columna}).")
            if self.seleccion == (fila, columna):
                self.seleccion = None
            self._notificar_cambio()
            return
        if tipo != "vacio":
            self._estado("No se puede añadir una entrega sobre otro elemento.")
            return
        self._agregar_entrega(fila, columna)

    def _agregar_entrega(self, fila: int, columna: int) -> None:
        demanda = simpledialog.askfloat(
            "Nueva entrega",
            f"Demanda de la entrega en ({fila}, {columna}) [kg]:",
            initialvalue=120.0,
            minvalue=0.0,
            parent=self,
        )
        if demanda is None:
            return
        try:
            self.escenario.agregar_entrega(fila, columna, demanda=demanda)
        except (ValueError, IndexError) as exc:
            self._estado(str(exc))
            messagebox.showwarning("Entrega inválida", str(exc))
            return
        self._estado(f"Entrega añadida en ({fila}, {columna}).")
        self._notificar_cambio()

    def _alternar_estacion(self, fila: int, columna: int) -> None:
        try:
            if (fila, columna) in self.escenario.estaciones:
                self.escenario.quitar_estacion(fila, columna)
                self._estado(f"Estación retirada de ({fila}, {columna}).")
            else:
                self.escenario.agregar_estacion(fila, columna)
                self._estado(f"Estación añadida en ({fila}, {columna}).")
        except (ValueError, IndexError) as exc:
            self._estado(str(exc))
            messagebox.showwarning("Estación inválida", str(exc))
            return
        self._notificar_cambio()

    def _alternar_obstaculo(self, fila: int, columna: int) -> None:
        try:
            if (fila, columna) in self.escenario.obstaculos:
                self.escenario.quitar_obstaculo(fila, columna)
                self._estado(f"Obstáculo retirado de ({fila}, {columna}).")
            else:
                self.escenario.agregar_obstaculo(fila, columna)
                self._estado(f"Obstáculo añadido en ({fila}, {columna}).")
        except (ValueError, IndexError) as exc:
            self._estado(str(exc))
            messagebox.showwarning("Obstáculo inválido", str(exc))
            return
        self._notificar_cambio()

    def _mover_obstaculo(
        self, origen: tuple[int, int], destino: tuple[int, int]
    ) -> None:
        if destino in self.escenario.posiciones_ocupadas():
            raise ValueError("La celda destino está ocupada por un elemento.")
        if destino in self.escenario.obstaculos:
            raise ValueError("La celda destino ya contiene un obstáculo.")
        self.escenario.quitar_obstaculo(*origen)
        try:
            self.escenario.agregar_obstaculo(*destino)
        except Exception:
            self.escenario.agregar_obstaculo(*origen)
            raise

    # ------------------------------------------------------------------
    # Diálogo de características de celda
    # ------------------------------------------------------------------
    def _editar_caracteristicas_celda(self, celda: tuple[int, int]) -> None:
        fila, columna = celda
        if not self.escenario.es_transitable(fila, columna):
            messagebox.showwarning(
                "Celda no transitable",
                "Quite el obstáculo antes de editar el terreno de esta celda.",
            )
            return
        dialogo, _aceptar, _cancelar = self._construir_dialogo_celda(fila, columna)
        dialogo.wait_window()

    def _construir_dialogo_celda(
        self, fila: int, columna: int
    ) -> tuple[tk.Toplevel, ttk.Button, ttk.Button]:
        """Construye el diálogo de edición y devuelve sus botones.

        Se separa de :meth:`_editar_caracteristicas_celda` para poder probar
        que el botón Cancelar está visible y que cancelar no guarda cambios.
        """
        actual = self.escenario.obtener_celda(fila, columna)
        dialogo = tk.Toplevel(self)
        dialogo.title(f"Editar celda ({fila}, {columna})")
        dialogo.geometry("430x330")
        dialogo.minsize(430, 330)
        dialogo.transient(self.winfo_toplevel())
        dialogo.grab_set()
        dialogo.columnconfigure(0, weight=1)
        dialogo.rowconfigure(0, weight=1)

        contenido = ttk.Frame(dialogo, padding=14)
        contenido.grid(row=0, column=0, sticky="nsew")
        contenido.columnconfigure(1, weight=1)

        terreno_var = tk.StringVar(value=actual.terreno)
        factor_var = tk.StringVar(value=f"{actual.factor_resistencia:g}")
        congestion_var = tk.StringVar(value=f"{actual.congestion:g}")

        ttk.Label(contenido, text="Tipo de terreno:").grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        combo = ttk.Combobox(
            contenido,
            textvariable=terreno_var,
            values=list(TERRENOS_VALIDOS),
            state="readonly",
        )
        combo.grid(row=0, column=1, sticky="ew", pady=(0, 6))

        ttk.Label(contenido, text="Factor de resistencia:").grid(
            row=1, column=0, sticky="w", pady=(0, 6)
        )
        ttk.Entry(contenido, textvariable=factor_var).grid(
            row=1, column=1, sticky="ew", pady=(0, 6)
        )

        ttk.Label(contenido, text="Congestión (0-1):").grid(
            row=2, column=0, sticky="w", pady=(0, 6)
        )
        ttk.Entry(contenido, textvariable=congestion_var).grid(
            row=2, column=1, sticky="ew", pady=(0, 6)
        )

        ttk.Label(
            contenido,
            text=(
                "El color de la celda se actualiza según el terreno. El único "
                "texto que se dibuja dentro es el factor de resistencia."
            ),
            wraplength=380,
            foreground="#52606d",
        ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))

        def al_cambiar_terreno(_evento=None) -> None:
            sugerido = RESISTENCIA_POR_TERRENO.get(terreno_var.get(), 1.0)
            factor_var.set(f"{sugerido:g}")

        combo.bind("<<ComboboxSelected>>", al_cambiar_terreno)

        def aceptar() -> None:
            try:
                aplicar_caracteristicas_celda(
                    escenario=self.escenario,
                    fila=fila,
                    columna=columna,
                    terreno=terreno_var.get(),
                    factor_resistencia=float(factor_var.get().replace(",", ".")),
                    congestion=float(congestion_var.get().replace(",", ".")),
                    es_obstaculo=False,
                )
            except (ValueError, IndexError, tk.TclError) as exc:
                messagebox.showerror("Datos inválidos", str(exc), parent=dialogo)
                return
            dialogo.destroy()
            self._notificar_cambio()

        def cancelar() -> None:
            # No guarda nada: la celda conserva exactamente sus valores previos.
            dialogo.destroy()

        botones = ttk.Frame(dialogo, padding=(14, 10, 14, 14))
        botones.grid(row=1, column=0, sticky="ew")
        botones.columnconfigure(0, weight=1)
        botones.columnconfigure(1, weight=1)
        boton_aceptar = ttk.Button(
            botones, text="Aceptar", command=aceptar, width=14
        )
        boton_aceptar.grid(row=0, column=0, padx=(0, 6), sticky="e")
        boton_cancelar = ttk.Button(
            botones, text="Cancelar", command=cancelar, width=14
        )
        boton_cancelar.grid(row=0, column=1, padx=(6, 0), sticky="w")

        dialogo.protocol("WM_DELETE_WINDOW", cancelar)
        dialogo.update_idletasks()
        return dialogo, boton_aceptar, boton_cancelar

    def _editar_entrega(self, id_entrega: int) -> None:
        entrega = self.escenario.obtener_entrega(id_entrega)
        if entrega is None:
            return
        nombre = simpledialog.askstring(
            "Editar entrega",
            "Nombre de la entrega:",
            initialvalue=entrega.nombre,
            parent=self,
        )
        if nombre is None:
            return
        demanda = simpledialog.askfloat(
            "Editar entrega",
            "Demanda (kg):",
            initialvalue=entrega.demanda,
            minvalue=0.0,
            parent=self,
        )
        if demanda is None:
            return
        entrega.nombre = nombre.strip() or entrega.nombre
        entrega.demanda = demanda
        self._estado(f"Entrega {entrega.nombre} actualizada.")
        self._notificar_cambio()

    # ------------------------------------------------------------------
    # Validación
    # ------------------------------------------------------------------
    def validar_estructura(self) -> list[str]:
        errores = self.escenario.validar()
        if errores:
            mensaje = "Se encontraron errores:\n\n- " + "\n- ".join(errores)
            messagebox.showerror("Escenario inválido", mensaje)
        else:
            messagebox.showinfo("Validación", "La estructura del escenario es válida.")
        self._actualizar_resumen()
        return errores

    def validar_completa(self) -> dict:
        self._estado("Validando factibilidad...")
        resultado = validar_factibilidad(self.escenario)
        lineas = [
            f"Válido: {'sí' if resultado['valido'] else 'no'}",
            f"Hay solución factible: {'sí' if resultado['hay_solucion'] else 'no'}",
            f"Método: {resultado['metodo']}",
            f"Órdenes evaluadas: {resultado['evaluadas']}",
        ]
        if resultado["mejor_costo"] is not None:
            lineas.append(f"Mejor costo encontrado: {resultado['mejor_costo']:.4f}")
            lineas.append(f"Mejor orden: {resultado['mejor_orden']}")
        if resultado["errores"]:
            lineas.append("\nErrores:")
            lineas.extend(f"- {error}" for error in resultado["errores"])
        if resultado["advertencias"]:
            lineas.append("\nAdvertencias:")
            lineas.extend(f"- {aviso}" for aviso in resultado["advertencias"])
        texto = "\n".join(lineas)
        self._estado("Validación de factibilidad completada.")
        if resultado["hay_solucion"] and not resultado["errores"]:
            messagebox.showinfo("Factibilidad", texto)
        else:
            messagebox.showwarning("Factibilidad", texto)
        return resultado
