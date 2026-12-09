# fusion.py - politica de arbitraje del controlador central
#
# Cada pieza pasa frente a los tres sensores al mismo tiempo, y los tres
# modulos opinan. Cada familia de piezas pertenece a UN modulo (las piezas de
# color, las de tamano y las de estado son distintas), asi que la pregunta del
# controlador es: "que modulo reconoce esta pieza como suya?".
#
# Reglas (en orden):
#   1. Ningun modulo la reconoce como normal  -> RECHAZO (pieza desconocida)
#   2. Un solo modulo la reconoce             -> se acepta con la clase de ese modulo
#   3. Dos o mas la reconocen (pasa con piezas que comparten forma, por ejemplo
#      la chica de estado mide 3 cm, igual que la chica de tamano):
#        - si piden el MISMO LED, se acepta (no hay conflicto)
#        - si piden LEDs distintos, gana el que la reconstruye mejor
#          (menor error / umbral); si los dos mejores casi empatan -> NO SE
#
# Una anomalia en UN modulo no basta para rechazar: como cada familia de piezas
# es de un solo modulo, una pieza de color SIEMPRE se ve rara para el modulo
# de estado. Se rechaza solo si NINGUN modulo la reconoce.
#
# La relacion error / umbral sirve para comparar modulos distintos: 0.2 quiere
# decir "la reconstruyo muy bien", 0.9 "casi la marco como anomalia".

EMPATE = 0.15   # si los dos mejores difieren menos que esto en error/umbral -> no se

# Que LED prende cada clase (mismo orden en los tres modulos)
LED = {
    'color_rojo': b'1', 'color_verde': b'2', 'color_azul': b'3',
    'tamano_chica': b'1', 'tamano_mediana': b'2', 'tamano_grande': b'3',
    'estado_lisa': b'1', 'estado_marcada': b'2', 'estado_rayada': b'3',
}


def decidir(opiniones):
    """opiniones: lista de diccionarios de Modulo.opinar().
    Devuelve (decision, modulo_ganador, clase, motivo)."""
    normales = [o for o in opiniones if o['estado'] == 'normal']

    if not normales:
        return 'RECHAZO', None, None, 'ningun modulo reconoce la pieza'

    if len(normales) == 1:
        o = normales[0]
        return 'ACEPTAR', o['modulo'], o['clase'], 'un solo modulo la reconoce'

    normales.sort(key=lambda o: o['error'] / o['umbral'])
    mejor, segundo = normales[0], normales[1]
    r1 = mejor['error'] / mejor['umbral']
    r2 = segundo['error'] / segundo['umbral']
    if LED[mejor['clase']] == LED[segundo['clase']]:
        return ('ACEPTAR', mejor['modulo'], mejor['clase'],
                f"{mejor['modulo']} y {segundo['modulo']} piden el mismo LED")
    if r2 - r1 < EMPATE:
        return ('NO_SE', None, None,
                f"{mejor['modulo']} ({r1:.2f}) y {segundo['modulo']} ({r2:.2f}) casi empatan")
    return ('ACEPTAR', mejor['modulo'], mejor['clase'],
            f"{mejor['modulo']} la reconoce mejor ({r1:.2f} contra {r2:.2f})")
