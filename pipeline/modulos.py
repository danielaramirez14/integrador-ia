# modulos.py - cada dominio como un modulo con la MISMA funcion
#
# Cada modulo recibe la ventana cruda (las 5 columnas que manda el Arduino)
# y devuelve su opinion sobre la pieza:
#     {'modulo', 'estado', 'clase', 'error', 'umbral', 'confianza'}
# donde estado es 'normal', 'anomalia' o 'baja_confianza'.
#
# Por dentro hace exactamente lo mismo que control.py del repo individual:
# limpiar -> caracteristicas -> detector (autoencoder) -> clasificador.

import os
import numpy as np
import pandas as pd
import joblib
from procesamiento import DOMINIOS, limpiar_ventana, calcular_features

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Confianza minima del clasificador (k-NN: fraccion de vecinos de acuerdo).
# En estado no se usa (reentrenado en la semana 13 con pocas pasadas).
CONFIANZA_MIN = {'color': 0.8, 'tamano': 0.6, 'estado': None}

# Calibracion en vivo del ultrasonico con la pieza grande de referencia (7 cm):
# en el entrenamiento bajaba 6.49 cm y hoy 7.86 cm -> 0.83 (igual que control.py)
CALIBRACION = {'color': 1.0, 'tamano': 0.83, 'estado': 1.0}


class Modulo:
    def __init__(self, dom):
        self.dom = dom
        self.columnas_senal = DOMINIOS[dom]['columnas']
        carpeta = os.path.join(RAIZ, f'dominio_{dom}')
        clasificador = joblib.load(os.path.join(carpeta, 'modelo.pkl'))
        self.modelo = clasificador['modelo']
        self.escalador = clasificador['escalador']
        self.columnas = clasificador['columnas']
        self.detector = joblib.load(os.path.join(carpeta, 'detector.pkl'))

    def caracteristicas(self, ventana):
        """ventana: {columna: arreglo crudo} con TODAS las columnas del Arduino."""
        limpia = {col: limpiar_ventana(ventana[col], self.dom) * CALIBRACION[self.dom]
                 for col in self.columnas_senal}
        if self.dom == 'tamano':   # rebotes del ultrasonico (igual que control.py)
            limpia = {col: np.minimum(x, 1.5) for col, x in limpia.items()}
        return pd.DataFrame([calcular_features(limpia, self.dom)])[self.columnas]

    def opinar(self, ventana):
        X = self.caracteristicas(ventana)

        # 1. Detector de anomalias del modulo
        Xe = self.detector['escalador'].transform(X[self.detector['columnas']])
        error = float(np.mean((Xe - self.detector['autoencoder'].predict(Xe)) ** 2))
        umbral = float(self.detector['umbral'])
        opinion = {'modulo': self.dom, 'error': error, 'umbral': umbral,
                   'clase': None, 'confianza': None}
        if error > umbral:
            opinion['estado'] = 'anomalia'
            return opinion

        # 2. Clasificador del modulo
        Xc = self.escalador.transform(X)
        opinion['clase'] = self.modelo.predict(Xc)[0]
        if CONFIANZA_MIN[self.dom] is not None:
            opinion['confianza'] = float(self.modelo.predict_proba(Xc).max())
            if opinion['confianza'] < CONFIANZA_MIN[self.dom]:
                opinion['estado'] = 'baja_confianza'
                return opinion
        opinion['estado'] = 'normal'
        return opinion


def cargar_modulos():
    return [Modulo(dom) for dom in DOMINIOS]
