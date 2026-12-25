"""Llena en memoria los cascarones con paredes interiores (lo usa jugar.py)."""
import math
import random
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from svg_map import load_level

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
SEP = 1.2               # metros mínimos entre ejes de paredes (garantiza el paso)

BIOMAS = [  # piso, techo, color de pared
    ("piedra", "madera", "#8a8a8a"),
    ("baldosa", "piedra", "#3060b0"),
    ("pasto", "piedra", "#40a050"),
    ("madera", "madera", "#b04030"),
]


def pieza(rng):
    """Lista de polilíneas en metros, centradas en (0, 0)."""
    tipo = rng.choice(["pilar", "columna", "arco", "muro", "ele", "biombo"])
    r = rng.uniform(.3, .6)
    largo = rng.uniform(.8, 1.5)
    if tipo == "pilar":
        lineas = [[(-r, -r), (r, -r), (r, r), (-r, r), (-r, -r)]]
    elif tipo == "columna":
        lineas = [[(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, math.tau, 11)]]
    elif tipo == "arco":
        lineas = [[(largo * math.cos(t), largo * math.sin(t))
                   for t in np.linspace(0, rng.uniform(.5, 1) * math.pi, 9)]]
    elif tipo == "muro":
        lineas = [[(-largo, 0), (largo, 0)]]
    elif tipo == "ele":
        lineas = [[(-largo, 0), (0, 0), (0, largo)]]
    else:  # biombo: muro con un hueco de 1.4 m
        lineas = [[(-.7 - largo, 0), (-.7, 0)], [(.7, 0), (.7 + largo, 0)]]
    giro = rng.randrange(4) * math.pi / 2
    c, s = math.cos(giro), math.sin(giro)
    return [np.array([(c * x - s * y, s * x + c * y) for x, y in l]) for l in lineas]


def dist_punto(p, a, b):
    e = b - a
    t = np.clip(((p - a) * e).sum(-1) / (e * e).sum(-1), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * e, axis=-1)


def dist_segmento(p, q, a, b):
    """Distancia del segmento pq a los segmentos a[i]b[i]."""
    cruz = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
    corta = ((cruz(q - p, a - p) * cruz(q - p, b - p) < 0)
             & (cruz(b - a, p - a) * cruz(b - a, q - a) < 0))
    if corta.any():
        return 0.0
    return min(dist_punto(p, a, b).min(), dist_punto(q, a, b).min(),
               dist_punto(a, p, q).min(), dist_punto(b, p, q).min())


def dentro(p, a, b):
    """Regla par-impar contra el borde."""
    m = (a[:, 1] > p[1]) != (b[:, 1] > p[1])
    a, b = a[m], b[m]
    x = a[:, 0] + (p[1] - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
    return (x > p[0]).sum() % 2 == 1


def ruido(p, rejilla, celda=3.0):
    """Ruido de valor suave entre 0 y 1: agrupa las piezas en zonas."""
    x, y = p / celda
    i, j = int(x), int(y)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    g = rejilla[i:i + 2, j:j + 2]
    return (g[0] * (1 - fx) + g[1] * fx) @ np.array([1 - fy, fy])


def llenar(ruta, seed):
    rng = random.Random(f"{seed}-{ruta.stem}")
    rejilla = np.random.default_rng(rng.randrange(2**32)).random((16, 16))
    nivel = load_level(ruta)
    arbol = ET.parse(ruta)
    root = arbol.getroot()
    escala = float(root.get("data-scale", 64))
    anclas = {e.get("data-lado"): np.array([float(e.get("cx")), float(e.get("cy"))]) / escala
              for e in root.iter(f"{{{NS}}}circle") if e.get("class") == "ancla"}
    piso, techo, color = rng.choice(BIOMAS)
    for e in root.iter():
        if e.get("class") == "zone":
            e.set("data-floor", piso)
            e.set("data-ceiling", techo)
        elif e.get("stroke"):
            e.set("stroke", color)

    a, b = nivel.a, nivel.b
    borde_a, borde_b = a.copy(), b.copy()
    bajo, alto = a.min(0), a.max(0)
    meta = max(2, round(float(np.prod(alto - bajo)) / 18))
    puestas = 0

    def punto():
        return np.array([rng.uniform(bajo[0], alto[0]), rng.uniform(bajo[1], alto[1])])

    for _ in range(3000):
        if puestas == meta:
            break
        centro = punto()
        if rng.random() > ruido(centro, rejilla):
            continue
        lineas = [l + centro for l in pieza(rng)]
        segs = [(p, q) for l in lineas for p, q in zip(l, l[1:])]
        if not all(dentro(p, borde_a, borde_b) and dentro(q, borde_a, borde_b)
                   and dist_segmento(p, q, a, b) >= SEP
                   and all(dist_punto(x, p, q) >= SEP for x in anclas.values())
                   for p, q in segs):
            continue
        for l in lineas:
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in l * escala)
            ET.SubElement(root, f"{{{NS}}}polyline", points=pts, stroke=color)
        a = np.vstack([a] + [p for p, _ in segs])
        b = np.vstack([b] + [q for _, q in segs])
        puestas += 1

    # Marcas para el juego (el motor actual las ignora)
    marcas = []
    def marcar(tipo, cuantas):
        for _ in range(2000):
            if cuantas == 0:
                return
            p = punto()
            if (dentro(p, borde_a, borde_b) and dist_punto(p, a, b).min() > .7
                    and np.linalg.norm(p - nivel.start) > 3
                    and all(np.linalg.norm(p - m) > 1.2 for m in marcas)):
                marcas.append(p)
                cuantas -= 1
                ET.SubElement(root, f"{{{NS}}}circle", {
                    "class": "spawn", "data-kind": tipo, "r": "8",
                    "cx": f"{p[0] * escala:.1f}", "cy": f"{p[1] * escala:.1f}"})
    marcar("enemigo", max(1, meta // 2))
    marcar("objeto", 1)
    return arbol, anclas["N"] * escala, nivel.start * escala


def generar(seed):
    """Llena todos los cascarones en memoria: {ruta del cascarón: Level}."""
    rutas = sorted((Path(__file__).parent / "cascarones").glob("*.svg"))
    if not rutas:
        raise SystemExit("No hay cascarones: ejecuta primero python cascarones.py")
    random.Random(seed).shuffle(rutas)
    salas = [llenar(r, seed) for r in rutas]
    niveles = {}
    # Portal en el norte hacia la sala siguiente, para recorrerlas todas
    for i, (arbol, norte, _) in enumerate(salas):
        j = (i + 1) % len(salas)
        inicio = salas[j][2]
        ET.SubElement(arbol.getroot(), f"{{{NS}}}circle", {
            "class": "portal", "cx": f"{norte[0]:.1f}", "cy": f"{norte[1]:.1f}", "r": "26",
            "data-target": rutas[j].name, "data-x": f"{inicio[0]:.1f}",
            "data-y": f"{inicio[1]:.1f}", "data-angle": "-90"})
        niveles[rutas[i]] = load_level(arbol.getroot())
    return niveles
