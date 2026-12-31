"""Convierte un SVG en una lista de segmentos de pared."""
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

import numpy as np

import objetos

NUM = r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?"
PASO = 0.35             # largo aproximado (metros) de cada tramo de una curva
ARGS = dict(M=2, L=2, H=1, V=1, C=6, S=4, Q=4, T=2, A=7, Z=0)


@dataclass
class Level:
    a: np.ndarray        # (N, 2) inicio de cada segmento
    b: np.ndarray        # (N, 2) final
    color: np.ndarray    # (N, 3)
    start: np.ndarray    # (2,)
    angle: float         # radianes
    doors: list          # índices de los segmentos que son puertas
    zones: list          # (puntos, textura_piso, textura_techo)
    portals: list        # dict: pos, radius, target, dest, angle
    material: list       # por segmento: nombre de textura o None
    sprites: list        # dict: name, pos, width, height, z, glow
    cascadas: list = field(default_factory=list)   # (inicio, fin); no son paredes
    alto: list = field(default_factory=list)   # altura por segmento, 0..1


def nums(text):
    return [float(n) for n in re.findall(NUM, text or "")]


def transform_matrix(text):
    m = np.eye(3)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = nums(args)
        t = np.eye(3)
        if name == "translate":
            t[:2, 2] = v[0], v[1] if len(v) > 1 else 0
        elif name == "scale":
            t[0, 0], t[1, 1] = v[0], v[-1]
        elif name == "rotate":
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            t[:2, :2] = [[c, -s], [s, c]]
            if len(v) == 3:  # rotación alrededor de (cx, cy)
                p = np.array(v[1:])
                t[:2, 2] = p - t[:2, :2] @ p
        elif name == "matrix":
            t[:2] = np.array(v).reshape(3, 2).T
        else:
            raise ValueError(f"Transformación no soportada: {name}")
        m = m @ t
    return m


def bezier(pts, paso):
    """Puntos (sin el inicial) de una Bézier de cualquier grado."""
    pts = np.array(pts, float)
    largo = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
    n = max(4, math.ceil(largo / paso))
    res = []
    for t in np.linspace(0, 1, n + 1)[1:]:
        q = pts
        while len(q) > 1:
            q = q[:-1] * (1 - t) + q[1:] * t
        res.append((float(q[0, 0]), float(q[0, 1])))
    return res


def arco(p, q, rx, ry, giro, grande, barrido, paso):
    """Arco elíptico de SVG (parámetros de extremos -> centro)."""
    p, q = np.array(p, float), np.array(q, float)
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0 or np.allclose(p, q):
        return [(float(q[0]), float(q[1]))]
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    rot = np.array([[c, -s], [s, c]])
    x, y = rot.T @ (p - q) / 2
    k = (x / rx) ** 2 + (y / ry) ** 2
    if k > 1:                       # radios demasiado pequeños: se agrandan
        rx, ry = rx * math.sqrt(k), ry * math.sqrt(k)
    den = (rx * y) ** 2 + (ry * x) ** 2
    f = math.sqrt(max(0.0, (rx * ry) ** 2 - den) / den)
    if bool(grande) == bool(barrido):
        f = -f
    cx, cy = f * rx * y / ry, -f * ry * x / rx
    centro = rot @ (cx, cy) + (p + q) / 2
    a0 = math.atan2((y - cy) / ry, (x - cx) / rx)
    da = math.atan2((-y - cy) / ry, (-x - cx) / rx) - a0
    if barrido and da < 0:
        da += math.tau
    elif not barrido and da > 0:
        da -= math.tau
    n = max(2, math.ceil(abs(da) * max(rx, ry) / paso), math.ceil(abs(da) / (math.pi / 8)))
    res = [centro + rot @ (rx * math.cos(a), ry * math.sin(a))
           for a in a0 + da * np.arange(1, n) / n]
    return [(float(v[0]), float(v[1])) for v in res] + [(float(q[0]), float(q[1]))]


def path_lines(d, paso):
    """Comandos M L H V C S Q T A Z, absolutos y relativos. Las curvas se trocean."""
    tokens = re.findall(rf"[A-Za-z]|{NUM}", d)
    lines, pts, i, cmd = [], [], 0, None
    pos = start = (0.0, 0.0)
    ctrl, previo = None, ""
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
        c = cmd.upper()
        if c not in ARGS:
            raise ValueError(f"Comando de path no soportado: {cmd}")
        v = [float(t) for t in tokens[i:i + ARGS[c]]]
        i += ARGS[c]
        ox, oy = pos if cmd.islower() else (0.0, 0.0)
        abs_ = lambda k: (v[k] + ox, v[k + 1] + oy)
        nuevo = None
        if c == "Z":
            pts.append(start)
            pos = start
        elif c == "M":
            if len(pts) > 1:
                lines.append(pts)
            pos = start = abs_(0)
            pts = [pos]
            cmd = "l" if cmd.islower() else "L"
        else:
            if c == "H":
                fin, tramo = (v[0] + ox, pos[1]), None
            elif c == "V":
                fin, tramo = (pos[0], v[0] + oy), None
            elif c == "L":
                fin, tramo = abs_(0), None
            elif c == "A":
                fin = abs_(5)
                tramo = arco(pos, fin, *v[:5], paso)
            else:
                suave = c in "ST" and previo in ("CS" if c == "S" else "QT")
                reflejo = (2 * pos[0] - ctrl[0], 2 * pos[1] - ctrl[1]) if suave else pos
                if c == "C":
                    control = [abs_(0), abs_(2), abs_(4)]
                elif c == "S":
                    control = [reflejo, abs_(0), abs_(2)]
                elif c == "Q":
                    control = [abs_(0), abs_(2)]
                else:
                    control = [reflejo, abs_(0)]
                nuevo, fin = control[-2], control[-1]
                tramo = bezier([pos] + control, paso)
            pts += tramo or [fin]
            pos = fin
        ctrl, previo = nuevo, c
    if len(pts) > 1:
        lines.append(pts)
    return lines


