"""Pruebas automáticas de SIPOTDA (interfaz, modelo de datos, MLP y algoritmos).

Cubren los requisitos funcionales del sistema actual:

- arranque de la aplicación y organización de la interfaz;
- modelo de celdas, escenarios, compatibilidad y persistencia;
- generación del dataset, entrenamiento, evaluación y carga del MLP;
- A*, algoritmo genético, FuelManager y flujo integral;
- validaciones y efecto real de los parámetros de la interfaz.

Las pruebas de interfaz se omiten automáticamente si no hay un servidor
gráfico disponible.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from algoritmos.algoritmo_genetico import algoritmo_genetico
from algoritmos.astar import buscar_ruta
from algoritmos.comun import PlanificadorRutas, normalizar_orden
from configuracion.parametros import (
    combinar_parametros,
    validar_parametros,
    valores_predeterminados,
)
from experimentos.datos_mlp import dividir_dataset, generar_dataset
from experimentos.ejecutar_experimentos import ejecutar_todo
from experimentos.graficas import generar_graficas_planificacion
from experimentos.modelo_mlp import (
    ESTADO_CARGADO,
    ESTADO_ERROR,
    ESTADO_NO_CARGADO,
    ModeloMLP,
    cargar_modelo,
    entrenar_modelo,
    estado_modelo,
)
from gestion_archivos.errores import ErrorArchivo
from gestion_archivos.guardar_escenario import guardar_escenario
from gestion_archivos.lector_json import cargar_escenario
from gestion_archivos.validar_escenario import validar_factibilidad
from interfaz.componentes import COLORES_TERRENO
from modelos.celda import Celda
from modelos.escenario import Escenario
from modelos.fisica import estimar_tramo
from modelos.fuel_manager import FuelManager
from modelos.solucion import Solucion


PDF = RAIZ / "escenarios"

try:  # La interfaz Tkinter puede no estar disponible en un entorno sin pantalla.
    import tkinter as tk

    _raiz_prueba = tk.Tk()
    _raiz_prueba.withdraw()
    _raiz_prueba.destroy()
    TK_DISPONIBLE = True
except Exception:  # pragma: no cover - depende del entorno
    tk = None  # type: ignore[assignment]
    TK_DISPONIBLE = False


def _requiere_tk(clase):
    if not TK_DISPONIBLE:
        clase = unittest.skip("No hay servidor gráfico disponible")(clase)
    return clase


class BaseConModelo(unittest.TestCase):
    """Entrena una vez un modelo pequeño para las pruebas que lo necesitan."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._directorio = tempfile.TemporaryDirectory()
        cls.ruta_modelo = Path(cls._directorio.name) / "modelo_prueba.json"
        cls.modelo = entrenar_modelo(
            {
                "mlp": {
                    "n_oculto": 8,
                    "learning_rate": 0.08,
                    "epocas": 50,
                    "lote_tamanio": 64,
                    "semilla": 7,
                    "muestras": 500,
                }
            },
            cls.ruta_modelo,
        )
        cls.escenario = cargar_escenario(PDF / "escenario_predeterminado.json")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._directorio.cleanup()


class PruebasParametros(unittest.TestCase):
    def test_01_parametros_predeterminados_completos_y_validos(self) -> None:
        config = combinar_parametros(None)
        self.assertEqual(set(config), {"vehiculo", "astar", "algoritmo_genetico", "mlp"})
        for seccion, valores in valores_predeterminados().items():
            for clave, valor in valores.items():
                self.assertIn(clave, config[seccion])
                self.assertEqual(config[seccion][clave], valor)
        self.assertEqual(validar_parametros(config), [])
        # Cero no es vacío: se conserva si el usuario lo indica.
        personalizado = combinar_parametros({"vehiculo": {"carga_inicial": 0}})
        self.assertEqual(personalizado["vehiculo"]["carga_inicial"], 0.0)

    def test_02_parametros_invalidos_se_rechazan_por_campo(self) -> None:
        config = combinar_parametros(
            {
                "vehiculo": {
                    "capacidad_carga": 0,
                    "combustible_inicial": 100,
                    "capacidad_tanque": 50,
                    "reserva_seguridad": 0,
                    "velocidad_promedio": 0,
                },
                "astar": {"lambda": 1.5, "tiempo_referencia": 0},
                "algoritmo_genetico": {"tamano_poblacion": 1, "elitismo": 5},
            }
        )
        errores = "\n".join(validar_parametros(config))
        for texto in (
            "Capacidad de carga",
            "Combustible inicial",
            "Velocidad promedio",
            "Ponderación λ",
            "Tiempo de referencia",
            "Tamaño de población",
            "Elitismo",
        ):
            self.assertIn(texto, errores)


class PruebasEscenarios(unittest.TestCase):
    def test_03_todos_los_escenarios_se_cargan_y_conservan_celdas(self) -> None:
        archivos = sorted(PDF.glob("*.json"))
        self.assertGreaterEqual(len(archivos), 4)
        for ruta in archivos:
            escenario = cargar_escenario(ruta, validar=False)
            self.assertEqual((escenario.filas, escenario.columnas), (12, 12))
            self.assertEqual(len(escenario.celdas), 12)
            self.assertEqual(len(escenario.celdas[0]), 12)
            self.assertTrue(hasattr(escenario.celdas[0][0], "factor_resistencia"))
            # Ida y vuelta completa en memoria.
            copia = Escenario.desde_dict(escenario.a_dict())
            self.assertEqual(copia.resumen(), escenario.resumen())
            self.assertEqual(
                copia.celdas[3][4].terreno, escenario.celdas[3][4].terreno
            )

    def test_04_escenario_bloqueado_es_infactible(self) -> None:
        escenario = cargar_escenario(PDF / "escenario_bloqueado.json", validar=False)
        resultado = validar_factibilidad(escenario)
        self.assertFalse(resultado["hay_solucion"])
        self.assertTrue(resultado["errores"])

    def test_05_compatibilidad_con_escenario_antiguo(self) -> None:
        escenario = cargar_escenario(PDF / "escenario_predeterminado.json")
        datos = escenario.a_dict()
        datos.pop("celdas")
        datos.pop("parametros")
        datos["costos"] = [
            [1.0 for _ in range(12)] for _ in range(12)
        ]
        datos["costos"][2][3] = 0.7
        datos["costos"][4][5] = 2.0
        datos["recursos"] = {"combustible": 50}  # campo heredado ignorado
        antiguo = Escenario.desde_dict(datos)
        self.assertEqual(antiguo.celdas[2][3].terreno, "carretera")
        self.assertEqual(antiguo.celdas[4][5].terreno, "dificil")
        self.assertEqual(antiguo.celdas[2][3].factor_resistencia, 0.7)
        self.assertEqual(antiguo.parametros, valores_predeterminados())

    def test_06_guardar_y_cargar_conserva_caracteristicas(self) -> None:
        escenario = cargar_escenario(PDF / "escenario_predeterminado.json")
        escenario.celdas[3][4].terreno = "dificil"
        escenario.celdas[3][4].factor_resistencia = 1.9
        escenario.celdas[3][4].congestion = 0.4
        escenario.agregar_estacion(5, 5)
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "escenario.json"
            guardar_escenario(escenario, ruta, sobrescribir=True)
            recuperado = cargar_escenario(ruta, validar=False)
        celda = recuperado.celdas[3][4]
        self.assertEqual(celda.terreno, "dificil")
        self.assertAlmostEqual(celda.factor_resistencia, 1.9)
        self.assertAlmostEqual(celda.congestion, 0.4)
        self.assertIn((5, 5), recuperado.estaciones)
        self.assertEqual(recuperado.parametros, escenario.parametros)


