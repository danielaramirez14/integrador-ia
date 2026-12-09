# Bitácora del proyecto integrador

Trabajo individual: tengo los tres dominios (color, tamaño y estado), así que cada "integrante" del integrador es uno de mis módulos.

## Revisión 1 (semana 9) - Integración de los clasificadores

### Estrategia de fusión

Mis tres sensores leen al mismo tiempo: el Arduino manda una línea con las 5 señales (`rojo,verde,azul,distancia_cm,superficie`). El controlador central (`pipeline/controlador.py`) captura una ventana de 200 muestras con las 5 señales cuando cualquiera de los tres sensores detecta una pieza, y se la pasa a los tres módulos. Cada módulo usa su propio clasificador de la semana 7 (k-NN en color y tamaño, SVM en estado) con las mismas funciones de limpieza y características del repositorio individual.

Como cada familia de piezas pertenece a un solo módulo (las mediana de colores, las de tamaño paradas y las chicas con cinta), la fusión no es "votar", sino decidir **qué módulo reconoce la pieza como suya**. Por eso cada módulo tiene también su detector (semana 12) y la fusión usa sus opiniones (ver semana 13).

### Diagrama del bucle de control

```
pieza en la banda -> 3 sensores -> Arduino -> serial -> controlador.py
   -> 3 módulos opinan -> fusion.py decide -> Arduino -> LED (1, 2, 3) o 3 LEDs (rechazo)
```

## Semana 10 - Quién detecta las anomalías

Decisión: **cada módulo detecta sus propias anomalías**. Lo elegí porque cada sensor solo ve bien su familia de piezas, y un autoencoder compartido tendría que aprender piezas con las tres propiedades a la vez, que yo no tengo. Además, si un sensor falla, los otros dos módulos siguen funcionando.

## Semana 11 - Agrupamiento con los módulos juntos

En el repositorio individual corrí K-Means y DBSCAN por dominio. Juntar las características de los tres dominios en una sola tabla no tiene sentido con mis datos, porque cada ventana de entrenamiento solo tiene la señal de su propio sensor. Para el integrador, el controlador guarda cada ventana con las 5 señales en `datos/ventanas/`, para tener esos datos combinados.

## Semana 12 - Política de anomalías del sistema

Una anomalía en un solo módulo **no** basta para rechazar: una pieza de color siempre es "rara" para el módulo de estado, y al revés. El sistema rechaza solo cuando **ningún módulo** reconoce la pieza.

Prueba sin hardware (ventanas de entrenamiento de un dominio, con los otros sensores en reposo): las piezas de color y estado las reconoce solo su módulo y se aceptan con su clase; en tamaño, 2 de 6 se rechazaron porque su propio detector también las marcó (sus falsas alarmas, que ya conocía de la semana 12).

**Pendiente:** prueba en vivo pasando una pieza que es normal para un módulo y anómala para otro.

## Semana 13 - Arbitraje y "no sé"

Reglas de `pipeline/fusion.py`:

1. Ningún módulo la reconoce -> **rechazo** (3 LEDs).
2. Un solo módulo la reconoce -> se acepta con la clase de ese módulo (su LED).
3. Dos o más la reconocen:
   - si piden el mismo LED -> se acepta;
   - si piden LEDs distintos -> gana el que la reconstruye mejor (menor error/umbral);
   - si los dos mejores casi empatan (diferencia < 0.15) -> **NO SÉ** y se rechaza.

El caso 3 puede pasar con mis piezas: la chica de estado mide 3 cm de alto, igual que la chica de tamaño.

**Pendiente:** prueba en vivo con piezas de los tres dominios y casos donde el sistema completo falla aunque los módulos acierten.
