# controlador.py - controlador central del proyecto integrador
#
# Lee, decide y actua con los TRES modulos a la vez:
#   1. LEER: captura una ventana de 200 muestras con las 5 columnas del Arduino
#      (rojo, verde, azul, distancia_cm, reflectancia) cuando pasa una pieza
#   2. DECIDIR: cada modulo (color, tamano, estado) da su opinion con su propio
#      detector y su propio clasificador (modulos.py); fusion.py arbitra
#   3. ACTUAR: manda al Arduino '1', '2' o '3' (LED de la clase) o 'X' (rechazo)
#   4. REGISTRAR: datos/registro_integrador.csv y la ventana cruda de cada
#      pieza en datos/ventanas/ (sirven para entrenar un autoencoder compartido)
#
# Se corre desde la raiz del repositorio, con arduino/control/control.ino cargado:
#     python pipeline/controlador.py

import os
import csv
import time
from collections import deque
from datetime import datetime
import numpy as np
import pandas as pd
import serial
from modulos import cargar_modulos
from fusion import decidir, LED

PUERTO = 'COM3'
BAUDIOS = 115200
N_MUESTRAS = 200
N_ANTES = 40
COLUMNAS = ['rojo', 'verde', 'azul', 'distancia_cm', 'reflectancia']

# Cuanto tiene que bajar cada senal respecto al reposo para contar como pieza
# (los mismos umbrales que control.py de cada modulo)
UMBRAL_DETECCION = {'color': 300, 'tamano': 1.5, 'estado': 150}
SENALES = {'color': ['rojo', 'verde', 'azul'], 'tamano': ['distancia_cm'],
           'estado': ['reflectancia']}

RECHAZO = b'X'


def leer_muestra(ser):
    partes = ser.readline().decode('utf-8', errors='ignore').strip().split(',')
    if len(partes) != 5:
        return None
    try:
        return dict(zip(COLUMNAS, [float(p) for p in partes]))
    except ValueError:
        return None


def medir_reposo(ser, n=100):
    lecturas = []
    while len(lecturas) < n:
        m = leer_muestra(ser)
        if m is not None:
            lecturas.append(m)
    return {dom: float(np.median([sum(m[c] for c in cols) for m in lecturas]))
            for dom, cols in SENALES.items()}


def hay_pieza(m, reposo):
    """Hay pieza si CUALQUIERA de los tres sensores se aleja de su reposo."""
    return any(reposo[dom] - sum(m[c] for c in cols) > UMBRAL_DETECCION[dom]
               for dom, cols in SENALES.items())


def capturar_ventana(ser, reposo):
    antes = deque(maxlen=N_ANTES)
    while True:
        m = leer_muestra(ser)
        if m is None:
            continue
        if hay_pieza(m, reposo):
            break
        antes.append(m)
    ventana = list(antes) + [m]
    while len(ventana) < N_MUESTRAS:
        m = leer_muestra(ser)
        if m is not None:
            ventana.append(m)
    return {c: np.array([v[c] for v in ventana]) for c in COLUMNAS}


def registrar(ahora, opiniones, decision, ganador, clase, motivo, ventana):
    os.makedirs('datos/ventanas', exist_ok=True)
    nombre = f"datos/ventanas/{ahora.strftime('%Y%m%d_%H%M%S')}.csv"
    pd.DataFrame(ventana).to_csv(nombre, index_label='t')
    nuevo = not os.path.exists('datos/registro_integrador.csv')
    with open('datos/registro_integrador.csv', 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(['fecha', 'decision', 'modulo', 'clase', 'motivo',
                        'color', 'tamano', 'estado', 'ventana'])
        resumen = {o['modulo']: f"{o['estado']}:{o['clase']}:{o['error'] / o['umbral']:.2f}"
                   for o in opiniones}
        w.writerow([ahora.isoformat(timespec='seconds'), decision, ganador or '',
                    clase or '', motivo, resumen['color'], resumen['tamano'],
                    resumen['estado'], nombre])


if __name__ == '__main__':
    modulos = cargar_modulos()
    ser = serial.Serial(PUERTO, BAUDIOS, timeout=1)
    time.sleep(2)
    ser.write(b'0')

    print("Midiendo el reposo de los tres sensores, no pongas piezas...")
    reposo = medir_reposo(ser)
    print("Reposo:", {k: round(v, 2) for k, v in reposo.items()})
    print("Sistema en marcha. Ctrl+C para detener.")

    try:
        while True:
            # 1. LEER
            ser.reset_input_buffer()
            ventana = capturar_ventana(ser, reposo)
            ahora = datetime.now()
            t0 = time.time()

            # 2. DECIDIR: cada modulo opina y fusion.py arbitra
            opiniones = [m.opinar(ventana) for m in modulos]
            decision, propiedades, clase, motivo = decidir(opiniones)

            # 3. ACTUAR
            ser.write(LED[clase] if decision == 'ACEPTAR' else RECHAZO)

            print("\n" + "-" * 60)
            for o in opiniones:
                extra = '' if o['confianza'] is None else f", confianza {o['confianza']:.2f}"
                print(f"  {o['modulo']:7s} {o['estado']:15s} {str(o['clase']):16s} "
                      f"error/umbral {o['error'] / o['umbral']:.2f}{extra}")
            final = motivo if decision == 'ACEPTAR' else decision
            print(f"-> {final}   (LED: {clase if clase else '3 LEDs'}; {motivo if decision != 'ACEPTAR' else ''} decidir tardo {1000 * (time.time() - t0):.0f} ms)")

            # 4. REGISTRAR
            registrar(ahora, opiniones, decision, '+'.join(propiedades), clase, motivo, ventana)

            time.sleep(1.0)
            ser.write(b'0')
    except KeyboardInterrupt:
        ser.write(b'0')
        ser.close()
        print("\nDetenido.")
