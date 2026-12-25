"""Convierte un SVG en una lista de segmentos de pared."""
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

import numpy as np

NUM = r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?"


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


def path_lines(d):
    """Solo comandos rectos: M, L, H, V, Z (absolutos y relativos)."""
    tokens = re.findall(rf"[A-Za-z]|{NUM}", d)
    lines, pts, cmd, i = [], [], None, 0
    pos = start = (0.0, 0.0)
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
            if cmd in "Zz":
                pts.append(start)
                pos = start
                continue
        c = cmd.upper()
        if c not in "MLHV":
            raise ValueError(f"Comando de path no soportado: {cmd} (usa solo rectas)")
        rel = cmd.islower()
        x, y = pos
        if c == "H":
            x = float(tokens[i]) + (x if rel else 0)
            i += 1
        elif c == "V":
            y = float(tokens[i]) + (y if rel else 0)
            i += 1
        else:
            x = float(tokens[i]) + (pos[0] if rel else 0)
            y = float(tokens[i + 1]) + (pos[1] if rel else 0)
            i += 2
        pos = (x, y)
        if c == "M":
            if pts:
                lines.append(pts)
            pts, start = [pos], pos
            cmd = "l" if rel else "L"  # pares extra tras M son líneas
        else:
            pts.append(pos)
    if pts:
        lines.append(pts)
    return lines


def shape_lines(tag, el):
    f = lambda k: float(el.get(k, 0))
    if tag == "line":
        return [[(f("x1"), f("y1")), (f("x2"), f("y2"))]]
    if tag == "rect":
        x, y, w, h = f("x"), f("y"), f("width"), f("height")
        return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]]
    if tag in ("polyline", "polygon"):
        v = nums(el.get("points"))
        pts = list(zip(v[::2], v[1::2]))
        return [pts + pts[:1] if tag == "polygon" else pts]
    if tag == "path":
        return path_lines(el.get("d", ""))
    return []


def get_color(el, inherited):
    style = dict(p.split(":", 1) for p in el.get("style", "").split(";") if ":" in p)
    style = {k.strip(): v.strip() for k, v in style.items()}
    for key in ("stroke", "fill"):
        value = style.get(key) or el.get(key)
        if value and re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))
    return inherited


def load_level(filename):
    root = ET.parse(filename).getroot()
    scale = float(root.get("data-scale", 64))  # unidades SVG = 1 metro
    segments, colors = [], []
    player = None
    doors, zones, portals = [], [], []

    def walk(el, matrix, color):
        nonlocal player
        tag = el.tag.split("}")[-1]
        if tag in ("defs", "metadata", "clipPath"):
            return
        matrix = matrix @ transform_matrix(el.get("transform"))
        color = get_color(el, color)

        def world(p):
            return (matrix @ (p[0], p[1], 1))[:2] / scale

        if el.get("id") == "player":
            p = world((float(el.get("cx", 0)), float(el.get("cy", 0))))
            player = p, math.radians(float(el.get("data-angle", 0)))
            return
        kind = el.get("class")
        if kind == "portal":
            f = lambda k: float(el.get(k, 0))
            portals.append(dict(
                pos=world((f("cx"), f("cy"))), radius=f("r") / scale,
                target=el.get("data-target"),
                dest=np.array([f("data-x"), f("data-y")]) / scale,
                angle=math.radians(f("data-angle"))))
            return
        if kind == "zone":
            for pts in shape_lines(tag, el):
                zones.append(([world(p) for p in pts],
                              el.get("data-floor", "piedra"),
                              el.get("data-ceiling", "madera")))
            return
        for pts in shape_lines(tag, el):
            for p, q in zip(pts, pts[1:]):
                a, b = world(p), world(q)
                if np.linalg.norm(b - a) > 1e-6:
                    if kind == "door":
                        doors.append(len(segments))
                    segments.append((a, b))
                    colors.append(color)
        for child in el:
            walk(child, matrix, color)

    walk(root, np.eye(3), (160, 160, 160))
    if player is None:
        raise ValueError('Falta un <circle id="player" .../> en el SVG')
    if not segments:
        raise ValueError("El SVG no tiene paredes")
    seg = np.array(segments)
    return Level(seg[:, 0], seg[:, 1], np.array(colors), *player, doors, zones, portals)