class PruebasDatasetMLP(BaseConModelo):
    def test_07_dataset_sintetico_valido(self) -> None:
        X, y = generar_dataset(muestras=300, semilla=11)
        self.assertEqual(X.shape, (300, 8))
        self.assertEqual(y.shape, (300, 2))
        self.assertTrue(np.all(np.isfinite(X)))
        self.assertTrue(np.all(np.isfinite(y)))
        self.assertTrue(np.all(y > 0))
        np.testing.assert_allclose(X[:, 7], X[:, 5] / X[:, 6], rtol=1e-9)
        self.assertGreaterEqual(float(X[:, 0].min()), 1.0)

    def test_08_dataset_tiene_relaciones_fisicas_coherentes(self) -> None:
        rapido = estimar_tramo(5.0, "carretera", 0.7, 0.0, 60.0, 100.0, 1000.0)
        lento = estimar_tramo(5.0, "dificil", 1.5, 0.8, 20.0, 900.0, 1000.0)
        self.assertGreater(lento[0], rapido[0])
        self.assertGreater(lento[1], rapido[1])

    def test_09_division_entrenamiento_validacion_prueba(self) -> None:
        X, y = generar_dataset(muestras=200, semilla=5)
        Xtr, Xva, Xte, ytr, yva, yte = dividir_dataset(X, y, semilla=5)
        self.assertEqual(
            (len(Xtr), len(Xva), len(Xte), len(ytr), len(yva), len(yte)),
            (140, 30, 30, 140, 30, 30),
        )
        # El conjunto de prueba es disjunto del de entrenamiento.
        self.assertEqual(len({tuple(f) for f in Xtr} & {tuple(f) for f in Xte}), 0)

    def test_10_mlp_entrena_y_reporta_mae_mse(self) -> None:
        metricas = self.modelo.metricas
        self.assertIn("validacion", metricas)
        self.assertIn("prueba", metricas)
        for conjunto in ("validacion", "prueba"):
            for clave in (
                "mae_tiempo",
                "mse_tiempo",
                "mae_combustible",
                "mse_combustible",
            ):
                valor = metricas[conjunto][clave]
                self.assertGreaterEqual(valor, 0.0)
                self.assertTrue(np.isfinite(valor))
        self.assertEqual(
            metricas["muestras"]["total"],
            sum(
                metricas["muestras"][parte]
                for parte in ("entrenamiento", "validacion", "prueba")
            ),
        )
        self.assertGreater(metricas["epocas_ejecutadas"], 0)

    def test_11_modelo_se_carga_sin_reentrenar(self) -> None:
        cargado = cargar_modelo(self.ruta_modelo)
        a = self.modelo.predecir_tramo(3.0, "normal", 1.0, 0.2, 40.0, 500.0, 1000.0)
        b = cargado.predecir_tramo(3.0, "normal", 1.0, 0.2, 40.0, 500.0, 1000.0)
        np.testing.assert_allclose(a, b, rtol=1e-9)
        self.assertEqual(estado_modelo(self.ruta_modelo)["estado"], ESTADO_CARGADO)
        self.assertEqual(
            estado_modelo(Path(self._directorio.name) / "no_existe.json")["estado"],
            ESTADO_NO_CARGADO,
        )

    def test_12_modelo_corrupto_reporta_error(self) -> None:
        ruta = Path(self._directorio.name) / "corrupto.json"
        ruta.write_text("{ esto no es json", encoding="utf-8")
        self.assertEqual(estado_modelo(ruta)["estado"], ESTADO_ERROR)
        with self.assertRaises(Exception):
            ModeloMLP.cargar(ruta)

    def test_13_inferencia_responde_a_las_caracteristicas(self) -> None:
        carretera = self.modelo.predecir_tramo(2.0, "carretera", 0.7, 0.0, 40.0, 0.0, 1000.0)
        dificil = self.modelo.predecir_tramo(2.0, "dificil", 1.5, 0.8, 40.0, 900.0, 1000.0)
        self.assertTrue(all(v >= 0.0 for v in carretera + dificil))
        self.assertGreater(dificil[0], carretera[0])
        self.assertGreater(dificil[1], carretera[1])
        con_carga = self.modelo.predecir_tramo(2.0, "normal", 1.0, 0.2, 40.0, 900.0, 1000.0)
        sin_carga = self.modelo.predecir_tramo(2.0, "normal", 1.0, 0.2, 40.0, 0.0, 1000.0)
        self.assertGreater(con_carga[0], sin_carga[0])
        self.assertGreater(con_carga[1], sin_carga[1])


