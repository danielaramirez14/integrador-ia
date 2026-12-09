# fusion.py - politica de arbitraje del controlador central
#
# Cada pieza pasa frente a los tres sensores al mismo tiempo y los tres modulos
# opinan. Una misma pieza puede tener varias propiedades a la vez:
#   - la mediana parada tiene tamano (5 cm) y color (sus caras son de color)
#   - la chica acostada tiene tamano (3 cm) y estado (lisa, marcada o rayada)
#   - la grande parada tiene tamano (7 cm) y estado (su cara es lisa)
# Por eso la decision es la COMBINACION de lo que reconocen los modulos, por
# ejemplo "mediana + roja" o "chica + marcada".
#
# Reglas (version 2, despues de la primera prueba en vivo):
#   1. Se acepta si al menos MIN_MODULOS modulos la reconocen como normal:
#      toda pieza real tiene DOS propiedades (tamano + color o tamano + estado).
#      En la primera prueba se aceptaba con uno solo y pasaban objetos ajenos
#      (el portapilas paso como "grande" y el squishy como "verde").
#   2. Si no llega a MIN_MODULOS pero algun modulo duda (baja confianza) -> NO SE
#   3. Si no                                                           -> RECHAZO
#
# Accion (3 LEDs, jerarquia): manda el estado de la superficie (control de
# calidad): si el modulo de estado reconoce la pieza se prende el LED de su
# estado (lisa, marcada o rayada); si no, el de color; si no, el de tamano.
# Las piezas de color y la grande tambien son lisas, asi que prenden "lisa".
# El rechazo y el "no se" prenden los 3 LEDs.

PRIORIDAD = ['estado', 'color', 'tamano']
MIN_MODULOS = 2

LED = {
    'color_rojo': b'1', 'color_verde': b'2', 'color_azul': b'3',
    'tamano_chica': b'1', 'tamano_mediana': b'2', 'tamano_grande': b'3',
    'estado_lisa': b'1', 'estado_marcada': b'2', 'estado_rayada': b'3',
}


def decidir(opiniones):
    """opiniones: lista de diccionarios de Modulo.opinar().
    Devuelve (decision, propiedades, clase_para_el_LED, motivo)."""
    normales = {o['modulo']: o['clase'] for o in opiniones if o['estado'] == 'normal'}
    dudosos = [o['modulo'] for o in opiniones if o['estado'] == 'baja_confianza']

    if len(normales) < MIN_MODULOS:
        if dudosos and len(normales) + len(dudosos) >= MIN_MODULOS:
            return 'NO_SE', normales, None, f"{', '.join(dudosos)} no esta(n) seguro(s)"
        return 'RECHAZO', normales, None, f"solo {len(normales)} modulo(s) la reconoce(n)"

    for modulo in PRIORIDAD:                        # estado, luego color, luego tamano
        if modulo in normales:
            clase_led = normales[modulo]
            break
    texto = ' + '.join(normales[m].split('_')[1] for m in ['estado', 'color', 'tamano'] if m in normales)
    return 'ACEPTAR', normales, clase_led, f"pieza: {texto}"
