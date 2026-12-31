"""Objetos puntuales: piezas superpuestas en el mundo y un contorno sólido invisible.

En el mapa: <circle class="objeto" data-objeto="canon" cx=".." cy=".." data-angle="30" r="8"/>
"""
import math

import numpy as np

# pieza: (imagen, adelante, lado, ancho, alto, z)   en metros
CANON = [("canon_cuna", -0.12, 0.0, 0.50, 0.26, 0.0),
         ("canon_rueda", -0.05, 0.25, 0.34, 0.34, 0.0), ("canon_rueda", -0.05, -0.25, 0.34, 0.34, 0.0),
         ("canon_tubo", -0.46, 0.0, 0.14, 0.14, 0.26)]
CANON += [("canon_tubo", -0.34 + i * 0.11, 0.0, 0.30 - i * 0.017, 0.30 - i * 0.017, 0.18 + i * 0.012)
          for i in range(8)]
CANON += [("canon_tubo", 0.53, 0.0, 0.21, 0.21, 0.265)]

# nombre: (radio del choque, altura del choque, piezas)
OBJETOS = {
    "esponjas": (0.38, 0.9, [("esponja_tubo", 0.0, 0.0, 0.42, 0.95, 0), ("esponja_tubo", 0.22, 0.2, 0.3, 0.66, 0),
                             ("esponja_tubo", -0.2, 0.24, 0.26, 0.5, 0), ("esponja_tubo", -0.22, -0.2, 0.34, 0.74, 0),
                             ("esponja_tubo", 0.2, -0.24, 0.22, 0.38, 0)]),
    "esponja_gigante": (0.42, 0.75, [("esponja_barril", 0.0, 0.0, 0.95, 0.85, 0)]),
    "balde": (0.26, 0.45, [("balde", 0.0, 0.0, 0.62, 0.62, 0)]),
    "anfora": (0.2, 0.48, [("anfora", 0.0, 0.0, 0.5, 0.58, 0)]),
    "ancla": (0.2, 0.8, [("ancla", 0.0, 0.0, 0.8, 0.92, 0)]),
    "canon": (0.36, 0.42, CANON),
}


def armar(nombre, pos, angulo):
    """(sprites, contorno en metros, altura del choque)."""
    radio, alto, piezas = OBJETOS[nombre]
    frente = np.array([math.cos(angulo), math.sin(angulo)])
    lado = np.array([-frente[1], frente[0]])
    sprites = [dict(name=f"obj_{img}", pos=pos + frente * x + lado * y, width=w, height=h, z=z,
                    glow=0.0, material=1) for img, x, y, w, h, z in piezas]
    # el mapa de normales debe estar en el atlas, en la capa siguiente a su color
    sprites += [dict(name=n + "#n", pos=pos.copy(), width=0.0, height=0.0, z=0.0, glow=0.0)
                for n in sorted({s["name"] for s in sprites})]
    contorno = [pos + radio * np.array([math.cos(a), math.sin(a)]) for a in np.arange(8) * math.pi / 4]
    return sprites, contorno, alto
