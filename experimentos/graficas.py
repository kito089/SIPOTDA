"""Gráficas generadas exclusivamente con los datos reales de una ejecución."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from modelos.resultados import ResultadoEjecucion  # noqa: E402
from modelos.solucion import Solucion  # noqa: E402

DIR_GRAFICAS = Path(__file__).resolve().parent.parent / "resultados" / "graficas"


def _guardar(fig, ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(ruta, dpi=140)
    plt.close(fig)
    return ruta


def _historial_aptitudes(resultado: ResultadoEjecucion) -> list[float]:
    metricas = resultado.metricas or {}
    aptitudes = metricas.get("historial_aptitudes") or []
    if aptitudes:
        return [float(valor) for valor in aptitudes]
    objetivos = metricas.get("historial_objetivos") or []
    return [1.0 / (1.0 + max(0.0, float(valor))) for valor in objetivos]


def generar_graficas_planificacion(
    solucion: Solucion,
    resultado: ResultadoEjecucion,
    directorio: str | Path | None = None,
) -> list[Path]:
    """Genera y guarda las gráficas obligatorias de la planificación.

    - mejor aptitud por generación;
    - evolución acumulada de tiempo y combustible por trayecto;
    - tiempo y combustible de cada trayecto.
    """
    destino = Path(directorio or DIR_GRAFICAS)
    destino.mkdir(parents=True, exist_ok=True)
    rutas: list[Path] = []

    # 1. Mejor aptitud por generación.
    aptitudes = _historial_aptitudes(resultado)
    if aptitudes:
        fig, eje = plt.subplots(figsize=(7, 4))
        eje.plot(range(len(aptitudes)), aptitudes, color="#1f4e79", linewidth=2)
        eje.set_title("Mejor aptitud por generación")
        eje.set_xlabel("Generación")
        eje.set_ylabel("Aptitud = 1 / (1 + costo objetivo)")
        eje.grid(True, alpha=0.3)
        rutas.append(_guardar(fig, destino / "mejor_aptitud_por_generacion.png"))

    tramos = list(solucion.rutas)
    if tramos:
        indices = list(range(1, len(tramos) + 1))
        tiempos = [max(0.0, tramo.tiempo) for tramo in tramos]
        combustibles = [max(0.0, tramo.combustible) for tramo in tramos]

        # 2. Evolución acumulada por trayecto.
        fig, ejes = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
        acumulado_tiempo: list[float] = []
        acumulado_combustible: list[float] = []
        total_t = 0.0
        total_c = 0.0
        for tiempo, combustible in zip(tiempos, combustibles):
            total_t += tiempo
            total_c += combustible
            acumulado_tiempo.append(total_t)
            acumulado_combustible.append(total_c)
        ejes[0].plot(indices, acumulado_tiempo, color="#1f4e79", marker="o")
        ejes[0].set_ylabel("Tiempo acumulado (min)")
        ejes[0].grid(True, alpha=0.3)
        ejes[0].set_title("Evolución acumulada de tiempo y combustible")
        ejes[1].plot(indices, acumulado_combustible, color="#b26a00", marker="o")
        ejes[1].set_ylabel("Combustible acumulado (L)")
        ejes[1].set_xlabel("Trayecto")
        ejes[1].grid(True, alpha=0.3)
        rutas.append(_guardar(fig, destino / "evolucion_tiempo_combustible.png"))

        # 3. Tiempo y combustible por trayecto.
        fig, eje = plt.subplots(figsize=(8, 4))
        eje.bar([i - 0.2 for i in indices], tiempos, width=0.4, label="Tiempo (min)", color="#1f4e79")
        eje.set_ylabel("Tiempo (min)")
        eje.set_xlabel("Trayecto")
        eje.set_xticks(indices)
        segundo = eje.twinx()
        segundo.bar([i + 0.2 for i in indices], combustibles, width=0.4, label="Combustible (L)", color="#b26a00")
        segundo.set_ylabel("Combustible (L)")
        lineas, etiquetas = eje.get_legend_handles_labels()
        lineas2, etiquetas2 = segundo.get_legend_handles_labels()
        eje.legend(lineas + lineas2, etiquetas + etiquetas2, loc="upper right")
        eje.set_title("Tiempo y combustible por trayecto")
        rutas.append(_guardar(fig, destino / "tiempo_combustible_por_trayecto.png"))

        # 4. Evolución real del nivel de combustible (consumos y recargas).
        capacidad = float(getattr(solucion, "capacidad_tanque", 0.0) or 0.0)
        reserva = float(getattr(solucion, "reserva_seguridad", 0.0) or 0.0)
        niveles = [float(getattr(solucion, "combustible_inicial", 0.0) or 0.0)]
        etiquetas = ["Inicio"]
        for indice, tramo in enumerate(tramos, start=1):
            niveles.append(float(tramo.nivel_despues))
            etiquetas.append(f"T{indice}")
            if tramo.recarga and tramo.recarga_litros > 1e-9:
                niveles.append(float(tramo.nivel_tras_recarga))
                etiquetas.append(f"R{indice}")
        if niveles[0] > 0.0 or any(valor > 0.0 for valor in niveles[1:]):
            fig, eje = plt.subplots(figsize=(8, 4))
            eje.plot(
                range(len(niveles)),
                niveles,
                color="#1f4e79",
                marker="o",
                linewidth=2,
                label="Nivel del tanque (L)",
            )
            if capacidad > 0:
                eje.axhline(
                    capacidad,
                    color="#555555",
                    linestyle="--",
                    linewidth=1,
                    label=f"Capacidad ({capacidad:g} L)",
                )
            if reserva > 0:
                eje.axhline(
                    reserva,
                    color="#b00020",
                    linestyle=":",
                    linewidth=1.5,
                    label=f"Reserva ({reserva:g} L)",
                )
            eje.set_xticks(range(len(niveles)))
            eje.set_xticklabels(etiquetas, rotation=45, ha="right", fontsize=8)
            eje.set_xlabel("Desplazamiento (T) y recarga (R)")
            eje.set_ylabel("Combustible (L)")
            eje.set_title("Evolución del combustible durante la ruta")
            eje.grid(True, alpha=0.3)
            eje.legend(loc="best")
            rutas.append(_guardar(fig, destino / "evolucion_combustible.png"))

    return rutas
