# Retroalimentacion

Esto lo llena el asesor despues de cada revision de avances (semanas 9, 14 y
17). Se ve haciendo un `git pull` normal del repositorio del equipo. No se
edita: crece con una seccion nueva en cada revision, las anteriores no se
borran.

Es retroalimentacion **del equipo completo**, sobre el clasificador
multi-dominio integrado. La autoevaluacion entre pares es individual y
anonima, y no vive aqui: cada integrante la recibe por separado.

Los niveles son los de la rubrica de `evaluacion/proyecto_integrador`:
**Excelente**, **Bueno**, **Suficiente**, **Insuficiente**.

---

## Revision 2 (semana 14)

| Instrumento | Peso | Nivel |
|---|---|---|
| Evidencias | 45% | Excelente |
| BITACORA.md del equipo | 25% | Excelente |
| Preguntas | 20% | 100.00 |
| Autoevaluacion entre pares | 10% | no aplica |

### Evidencias

El controlador (`pipeline/controlador.py`) junta los tres módulos: cada uno detecta y clasifica (`pipeline/modulos.py`) y `pipeline/fusion.py` arbitra. Están los cuatro avances de las semanas 10 a 13, escritos en el `README.md` con su evidencia: un detector por módulo y por qué (semana 10), el agrupamiento de los módulos juntos con `pipeline/figuras/clustering.png` (semana 11), la política "al menos 2 módulos y uno es tamaño" (semana 12), y la fusión con "no sé", la jerarquía de LEDs, el rechazo `X` y el diagrama `pipeline/figuras/decision.png` (semana 13). Hay video en `evidencias/` y el registro de cada pieza en `datos/registro_integrador.csv`.

### BITACORA.md del equipo

Muy buena: las tres pruebas en vivo con su tabla pieza por pieza, y cómo cambió la política después de cada una. Que reconozcan que el squishy todavía pasa es parte de entender el sistema.

### Preguntas

Son las mismas de tu revisión individual: las dos bien.

### Autoevaluacion entre pares

No aplica: el equipo es de una sola integrante.

### Para la siguiente revision

Esta fue la última revisión del semestre. Si sigue con el sistema, el siguiente paso natural es el que ya está en el README: entrenar un autoencoder con las ventanas de las 5 señales juntas que guarda el controlador.
