# autoencoder.py - detector de anomalias con autoencoder (semana 12)
#
# Se corre desde la raiz del repositorio (despues de pca.py):
#     python codigo/autoencoder.py
#
# Para cada dominio:
#   1. separa las piezas NORMALES en entrenamiento y prueba (igual que la semana 7)
#   2. entrena un autoencoder (red que tiene que reconstruir su entrada pasando
#      por un cuello de botella) SOLO con las normales de entrenamiento
#   3. umbral = percentil PERCENTIL[dom] del error de reconstruccion de entrenamiento
#   4. mide: piezas raras detectadas y falsas alarmas en normales de prueba
#   5. guarda detector_<dom>.pkl (autoencoder, escalador, umbral, columnas)
#
# Genera:
#   detector_color.pkl, detector_tamano.pkl, detector_estado.pkl (en la raiz)
#   figuras/anomalias.png   (histogramas del error: normales vs raras + umbral)

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import joblib
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
from sklearn.model_selection import train_test_split
from procesamiento import DOMINIOS, archivo_features

CUELLO = 2           # neuronas en el cuello de botella
# Umbral: percentil del error de las normales de entrenamiento.
# Color usa 99 desde la semana 13: en vivo, con la banda nueva, las piezas normales
# de color salian como falsa alarma con el 95 (ver bitacora s13).
PERCENTIL = {'color': 99, 'tamano': 95, 'estado': 95}


def archivo_detector(dom):
    return f'detector_{dom}.pkl'


def entrenar_autoencoder(X, cuello):
    """La entrada y la salida son lo mismo: aprende a reconstruir piezas normales."""
    ae = MLPRegressor(hidden_layer_sizes=(8, cuello, 8), activation='tanh',
                      max_iter=5000, random_state=42)
    return ae.fit(X, X)


def error_reconstruccion(ae, X):
    """Error cuadratico medio de cada pieza entre lo que entra y lo que sale."""
    return np.mean((X - ae.predict(X)) ** 2, axis=1)


fig, ejes = plt.subplots(1, 3, figsize=(18, 5))
resultados = []

for i, dom in enumerate(DOMINIOS):
    print(f"\n========== {dom.upper()} ==========")
    normales = pd.read_csv(archivo_features(dom))
    raras = pd.read_csv(f'datos/features_anomalias_{dom}.csv')
    columnas = [c for c in normales.columns if c not in ('ventana', 'etiqueta')]

    # 1. Misma particion que la semana 7 (las normales de prueba miden falsas alarmas)
    tr, te = train_test_split(normales, test_size=0.25,
                              stratify=normales['etiqueta'], random_state=42)

    # 2. Escalador y autoencoder SOLO con normales de entrenamiento
    escalador = StandardScaler().fit(tr[columnas])
    X_tr = escalador.transform(tr[columnas])
    X_te = escalador.transform(te[columnas])
    X_ra = escalador.transform(raras[columnas])          # TODO 1: raras con el escalador del detector
    ae = entrenar_autoencoder(X_tr, CUELLO)

    e_tr = error_reconstruccion(ae, X_tr)
    e_te = error_reconstruccion(ae, X_te)
    e_ra = error_reconstruccion(ae, X_ra)

    # 3. Umbral
    umbral = float(np.percentile(e_tr, PERCENTIL[dom]))
    print(f"Umbral (percentil {PERCENTIL[dom]} del error de entrenamiento): {umbral:.3f}")

    # 4. TODO 2: detectadas y falsas alarmas
    detectadas = int(np.sum(e_ra > umbral))
    falsas = int(np.sum(e_te > umbral))
    print(f"Piezas raras detectadas: {detectadas} de {len(e_ra)} ({detectadas / len(e_ra):.0%})")
    print(f"Falsas alarmas en normales de prueba: {falsas} de {len(e_te)} ({falsas / len(e_te):.0%})")
    raras = raras.assign(error=e_ra, detectada=e_ra > umbral)
    print("Detectadas por tipo de pieza rara:")
    print(raras.groupby('objeto')['detectada'].agg(['sum', 'count']).to_string())
    print(f"Error mediano: normales prueba {np.median(e_te):.3f}, raras {np.median(e_ra):.3f}")
    resultados.append({'dominio': dom, 'detectadas': detectadas, 'raras': len(e_ra),
                       'falsas': falsas, 'normales_prueba': len(e_te), 'umbral': umbral})

    # 5. Guardar el detector
    joblib.dump({'autoencoder': ae, 'escalador': escalador, 'umbral': umbral,
                 'columnas': columnas, 'percentil': PERCENTIL[dom], 'cuello': CUELLO},
                archivo_detector(dom))
    print(f"Guardado {archivo_detector(dom)}")

    # TODO 3: histogramas con el umbral (escala log porque las raras llegan muy lejos)
    todos = np.concatenate([e_tr, e_te, e_ra])
    bins = np.logspace(np.log10(todos.min()), np.log10(todos.max()), 30)
    ejes[i].hist(np.concatenate([e_tr, e_te]), bins=bins, alpha=0.6, label='normales')
    ejes[i].hist(e_ra, bins=bins, alpha=0.6, color='red', label='piezas raras')
    ejes[i].axvline(umbral, color='black', ls='--', label=f'umbral ({umbral:.2f})')
    ejes[i].set_xscale('log')
    ejes[i].set_xlabel('error de reconstruccion')
    ejes[i].set_ylabel('numero de piezas')
    ejes[i].set_title(f'{dom}: {detectadas}/{len(e_ra)} detectadas, '
                      f'{falsas}/{len(e_te)} falsas alarmas')
    ejes[i].legend(fontsize=8)

fig.tight_layout()
fig.savefig('figuras/anomalias.png', dpi=130)
print("\nGuardado figuras/anomalias.png")
print(pd.DataFrame(resultados).to_string(index=False))

# Extra: tamano del cuello de botella
print("\nExtra: cuello de botella (detectadas / falsas alarmas)")
for dom in DOMINIOS:
    normales = pd.read_csv(archivo_features(dom))
    raras = pd.read_csv(f'datos/features_anomalias_{dom}.csv')
    columnas = [c for c in normales.columns if c not in ('ventana', 'etiqueta')]
    tr, te = train_test_split(normales, test_size=0.25,
                              stratify=normales['etiqueta'], random_state=42)
    esc = StandardScaler().fit(tr[columnas])
    fila = []
    for cuello in [1, 2, 3, 4, 6]:
        ae = entrenar_autoencoder(esc.transform(tr[columnas]), cuello)
        u = np.percentile(error_reconstruccion(ae, esc.transform(tr[columnas])), PERCENTIL[dom])
        d = np.sum(error_reconstruccion(ae, esc.transform(raras[columnas])) > u)
        f = np.sum(error_reconstruccion(ae, esc.transform(te[columnas])) > u)
        fila.append(f"{cuello}: {d}/{len(raras)}, {f}/{len(te)}")
    print(f"  {dom:7s} " + " | ".join(fila))
