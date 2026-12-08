"""Exportación de resultados a CSV y de la planificación a JSON."""

from __future__ import annotations

import csv
import json
import os
import tempfile
from pathlib import Path
from typing import Iterable

from modelos.resultados import COLUMNAS_CSV, ResultadoEjecucion

from .errores import ErrorArchivo


def _escribir_csv(filas: list[dict], columnas: list[str], ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporal = tempfile.mkstemp(
        prefix=ruta.stem + "_", suffix=".tmp", dir=str(ruta.parent)
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=columnas, extrasaction="ignore")
            escritor.writeheader()
            for fila in filas:
                escritor.writerow(fila)
        os.replace(temporal, ruta)
    except OSError as exc:
        if os.path.exists(temporal):
            os.unlink(temporal)
        raise ErrorArchivo(f"No se pudo escribir {ruta}: {exc}") from exc
    return ruta


def exportar_resultados_csv(
    resultados: Iterable[ResultadoEjecucion],
    ruta: str | Path,
) -> Path:
    """Exporta una lista de resultados a CSV con columnas estables."""
    filas = [resultado.a_fila_csv() for resultado in resultados]
    return _escribir_csv(filas, list(COLUMNAS_CSV), Path(ruta))


def guardar_planificacion_json(plan: dict, ruta: str | Path) -> Path:
    """Guarda la planificación final en JSON de forma atómica."""
    path = Path(ruta)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporal = tempfile.mkstemp(
        prefix=path.stem + "_", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
            json.dump(plan, archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")
        os.replace(temporal, path)
    except OSError as exc:
        if os.path.exists(temporal):
            os.unlink(temporal)
        raise ErrorArchivo(f"No se pudo guardar {path}: {exc}") from exc
    return path


def leer_resultados_csv(ruta: str | Path) -> list[dict]:
    """Lee un CSV de resultados y devuelve sus filas como diccionarios."""
    path = Path(ruta)
    if not path.exists():
        raise ErrorArchivo(f"No existe el archivo: {path}")
    try:
        with path.open("r", encoding="utf-8", newline="") as archivo:
            return list(csv.DictReader(archivo))
    except OSError as exc:
        raise ErrorArchivo(f"No se pudo leer {path}: {exc}") from exc
