"""Pone huecos de sol y cascadas en las salas generadas."""
import numpy as np

from enemigos import toque_pared
from world import floor_at

PROB_LUZ, PROB_CASCADA = 0.4, 0.35


def adornar(level, puntos, entrada, rng):
    """puntos: sitios libres de la sala (hasta 2). Se llama antes del primer dibujo."""
    puntos = list(puntos)
    if puntos and rng.random() < PROB_LUZ and any(z[2] != "cielo" for z in level.zones):
        c, r = puntos.pop(), rng.uniform(0.6, 1.1)
        octagono = [c + r * np.array([np.cos(a), np.sin(a)]) for a in np.arange(8) * np.pi / 4]
        level.zones.append((octagono, floor_at(level, c), "cielo"))
    if puntos and rng.random() < PROB_CASCADA:
        c = puntos.pop()
        v = c - entrada
        lado = np.array([-v[1], v[0]]) / max(np.linalg.norm(v), 1e-6)      # de frente a quien entra
        extremos = []
        for s in (1, -1):
            fin = c + lado * s * 1.2
            t = toque_pared(level, c, fin)
            extremos.append(fin if t is None else c + (fin - c) * t * 0.9)
        level.cascadas.append(tuple(extremos))
