"""Configuración centralizada de SIPOTDA.

Todas las secciones del sistema (vehículo, A*, algoritmo genético y modelo)
tienen aquí un valor predeterminado documentado.  Un escenario puede
sobrescribir cualquier valor; los campos ausentes se completan con estos
predeterminados, de modo que nunca exista una configuración vacía.

Unidades
--------
- ``vehiculo.capacidad_carga`` y ``carga_inicial``: kilogramos (kg).
- ``vehiculo.capacidad_tanque``, ``combustible_inicial`` y
  ``reserva_seguridad``: litros (L).
- ``vehiculo.velocidad_promedio``: kilómetros por hora (km/h).  Cada celda de
  la cuadrícula representa un kilómetro de recorrido.
- ``astar.tiempo_referencia``: minutos; ``astar.combustible_referencia``: litros.
  Se usan para normalizar ambos objetivos antes de combinarlos con ``λ``.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any


PREDETERMINADOS: dict[str, dict[str, Any]] = {
    "vehiculo": {
        "capacidad_carga": 1000.0,
        "carga_inicial": 500.0,
        "capacidad_tanque": 60.0,
        "combustible_inicial": 45.0,
        "reserva_seguridad": 5.0,
        "velocidad_promedio": 40.0,
    },
    "astar": {
        "lambda": 0.5,
        "tiempo_referencia": 100.0,
        "combustible_referencia": 10.0,
    },
    "algoritmo_genetico": {
        "tamano_poblacion": 50,
        "generaciones": 100,
        "prob_cruza": 0.8,
        "prob_mutacion": 0.1,
        "tamano_torneo": 3,
        "elitismo": 2,
        "semilla": 42,
        "max_evaluaciones": 20000,
    },
    "mlp": {
        "n_oculto": 12,
        "learning_rate": 0.05,
        "epocas": 400,
        "lote_tamanio": 32,
        "semilla": 42,
        "muestras": 4000,
    },
}


def valores_predeterminados() -> dict[str, dict[str, Any]]:
    """Copia independiente de la configuración predeterminada."""
    return copy.deepcopy(PREDETERMINADOS)


def combinar_parametros(datos: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    """Completa ``datos`` con los predeterminados sin alterar el original.

    Solo se combinan diccionarios de primer nivel; cualquier valor presente en
    ``datos`` (incluido ``0`` o ``0.0``) tiene prioridad sobre el predeterminado.
    """
    base = valores_predeterminados()
    if not datos:
        return base
    for seccion, valores in datos.items():
        if isinstance(valores, dict) and isinstance(base.get(seccion), dict):
            base[seccion].update(valores)
        else:
            base[seccion] = copy.deepcopy(valores)
    return base


def _numero(config: dict, seccion: str, clave: str) -> float | None:
    try:
        valor = float(config[seccion][clave])
    except (KeyError, TypeError, ValueError):
        return None
    return valor if valor == valor and abs(valor) != float("inf") else None


def validar_parametros(config: dict[str, Any]) -> list[str]:
    """Valida la configuración completa y devuelve mensajes por campo."""
    errores: list[str] = []
    config = combinar_parametros(config)

    def exigir(seccion: str, clave: str, mensaje: str) -> float | None:
        valor = _numero(config, seccion, clave)
        if valor is None:
            errores.append(f"{mensaje}: valor numérico ausente.")
        return valor

    capacidad = exigir("vehiculo", "capacidad_carga", "Capacidad de carga")
    if capacidad is not None and capacidad <= 0:
        errores.append("Capacidad de carga: debe ser mayor que 0 kg.")

    carga = exigir("vehiculo", "carga_inicial", "Carga inicial")
    if carga is not None and carga < 0:
        errores.append("Carga inicial: no puede ser negativa.")
    if capacidad is not None and carga is not None and carga > capacidad:
        errores.append("Carga inicial: no puede superar la capacidad de carga.")

    tanque = exigir("vehiculo", "capacidad_tanque", "Capacidad del tanque")
    if tanque is not None and tanque <= 0:
        errores.append("Capacidad del tanque: debe ser mayor que 0 L.")

    combustible = exigir("vehiculo", "combustible_inicial", "Combustible inicial")
    if combustible is not None and combustible < 0:
        errores.append("Combustible inicial: no puede ser negativo.")
    if tanque is not None and combustible is not None and combustible > tanque:
        errores.append("Combustible inicial: no puede superar la capacidad del tanque.")

    reserva = exigir("vehiculo", "reserva_seguridad", "Reserva de seguridad")
    if reserva is not None and reserva < 0:
        errores.append("Reserva de seguridad: no puede ser negativa.")
    if tanque is not None and reserva is not None and reserva > tanque:
        errores.append("Reserva de seguridad: no puede superar la capacidad del tanque.")
    if combustible is not None and reserva is not None and combustible < reserva:
        # La reserva es un margen que nunca se consume (autonomía = nivel -
        # reserva).  Iniciar por debajo de ella deja 0 L útiles: ningún
        # desplazamiento sería posible y tampoco existiría estrategia de
        # recarga, porque repostar exige llegar a una estación.  Se rechaza
        # aquí, con mensaje por campo, en lugar de fallar la planificación con
        # un motivo genérico.
        errores.append(
            "Combustible inicial: "
            f"{combustible:g} L es inferior a la reserva de seguridad "
            f"({reserva:g} L); la autonomía útil sería 0 L y no se podría "
            "iniciar el recorrido."
        )

    velocidad = exigir("vehiculo", "velocidad_promedio", "Velocidad promedio")
    if velocidad is not None and velocidad <= 0:
        errores.append("Velocidad promedio: debe ser mayor que 0 km/h.")

    lam = exigir("astar", "lambda", "Ponderación λ")
    if lam is not None and not 0.0 <= lam <= 1.0:
        errores.append("Ponderación λ: debe estar entre 0 y 1.")

    tiempo_ref = exigir("astar", "tiempo_referencia", "Tiempo de referencia")
    if tiempo_ref is not None and tiempo_ref <= 0:
        errores.append("Tiempo de referencia: debe ser mayor que 0.")

    combustible_ref = exigir(
        "astar", "combustible_referencia", "Combustible de referencia"
    )
    if combustible_ref is not None and combustible_ref <= 0:
        errores.append("Combustible de referencia: debe ser mayor que 0.")

    poblacion = exigir(
        "algoritmo_genetico", "tamano_poblacion", "Tamaño de población"
    )
    if poblacion is not None:
        if poblacion != int(poblacion) or poblacion < 2:
            errores.append("Tamaño de población: debe ser un entero mayor o igual a 2.")
    generaciones = exigir(
        "algoritmo_genetico", "generaciones", "Número de generaciones"
    )
    if generaciones is not None and (generaciones != int(generaciones) or generaciones < 1):
        errores.append("Número de generaciones: debe ser un entero mayor que 0.")

    cruza = exigir("algoritmo_genetico", "prob_cruza", "Probabilidad de cruza")
    if cruza is not None and not 0.0 <= cruza <= 1.0:
        errores.append("Probabilidad de cruza: debe estar entre 0 y 1.")
    mutacion = exigir(
        "algoritmo_genetico", "prob_mutacion", "Probabilidad de mutación"
    )
    if mutacion is not None and not 0.0 <= mutacion <= 1.0:
        errores.append("Probabilidad de mutación: debe estar entre 0 y 1.")

    torneo = exigir("algoritmo_genetico", "tamano_torneo", "Tamaño del torneo")
    if torneo is not None and (torneo != int(torneo) or torneo < 1):
        errores.append("Tamaño del torneo: debe ser un entero mayor que 0.")
    if torneo is not None and poblacion is not None and torneo > poblacion:
        errores.append("Tamaño del torneo: no puede superar el tamaño de población.")

    elitismo = exigir("algoritmo_genetico", "elitismo", "Elitismo")
    if elitismo is not None and (elitismo != int(elitismo) or elitismo < 0):
        errores.append("Elitismo: debe ser un entero mayor o igual a 0.")
    if elitismo is not None and poblacion is not None and elitismo >= poblacion:
        errores.append("Elitismo: debe ser menor que el tamaño de población.")

    try:
        semilla = config["algoritmo_genetico"].get("semilla")
        if semilla is None or int(semilla) < 0:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        errores.append("Semilla: debe ser un entero no negativo.")

    try:
        max_eval = int(config["algoritmo_genetico"].get("max_evaluaciones", 0))
        if max_eval <= 0:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        errores.append("Máximo de evaluaciones: debe ser un entero mayor que 0.")

    return errores


def cargar_archivo(ruta: str | Path | None = None) -> dict[str, Any]:
    """Carga overrides desde ``configuracion/parametros.json`` si existe."""
    if ruta is None:
        ruta = Path(__file__).resolve().parent / "parametros.json"
    path = Path(ruta)
    if not path.exists():
        return valores_predeterminados()
    with path.open("r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    if not isinstance(datos, dict):
        raise ValueError("El archivo de parámetros debe contener un objeto JSON.")
    return combinar_parametros(datos)


def guardar_archivo(config: dict[str, Any], ruta: str | Path | None = None) -> Path:
    if ruta is None:
        ruta = Path(__file__).resolve().parent / "parametros.json"
    path = Path(ruta)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as archivo:
        json.dump(combinar_parametros(config), archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")
    return path
