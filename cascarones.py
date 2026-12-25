"""Genera cascarones (salas sin paredes interiores) en cascarones/*.svg"""
import math
from pathlib import Path

from svg_map import path_lines

S = 64                  # unidades SVG por metro
M = 0.5                 # margen en metros (el motor no admite coordenadas negativas)
TAMANOS = {"chica": 6, "mediana": 10, "grande": 14}

# Siluetas en un cuadrado de 0 a 1
FORMAS = {
    "cuadrado": [(0, 0), (1, 0), (1, 1), (0, 1)],
    "octagono": [(.25, 0), (.75, 0), (1, .25), (1, .75), (.75, 1), (.25, 1), (0, .75), (0, .25)],
    "cruz": [(.3, 0), (.7, 0), (.7, .3), (1, .3), (1, .7), (.7, .7), (.7, 1), (.3, 1),
             (.3, .7), (0, .7), (0, .3), (.3, .3)],
    "ele": [(0, 0), (.7, 0), (.7, .3), (1, .3), (1, 1), (0, 1)],
    "hexagono": [(.25, 0), (.75, 0), (1, .5), (.75, 1), (.25, 1), (0, .5)],
    "reloj": [(0, 0), (1, 0), (1, .3), (.8, .5), (1, .7), (1, 1), (0, 1), (0, .7),
              (.2, .5), (0, .3)],
    "nichos": [(.1, .1), (.35, .1), (.35, 0), (.65, 0), (.65, .1), (.9, .1), (.9, .35),
               (1, .35), (1, .65), (.9, .65), (.9, .9), (.65, .9), (.65, 1), (.35, 1),
               (.35, .9), (.1, .9), (.1, .65), (0, .65), (0, .35), (.1, .35)],
}


# Siluetas curvas: comandos de path. ("A", radio, x, y) o ("C", x1, y1, x2, y2, x, y)
CURVAS = {
    "rotonda": [("M", 0, .5), ("A", .5, 1, .5), ("A", .5, 0, .5)],
    "capsula": [("M", .15, .35), ("A", .35, .85, .35), ("L", .85, .65), ("A", .35, .15, .65)],
    "trebol": [("M", .25, .25), ("A", .25, .75, .25), ("A", .25, .75, .75),
               ("A", .25, .25, .75), ("A", .25, .25, .25)],
    "ondas": [("M", 0, 0), ("C", .3, .2, .7, .2, 1, 0), ("C", .8, .3, .8, .7, 1, 1),
              ("C", .7, .8, .3, .8, 0, 1), ("C", .2, .7, .2, .3, 0, 0)],
}


def path_d(cmds, lado):
    u = lambda v: round((v * lado + M) * S, 1)
    partes = []
    for c, *v in cmds:
        if c == "A":
            r = round(v[0] * lado * S, 1)
            partes.append(f"A {r} {r} 0 0 1 {u(v[1])} {u(v[2])}")
        else:
            partes.append(c + " " + " ".join(str(u(x)) for x in v))
    return " ".join(partes) + " Z"


def cruces(pts, eje):
    """Valores donde la línea central (x=0.5 si eje=1, y=0.5 si eje=0) corta el borde."""
    fijo = 1 - eje
    res = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        if p[fijo] != q[fijo] and min(p[fijo], q[fijo]) <= .5 <= max(p[fijo], q[fijo]):
            t = (.5 - p[fijo]) / (q[fijo] - p[fijo])
            res.append(p[eje] + t * (q[eje] - p[eje]))
    return min(res), max(res)


def anclas(pts, lado):
    """Posibles puertas N, S, O, E, a 0.8 m hacia dentro del borde."""
    d = .8 / lado
    (n, s), (o, e) = cruces(pts, 1), cruces(pts, 0)
    return {"N": (.5, n + d), "S": (.5, s - d), "O": (o + d, .5), "E": (e - d, .5)}


def svg(forma, lado):
    u = lambda p: tuple(round((v * lado + M) * S, 1) for v in p)
    if forma in CURVAS:
        d = path_d(CURVAS[forma], lado)
        pts = [((x / S - M) / lado, (y / S - M) / lado) for x, y in path_lines(d, .35 * S)[0]]
    else:
        pts = FORMAS[forma]
        d = "M " + " L ".join("{} {}".format(*u(p)) for p in pts) + " Z"
    total = int((lado + 2 * M) * S)
    a = anclas(pts, lado)
    marcas = "\n".join(
        '  <circle class="ancla" data-lado="{}" cx="{}" cy="{}" r="8"/>'.format(k, *u(p))
        for k, p in a.items())
    px, py = u(a["S"])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" data-scale="{S}" fill="none" stroke-width="6">
  <path class="zone" d="{d}" data-floor="piedra" data-ceiling="madera"/>
  <path d="{d}" stroke="#8a8a8a"/>
{marcas}
  <circle id="player" cx="{px}" cy="{py}" r="12" data-angle="-90"/>
</svg>
'''


if __name__ == "__main__":
    carpeta = Path(__file__).parent / "cascarones"
    carpeta.mkdir(exist_ok=True)
    formas = [*FORMAS, *CURVAS]
    for forma in formas:
        for tam, lado in TAMANOS.items():
            (carpeta / f"{forma}_{tam}.svg").write_text(svg(forma, lado), encoding="utf-8")
    print(f"{len(formas) * len(TAMANOS)} cascarones en {carpeta}")