def shape_lines(tag, el, paso):
    f = lambda k: float(el.get(k, 0))
    if tag == "line":
        return [[(f("x1"), f("y1")), (f("x2"), f("y2"))]]
    if tag == "rect":
        x, y, w, h = f("x"), f("y"), f("width"), f("height")
        rx, ry = f("rx") or f("ry"), f("ry") or f("rx")
        if rx:
            rx, ry = min(rx, w / 2), min(ry, h / 2)
            a = f"A {rx} {ry} 0 0 1"
            return path_lines(
                f"M {x + rx} {y} H {x + w - rx} {a} {x + w} {y + ry} V {y + h - ry} "
                f"{a} {x + w - rx} {y + h} H {x + rx} {a} {x} {y + h - ry} V {y + ry} "
                f"{a} {x + rx} {y} Z", paso)
        return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]]
    if tag in ("circle", "ellipse"):
        cx, cy = f("cx"), f("cy")
        rx, ry = (f("r"), f("r")) if tag == "circle" else (f("rx"), f("ry"))
        a = f"A {rx} {ry} 0 0 1"
        return path_lines(f"M {cx - rx} {cy} {a} {cx + rx} {cy} {a} {cx - rx} {cy}", paso)
    if tag in ("polyline", "polygon"):
        v = nums(el.get("points"))
        pts = list(zip(v[::2], v[1::2]))
        return [pts + pts[:1] if tag == "polygon" else pts]
    if tag == "path":
        return path_lines(el.get("d", ""), paso)
    return []


def get_color(el, inherited):
    style = dict(p.split(":", 1) for p in el.get("style", "").split(";") if ":" in p)
    style = {k.strip(): v.strip() for k, v in style.items()}
    for key in ("stroke", "fill"):
        value = style.get(key) or el.get(key)
        if value and re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))
    return inherited


def load_level(source):
    """source: ruta de un SVG o un elemento <svg> ya en memoria."""
    root = source if isinstance(source, ET.Element) else ET.parse(source).getroot()
    scale = float(root.get("data-scale", 64))  # unidades SVG = 1 metro
    paso = PASO * scale
    segments, colors, materials = [], [], []
    alturas = []
    sprites = []
    player = None
    cascadas = []
    doors, zones, portals = [], [], []

    def walk(el, matrix, color, material=None, alto=1.0):
        nonlocal player
        tag = el.tag.split("}")[-1]
        if tag in ("defs", "metadata", "clipPath"):
            return
        matrix = matrix @ transform_matrix(el.get("transform"))
        color = get_color(el, color)
        material = el.get("data-material", material)
        alto = float(el.get("data-height", alto))

        def world(p):
            return (matrix @ (p[0], p[1], 1))[:2] / scale

        if el.get("id") == "player":
            p = world((float(el.get("cx", 0)), float(el.get("cy", 0))))
            player = p, math.radians(float(el.get("data-angle", 0)))
            return
        kind = el.get("class")
        if kind in ("ancla", "spawn"):     # marcas: nunca son paredes
            return
        if kind == "sprite":
            height = float(el.get("data-height", 0.8))    # metros
            sprites.append(dict(
                name=el.get("data-sprite", "barril"),
                pos=world((float(el.get("cx", 0)), float(el.get("cy", 0)))),
                height=height, width=float(el.get("data-width", height)),
                z=float(el.get("data-z", 0)), glow=float(el.get("data-glow", 0))))
            return
        if kind == "portal":
            f = lambda k: float(el.get(k, 0))
            portals.append(dict(
                pos=world((f("cx"), f("cy"))), radius=f("r") / scale,
                target=el.get("data-target"),
                dest=np.array([f("data-x"), f("data-y")]) / scale,
                angle=math.radians(f("data-angle"))))
            return
        if kind == "objeto":              # piezas que se ven + contorno sólido invisible
            piezas, borde, h = objetos.armar(
                el.get("data-objeto", "balde"), world((float(el.get("cx", 0)), float(el.get("cy", 0)))),
                math.radians(float(el.get("data-angle", 0))))
            sprites.extend(piezas)
            for a, b in zip(borde, borde[1:] + borde[:1]):
                segments.append((a, b))
                colors.append(color)
                materials.append("solido")
                alturas.append(h)
            return
        if kind == "cascada":             # se atraviesa: no entra en los segmentos
            for pts in shape_lines(tag, el, paso):
                cascadas.extend((world(p), world(q)) for p, q in zip(pts, pts[1:]))
            return
        if kind == "zone":
            for pts in shape_lines(tag, el, paso):
                zones.append(([world(p) for p in pts],
                              el.get("data-floor", "piedra"),
                              el.get("data-ceiling", "madera")))
            return
        for pts in shape_lines(tag, el, paso):
            for p, q in zip(pts, pts[1:]):
                a, b = world(p), world(q)
                if np.linalg.norm(b - a) > 1e-6:
                    if kind == "door":
                        doors.append(len(segments))
                    segments.append((a, b))
                    colors.append(color)
                    materials.append(material)
                    alturas.append(alto)
        for child in el:
            walk(child, matrix, color, material, alto)

    walk(root, np.eye(3), (160, 160, 160))
    if player is None:
        raise ValueError('Falta un <circle id="player" .../> en el SVG')
    if not segments:
        raise ValueError("El SVG no tiene paredes")
    seg = np.array(segments)
    return Level(seg[:, 0], seg[:, 1], np.array(colors), *player, doors, zones, portals, materials, sprites, cascadas, alturas)
