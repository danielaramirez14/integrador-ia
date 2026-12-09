# Bitácora del proyecto integrador

## Revisión 1 (semana 9) - Integración de los clasificadores

### Estrategia de fusión

Los tres sensores leen al mismo tiempo: el Arduino manda una línea con las 5 señales (`rojo,verde,azul,distancia_cm,superficie`). El controlador central (`pipeline/controlador.py`) captura una ventana de 200 muestras con las 5 señales cuando cualquiera de los tres sensores detecta una pieza, y se la pasa a los tres módulos. Cada módulo usa su propio clasificador de la semana 7 (k-NN en color y tamaño; en estado, SVM y desde la semana 13 k-NN) con las mismas funciones de limpieza y características del repositorio `clasificador-piezas-ia`.

Como cada familia de piezas pertenece a un solo módulo (las mediana de colores, las de tamaño paradas y las chicas con cinta), la fusión no es "votar", sino decidir **qué módulo reconoce la pieza como suya**. Por eso cada módulo tiene también su detector (semana 12) y la fusión usa sus opiniones (ver semana 13).

### Diagrama del bucle de control

```
pieza en la banda -> 3 sensores -> Arduino -> serial -> controlador.py
   -> 3 módulos opinan -> fusion.py decide -> Arduino -> LED (1, 2, 3) o 3 LEDs (rechazo)
```

## Semana 10 - Quién detecta las anomalías

Decisión: **cada módulo detecta sus propias anomalías**. Lo elegí porque cada sensor solo ve bien su familia de piezas, y un autoencoder compartido tendría que aprender piezas con las tres propiedades a la vez, que yo no tengo. Además, si un sensor falla, los otros dos módulos siguen funcionando.

## Semana 11 - Agrupamiento con los módulos juntos

`pipeline/clustering.py` toma las 18 ventanas que guardó el controlador en las 3 pruebas en vivo (cada una con las 5 señales), calcula las características de los 3 módulos con su misma función y las junta en una tabla de 16 columnas. PCA a 2 dimensiones explica 47.6 % + 27.1 % (`pipeline/figuras/clustering.png`).

- **K-Means (k = 4):** la mediana roja y la grande quedan juntas, la llanta y el portapilas forman cada uno su propio grupo, y **el squishy cae en el mismo grupo que la chica marcada**.
- **DBSCAN (eps = 3.4, min_samples = 3):** encuentra 4 grupos sin ruido: mediana roja sola, llanta sola, portapilas solo, y un grupo con chica marcada, grande y squishy.

Conclusión: con los datos de los tres sensores juntos, el portapilas y la llanta se separan solos de las piezas normales, pero el squishy queda pegado a la chica. Es lo mismo que pasó en la prueba en vivo 3: el squishy engaña a los tres módulos.

## Semana 12 - Diseño del detector de anomalías

- **Arquitectura:** un autoencoder por módulo (`dominio_<nombre>/detector.pkl`, código en `dominio_<nombre>/autoencoder.py`): red 8-2-8 (cuello de 2 neuronas, activación tanh) que reconstruye las características del módulo.
- **Datos de entrenamiento:** solo piezas normales de cada dominio (las de entrenamiento del repositorio `clasificador-piezas-ia`; en estado, las 21 pasadas recapturadas en la semana 13).
- **Umbral:** percentil del error de reconstrucción de las normales de entrenamiento: color 0.69 (percentil 99), tamaño 0.47 (percentil 95), estado 1.23 (el error más alto de las 21 pasadas).
- **Cómo entra al bucle:** cada módulo primero pasa su ventana por su detector; si el error supera el umbral, ese módulo opina "anomalía" y no clasifica. Después `fusion.py` junta las opiniones de los tres (ver semana 13).

## Semana 12 - Política de anomalías del sistema

Una anomalía en un solo módulo **no** basta para rechazar: una pieza de color siempre es "rara" para el módulo de estado, y al revés. El sistema rechaza solo cuando **ningún módulo** reconoce la pieza.

Prueba sin hardware (ventanas de entrenamiento de un dominio, con los otros sensores en reposo): las piezas de color y estado las reconoce solo su módulo y se aceptan con su clase; en tamaño, 2 de 6 se rechazaron porque su propio detector también las marcó (sus falsas alarmas, que ya conocía de la semana 12).

**Pendiente:** prueba en vivo pasando una pieza que es normal para un módulo y anómala para otro.

## Semana 13 - Arbitraje y "no sé"

Una misma pieza puede tener varias propiedades: la mediana (parada) tiene tamaño y color, la chica (acostada) tiene tamaño y estado, y la grande (parada) tiene tamaño y su cara lisa. Por eso `pipeline/fusion.py` **junta** lo que reconoce cada módulo ("roja + mediana", "marcada + chica").

