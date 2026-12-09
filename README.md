# Proyecto integrador - Clasificador de piezas (color, tamaño y estado)

Curso de Inteligencia Artificial.

- Integrante: Daniela Elizabeth Ramírez Alvarado (220398884). Trabajo individual: los tres módulos y el controlador central son míos.
- Repositorio individual de prácticas: `clasificador-piezas-ia` (de ahí salen los modelos y detectores de cada módulo).

## Módulos

| Módulo | Sensor | Señal | Clases | Clasificador | Detector |
|---|---|---|---|---|---|
| `dominio_color/` | TCS3200 | rojo, verde, azul (µs) | rojo, verde, azul | k-NN (k = 5) | autoencoder 8-2-8, umbral 0.73 |
| `dominio_tamano/` | HC-SR04 | distancia (cm) | chica, mediana, grande | k-NN (k = 5) | autoencoder 8-2-8, umbral 0.47 |
| `dominio_estado/` | TCRT5000 | reflectancia | lisa, marcada, rayada | SVM (RBF) | autoencoder 8-2-8, umbral 0.59 |

Cada carpeta tiene `modelo.pkl` (clasificador + escalador + columnas), `detector.pkl` (autoencoder + escalador + umbral + columnas) y `features.csv` (los datos con los que se entrenó).

**Piezas** (cubos de 4 × 4 cm de base):

| Familia | Pieza | Cómo pasa | Altura |
|---|---|---|---|
| Color | mediana (5 × 4 × 4) con caras roja, verde y azul | acostada | 4 cm |
| Tamaño | chica (3 × 4 × 4), mediana (5 × 4 × 4), grande (7 × 4 × 4) | parada | 3, 5 y 7 cm |
| Estado | chica (3 × 4 × 4) con cara lisa, con una raya o con muchas rayas de cinta | acostada | 3 cm |

## Cómo correrlo

1. Cargar `arduino/control/control.ino` en el Arduino (manda `rojo,verde,azul,distancia_cm,superficie` y obedece `1`, `2`, `3`, `X`, `0`).
2. Desde la raíz del repositorio:

```
python pipeline/controlador.py
```

Requiere `numpy`, `pandas`, `scikit-learn`, `scipy`, `joblib` y `pyserial`. El puerto se cambia en `PUERTO` dentro de `pipeline/controlador.py`.

## Arquitectura

```
Arduino (3 sensores) --serial--> controlador.py
                                    | captura 1 ventana con las 5 señales
                                    v
              +--------------+---------------+---------------+
              | módulo color | módulo tamaño | módulo estado |   modulos.py: cada uno
              | detector     | detector      | detector      |   limpia, extrae, detecta
              | clasificador | clasificador  | clasificador  |   y clasifica
              +--------------+---------------+---------------+
                                    | 3 opiniones
                                    v
                              fusion.py (arbitraje)
                                    |
              '1' / '2' / '3' (LED de la clase)  o  'X' (rechazo, 3 LEDs)
```

Todos los módulos exponen la misma función: `opinar(ventana_cruda)` devuelve estado (`normal`, `anomalia` o `baja_confianza`), clase, error de reconstrucción, umbral y confianza.

## Decisiones (semanas 10 a 13)

| Semana | Decisión | Por qué |
|---|---|---|
| 10 | **Cada módulo detecta sus propias anomalías** (un autoencoder por dominio) | Cada familia de piezas es de un solo sensor: un autoencoder por módulo aprende "normal" con las piezas que de verdad le corresponden. Un autoencoder compartido necesitaría piezas que tengan color, tamaño y estado a la vez, y mis piezas son de una sola familia. |
| 12 | **Política de anomalías: se rechaza solo si NINGÚN módulo reconoce la pieza** | Una pieza de color siempre se ve rara para el módulo de estado (y al revés). Si una anomalía en un solo módulo bastara para rechazar, se rechazarían todas las piezas. |
| 13 | **Arbitraje** cuando dos o más módulos reconocen la pieza: si piden el mismo LED se acepta; si piden LEDs distintos gana el que la reconstruye mejor (menor error/umbral) y, si casi empatan (diferencia < 0.15), el sistema responde **NO SÉ** y la rechaza | Pasa con piezas de la misma forma: la chica de estado mide 3 cm igual que la chica de tamaño. |
| 13 | **Acción de rechazo:** prender los 3 LEDs (`X`) | Se distingue de las 3 clases, que prenden un solo LED. |

Cada pieza queda en `datos/registro_integrador.csv` (decisión y la opinión de los tres módulos) y su ventana cruda en `datos/ventanas/`. Esas ventanas, con las 5 señales juntas, son los datos para entrenar más adelante un autoencoder compartido.

## Pendiente

- Semana 17: despliegue en el PLC S7-1214C (`plc_client.py`).
