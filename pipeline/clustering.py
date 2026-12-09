# clustering.py - agrupamiento de los datos de los tres modulos juntos (semana 11)
#
# Usa las ventanas que guardo el controlador central en datos/ventanas/ (cada una
# con las 5 senales de los 3 sensores), calcula las caracteristicas de los tres
# modulos con su misma funcion (modulos.py) y las junta en una sola tabla.
# Despues: PCA a 2 dimensiones, K-Means y DBSCAN.
#
# Se corre desde la raiz del repositorio:
#     python pipeline/clustering.py
# Genera pipeline/figuras/clustering.png

import glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans, DBSCAN
from sklearn.neighbors import NearestNeighbors
from modulos import cargar_modulos

# Orden en que pasaron las piezas en las 3 pruebas en vivo (6 por prueba)
PIEZAS = ['mediana roja', 'chica marcada', 'grande', 'portapilas', 'squishy', 'llanta']

modulos = cargar_modulos()
archivos = sorted(glob.glob('datos/ventanas/*.csv'))
filas = []
for i, archivo in enumerate(archivos):
    w = pd.read_csv(archivo)
    ventana = {c: w[c].values for c in ['rojo', 'verde', 'azul', 'distancia_cm', 'reflectancia']}
    fila = {}
    for m in modulos:
        x = m.caracteristicas(ventana).iloc[0]
        fila.update({f'{m.dom}:{k}': v for k, v in x.items()})
    fila['pieza'] = PIEZAS[i % len(PIEZAS)]
    filas.append(fila)
tabla = pd.DataFrame(filas)
columnas = [c for c in tabla.columns if c != 'pieza']
print(f"Ventanas: {len(tabla)}   caracteristicas juntas: {len(columnas)}")

X = StandardScaler().fit_transform(tabla[columnas])
pca = PCA(n_components=2).fit(X)
Z = pca.transform(X)
var = pca.explained_variance_ratio_
print(f"Varianza PC1 {var[0]:.1%}, PC2 {var[1]:.1%}")

km = KMeans(n_clusters=4, n_init=10, random_state=42).fit_predict(X)
print("\nK-Means (k = 4) contra la pieza real:")
print(pd.crosstab(tabla['pieza'], km).to_string())

kd = np.sort(NearestNeighbors(n_neighbors=3).fit(X).kneighbors(X)[0][:, -1])
eps = round(float(np.percentile(kd, 90)), 1)
db = DBSCAN(eps=eps, min_samples=3).fit_predict(X)
print(f"\nDBSCAN (eps = {eps}, min_samples = 3) contra la pieza real (-1 = ruido):")
print(pd.crosstab(tabla['pieza'], db).to_string())

fig, ejes = plt.subplots(1, 3, figsize=(18, 5.5))
marcas = {'mediana roja': 'o', 'chica marcada': 's', 'grande': '^',
          'portapilas': 'x', 'squishy': 'x', 'llanta': 'x'}
for p in PIEZAS:
    m = (tabla['pieza'] == p).values
    ejes[0].scatter(Z[m, 0], Z[m, 1], marker=marcas[p], s=70, label=p)
ejes[0].set_title('pieza real (x = pieza rara)')
ejes[0].legend(fontsize=8)
ejes[1].scatter(Z[:, 0], Z[:, 1], c=km, cmap='viridis', s=60)
ejes[1].set_title('K-Means (k = 4)')
ruido = db == -1
ejes[2].scatter(Z[~ruido, 0], Z[~ruido, 1], c=db[~ruido], cmap='tab10', s=60)
ejes[2].scatter(Z[ruido, 0], Z[ruido, 1], marker='x', color='red', s=80, label='ruido')
ejes[2].set_title(f'DBSCAN (eps = {eps})')
ejes[2].legend(fontsize=8)
for ax in ejes:
    ax.set_xlabel(f'PC1 ({var[0]:.0%})')
    ax.set_ylabel(f'PC2 ({var[1]:.0%})')
    ax.grid(alpha=0.3)
fig.suptitle('Datos de los tres modulos juntos (ventanas del controlador central)')
fig.tight_layout()
fig.savefig('pipeline/figuras/clustering.png', dpi=120)
print("\nGuardado pipeline/figuras/clustering.png")
