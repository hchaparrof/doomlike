"""Cada enemigo se define aquí, y solo aquí: cifras, comportamiento, cuerpo, voz y pisos."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Tipo:
    vida: int
    vel: float
    alcance: float
    dano: int
    aviso: float
    pausa: float
    alto: float
    radio: float = 0.3
    proyectil: float = 0.0
    huye: float = 0.0
    firme: bool = False       # no se interrumpe
    blindaje: float = 1.0     # daño que entra por el lado de la pinza grande
    emboscada: float = 0.0
    alarma: bool = False
    embiste: float = 0.0
    giro: float = 5.0         # rad/s: lo que tarda en encararte (para rodearlo)
    cuerpo: dict = field(default_factory=dict)   # piezas que dibuja arte.py
    voz: tuple = (300, 0.3, 3)                    # (tono Hz, ruido 0..1, chasquidos)


# cuerpo: ancho y largo del caparazón, pares de patas, pinzas (izq, der), antenas, percebes
TIPOS = {
    "camaron": Tipo(45, 2.4, 0.9, 8, .30, .7, .55, radio=.25, giro=7, voz=(900, .2, 4),
                    cuerpo=dict(ancho=10, largo=16, patas=3, pinzas=(4, 4), antenas=22, percebes=0)),
    "pistola": Tipo(60, 1.6, 7.0, 10, .80, 1.4, .65, huye=2.5, voz=(1500, .7, 1),
                    cuerpo=dict(ancho=11, largo=16, patas=3, pinzas=(3, 11), antenas=18, percebes=1)),
    "cangrejo": Tipo(140, 1.2, 1.0, 18, .55, .9, .60, radio=.4, firme=True, blindaje=.2, giro=1.8,
                     voz=(180, .5, 5), cuerpo=dict(ancho=17, largo=12, patas=3, pinzas=(12, 6), antenas=0, percebes=5)),
    "ermitano": Tipo(100, 2.0, 1.0, 22, .25, 1.0, .60, radio=.35, emboscada=2.5, voz=(240, .8, 2),
                     cuerpo=dict(ancho=16, largo=16, patas=2, pinzas=(7, 6), antenas=8, percebes=7)),
    "langosta": Tipo(90, 1.4, 8.0, 14, .70, 1.6, .75, proyectil=4.5, huye=3.0, alarma=True, giro=4,
                     voz=(600, .1, 7), cuerpo=dict(ancho=12, largo=19, patas=4, pinzas=(0, 0), antenas=30,
                                                   percebes=3, brilla=True)),
    "bogavante": Tipo(220, 1.3, 8.0, 30, .80, 1.8, .85, radio=.45, firme=True, embiste=7.0, giro=2.5,
                      voz=(110, .4, 3), cuerpo=dict(ancho=14, largo=19, patas=4, pinzas=(11, 11), antenas=20, percebes=4)),
    "jefe": Tipo(600, 1.5, 9.0, 18, .60, .9, .95, radio=.45, proyectil=5.5, firme=True, giro=3,
                 voz=(70, .5, 6), cuerpo=dict(ancho=21, largo=20, patas=4, pinzas=(11, 11), antenas=20, percebes=9)),
}
RANGOS = [(1.0, 1.0, 1.0), (1.5, 1.25, 1.1), (2.2, 1.5, 1.2)]      # vida, daño, velocidad
COLORES = [(232, 132, 106), (184, 56, 60), (92, 66, 165)]
FAUNA = {1: dict(camaron=5, cangrejo=2),
         2: dict(camaron=4, cangrejo=2, ermitano=1, pistola=2),
         3: dict(camaron=3, cangrejo=2, pistola=2, langosta=1),
         4: dict(camaron=3, ermitano=2, langosta=2, bogavante=1),
         5: dict(camaron=2, cangrejo=2, pistola=2, ermitano=1, langosta=2, bogavante=2)}
UNICOS = ("langosta", "bogavante")
# Odio que cuesta cada criatura (el jefe no usa odio)
COSTE = dict(camaron=1, pistola=2, ermitano=2, cangrejo=3, langosta=3, bogavante=5)

# Animación: estado -> (cuadros, cuadros por segundo). 'ataca' avanza con el aviso.
CUADROS = dict(quieto=(2, 2), camina=(4, 8), ataca=(3, 0), dolor=(1, 0), muerto=(2, 6), oculto=(1, 0))
# Vistas dibujadas: f frente, l lado (se refleja para el otro), e espalda
VISTAS = dict(f=list(CUADROS), l=["camina", "ataca"], e=["camina"])


def nombres(tipo, rango):
    """Todos los cuadros de un enemigo: hay que registrarlos antes del primer dibujo."""
    res = [f"{tipo}{rango}_{v}_{e}{i}" for v, estados in VISTAS.items() for e in estados
           for i in range(CUADROS[e][0])]
    if TIPOS[tipo].cuerpo.get("brilla"):
        res += [f"{tipo}{rango}_luz_{i}" for i in range(4)]
    return res