class PruebasAlgoritmos(BaseConModelo):
    def test_14_astar_solo_movimiento_ortogonal(self) -> None:
        resultado = buscar_ruta(self.escenario, self.escenario.inicio, self.escenario.destino)
        self.assertTrue(resultado.exito)
        self.assertEqual(resultado.camino[0], self.escenario.inicio)
        self.assertEqual(resultado.camino[-1], self.escenario.destino)
        for (f1, c1), (f2, c2) in zip(resultado.camino, resultado.camino[1:]):
            self.assertEqual(abs(f1 - f2) + abs(c1 - c2), 1)
            self.assertTrue(self.escenario.es_transitable(f1, c1))
        self.assertGreater(resultado.costo, 0.0)

    def test_15_astar_respeta_obstaculos_y_objetivo_bloqueado(self) -> None:
        escenario = self.escenario.clonar()
        escenario.agregar_obstaculo(0, 1)
        escenario.agregar_obstaculo(1, 0)
        resultado = buscar_ruta(escenario, (0, 0), escenario.destino)
        self.assertFalse(resultado.exito)
        resultado_libre = buscar_ruta(self.escenario, (0, 0), (0, 2), evitar={(0, 1)})
        self.assertTrue(resultado_libre.exito)
        self.assertNotIn((0, 1), resultado_libre.camino)

    def test_16_algoritmo_genetico_devuelve_permutacion_valida(self) -> None:
        resultado = algoritmo_genetico(
            self.escenario,
            semilla=123,
            tamano_poblacion=8,
            generaciones=4,
            prob_cruza=0.8,
            prob_mutacion=0.1,
            elitismo=1,
            tamano_torneo=2,
            max_evaluaciones=400,
            planificador=PlanificadorRutas(self.escenario, modelo=self.modelo),
        )
        self.assertTrue(resultado.exito, resultado.mensaje)
        ids = [e.id for e in self.escenario.entregas]
        self.assertEqual(sorted(resultado.solucion.orden_entregas), sorted(ids))
        self.assertTrue(resultado.solucion.valida)
        self.assertGreaterEqual(resultado.metricas["mejor_aptitud"], 0.0)
        self.assertEqual(len(resultado.metricas["historial_aptitudes"]), 5)
        self.assertEqual(resultado.metricas["poblacion"], 8)

    def test_17_fuel_manager_respeta_reserva_y_recarga(self) -> None:
        fuel = FuelManager(capacidad_tanque=10.0, reserva_seguridad=2.0, combustible_inicial=8.0)
        self.assertAlmostEqual(fuel.autonomia, 6.0)
        self.assertTrue(fuel.puede_completar(5.0))
        self.assertFalse(fuel.puede_completar(7.0))
        # Llegar exactamente al límite de la reserva está permitido.
        self.assertAlmostEqual(fuel.consumir(5.0), 5.0)
        self.assertAlmostEqual(fuel.nivel, 3.0)
        self.assertAlmostEqual(fuel.recargar(), 7.0)
        self.assertEqual(fuel.recargas, 1)
        # El consumo que excede la autonomía se rechaza de forma explícita:
        # nunca se recorta en silencio ni se toca la reserva.
        with self.assertRaises(ValueError):
            fuel.consumir(100.0)
        self.assertAlmostEqual(fuel.nivel, 10.0)
        self.assertAlmostEqual(fuel.consumido_total, 5.0)
        self.assertEqual(len(fuel.historial), 2)
        # Una recarga sin litros añadidos no cuenta como visita.
        self.assertAlmostEqual(fuel.recargar(), 0.0)
        self.assertEqual(fuel.recargas, 1)
        with self.assertRaises(ValueError):
            FuelManager(10.0, 12.0, 5.0)

    def test_18_planificador_usa_mlp_y_carga_por_tramo(self) -> None:
        planificador = PlanificadorRutas(self.escenario, modelo=self.modelo)
        orden = normalizar_orden(self.escenario, [1, 2, 3, 4, 5])
        solucion = planificador.evaluar(orden, "prueba")
        self.assertTrue(solucion.valida, solucion.violaciones)
        self.assertEqual(solucion.orden_entregas, orden)
        self.assertGreater(solucion.pasos, 0)
        self.assertGreater(solucion.tiempo_consumido, 0.0)
        self.assertGreater(solucion.combustible_consumido, 0.0)
        self.assertGreaterEqual(solucion.combustible_restante, 0.0)
        self.assertTrue(all(tramo.tiempo >= 0 for tramo in solucion.rutas))

    def test_19_cambiar_terreno_cambia_estimacion_y_costo(self) -> None:
        from interfaz.editor_escenario import aplicar_caracteristicas_celda

        escenario = cargar_escenario(PDF / "escenario_predeterminado.json")
        origen, destino = (6, 6), (6, 7)
        aplicar_caracteristicas_celda(
            escenario, *destino, terreno="normal", factor_resistencia=1.0,
            congestion=0.0, es_obstaculo=False,
        )
        planificador_antes = PlanificadorRutas(escenario, modelo=self.modelo)
        tiempo_antes, combustible_antes = planificador_antes._estimar(
            1.0, escenario.obtener_celda(*destino), 0.0
        )
        costo_antes = planificador_antes.distancia(origen, destino)
        aplicar_caracteristicas_celda(
            escenario, *destino, terreno="dificil", factor_resistencia=1.8,
            congestion=0.6, es_obstaculo=False,
        )
        planificador_despues = PlanificadorRutas(escenario, modelo=self.modelo)
        tiempo_despues, combustible_despues = planificador_despues._estimar(
            1.0, escenario.obtener_celda(*destino), 0.0
        )
        costo_despues = planificador_despues.distancia(origen, destino)
        self.assertGreater(tiempo_despues, tiempo_antes)
        self.assertGreater(combustible_despues, combustible_antes)
        self.assertGreater(costo_despues, costo_antes)

    def test_20_parametros_afectan_algoritmos(self) -> None:
        def ejecutar(overrides: dict) -> dict:
            parametros = combinar_parametros(
                {
                    "vehiculo": {"velocidad_promedio": overrides["velocidad"]},
                    "astar": {"lambda": overrides["lambda"]},
                    "algoritmo_genetico": {
                        "tamano_poblacion": 8,
                        "generaciones": 3,
                        "semilla": overrides["semilla"],
                        "elitismo": 1,
                    },
                }
            )
            escenario = self.escenario.clonar()
            escenario.parametros = parametros
            datos = ejecutar_todo(
                escenario,
                parametros=parametros,
                modelo=self.modelo,
                generar_graficas=False,
                guardar=False,
            )
            return datos["plan"]

        lento = ejecutar({"velocidad": 20.0, "lambda": 1.0, "semilla": 1})
        rapido = ejecutar({"velocidad": 80.0, "lambda": 1.0, "semilla": 1})
        self.assertGreater(lento["tiempo_total"], rapido["tiempo_total"])
        # Con λ=1 el costo es tiempo normalizado; con λ=0, combustible normalizado.
        solo_tiempo = ejecutar({"velocidad": 40.0, "lambda": 1.0, "semilla": 2})
        solo_combustible = ejecutar({"velocidad": 40.0, "lambda": 0.0, "semilla": 2})
        self.assertAlmostEqual(
            solo_tiempo["costo_total"], solo_tiempo["tiempo_total"] / 100.0, places=5
        )
        self.assertAlmostEqual(
            solo_combustible["costo_total"],
            solo_combustible["combustible_consumido"] / 10.0,
            places=5,
        )
        # El objetivo depende de λ de forma demostrable.
        self.assertNotAlmostEqual(
            solo_tiempo["costo_total"], solo_combustible["costo_total"], places=3
        )


