"""Cada enemigo se define aquí, y solo aquí: cifras, comportamiento, cuerpo, voz y pisos."""
import json
from pathlib import Path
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
    "pistola": Tipo(60, 1.6, 7.0, 10, .80, 1.4, .65, huye=2.5, voz=(1500, .7, 1),
                    cuerpo=dict(ancho=11, largo=16, patas=3, pinzas=(3, 11), antenas=18, percebes=1)),
    "jefe": Tipo(600, 1.5, 9.0, 18, .60, .9, .95, radio=.45, proyectil=5.5, firme=True, giro=3,
                 voz=(70, .5, 6), cuerpo=dict(ancho=21, largo=20, patas=4, pinzas=(11, 11), antenas=20, percebes=9)),
}
RANGOS = [(1.0, 1.0, 1.0), (1.5, 1.25, 1.1), (2.2, 1.5, 1.2)]      # vida, daño, velocidad
COLORES = [(232, 132, 106), (184, 56, 60), (92, 66, 165)]
FAUNA = {1: dict(),
         2: dict(pistola=2),
         3: dict(pistola=2, ),
         4: dict(),
         5: dict(pistola=2, )}
UNICOS = ()
# Odio que cuesta cada criatura (el jefe no usa odio)
COSTE = dict(pistola=2, )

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


# Cada carpeta enemigo/<nombre>/ficha.json se registra sola
for _f in sorted((Path(__file__).parent / "enemigo").glob("*/ficha.json")):
    _d = json.loads(_f.read_text(encoding="utf-8"))
    _n, _pisos = _f.parent.name, _d.pop("pisos")
    COSTE[_n] = _d.pop("coste")
    if _d.pop("unico", False):
        UNICOS += (_n,)
    _d["voz"] = tuple(_d["voz"])
    TIPOS[_n] = Tipo(**_d)
    for _p, _peso in _pisos.items():
        FAUNA[int(_p)][_n] = _peso
