# SIPOTDA - Planificación logística con IA

Sistema de escritorio en Python (Tkinter) para planificar rutas de reparto sobre
una cuadrícula simulada de 12x12 con obstáculos, tipos de terreno, congestión y
consumo de combustible.

La arquitectura vigente integra:

- **MLP** (perceptrón multicapa) que estima tiempo y combustible a partir de las
  características del tramo y del vehículo.
- **Algoritmo genético** que optimiza el orden de las entregas.
- **A\*** que calcula el trayecto de menor costo entre ubicaciones consecutivas.
- **FuelManager** que controla el combustible, la reserva de seguridad e inserta
  recargas en estaciones cuando es necesario.

La referencia de diseño es `docs/nueva_arquitectura.md`; el detalle de la última
actualización está en `Planificacion/05_ACTUALIZACION_INTEGRAL.md`.

## Requisitos

- Python 3.10 o superior (probado con Python 3.14).
- Tkinter (incluido en las instalaciones oficiales de Python; en Linux puede
  requerir el paquete del sistema `python3-tk`).
- numpy y matplotlib.

## Instalación

```powershell
python -m pip install -r requirements.txt
```

## Uso

```powershell
python main.py
```

Flujo dentro de la aplicación:

1. Elegir o editar un escenario en el mapa 12x12 (la leyenda está debajo del
   mapa y la configuración a la derecha).
2. Ajustar los **Parámetros del vehículo** y los **Parámetros de los modelos**
   (A\*, algoritmo genético y MLP).
3. Si el MLP no está cargado, entrenarlo desde la pestaña de modelos
   ("Entrenar / Reentrenar modelo").
4. Pulsar **Ejecutar** para validar la configuración y el escenario, optimizar
   con el algoritmo genético y ver los resultados en la pestaña **Resultados**.

## Pruebas

```powershell
python -m unittest discover -s pruebas -v
```

Las pruebas cubren parámetros, escenarios, dataset y MLP, A\*, algoritmo
genético, FuelManager, flujo integral e interfaz.

## Estructura

| Carpeta | Contenido |
|---|---|
| `configuracion/` | Parámetros predeterminados, combinación y validación. |
| `modelos/` | Escenario, celda, entrega, solución, MLP, física de referencia, normalización y FuelManager. |
| `algoritmos/` | A\*, planificador de rutas y algoritmo genético. |
| `experimentos/` | Dataset, entrenamiento/persistencia del MLP, flujo integral y gráficas. |
| `gestion_archivos/` | Carga/guardado JSON, validación y exportación de resultados. |
| `interfaz/` | Ventana, editor de escenario, visualizador, configuración y resultados. |
| `escenarios/` | Escenarios oficiales en formato JSON. |
| `resultados/` | Modelo entrenado, plan final, CSV y gráficas generadas. |
| `pruebas/` | Pruebas automáticas. |

## Limitaciones

- El entorno es simulado: no se usan mapas reales ni tráfico en tiempo real.
- El MLP aprende de reglas físicas simplificadas documentadas en
  `modelos/fisica.py`; es una aproximación, no una medición real.
- La selección de estaciones de combustible es voraz; nunca genera rutas que
  violen la reserva, pero puede declarar infactible un trayecto que requiera una
  combinación de estaciones.
- No se usan bibliotecas externas de machine learning ni de optimización.