class PruebasCombustible(BaseConModelo):
    """Auditoría del combustible: consumo, recargas, reserva y trazabilidad.

    Los escenarios de esta clase mantienen constantes el mapa, las entregas,
    sus demandas, los obstáculos y las características de las celdas; solo
    cambia el combustible inicial (o el tanque cuando la prueba lo exige).
    """

    ESTACIONES = ((2, 5), (5, 5), (5, 8), (8, 5), (8, 8), (10, 5), (10, 9))

    def _escenario(self, estaciones: bool = True, parametros: dict | None = None):
        escenario = self.escenario.clonar()
        if estaciones:
            for posicion in self.ESTACIONES:
                if (
                    posicion not in escenario.posiciones_ocupadas()
                    and escenario.es_transitable(*posicion)
                ):
                    escenario.agregar_estacion(*posicion)
        if parametros is not None:
            escenario.parametros = combinar_parametros(parametros)
        return escenario

    def _evaluar(
        self,
        combustible_inicial: float,
        reserva: float = 0.5,
        tanque: float | None = None,
        orden: tuple[int, ...] = (1, 2, 3, 4, 5),
        estaciones: bool = True,
        con_mlp: bool = False,
    ):
        """Evalúa un orden con el modelo físico determinista (o el MLP).

        El modelo físico es reproducible entre ejecuciones, por lo que los
        umbrales de tanque de estas pruebas son estables; el caso con MLP
        comprueba que el comportamiento es equivalente con el modelo real.
        """
        tanque = tanque if tanque is not None else combustible_inicial
        escenario = self._escenario(
            estaciones=estaciones,
            parametros={
                "vehiculo": {
                    "capacidad_tanque": tanque,
                    "combustible_inicial": combustible_inicial,
                    "reserva_seguridad": reserva,
                }
            },
        )
        planificador = PlanificadorRutas(
            escenario,
            modelo=self.modelo if con_mlp else None,
            config=escenario.parametros,
        )
        return planificador, planificador.evaluar(list(orden))

    # -- A: combustible suficiente, no se necesita recarga -----------------
    def test_41_combustible_suficiente_sin_recargas(self) -> None:
        planificador, solucion = self._evaluar(45.0, reserva=5.0, estaciones=False)
        self.assertTrue(solucion.valida, solucion.violaciones)
        self.assertEqual(solucion.recargas, 0)
        self.assertEqual(solucion.combustible_inicial, 45.0)
        self.assertAlmostEqual(
            solucion.combustible_consumido,
            sum(t.combustible for t in solucion.rutas),
            places=6,
        )
        self.assertAlmostEqual(
            solucion.combustible_restante,
            45.0 - solucion.combustible_consumido,
            places=6,
        )
        self.assertGreaterEqual(solucion.combustible_restante, 5.0)

    # -- B: barrido obligatorio 2 / 2.15 / 2.5 / 3 / 5 L -------------------
    def test_42_barrido_combustible_inicial_con_estaciones(self) -> None:
        resultados = {}
        for inicial in (2.0, 2.15, 2.5, 3.0, 5.0):
            _, solucion = self._evaluar(inicial, reserva=0.5)
            resultados[inicial] = solucion
            self.assertTrue(
                solucion.valida,
                f"inicial={inicial}: {solucion.violaciones}",
            )
            self.assertGreaterEqual(solucion.combustible_restante, 0.5 - 1e-6)
            # El consumo total supera el tanque: sin estaciones sería inviable.
            self.assertGreater(
                solucion.combustible_consumido, inicial, f"inicial={inicial}"
            )
        # Todos necesitan repostar; los tanques pequeños, más de una vez.
        for inicial in (2.0, 2.15, 2.5, 3.0, 5.0):
            self.assertGreaterEqual(
                resultados[inicial].recargas, 1, f"inicial={inicial}"
            )
        for inicial in (2.0, 2.15, 2.5, 3.0):
            self.assertGreaterEqual(
                resultados[inicial].recargas, 2, f"inicial={inicial}"
            )

    # -- B2: el mismo barrido con el MLP del sistema ------------------------
    def test_42b_barrido_con_mlp(self) -> None:
        # El MLP pequeño de la suite predice consumos mayores que el modelo
        # físico, así que sus umbrales son propios: lo que se comprueba es la
        # coherencia del comportamiento (factible con holgura, inviable sin
        # combustible, siempre con motivo explícito).
        _, solucion = self._evaluar(8.0, reserva=0.5, con_mlp=True)
        self.assertTrue(solucion.valida, solucion.violaciones)
        self.assertGreaterEqual(solucion.combustible_restante, 0.5 - 1e-6)
        _, insuficiente = self._evaluar(2.0, reserva=0.5, con_mlp=True)
        self.assertFalse(insuficiente.valida)
        self.assertIn("No se pudo completar", insuficiente.violaciones[0])

    # -- C: insuficiente y sin estación alcanzable -------------------------
    def test_43_sin_estaciones_declara_motivo_explicito(self) -> None:
        for inicial in (2.0, 2.15, 2.5, 3.0):
            _, solucion = self._evaluar(inicial, reserva=0.5, estaciones=False)
            self.assertFalse(solucion.valida, f"inicial={inicial}")
            motivo = solucion.violaciones[0]
            # El motivo identifica el tramo, el consumo requerido, la
            # autonomía útil y la reserva: nunca un error genérico.
            for texto in ("requiere", "autonomía útil", "reserva", "->"):
                self.assertIn(texto, motivo, f"inicial={inicial}: {motivo}")
            self.assertIn("No se pudo completar", motivo)
        # El mismo escenario con un tanque holgado sí es factible.
        _, solucion = self._evaluar(45.0, reserva=5.0, estaciones=False)
        self.assertTrue(solucion.valida, solucion.violaciones)

    # -- D: detecta que no alcanza, visita estación, recarga y continúa ----
    def test_44_visita_estacion_recarga_y_continua(self) -> None:
        _, solucion = self._evaluar(2.5, reserva=0.2)
        self.assertTrue(solucion.valida, solucion.violaciones)
        recargas = [t for t in solucion.rutas if t.recarga]
        self.assertGreaterEqual(len(recargas), 1)
        # La recarga llena el tanque exactamente hasta la capacidad.
        for tramo in recargas:
            self.assertGreater(tramo.recarga_litros, 0.0)
            self.assertAlmostEqual(
                tramo.nivel_tras_recarga, solucion.capacidad_tanque, places=6
            )
        # El combustible nunca baja de la reserva ni supera el tanque.
        for tramo in solucion.rutas:
            self.assertGreaterEqual(tramo.nivel_despues, 0.2 - 1e-6)
            self.assertLessEqual(tramo.nivel_tras_recarga, 2.5 + 1e-6)

    # -- E: la capacidad del tanque limita la recarga -----------------------
    def test_45_capacidad_de_tanque_limita_y_motivo_explicito(self) -> None:
        _, solucion = self._evaluar(0.6, reserva=0.1)
        self.assertFalse(solucion.valida)
        motivo = solucion.violaciones[0]
        self.assertIn("estación", motivo)
        self.assertIn("autonomía", motivo)
        # Con un tanque minúsculo ningún tramo puede superar capacidad - reserva.
        for tramo in solucion.rutas:
            self.assertLessEqual(tramo.combustible, 0.5 + 1e-6)

    # -- F: la reserva no se descuenta dos veces ----------------------------
    def test_46_reserva_no_se_descuenta_dos_veces(self) -> None:
        fuel = FuelManager(capacidad_tanque=6.0, reserva_seguridad=1.0, combustible_inicial=6.0)
        self.assertAlmostEqual(fuel.autonomia, 5.0)
        # Consumir exactamente la autonomía deja el nivel en la reserva, sin
        # restarla otra vez.
        self.assertAlmostEqual(fuel.consumir(5.0), 5.0)
        self.assertAlmostEqual(fuel.nivel, 1.0)
        self.assertAlmostEqual(fuel.consumido_total, 5.0)
        self.assertAlmostEqual(fuel.estado()["nivel"], 1.0)

        _, solucion = self._evaluar(2.5, reserva=0.2)
        self.assertTrue(solucion.valida, solucion.violaciones)
        # El total es la suma de los tramos (sin doble conteo) y el nivel
        # encadena: despues[i] + recarga[i] == antes[i+1].
        self.assertAlmostEqual(
            solucion.combustible_consumido,
            sum(t.combustible for t in solucion.rutas),
            places=6,
        )
        self.assertAlmostEqual(solucion.combustible_restante, solucion.rutas[-1].nivel_despues, places=6)
        for actual, siguiente in zip(solucion.rutas, solucion.rutas[1:]):
            self.assertAlmostEqual(
                actual.nivel_despues + actual.recarga_litros,
                siguiente.nivel_antes,
                places=6,
            )
        self.assertAlmostEqual(
            solucion.combustible_inicial, solucion.rutas[0].nivel_antes, places=6
        )

    # -- G: varias recargas en un mismo plan --------------------------------
    def test_47_plan_con_varias_recargas(self) -> None:
        _, solucion = self._evaluar(2.0, reserva=0.5)
        self.assertTrue(solucion.valida, solucion.violaciones)
        self.assertGreaterEqual(solucion.recargas, 2)
        visitadas = [tuple(t.destino) for t in solucion.rutas if t.recarga]
        self.assertGreaterEqual(len(visitadas), 2)
        self.assertEqual(
            solucion.detalle["estaciones_visitadas"], [list(p) for p in visitadas]
        )
        # Ninguna estación se visita dos veces dentro de un mismo trayecto.
        self.assertEqual(len(visitadas), len(set(visitadas)))

    # -- H: el terreno modifica el consumo ----------------------------------
    def test_48_terreno_modifica_consumo(self) -> None:
        base = self._escenario(
            estaciones=False,
            parametros={
                "vehiculo": {
                    "capacidad_tanque": 45.0,
                    "combustible_inicial": 45.0,
                    "reserva_seguridad": 5.0,
                }
            },
        )
        normal = PlanificadorRutas(base, modelo=None, config=base.parametros)
        solucion_normal = normal.evaluar([1, 2, 3, 4, 5])
        self.assertTrue(solucion_normal.valida, solucion_normal.violaciones)
        dificil = base.clonar()
        # Se endurece una celda intermedia del último tramo de la ruta real.
        from interfaz.editor_escenario import aplicar_caracteristicas_celda

        camino = solucion_normal.rutas[-1].camino
        fila, columna = camino[len(camino) // 2]
        aplicar_caracteristicas_celda(
            dificil, fila, columna, "dificil", 2.8, 0.9, False
        )
        modificado = PlanificadorRutas(dificil, modelo=None, config=dificil.parametros)
        solucion_dificil = modificado.evaluar([1, 2, 3, 4, 5])
        self.assertTrue(solucion_dificil.valida, solucion_dificil.violaciones)
        # La misma transición ahora cuesta más combustible y más tiempo.
        carga = solucion_normal.rutas[-1].carga
        consumo_antes = normal._estimar_paso(fila, columna, carga)[1]
        consumo_despues = modificado._estimar_paso(fila, columna, carga)[1]
        self.assertGreater(consumo_despues, consumo_antes)
        tiempo_antes = normal._estimar_paso(fila, columna, carga)[0]
        tiempo_despues = modificado._estimar_paso(fila, columna, carga)[0]
        self.assertGreater(tiempo_despues, tiempo_antes)
        # El tramo endurecido del plan recalculado, si conserva la celda,
        # también cuesta más que en el plan original.
        for tramo_antes in solucion_normal.rutas:
            if (fila, columna) in tramo_antes.camino:
                break
        for tramo_despues in solucion_dificil.rutas:
            if (fila, columna) in tramo_despues.camino:
                self.assertGreater(
                    round(tramo_despues.combustible, 6),
                    round(tramo_antes.combustible, 6),
                )
                break

    # -- I: la carga modifica el consumo y se actualiza tras cada entrega ---
    def test_49_carga_modifica_consumo_y_se_actualiza(self) -> None:
        _, liviano = self._evaluar(45.0, reserva=5.0)
        # Mismo escenario, mismo orden, pero con el tanque lleno de carga.
        pesado_escenario = self._escenario(
            estaciones=True,
            parametros={
                "vehiculo": {
                    "capacidad_carga": 1000.0,
                    "carga_inicial": 1000.0,
                    "capacidad_tanque": 45.0,
                    "combustible_inicial": 45.0,
                    "reserva_seguridad": 5.0,
                }
            },
        )
        pesado = PlanificadorRutas(
            pesado_escenario, modelo=self.modelo, config=pesado_escenario.parametros
        )
        solucion_pesada = pesado.evaluar([1, 2, 3, 4, 5])
        self.assertTrue(solucion_pesada.valida, solucion_pesada.violaciones)
        self.assertGreater(
            solucion_pesada.combustible_consumido,
            liviano.combustible_consumido,
        )
        # El primer tramo transporta la carga inicial; la carga decrece
        # después de cada entrega.
        cargas = [t.carga for t in liviano.rutas]
        self.assertGreater(cargas[0], 0.0)
        self.assertEqual(max(cargas), liviano.carga_inicial)
        for anterior, siguiente in zip(cargas, cargas[1:]):
            self.assertLessEqual(siguiente, anterior + 1e-9)
        # Al final la carga es la inicial menos la demanda entregada.
        demanda = sum(e.demanda for e in self.escenario.entregas)
        self.assertAlmostEqual(
            liviano.detalle["carga_final"], liviano.carga_inicial - demanda, places=6
        )

    # -- J: aislamiento entre cromosomas del algoritmo genético -------------
    def test_50_evaluaciones_aisladas_y_deterministas(self) -> None:
        planificador, primera = self._evaluar(2.5, reserva=0.2, orden=(1, 2, 3, 4, 5))
        self.assertTrue(primera.valida)
        # Otro cromosoma parte del mismo estado inicial: el combustible
        # consumido por el primero no contamina la segunda evaluación.
        segunda = planificador.evaluar([5, 4, 3, 2, 1])
        self.assertEqual(segunda.combustible_inicial, 2.5)
        self.assertEqual(segunda.capacidad_tanque, 2.5)
        self.assertAlmostEqual(segunda.autonomia_inicial, 2.3, places=6)
        # Determinismo: la misma permutación produce el mismo resultado.
        repetida = planificador.evaluar([1, 2, 3, 4, 5])
        self.assertAlmostEqual(
            repetida.combustible_consumido, primera.combustible_consumido, places=9
        )
        self.assertEqual(repetida.recargas, primera.recargas)
        # El clon no comparte estructuras internas con el original.
        clon = primera.clonar()
        clon.detalle["combustible"]["eventos"].append({"tipo": "falso"})
        clon.detalle["orden_nombres"].append("intruso")
        self.assertNotIn(
            {"tipo": "falso"},
            primera.detalle["combustible"]["eventos"],
        )
        self.assertEqual(len(primera.detalle["orden_nombres"]), 5)

    # -- K: la estación se elige por consumo estimado, no por distancia -----
    def test_51_estacion_se_elige_por_consumo_no_por_distancia(self) -> None:
        escenario = self._escenario(
            estaciones=False,
            parametros={
                "vehiculo": {
                    "capacidad_tanque": 60.0,
                    "combustible_inicial": 60.0,
                    "reserva_seguridad": 5.0,
                }
            },
        )
        from interfaz.editor_escenario import aplicar_caracteristicas_celda

        # Se buscan celdas libres para el arreglo: `desde`, una vecina
        # horizontal (estación cercana) y una a dos pasos por otra columna
        # (estación lejana, con camino que no pasa por la celda cara).
        ocupadas = escenario.posiciones_ocupadas()
        desde = cercana = lejana = None
        for f in range(12 - 2):
            for c in range(12 - 1):
                cuarteto = [(f, c), (f, c + 1), (f + 1, c), (f + 2, c)]
                if any(p in ocupadas for p in cuarteto):
                    continue
                if not all(escenario.es_transitable(*p) for p in cuarteto):
                    continue
                desde, cercana, lejana = (f, c), (f, c + 1), (f + 2, c)
                break
            if desde:
                break
        self.assertIsNotNone(desde)
        # Estación cercana pero cara (terreno difícil y congestionado) y
        # estación lejana pero barata (carretera lisa).
        escenario.agregar_estacion(*cercana)
        escenario.agregar_estacion(*lejana)
        aplicar_caracteristicas_celda(escenario, *cercana, "dificil", 2.8, 0.9, False)
        for p in ((desde[0] + 1, desde[1]), lejana):
            aplicar_caracteristicas_celda(escenario, *p, "carretera", 0.7, 0.0, False)
        planificador = PlanificadorRutas(escenario, modelo=None, config=escenario.parametros)
        elegida = planificador._estacion_salida(desde, 500.0, 100.0, set())
        self.assertIsNotNone(elegida)
        consumo_cercana = planificador._tramo(desde, cercana, "X", "A", 500.0).combustible
        consumo_lejana = planificador._tramo(desde, lejana, "X", "B", 500.0).combustible
        self.assertGreater(consumo_cercana, consumo_lejana)
        self.assertEqual(elegida, lejana)
        # La elegida está geométricamente más lejos: el criterio es el consumo.
        manhattan = escenario.distancia_manhattan
        self.assertGreater(manhattan(desde, elegida), manhattan(desde, cercana))

    # -- L: validación de configuración con mensaje por campo ---------------
    def test_52_combustible_inferior_a_la_reserva_se_rechaza_por_campo(self) -> None:
        config = combinar_parametros({"vehiculo": {"combustible_inicial": 3.0}})
        errores = validar_parametros(config)
        self.assertTrue(errores)
        mensaje = errores[0]
        self.assertIn("Combustible inicial", mensaje)
        self.assertIn("reserva de seguridad", mensaje)
        self.assertIn("0 L", mensaje)
        # El planificador, llamado directamente, también da un motivo claro.
        _, solucion = self._evaluar(3.0, reserva=5.0, tanque=60.0, estaciones=False)
        self.assertFalse(solucion.valida)
        self.assertIn("autonomía útil", solucion.violaciones[0])
        self.assertIn("0 L", solucion.violaciones[0])


class PruebasIntegracion(BaseConModelo):
    def test_21_flujo_integral_completo(self) -> None:
        parametros = combinar_parametros(
            {"algoritmo_genetico": {"tamano_poblacion": 10, "generaciones": 4}}
        )
        datos = ejecutar_todo(
            self.escenario,
            parametros=parametros,
            modelo=self.modelo,
            generar_graficas=False,
            guardar=False,
        )
        self.assertEqual(datos["errores"], [])
        self.assertEqual(len(datos["resultados"]), 1)
        plan = datos["plan"]
        self.assertTrue(plan["plan_valido"])
        self.assertGreater(plan["pasos"], 0)
        self.assertGreater(plan["tiempo_total"], 0.0)
        self.assertGreater(plan["combustible_consumido"], 0.0)
        self.assertGreaterEqual(plan["combustible_restante"], 0.0)
        self.assertEqual(plan["orden_entregas"], datos["solucion"].orden_entregas)
        self.assertEqual(plan["rutas"][0]["origen"], list(self.escenario.inicio))
        self.assertEqual(plan["rutas"][-1]["destino"], list(self.escenario.destino))
        self.assertEqual(plan["metricas"]["generaciones"], 4)
        self.assertGreaterEqual(plan["metricas"]["evaluaciones"], 11)
        self.assertTrue(plan["metricas_mlp"]["prueba"]["mae_tiempo"] >= 0)

    def test_28_ejecutar_inserta_recargas_de_combustible(self) -> None:
        escenario = self.escenario.clonar()
        for posicion in ((2, 5), (5, 5), (5, 8), (8, 5), (8, 8), (10, 5), (10, 9)):
            if (posicion not in escenario.posiciones_ocupadas()
                    and escenario.es_transitable(*posicion)):
                escenario.agregar_estacion(*posicion)
        parametros = combinar_parametros(
            {
                "vehiculo": {
                    "capacidad_tanque": 3.0,
                    "combustible_inicial": 3.0,
                    "reserva_seguridad": 0.1,
                },
                "algoritmo_genetico": {"tamano_poblacion": 10, "generaciones": 4},
            }
        )
        escenario.parametros = parametros
        datos = ejecutar_todo(
            escenario,
            parametros=parametros,
            modelo=self.modelo,
            generar_graficas=False,
            guardar=False,
        )
        plan = datos["plan"]
        self.assertTrue(plan["plan_valido"], plan["metricas"]["violaciones"])
        self.assertGreater(plan["recargas"], 0)
        self.assertTrue(any(tramo["recarga"] for tramo in plan["rutas"]))
        self.assertGreaterEqual(plan["combustible_restante"], 0.1 - 1e-6)
        self.assertIn("Estación", [t["destino_nombre"] for t in plan["rutas"]])

    def test_29_ejecutar_sin_modelo_falla_con_mensaje_claro(self) -> None:
        with self.assertRaises(ValueError) as contexto:
            ejecutar_todo(
                self.escenario.clonar(),
                modelo=None,
                generar_graficas=False,
                guardar=False,
            )
        self.assertIn("MLP", str(contexto.exception))

    def test_23_no_se_planifica_escenario_infactible(self) -> None:
        escenario = cargar_escenario(PDF / "escenario_bloqueado.json", validar=False)
        with self.assertRaises(ValueError) as contexto:
            ejecutar_todo(
                escenario,
                modelo=self.modelo,
                generar_graficas=False,
                guardar=False,
            )
        self.assertIn("inválido", str(contexto.exception).lower())

    def test_24_graficas_se_generan_con_datos_reales(self) -> None:
        parametros = combinar_parametros(
            {"algoritmo_genetico": {"tamano_poblacion": 8, "generaciones": 3}}
        )
        datos = ejecutar_todo(
            self.escenario,
            parametros=parametros,
            modelo=self.modelo,
            generar_graficas=False,
            guardar=False,
        )
        with tempfile.TemporaryDirectory() as directorio:
            rutas = generar_graficas_planificacion(
                datos["solucion"], datos["resultados"][0], directorio
            )
            self.assertEqual(len(rutas), 4)
            nombres = {Path(ruta).name for ruta in rutas}
            self.assertIn("evolucion_combustible.png", nombres)
            for ruta in rutas:
                self.assertTrue(Path(ruta).exists())
                self.assertGreater(Path(ruta).stat().st_size, 1000)


@_requiere_tk
class PruebasInterfaz(BaseConModelo):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        from interfaz.ventana_principal import VentanaPrincipal

        cls.VentanaPrincipal = VentanaPrincipal

    def _crear_ventana(self):
        ventana = self.VentanaPrincipal()
        ventana.withdraw()
        ventana.update_idletasks()
        self.addCleanup(self._cerrar_ventana, ventana)
        return ventana

    @staticmethod
    def _cerrar_ventana(ventana) -> None:
        try:
            ventana.destroy()
        except Exception:
            pass

    def test_25_aplicacion_arranca_y_tiene_dos_pestanas(self) -> None:
        ventana = self._crear_ventana()
        self.assertIn("SIPOTDA", ventana.title())
        self.assertEqual(len(ventana.notebook.tabs()), 2)
        self.assertEqual(ventana.notebook.tab(0, "text"), "Escenario")
        self.assertEqual(ventana.notebook.tab(1, "text"), "Resultados")
        # El bucle de eventos funciona.
        ventana.after(50, ventana.quit)
        ventana.mainloop()

    def test_26_mapa_12x12_y_leyenda_debajo(self) -> None:
        ventana = self._crear_ventana()
        self.assertEqual((ventana.escenario.filas, ventana.escenario.columnas), (12, 12))
        visualizador = ventana.editor.visualizador
        self.assertEqual(
            int(visualizador.cget("width")), 12 * 38 + 2
        )
        self.assertEqual(int(visualizador.cget("height")), 12 * 38 + 2)
        leyenda = None
        for hijo in ventana.editor.winfo_children():
            try:
                texto = hijo.cget("text")
            except Exception:
                continue
            if str(texto).strip() == "Leyenda":
                leyenda = hijo
                break
        self.assertIsNotNone(leyenda)
        self.assertGreater(
            int(leyenda.grid_info()["row"]),
            int(visualizador.master.grid_info()["row"]),
        )

    def test_27_mapa_a_la_izquierda_y_configuracion_a_la_derecha(self) -> None:
        ventana = self._crear_ventana()
        izquierda = ventana.editor.master
        derecha = ventana.panel_config.master
        self.assertEqual(int(izquierda.grid_info()["column"]), 0)
        self.assertEqual(int(derecha.grid_info()["column"]), 1)
        self.assertLess(int(izquierda.grid_info()["column"]), int(derecha.grid_info()["column"]))
        # No hay sección "Información" ni configuración debajo del mapa.
        self.assertFalse(hasattr(ventana.editor, "panel_informacion"))

    def test_28_panel_dos_pestanas_de_configuracion(self) -> None:
        ventana = self._crear_ventana()
        notebook = ventana.panel_config.notebook
        titulos = [notebook.tab(i, "text") for i in range(len(notebook.tabs()))]
        self.assertEqual(titulos, ["Parámetros del vehículo", "Parámetros de los modelos"])
        notebook.select(1)
        ventana.update_idletasks()
        self.assertEqual(notebook.index("current"), 1)
        notebook.select(0)
        ventana.update_idletasks()
        self.assertEqual(notebook.index("current"), 0)

    def test_29_boton_cancelar_visible_en_el_dialogo(self) -> None:
        ventana = self._crear_ventana()
        dialogo, aceptar, cancelar = ventana.editor._construir_dialogo_celda(5, 5)
        self.addCleanup(lambda: dialogo.destroy() if dialogo.winfo_exists() else None)
        dialogo.update_idletasks()
        self.assertEqual(cancelar.cget("text"), "Cancelar")
        self.assertGreaterEqual(cancelar.winfo_reqwidth(), 80)
        self.assertGreaterEqual(cancelar.winfo_reqheight(), 20)
        ancho_minimo, alto_minimo = dialogo.minsize()
        self.assertGreaterEqual(ancho_minimo, 380)
        self.assertGreaterEqual(alto_minimo, 280)
        self.assertGreaterEqual(ancho_minimo, cancelar.winfo_reqwidth() * 2 + 40)
        self.assertGreaterEqual(alto_minimo, cancelar.winfo_reqheight() * 3)
        self.assertEqual(cancelar.winfo_manager(), "grid")
        self.assertEqual(aceptar.winfo_manager(), "grid")
        # Ambos botones comparten fila y están completos dentro del diálogo.
        self.assertEqual(cancelar.grid_info()["row"], aceptar.grid_info()["row"])
        self.assertEqual(cancelar.grid_info()["column"], 1)
        self.assertGreater(cancelar.winfo_reqwidth(), 0)
        self.assertGreater(cancelar.winfo_reqheight(), 0)

    def test_30_cancelar_no_guarda_cambios(self) -> None:
        ventana = self._crear_ventana()
        fila, columna = 5, 5
        celda = ventana.escenario.obtener_celda(fila, columna)
        original = (celda.terreno, celda.factor_resistencia, celda.congestion)
        dialogo, _aceptar, cancelar = ventana.editor._construir_dialogo_celda(fila, columna)

        def entradas(widget):
            encontradas = []
            for hijo in widget.winfo_children():
                if hijo.winfo_class() == "TEntry":
                    encontradas.append(hijo)
                encontradas.extend(entradas(hijo))
            return encontradas

        campos = entradas(dialogo)
        self.assertGreaterEqual(len(campos), 2)
        campos[0].delete(0, "end")
        campos[0].insert(0, "2.75")
        campos[1].delete(0, "end")
        campos[1].insert(0, "0.9")
        cancelar.invoke()
        dialogo.update_idletasks()
        actual = (
            celda.terreno,
            celda.factor_resistencia,
            celda.congestion,
        )
        self.assertEqual(actual, original)
        self.assertFalse(dialogo.winfo_exists())

    def test_31_colores_por_terreno(self) -> None:
        ventana = self._crear_ventana()
        escenario = ventana.escenario
        for (fila, columna), terreno in (
            ((6, 6), "normal"),
            ((6, 7), "carretera"),
            ((6, 8), "dificil"),
        ):
            if escenario.es_transitable(fila, columna):
                escenario.obtener_celda(fila, columna).terreno = terreno
        escenario.recalcular_tipos()
        visualizador = ventana.editor.visualizador
        visualizador.establecer_escenario(escenario)
        ventana.update_idletasks()
        for (fila, columna), terreno in (
            ((6, 6), "normal"),
            ((6, 7), "carretera"),
            ((6, 8), "dificil"),
        ):
            x = columna * visualizador.tamano + visualizador.tamano // 2
            y = fila * visualizador.tamano + visualizador.tamano // 2
            elementos = visualizador.find_overlapping(x, y, x, y)
            relleno = visualizador.itemcget(elementos[0], "fill")
            self.assertEqual(relleno.lower(), COLORES_TERRENO[terreno].lower())
            self.assertEqual(
                COLORES_TERRENO[terreno],
                {"normal": "#b7f0b1", "carretera": "#ffe699", "dificil": "#ff6666"}[terreno],
            )

    def test_32_dentro_de_la_celda_solo_se_ve_la_resistencia(self) -> None:
        ventana = self._crear_ventana()
        visualizador = ventana.editor.visualizador
        visualizador.redibujar()
        textos = [
            visualizador.itemcget(item, "text")
            for item in visualizador.find_all()
            if visualizador.type(item) == "text"
        ]
        prohibidos = ("R:", "C:", "min", "L)", "kg", "km/h", "congestión")
        for texto in textos:
            for prohibido in prohibidos:
                self.assertNotIn(prohibido, texto)
        celda = ventana.escenario.obtener_celda(6, 6)
        self.assertIn(f"{celda.factor_resistencia:g}", textos)

    def test_33_edicion_de_celda_actualiza_resistencia(self) -> None:
        from interfaz.editor_escenario import aplicar_caracteristicas_celda

        ventana = self._crear_ventana()
        celda = ventana.escenario.obtener_celda(7, 7)
        aplicar_caracteristicas_celda(
            ventana.escenario, 7, 7, "dificil", 2.1, 0.5, False
        )
        self.assertEqual(celda.terreno, "dificil")
        self.assertAlmostEqual(celda.factor_resistencia, 2.1)
        self.assertAlmostEqual(celda.congestion, 0.5)
        with self.assertRaises(ValueError):
            aplicar_caracteristicas_celda(
                ventana.escenario, 7, 7, "inventado", 1.0, 0.0, False
            )
        with self.assertRaises(ValueError):
            aplicar_caracteristicas_celda(
                ventana.escenario, 7, 7, "normal", -1.0, 0.0, False
            )

    def test_34_parametros_de_la_interfaz_se_aplican_al_escenario(self) -> None:
        ventana = self._crear_ventana()
        panel = ventana.panel_config
        panel.var_capacidad_carga.set("1500")
        panel.var_carga_inicial.set("800")
        panel.var_capacidad_tanque.set("80")
        panel.var_combustible_inicial.set("70")
        panel.var_reserva.set("10")
        panel.var_velocidad.set("55")
        panel.var_lambda.set("0.7")
        panel.var_tiempo_ref.set("120")
        panel.var_combustible_ref.set("12")
        panel.var_ga_poblacion.set("30")
        panel.var_ga_generaciones.set("25")
        panel.var_ga_cruza.set("0.9")
        panel.var_ga_mutacion.set("0.2")
        panel.var_ga_torneo.set("4")
        panel.var_ga_elitismo.set("3")
        panel.var_ga_semilla.set("2026")
        errores = panel.aplicar_a_escenario()
        self.assertEqual(errores, [])
        config = ventana.escenario.configuracion()
        self.assertEqual(config["vehiculo"]["capacidad_carga"], 1500.0)
        self.assertEqual(config["vehiculo"]["carga_inicial"], 800.0)
        self.assertEqual(config["vehiculo"]["velocidad_promedio"], 55.0)
        self.assertEqual(config["astar"]["lambda"], 0.7)
        self.assertEqual(config["algoritmo_genetico"]["tamano_poblacion"], 30)
        self.assertEqual(config["algoritmo_genetico"]["semilla"], 2026)

    def test_35_configuracion_invalida_se_rechaza_en_la_interfaz(self) -> None:
        ventana = self._crear_ventana()
        panel = ventana.panel_config
        panel.var_lambda.set("1.8")
        panel.var_ga_poblacion.set("1")
        panel.var_combustible_inicial.set("999")
        errores = panel.aplicar_a_escenario()
        self.assertTrue(errores)
        texto = "\n".join(errores)
        self.assertIn("Ponderación λ", texto)
        self.assertIn("Tamaño de población", texto)
        # El escenario conserva su configuración previa válida.
        self.assertEqual(validar_parametros(ventana.escenario.configuracion()), [])

    def test_36_cambiar_escenario_no_conserva_valores_obsoletos(self) -> None:
        ventana = self._crear_ventana()
        primer = self.escenario.clonar()
        primer.parametros = combinar_parametros({"vehiculo": {"velocidad_promedio": 20}})
        segundo = self.escenario.clonar()
        segundo.parametros = combinar_parametros({"vehiculo": {"velocidad_promedio": 90}})
        ventana.panel_config.cargar_desde(primer)
        self.assertEqual(ventana.panel_config.var_velocidad.get(), "20")
        ventana.panel_config.cargar_desde(segundo)
        self.assertEqual(ventana.panel_config.var_velocidad.get(), "90")
        # Los parámetros del segundo escenario se aplican de verdad.
        self.assertEqual(
            ventana.panel_config.obtener_parametros()["vehiculo"]["velocidad_promedio"],
            90.0,
        )

    def test_37_panel_resultados_muestra_metricas_y_ruta(self) -> None:
        ventana = self._crear_ventana()
        parametros = combinar_parametros(
            {"algoritmo_genetico": {"tamano_poblacion": 8, "generaciones": 3}}
        )
        datos = ejecutar_todo(
            self.escenario,
            parametros=parametros,
            modelo=self.modelo,
            generar_graficas=False,
            guardar=False,
        )
        panel = ventana.panel_resultados
        panel.mostrar_todo(
            datos["resultados"],
            plan=datos["plan"],
            escenario=self.escenario,
            graficas=[],
            metricas_mlp=datos["metricas_mlp"],
        )
        ventana.update_idletasks()
        for clave in ("factibilidad", "distancia", "tiempo", "combustible", "restante", "recargas", "generaciones", "aptitud"):
            texto = panel._indicadores[clave].cget("text")
            self.assertNotIn("n/d", texto)
        self.assertEqual(panel._indicadores["factibilidad"].cget("text"), "Sí")
        self.assertGreater(len(panel.tabla_tramos.get_children()), 0)
        lineas = [
            item
            for item in panel.visualizador.find_all()
            if panel.visualizador.type(item) == "line"
        ]
        self.assertGreater(len(lineas), 0)

    def test_38_panel_resultados_muestra_graficas_generadas(self) -> None:
        ventana = self._crear_ventana()
        parametros = combinar_parametros(
            {"algoritmo_genetico": {"tamano_poblacion": 8, "generaciones": 3}}
        )
        datos = ejecutar_todo(
            self.escenario,
            parametros=parametros,
            modelo=self.modelo,
            generar_graficas=False,
            guardar=False,
        )
        with tempfile.TemporaryDirectory() as directorio:
            rutas = generar_graficas_planificacion(
                datos["solucion"], datos["resultados"][0], directorio
            )
            ventana.panel_resultados.panel_graficas.actualizar(rutas)
            self.assertGreaterEqual(len(ventana.panel_resultados.panel_graficas.rutas), 3)
            self.assertTrue(ventana.panel_resultados.panel_graficas.var_grafica.get())

    def test_39_estado_del_mlp_en_el_panel(self) -> None:
        ventana = self._crear_ventana()
        panel = ventana.panel_config
        panel.actualizar_mlp(ESTADO_NO_CARGADO, "sin modelo")
        self.assertIn("no cargado", panel.var_mlp_estado.get().lower())
        panel.actualizar_mlp(ESTADO_CARGADO, "modelo.json", self.modelo.metricas)
        self.assertIn("cargado", panel.var_mlp_estado.get().lower())
        self.assertIn("MAE tiempo", panel.var_mlp_detalle.get())
        panel.actualizar_mlp(ESTADO_ERROR, "archivo corrupto")
        self.assertIn("Error", panel.var_mlp_estado.get())

    def test_40_entrenar_desde_la_interfaz_en_segundo_plano(self) -> None:
        """El botón de entrenamiento debe entrenar, guardar y actualizar el estado."""
        import time
        from unittest import mock

        import interfaz.ventana_principal as modulo_ventana

        ventana = self._crear_ventana()
        config = ventana.panel_config.obtener_parametros()
        config["mlp"].update({"epocas": 60, "muestras": 600, "n_oculto": 8})
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "modelo_interfaz.json"
            with mock.patch.object(modulo_ventana, "RUTA_MODELO", ruta), mock.patch.object(
                modulo_ventana.messagebox, "showinfo"
            ), mock.patch.object(
                ventana.panel_config, "obtener_parametros", return_value=config
            ):
                ventana.panel_config.btn_entrenar.invoke()
                limite = time.time() + 120
                while ventana._tarea_activa and time.time() < limite:
                    ventana.update()
                    time.sleep(0.02)
                ventana.update()
            self.assertFalse(ventana._tarea_activa, "el entrenamiento no terminó")
            self.assertTrue(ruta.exists(), "no se guardó el modelo entrenado")
            estado = ventana.panel_config.var_mlp_estado.get().lower()
            self.assertTrue(
                "cargado" in estado or "entrenado" in estado, estado
            )
            self.assertEqual(estado_modelo(ruta)["estado"], ESTADO_CARGADO)
            self.assertIsNotNone(ventana.modelo)
            self.assertIn("MAE tiempo", ventana.panel_config.var_mlp_detalle.get())
        # La ventana sigue respondiendo después del entrenamiento.
        self.assertTrue(ventana.editor.visualizador.winfo_exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