### Prueba en vivo 1 (política "basta un módulo")

| Pieza | Color | Tamaño | Estado | Decisión |
|---|---|---|---|---|
| Mediana roja | rojo | mediana | lisa | lisa + rojo + mediana, LED de "lisa" ✅ (su cara sí es lisa) |
| Chica marcada | verde | mediana | marcada | marcada + verde + mediana, LED de "marcada" |
| Grande | verde | grande | lisa | lisa + verde + grande, LED de "lisa" |
| Portapilas (rara) | anomalía | grande | anomalía | **aceptada como grande** |
| Squishy (rara) | verde | anomalía | anomalía | **aceptada como verde** |
| Llanta (rara) | anomalía | anomalía | anomalía | rechazo ✅ |

Dónde falló el sistema completo aunque los módulos acertaran:

- **Las piezas raras:** con "basta un módulo", el portapilas y el squishy pasaron porque un solo módulo los reconoció, aunque los otros dos los marcaron como anomalía. Solo se rechazó 1 de 3.
- Además, en la chica marcada el módulo de tamaño se equivocó (dijo mediana), pero el LED salió bien porque el defecto manda.

### Cambios después de la prueba (versión 2)

1. **Se acepta solo si al menos 2 módulos la reconocen.** Toda pieza real tiene dos propiedades; un objeto ajeno casi nunca engaña a dos módulos a la vez.
2. **Si no llegan 2 pero alguno duda** (baja confianza) -> **NO SÉ** (3 LEDs).
3. **Jerarquía del LED (se queda igual):** estado, luego color, luego tamaño. Las piezas de color y la grande también son lisas, así que es correcto que prendan "lisa".

Con las mismas 6 opiniones de la prueba 1, la versión 2 acepta las 3 piezas normales igual que antes y rechaza las 3 piezas raras.

### Prueba en vivo 2 (al menos 2 módulos)

| Pieza | Color | Tamaño | Estado | Decisión |
|---|---|---|---|---|
| Mediana roja | rojo | mediana | lisa | lisa + rojo + mediana ✅ |
| Chica marcada | verde | chica | anomalía | verde + chica (estado no vio la raya) |
| Grande | verde | grande | lisa | lisa + verde + grande ✅ |
| Portapilas (rara) | anomalía | mediana | anomalía | rechazo ✅ |
| Squishy (rara) | verde | anomalía | lisa | **aceptada como lisa + verde** |
| Llanta (rara) | anomalía | anomalía | anomalía | rechazo ✅ |

Mejoró de 1 a 2 piezas raras rechazadas, pero el squishy engañó a dos módulos a la vez (color y estado). En cambio, **tamaño** sí lo marcó como anomalía. Como toda pieza real tiene un tamaño (las tres familias pasan por el ultrasónico), el cambio final es:

**Versión 3:** se acepta solo si al menos 2 módulos la reconocen **y uno de ellos es tamaño**. Con las opiniones de las pruebas 1 y 2, la versión 3 acepta las 6 piezas normales y rechaza las 6 piezas raras.

### Prueba en vivo 3 (versión 3, final)

| Pieza | Color | Tamaño | Estado | Decisión |
|---|---|---|---|---|
| Mediana roja | rojo | mediana | lisa | lisa + rojo + mediana, LED de lisa ✅ |
| Chica marcada | verde | chica | marcada | marcada + verde + chica, LED de marcada ✅ |
| Grande | verde | grande | lisa | lisa + verde + grande, LED de lisa ✅ |
| Portapilas (rara) | anomalía | grande | anomalía | rechazo ✅ |
| Squishy (rara) | verde | chica | lisa | **aceptada como lisa + verde + chica** |
| Llanta (rara) | anomalía | chica | anomalía | rechazo ✅ |

Las 3 piezas normales salieron completas y con el LED correcto, y se rechazaron 2 de 3 piezas raras. El squishy esta vez sí engañó a los tres módulos: es blando, de un color parecido al verde, de una altura parecida a la chica y de superficie lisa, así que para mis tres sensores es igual a una pieza normal. Ninguna regla de fusión puede rechazarlo si los tres módulos lo reconocen; haría falta otro sensor (por ejemplo, de peso o de material).

Otra cosa que se ve en la tabla: el módulo de color siempre da un color (casi siempre "verde") aunque la pieza no sea de la familia de color. Por eso en el resultado de la chica y la grande aparece "verde"; no afecta al LED porque manda el estado.

Lo que el sistema todavía no resuelve: en la chica marcada de la prueba 2, el módulo de estado marcó la cara como anomalía (no vio la raya bien), así que la pieza se aceptó sin su estado ("verde + chica"). Es el mismo problema del módulo de estado que está explicado en la bitácora de `clasificador-piezas-ia` (semana 13).

Diagrama: `pipeline/figuras/decision.png`.
