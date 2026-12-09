# procesamiento.py - funciones compartidas por limpiar.py, features.py y control.py
#
# Todo lo que se le hace a una ventana vive AQUI, en un solo lugar.
# Asi el entrenamiento y el bucle de control hacen EXACTAMENTE lo mismo
# (si no, el modelo recibe en produccion datos distintos a los que aprendio:
# "training-serving skew", semana 8).

import numpy as np
import pandas as pd
from scipy.signal import find_peaks

FS = 45.0   # frecuencia de muestreo aproximada en Hz: delay(15) + lectura de los
            # tres sensores ~ 22 ms por muestra. Se puede medir con control.py.

DOMINIOS = {
    'color': {
        'archivo': 'datos/datos_color.csv',
        'columnas': ['rojo', 'verde', 'azul'],
        'rango': (1, 30000),        # pulseIn en us; 0 = timeout
        'descartar': [18],          # la banda se detuvo (ver bitacora s03)
        'k_filtro': 5,
        'umbral': 100,              # us por debajo del reposo = hay pieza
        'unidad': 'periodo (us)',
    },
    'tamano': {
        'archivo': 'datos/datos_tamano.csv',
        'columnas': ['distancia_cm'],
        'rango': (2, 400),          # HC-SR04; -1 = no hubo eco
        'descartar': [],
        'k_filtro': 5,
        'umbral': 1.0,              # cm por debajo del reposo = hay pieza
        'unidad': 'distancia (cm)',
    },
    'estado': {
        'archivo': 'datos/datos_estado.csv',
        'columnas': ['reflectancia'],
        'rango': (0, 1023),         # analogRead
        'descartar': [47, 55, 60],  # la banda se detuvo (ver bitacora s03)
        'k_filtro': 1,              # SIN filtro: con k=5 se borraban las cintas
        'umbral': 150,              # cuentas por debajo del reposo = hay pieza
        'unidad': 'lectura analogica',
    },
}


def archivo_limpio(dom):
    return f'datos/datos_limpios_{dom}.csv'


def archivo_features(dom):
    return f'datos/features_{dom}.csv'


def archivo_modelo(dom):
    return f'modelo_{dom}.pkl'


# ---------------------------------------------------------------------------
# LIMPIEZA (semana 4)
# ---------------------------------------------------------------------------

def limpiar_ventana(x, dom):
    """x: arreglo de una ventana (n muestras) de UNA columna.
    1. filtro de media movil centrado (k segun el dominio)
    2. resta la linea base (mediana de la ventana = valor de reposo)
    Devuelve un arreglo del mismo largo."""
    k = DOMINIOS[dom]['k_filtro']
    s = pd.Series(np.asarray(x, dtype=float))
    # min_periods=1: en las orillas promedia con los vecinos que haya,
    # asi no quedan NaN y la ventana conserva su largo
    s = s.rolling(window=k, center=True, min_periods=1).mean()
    # linea base: la mediana. La pieza ocupa menos de la cuarta parte de la
    # ventana, asi que la mediana cae en el reposo aunque el evento empiece pronto
    base = s.median()
    if dom == 'color':
        # En color se usa el CAMBIO EN PORCENTAJE respecto al reposo (semana 13):
        # el periodo del TCS3200 cambia con la luz del cuarto y la distancia, y con
        # eso cambian todas las bajadas en la misma proporcion. En % la pieza roja
        # baja ~75 % el canal rojo con cualquier nivel de luz.
        return ((s - base) / base * 100).values
    return (s - base).values


# ---------------------------------------------------------------------------
# CARACTERISTICAS (semanas 5 y 6)
# ---------------------------------------------------------------------------

def _espectro(x):
    espectro = np.abs(np.fft.rfft(x))[1:]                 # sin la barra de 0 Hz
    frecuencias = np.fft.rfftfreq(len(x), 1 / FS)[1:]
    return espectro, frecuencias


def _tiempo_y_frecuencia(x, umbral):
    """Las caracteristicas basicas de una senal limpia."""
    espectro, frecuencias = _espectro(x)
    return {
        'media':       x.mean(),
        'desv':        x.std(),
        'minimo':      x.min(),
        'maximo':      x.max(),
        'rango':       x.max() - x.min(),
        'energia':     np.sum(x ** 2),
        'duracion':    int(np.sum(np.abs(x) > umbral)),
        'f_dominante': frecuencias[np.argmax(espectro)],
        'centroide':   np.sum(frecuencias * espectro) / np.sum(espectro),
        'energia_esp': np.sum(espectro ** 2),
        'banda_baja':  np.sum(espectro[frecuencias < 3] ** 2),
        'banda_alta':  np.sum(espectro[frecuencias >= 3] ** 2),
    }


def _bultos(x, umbral):
    """Caracteristica inventada para el dominio de estado (extra semana 5):
    dentro del valle que hace la pieza, cuenta los 'bultos' que provoca
    una cinta (sube y vuelve a bajar)."""
    dentro = np.where(x < -umbral)[0]
    if len(dentro) < 3:
        return 0, 0.0, 0.0, 0.0
    evento = x[dentro.min():dentro.max() + 1]
    picos, info = find_peaks(evento, prominence=20)
    prom_max = info['prominences'].max() if len(picos) else 0.0
    return len(picos), prom_max, evento.mean(), evento.std()


# Las caracteristicas que se QUEDAN en cada dominio (las demas se calculan
# pero no se usan; la justificacion esta en la bitacora s05 y s06)
SELECCION = {
    # color: sin centroide desde la semana 13 (depende de la velocidad de la banda)
    'color':  ['minimo_rojo', 'minimo_verde', 'minimo_azul',
               'rango_rojo', 'rango_verde', 'rango_azul'],
    'tamano': ['minimo', 'rango', 'desv', 'duracion', 'centroide'],
    'estado': ['n_bultos', 'prom_bulto', 'media_evento', 'desv_evento',
               'centroide'],
}


def calcular_todas(ventana, dom):
    """ventana: diccionario {columna: arreglo limpio}. Devuelve TODAS las
    caracteristicas (sirve para explorar)."""
    cfg = DOMINIOS[dom]
    fila = {}
    for col in cfg['columnas']:
        f = _tiempo_y_frecuencia(ventana[col], cfg['umbral'])
        sufijo = f'_{col}' if dom == 'color' else ''
        for nombre, valor in f.items():
            fila[nombre + sufijo] = valor
    if dom == 'estado':
        n, prom, media_ev, desv_ev = _bultos(ventana['reflectancia'], cfg['umbral'])
        fila['n_bultos'] = n
        fila['prom_bulto'] = prom
        fila['media_evento'] = media_ev
        fila['desv_evento'] = desv_ev
    return fila


def calcular_features(ventana, dom):
    """Solo las caracteristicas elegidas, en el orden de SELECCION."""
    todas = calcular_todas(ventana, dom)
    return {nombre: todas[nombre] for nombre in SELECCION[dom]}
