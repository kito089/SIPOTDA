"""Orquestación del flujo completo MLP + A* + algoritmos genéticos + FuelManager.

``ejecutar_todo`` es el único punto de entrada que usa la interfaz para
planificar.  Recibe la configuración validada y un modelo MLP ya cargado;
nunca inventa datos ni presenta como éxito una ruta que vulnere restricciones.
"""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

from algoritmos.algoritmo_genetico import algoritmo_genetico
from algoritmos.comun import PlanificadorRutas
from configuracion.parametros import combinar_parametros, validar_parametros
from experimentos.graficas import DIR_GRAFICAS, generar_graficas_planificacion
from gestion_archivos.exportar_resultados import (
    exportar_resultados_csv,
    guardar_planificacion_json,
)
from modelos.escenario import Escenario
from modelos.resultados import ResultadoEjecucion

RAIZ = Path(__file__).resolve().parent.parent
DIR_CSV = RAIZ / "resultados" / "csv"
DIR_PLAN = RAIZ / "resultados"


def _construir_plan(
    escenario: Escenario,
    solucion,
    resultado: ResultadoEjecucion,
    config: dict,
    metricas_mlp: dict,
) -> dict:
    rutas = [
        {
            "origen_nombre": tramo.origen_nombre,
            "destino_nombre": tramo.destino_nombre,
            "origen": list(tramo.origen),
            "destino": list(tramo.destino),
            "camino": [list(posicion) for posicion in tramo.camino],
            "pasos": tramo.pasos,
            "tiempo": round(tramo.tiempo, 6),
            "combustible": round(tramo.combustible, 6),
            "recarga": tramo.recarga,
            "algoritmo": tramo.algoritmo,
            "carga": round(tramo.carga, 6),
            "nivel_antes": round(tramo.nivel_antes, 6),
            "nivel_despues": round(tramo.nivel_despues, 6),
            "recarga_litros": round(tramo.recarga_litros, 6),
            "nivel_tras_recarga": round(tramo.nivel_tras_recarga, 6),
        }
        for tramo in solucion.rutas
    ]
    nombres = [
        escenario.obtener_entrega(id_entrega).nombre
        if escenario.obtener_entrega(id_entrega)
        else f"E{id_entrega}"
        for id_entrega in solucion.orden_entregas
    ]
    metricas = resultado.metricas or {}
    historial = {
        "aptitudes": metricas.get("historial_aptitudes", []),
        "objetivos": metricas.get("historial_objetivos", []),
        "costos": metricas.get("historial_costos", []),
        "promedios": metricas.get("historial_promedios", []),
        "diversidad": metricas.get("historial_diversidad", []),
    }
    vehiculo = config["vehiculo"]
    justificacion = [
        "Orden de entregas optimizado con un algoritmo genético de permutaciones.",
        "Cada tramo se calculó con A* sobre la cuadrícula, sin diagonales y sin "
        "atravesar obstáculos.",
        "Tiempo y combustible se estimaron con el MLP cargado; la carga y el "
        "combustible se actualizaron tras cada entrega.",
        "FuelManager insertó recargas cuando el trayecto no cabía en la autonomía "
        "sin tocar la reserva de seguridad.",
        f"Función objetivo: λ={config['astar']['lambda']:g} · tiempo/"
        f"{config['astar']['tiempo_referencia']:g} + (1-λ) · combustible/"
        f"{config['astar']['combustible_referencia']:g}.",
    ]
    return {
        "id_plan": f"plan-{int(time.time())}",
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "escenario_id": escenario.id,
        "nombre_escenario": escenario.nombre,
        "plan_valido": bool(solucion.valida),
        "orden_entregas": list(solucion.orden_entregas),
        "nombres_entregas": nombres,
        "rutas": rutas,
        "costo_total": round(solucion.costo_total, 6),
        "costo_objetivo": round(solucion.costo_objetivo, 6),
        "pasos": solucion.pasos,
        "longitud_ruta": solucion.longitud_ruta,
        "tiempo_total": round(solucion.tiempo_consumido, 6),
        "combustible_consumido": round(solucion.combustible_consumido, 6),
        "combustible_restante": round(solucion.combustible_restante, 6),
        "combustible_inicial": round(solucion.combustible_inicial, 6),
        "capacidad_tanque": round(solucion.capacidad_tanque, 6),
        "reserva_seguridad": round(solucion.reserva_seguridad, 6),
        "autonomia_inicial": round(solucion.autonomia_inicial, 6),
        "recargas": solucion.recargas,
        "recargas_detalle": list(solucion.detalle.get("recargas_detalle", [])),
        "estaciones_visitadas": list(
            solucion.detalle.get("estaciones_visitadas", [])
        ),
        "motivo_combustible": solucion.detalle.get("motivo_combustible", ""),
        "eventos_combustible": list(
            solucion.detalle.get("combustible", {}).get("eventos", [])
        ),
        "carga_inicial": round(solucion.carga_inicial, 6),
        "demanda_total": round(sum(e.demanda for e in escenario.entregas), 6),
        "vehiculo": dict(vehiculo),
        "configuracion": config,
        "metricas": {
            "factibilidad": bool(solucion.valida),
            "violaciones": list(solucion.violaciones),
            "distancia_km": solucion.pasos,
            "tiempo_min": round(solucion.tiempo_consumido, 6),
            "combustible_consumido_l": round(solucion.combustible_consumido, 6),
            "combustible_restante_l": round(solucion.combustible_restante, 6),
            "recargas": solucion.recargas,
            "generaciones": metricas.get("generaciones_ejecutadas", 0),
            "generaciones_solicitadas": metricas.get("generaciones_solicitadas", 0),
            "evaluaciones": metricas.get("evaluaciones", 0),
            "mejor_aptitud": metricas.get("mejor_aptitud", 0.0),
            "poblacion": metricas.get("poblacion", 0),
            "semilla": resultado.semilla,
        },
        "historial": historial,
        "metricas_mlp": metricas_mlp,
        "estaciones": [list(estacion) for estacion in escenario.estaciones],
        "justificacion": justificacion,
        "detalle": dict(solucion.detalle),
    }


