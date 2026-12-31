"""Un mapa grande hecho de piezas SVG pequeñas.   python main.py maps/mundo/mundo.json

mundo.json: {"celda": 12, "inicio": "plaza", "mapa": ["cueva arrecife .", "jardin plaza@90 ."]}
Cada nombre es <nombre>.svg junto al json; "." es vacío; "@90" gira la pieza.
"""
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from svg_map import Level, load_level

NS = "{http://www.w3.org/2000/svg}"


def leer_pieza(ruta):
    """Parsea una pieza. Se le añaden jugador y pared de relleno, que load_level exige."""
    root = ET.parse(ruta).getroot()
    if not any(e.get("id") == "player" for e in root.iter()):
        ET.SubElement(root, NS + "circle", id="player", cx="384", cy="384")
    ET.SubElement(root, NS + "line", x1="0", y1="0", x2="1", y2="1")     # se descarta
    return load_level(root)


def cargar(ruta):
    ruta = Path(ruta)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    celda, filas = datos["celda"], [f.split() for f in datos["mapa"]]
    usadas = {(x, y): t for y, fila in enumerate(filas) for x, t in enumerate(fila) if t != "."}
    piezas, inicio = {}, None
    a, b, color, material, alto, puertas = [], [], [], [], [], []
    zonas, sprites, cascadas = [], [], []

    for (x, y), texto in usadas.items():
        nombre, _, giro = texto.partition("@")
        if nombre not in piezas:                      # cada archivo se lee una sola vez
            piezas[nombre] = leer_pieza(ruta.parent / f"{nombre}.svg")
        p = piezas[nombre]
        g = math.radians(float(giro or 0))
        rot = np.array([[math.cos(g), -math.sin(g)], [math.sin(g), math.cos(g)]])
        origen, medio = np.array([x, y], float) * celda, np.array([celda, celda]) / 2
        mover = lambda q: origen + medio + rot @ (q - medio)

        base = len(a)
        for i in range(len(p.a) - 1):                 # la última es la de relleno
            a.append(mover(p.a[i]))
            b.append(mover(p.b[i]))
            color.append(p.color[i])
            material.append(p.material[i])
            alto.append(p.alto[i])
        puertas += [base + i for i in p.doors]
        esquinas = [origen + np.array(c, float) * celda for c in ((0, 0), (1, 0), (1, 1), (0, 1))]
        zonas.append((esquinas, "piedra", "cielo"))   # suelo por defecto; la pieza pinta encima
        zonas += [([mover(q) for q in puntos], piso, techo) for puntos, piso, techo in p.zones]
        sprites += [dict(s, pos=mover(s["pos"])) for s in p.sprites]
        cascadas += [(mover(q), mover(r)) for q, r in p.cascadas]
        if nombre == datos["inicio"] and inicio is None:
            inicio = mover(p.start), p.angle + g

        # muro exterior solo donde no hay pieza vecina
        for k, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            if (x + dx, y + dy) not in usadas:
                a.append(esquinas[k])
                b.append(esquinas[(k + 1) % 4])
                color.append((110, 122, 122))
                material.append(None)
                alto.append(1.0)

    if inicio is None:
        raise ValueError(f"La pieza de inicio '{datos['inicio']}' no está en el mapa")
    print(f"Mundo: {len(usadas)} celdas, {len(piezas)} piezas, {len(a)} paredes, {len(sprites)} sprites")
    return Level(a=np.array(a), b=np.array(b), color=np.array(color), start=inicio[0], angle=inicio[1],
                 doors=puertas, zones=zonas, portals=[], material=material, sprites=sprites,
                 cascadas=cascadas, alto=alto)
