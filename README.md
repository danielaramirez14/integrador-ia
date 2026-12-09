# Proyecto integrador - Clasificador de piezas (color, tamaño y estado)

Curso de Inteligencia Artificial.

- Alumno: Daniela Elizabeth Ramírez Alvarado
- Código: 220398884
- Dominios: clasificación por color (rojo, verde, azul), estado (lisa, marcada, rayada), y tamaño (pequeña, mediana, grande).
- Repositorio de prácticas: `clasificador-piezas-ia` (de ahí salen los modelos y detectores de cada módulo).

## Módulos

| Módulo | Sensor | Señal | Clases | Clasificador | Detector |
|---|---|---|---|---|---|
| `dominio_color/` | TCS3200 | rojo, verde, azul (µs) | rojo, verde, azul | k-NN (k = 5) | autoencoder 8-2-8, umbral 0.69 |
| `dominio_tamano/` | HC-SR04 | distancia (cm) | chica, mediana, grande | k-NN (k = 5) | autoencoder 8-2-8, umbral 0.47 |
| `dominio_estado/` | TCRT5000 | reflectancia | lisa, marcada, rayada | k-NN (k = 3), reentrenado en la semana 13 | autoencoder 8-2-8, umbral 1.23 |

Cada carpeta tiene `modelo.pkl` (clasificador + escalador + columnas), `detector.pkl` (autoencoder + escalador + umbral + columnas) y `features.csv` (los datos con los que se entrenó).

**Piezas** (cubos de 4 × 4 cm de base):

| Familia | Pieza | Cómo pasa | Altura |
|---|---|---|---|
| Color | mediana (5 × 4 × 4) con caras roja, verde y azul | acostada | 4 cm |
| Tamaño | chica (3 × 4 × 4), mediana (5 × 4 × 4), grande (7 × 4 × 4) | parada | 3, 5 y 7 cm |

Las piezas se comparten: la mediana de color también es la mediana de tamaño, y la chica de estado también es la chica de tamaño.
| Estado | chica (3 × 4 × 4) con cara lisa, con una raya o con muchas rayas de cinta | acostada | 3 cm |

## Cómo correrlo

1. Cargar `pipeline/control/control.ino` en el Arduino (manda `rojo,verde,azul,distancia_cm,superficie` y obedece `1`, `2`, `3`, `X`, `0`).
2. Desde la raíz del repositorio:

```
python pipeline/controlador.py
```

Requiere `numpy`, `pandas`, `scikit-learn`, `scipy`, `joblib` y `pyserial`. El puerto se cambia en `PUERTO` dentro de `pipeline/controlador.py`.

## Muestreo común

| Parámetro | Valor | Dónde |
|---|---|---|
| Frecuencia de muestreo | ~45 Hz (`delay(15)` + lectura de los 3 sensores ≈ 22 ms por muestra) | `pipeline/control/control.ino`, `FS` en `pipeline/procesamiento.py` |
| `N_MUESTRAS` | 200 muestras por ventana (~4.4 s) | `pipeline/controlador.py` |
| `N_ANTES` | 40 muestras de antes de que llegue la pieza | `pipeline/controlador.py` |
| Baudios | 115200 | `control.ino` y `controlador.py` |

Los tres sensores se leen en la misma línea serial, así que los tres módulos comparten exactamente la misma frecuencia y la misma ventana.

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
| 12 | **Política de anomalías: se acepta solo si al menos 2 módulos reconocen la pieza y uno es tamaño** | Toda pieza real tiene dos propiedades y una siempre es su tamaño. Con "basta uno" pasaron el portapilas y el squishy; con "al menos 2" pasó el squishy (engañó a color y estado, pero no a tamaño). Una anomalía en un solo módulo no rechaza, porque una pieza de color siempre se ve rara para el módulo de estado. |
| 13 | **Fusión por combinación:** el sistema junta lo que reconoce cada módulo ("roja + mediana", "marcada + chica"). Si no llegan 2 módulos pero alguno duda (baja confianza), responde **NO SÉ** y la rechaza | La mediana de color también es la mediana de tamaño, y la chica de estado también es la chica de tamaño. |
| 13 | **LED (jerarquía):** estado, luego color, luego tamaño | Una orden por pieza. En control de calidad lo más importante es el estado de la superficie; las piezas de color y la grande también son lisas, así que prenden "lisa". |
| 13 | **Acción de rechazo:** prender los 3 LEDs (`X`) | Se distingue de las 3 clases, que prenden un solo LED. |

Cada pieza queda en `datos/registro_integrador.csv` (decisión y la opinión de los tres módulos) y su ventana cruda en `datos/ventanas/`. Esas ventanas, con las 5 señales juntas, son los datos para entrenar más adelante un autoencoder compartido.

## Agrupamiento con los módulos juntos (semana 11)

![clustering](pipeline/figuras/clustering.png)

Con las 18 ventanas de las pruebas en vivo y las características de los 3 módulos juntas, el portapilas y la llanta se separan solos, pero el squishy queda en el mismo grupo que la chica marcada (ver bitácora).

## Diagrama de decisión del sistema completo

![decisión](pipeline/figuras/decision.png)

**Preguntas de arbitraje (semana 13):**

- *Si un módulo dice anomalía y los otros clasifican con confianza, ¿qué gana?* Ganan los que clasifican, siempre que sean al menos 2 y uno sea tamaño: toda pieza real tiene dos propiedades, así que siempre se ve "rara" para el tercer módulo. Si no, se rechaza.
- *Si dos módulos clasifican cosas incompatibles, ¿es anomalía?* En mi sistema no hay propiedades incompatibles: color, tamaño y estado son cosas distintas de la misma pieza, así que se juntan ("roja + mediana"). El conflicto real es cuando ninguno está seguro: ahí responde **NO SÉ**.
- *Jerarquía (no votación):* los módulos responden preguntas distintas, así que no tiene sentido votar entre "roja" y "grande". Manda el estado de la superficie, porque en control de calidad dejar pasar un bloque rayado cuesta más que desviarlo; después color y después tamaño.

## Dónde está cada archivo

| Archivo de la guía | Dónde está |
|---|---|
| `equipo.csv` | raíz |
| `pipeline/controlador.py` | controlador central (lee, decide con los 3 módulos y actúa) |
| `pipeline/modulos.py`, `pipeline/fusion.py` | la función común de cada módulo y el arbitraje |
| `pipeline/control/control.ino` | Arduino: lee los 3 sensores en una sola línea y obedece `1`, `2`, `3`, `X`, `0` (`arduino/control/control.ino` es la misma copia) |
| `pipeline/figuras/decision.png` | diagrama de decisión |
| `pipeline/clustering.py`, `pipeline/figuras/clustering.png` | agrupamiento de los datos de los 3 módulos juntos (semana 11) |
| `dominio_<nombre>/modelo.pkl`, `detector.pkl`, `autoencoder.py`, `features.csv` | uno por módulo |
| `sensores.ino`, `leer_sensores.py`, `adquirir.py`, `limpiar.py`, `features.py`, `entrenar.py`, figuras de cada dominio | en el repositorio `clasificador-piezas-ia` (`codigo/`, `figuras/`), que procesa los tres dominios |
| Registro de cada pieza | `datos/registro_integrador.csv` y `datos/ventanas/` (se llenan al correr el controlador) |

## Pendiente

- Semana 17: despliegue en el PLC S7-1214C (`plc_client.py`).