def ejecutar_todo(
    escenario: Escenario,
    parametros: dict | None = None,
    modelo=None,
    *,
    generar_graficas: bool = True,
    guardar: bool = True,
) -> dict:
    """Ejecuta el flujo completo y devuelve resultados listos para la interfaz.

    Pasos:
    1. Validar configuración y escenario.
    2. Exigir un MLP cargado (no se usan datos aleatorios).
    3. Optimizar el orden con el algoritmo genético (A* + MLP por individuo).
    4. Construir la solución final con FuelManager y recargas.
    5. Generar gráficas y guardar resultados reales.
    """
    inicio = time.perf_counter()
    config = combinar_parametros(parametros if parametros is not None else escenario.configuracion())

    errores_config = validar_parametros(config)
    if errores_config:
        raise ValueError(
            "Configuración inválida:\n- " + "\n- ".join(errores_config)
        )

    errores_escenario = escenario.validar()
    if errores_escenario:
        raise ValueError(
            "Escenario inválido:\n- " + "\n- ".join(errores_escenario)
        )

    if modelo is None:
        raise ValueError(
            "El modelo MLP no está cargado. Entrene o cargue el modelo antes de "
            "ejecutar la planificación."
        )

    ga = config["algoritmo_genetico"]
    planificador = PlanificadorRutas(escenario, modelo=modelo, config=config)
    resultado = algoritmo_genetico(
        escenario=escenario,
        semilla=int(ga["semilla"]),
        tamano_poblacion=int(ga["tamano_poblacion"]),
        generaciones=int(ga["generaciones"]),
        prob_cruza=float(ga["prob_cruza"]),
        prob_mutacion=float(ga["prob_mutacion"]),
        elitismo=int(ga["elitismo"]),
        tamano_torneo=int(ga["tamano_torneo"]),
        max_evaluaciones=int(ga["max_evaluaciones"]),
        planificador=planificador,
    )
    solucion = resultado.solucion
    if solucion is None or not solucion.valida:
        detalle = "; ".join(solucion.violaciones) if solucion else "sin solución"
        raise ValueError(
            "El algoritmo genético no encontró una solución factible. " + detalle
        )

    metricas_mlp = dict(getattr(modelo, "metricas", {}) or {})
    plan = _construir_plan(escenario, solucion, resultado, config, metricas_mlp)

    graficas: list[Path] = []
    if generar_graficas:
        graficas = generar_graficas_planificacion(solucion, resultado, DIR_GRAFICAS)

    archivos: dict[str, object] = {}
    if guardar:
        DIR_CSV.mkdir(parents=True, exist_ok=True)
        DIR_PLAN.mkdir(parents=True, exist_ok=True)
        ruta_plan = DIR_PLAN / "planificacion_final.json"
        ruta_csv = DIR_CSV / "ultima_ejecucion.csv"
        guardar_planificacion_json(plan, ruta_plan)
        exportar_resultados_csv([resultado], ruta_csv)
        archivos = {
            "planificacion": str(ruta_plan),
            "resultados_completos": str(ruta_csv),
            "graficas": [str(ruta) for ruta in graficas],
        }
    else:
        archivos = {"graficas": [str(ruta) for ruta in graficas]}

    return {
        "resultados": [resultado],
        "plan": plan,
        "graficas": [str(ruta) for ruta in graficas],
        "archivos": archivos,
        "errores": [],
        "tiempo_total": time.perf_counter() - inicio,
        "metricas_mlp": metricas_mlp,
        "configuracion": config,
        "solucion": solucion,
    }


def construir_planificacion_final(
    escenario: Escenario,
    parametros: dict | None = None,
    modelo=None,
    *,
    generar_graficas: bool = True,
    guardar: bool = True,
) -> dict:
    """Alias compatible con el flujo anterior."""
    return ejecutar_todo(
        escenario,
        parametros,
        modelo,
        generar_graficas=generar_graficas,
        guardar=guardar,
    )
