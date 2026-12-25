"""Estado del juego: niveles, colisiones, puertas y portales."""
import math

import numpy as np

from svg_map import load_level

HALF = 0.1                    # medio grosor de pared (metros)
RADIUS = 0.25 + HALF          # distancia mínima del jugador al eje de la pared


def collide(level, pos):
    """Empuja al jugador fuera de las paredes (permite deslizarse)."""
    edge = level.b - level.a
    length2 = (edge ** 2).sum(axis=1)
    for _ in range(3):
        u = np.clip(((pos - level.a) * edge).sum(axis=1) / length2, 0, 1)
        delta = pos - (level.a + u[:, None] * edge)
        dist = np.linalg.norm(delta, axis=1)
        i = dist.argmin()
        if dist[i] >= RADIUS or dist[i] < 1e-9:
            break
        pos = pos + delta[i] / dist[i] * (RADIUS - dist[i])
    return pos


def move(level, pos, step):
    # Pasos cortos para no atravesar paredes con pocos FPS
    parts = max(1, math.ceil(np.linalg.norm(step) / (RADIUS / 2)))
    for _ in range(parts):
        pos = collide(level, pos + step / parts)
    return pos


class World:
    """Nivel actual, puertas y teletransportes."""

    def __init__(self, path):
        self.cache = {}
        self.load(path)

    def load(self, path):
        self.path = path
        if path not in self.cache:
            level = load_level(path)
            doors = [dict(i=i, end=level.b[i].copy(), open=0.0, opening=False)
                     for i in level.doors]
            self.cache[path] = level, doors
        self.level, self.doors = self.cache[path]

    def distance(self, door, pos):
        a = self.level.a[door["i"]]
        edge = door["end"] - a
        u = np.clip((pos - a) @ edge / (edge @ edge), 0, 1)
        return np.linalg.norm(pos - a - u * edge)

    def use(self, pos, angle):
        ahead = pos + 0.7 * np.array([math.cos(angle), math.sin(angle)])
        for door in self.doors:
            if self.distance(door, ahead) < 0.9:
                # No se cierra encima del jugador
                if not door["opening"] or self.distance(door, pos) > RADIUS + 0.1:
                    door["opening"] = not door["opening"]

    def update(self, dt, pos):
        for door in self.doors:
            if not door["opening"] and self.distance(door, pos) <= RADIUS:
                door["opening"] = True
            target = 0.95 if door["opening"] else 0.0
            door["open"] += float(np.clip(target - door["open"], -dt, dt))
            i = door["i"]  # la puerta se desliza encogiendo su segmento
            a = self.level.a[i]
            self.level.b[i] = a + (door["end"] - a) * (1 - door["open"])

    def teleport(self, pos, angle):
        for p in self.level.portals:
            if np.linalg.norm(pos - p["pos"]) < p["radius"]:
                self.load(self.path.parent / p["target"])
                return p["dest"].copy(), p["angle"]
        return pos, angle
