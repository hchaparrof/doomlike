"""Mapa de estrés: maps/grande.svg usando todo lo que entiende svg_map.py.

    python mapa_grande.py                    # 64 m, unos 1000 segmentos (cabe en el motor)
    python mapa_grande.py --segmentos 4000 --lado 128
    python main.py maps/grande.svg
"""
import argparse
import math
import random
import xml.etree.ElementTree as ET
from pathlib import Path

from svg_map import load_level

S, CELDA = 64, 8                      # unidades por metro, metros por celda


def estrella():
    pts = []
    for i in range(14):
        r = 160 if i % 2 else 70
        pts.append(f"{r * math.cos(i * math.pi / 7):.1f},{r * math.sin(i * math.pi / 7):.1f}")
    return f'<polygon points="{" ".join(pts)}"/>'


def espiral():
    pts = (f"{(20 + i * 4.5) * math.cos(i / 3):.1f},{(20 + i * 4.5) * math.sin(i / 3):.1f}"
           for i in range(30))
    return f'<polyline points="{" ".join(pts)}"/>'


# Cada figura cabe en un radio de 2.5 m, así quedan pasillos entre celdas
FIGURAS = [
    '<circle r="128"/>',
    '<ellipse rx="155" ry="70" transform="rotate(30)"/>',
    '<rect x="-130" y="-100" width="260" height="200" rx="60"/>',
    '<path d="M -150 0 C -100 -150 -50 -150 0 0 S 100 150 150 0"/>',
    '<path d="m -150 60 q 50 -130 100 0 t 100 0 t 100 0"/>',
    '<path d="M 0 -60 A 60 60 0 1 1 60 0 A 60 60 0 1 1 0 60 A 60 60 0 1 1 -60 0 '
    'A 60 60 0 1 1 0 -60 Z"/>',
    estrella(),
    espiral(),
    '<g transform="rotate(45) scale(0.8)"><rect x="-120" y="-120" width="240" height="240"/>'
    '<g transform="translate(0 0) scale(0.5)"><circle r="100"/></g></g>',
    '<g transform="matrix(1 0.3 0 1 0 0)"><path d="M -110 -110 h 220 v 220 h -220 z"/></g>',
    '<g><path d="M -50 -120 H -120 V 120 H 120 V -120 H 50"/>'
    '<line class="door" x1="-50" y1="-120" x2="50" y2="-120" stroke="#c07830"/></g>',
]
COLORES = ["#8a8a8a", "#b04030", "#3060b0", "#40a050", "#c0a040", "#9050a0", "#30a0a0"]
PISOS = ["piedra", "madera", "baldosa", "pasto"]


def crear(lado, meta, seed):
    rng = random.Random(seed)
    n = int(lado // CELDA)
    total = n * CELDA * S
    m = S // 2
    root = ET.fromstring(
        f'<svg viewBox="0 0 {total + S} {total + S}" '
        f'data-scale="{S}" fill="none" stroke-width="12">'
        f'<rect x="{m}" y="{m}" width="{total}" height="{total}" stroke="#8a8a8a"/>'
        f'<circle id="player" cx="{m + CELDA * S}" cy="{m + CELDA * S}" r="24" fill="#ffff00"/></svg>')
    # Un solo espacio de nombres: si se mezclan, ningún visor dibuja el archivo
    root.set("xmlns", "http://www.w3.org/2000/svg")
    celdas = [(i, j) for i in range(n) for j in range(n)]
    rng.shuffle(celdas)
    segmentos = 4
    for k, (i, j) in enumerate(celdas):
        x, y = m + i * CELDA * S, m + j * CELDA * S
        ET.SubElement(root, "rect", {
            "class": "zone", "x": str(x), "y": str(y), "width": str(CELDA * S),
            "height": str(CELDA * S), "data-floor": rng.choice(PISOS),
            "data-ceiling": rng.choice(PISOS)})
        g = ET.fromstring(
            f'<g transform="translate({x + CELDA * S / 2} {y + CELDA * S / 2})" '
            f'stroke="{rng.choice(COLORES)}">{FIGURAS[k % len(FIGURAS)]}</g>')
        prueba = ET.Element("svg", {"data-scale": str(S)})
        prueba.append(g)
        ET.SubElement(prueba, "circle", id="player")
        cuantos = len(load_level(prueba).a)
        if segmentos + cuantos <= meta:
            root.append(g)
            segmentos += cuantos
    return root


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--lado", type=float, default=64)
    p.add_argument("--segmentos", type=int, default=1024)
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    root = crear(a.lado, a.segmentos, a.seed)
    salida = Path(__file__).parent / "maps" / "grande.svg"
    salida.parent.mkdir(exist_ok=True)
    ET.ElementTree(root).write(salida, encoding="utf-8")
    nivel = load_level(salida)
    print(f"{salida.name}: {len(nivel.a)} segmentos, {4 * len(nivel.a)} caras de 4096")
    if len(nivel.a) > 1024:
        print("Supera MAX_WALLS: para verlo, súbelo en gpu.py a", 4 * len(nivel.a))
