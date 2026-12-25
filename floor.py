"""Piso y techo por píxel, con una textura por zona del SVG."""
from pathlib import Path

import numpy as np
import pygame

TEX = 64      # texels por metro
GRID = 32     # celdas por metro del mapa de zonas
NAMES = ["piedra", "madera", "baldosa", "pasto", "portal"]


def texture(name):
    """Usa textures/<name>.png si existe; si no, genera una."""
    file = Path(__file__).parent / "textures" / f"{name}.png"
    if file.exists():
        img = pygame.transform.scale(pygame.image.load(str(file)), (TEX, TEX))
        return pygame.surfarray.array3d(img)
    x, y = np.indices((TEX, TEX))
    noise = np.random.default_rng(1).integers(-14, 15, (TEX, TEX))
    if name == "madera":
        base, line = (130, 88, 48), (y % 16 < 2) | ((x + y // 16 * 23) % 64 < 2)
    elif name == "baldosa":
        base, line = (170, 80, 60), (x % 32 < 2) | (y % 32 < 2)
    elif name == "pasto":
        base, line = (60, 120, 50), noise > 9
    elif name == "portal":
        base, line = (40, 190, 220), (np.hypot(x - 32, y - 32) % 12 < 4)
    else:
        base, line = (120, 120, 125), (y % 32 < 2) | ((x + y // 32 * 32) % 64 < 2)
    img = np.array(base) + noise[..., None]
    img[line] = img[line] * 0.6
    return np.clip(img, 0, 255).astype(np.uint8)


PROBES = (24, 16)   # sondas por plano: columnas, filas


class Planes:
    def __init__(self, level, width, height, focal, fov, step=2):
        names = NAMES + sorted({n for z in level.zones for n in z[1:]} - set(NAMES))
        atlas = np.stack([texture(n) for n in names]).astype(np.float32)
        # Color medio de cada textura (lo leen las sondas) y su detalle (por píxel)
        self.palette = atlas.mean(axis=(1, 2)).astype(np.uint8)
        light = atlas.mean(axis=3)
        self.detail = np.clip(light / light.mean(axis=(1, 2), keepdims=True) * 128,
                              0, 255).astype(np.uint16)
        self.textured = True
        self.limit = np.ceil(np.vstack([level.a, level.b]).max(axis=0) * GRID).astype(int) + 1

        # Las zonas se "pintan" en orden: las últimas tapan a las anteriores
        maps = [pygame.Surface(self.limit.tolist()) for _ in range(2)]
        for surface, default in zip(maps, ("piedra", "madera")):
            surface.fill((names.index(default), 0, 0))
        for points, *zone_names in level.zones:
            for surface, name in zip(maps, zone_names):
                pygame.draw.polygon(surface, (names.index(name), 0, 0),
                                    [(p * GRID).tolist() for p in points])
        for p in level.portals:
            pygame.draw.circle(maps[0], (names.index("portal"), 0, 0),
                               (p["pos"] * GRID).tolist(), p["radius"] * GRID)
        self.floor, self.ceiling = (pygame.surfarray.array3d(m)[..., 0] for m in maps)

        self.size = (width, height)
        cols, rows = width // step, height // 2 // step
        dist = focal * 0.5 / ((np.arange(rows) + 0.5) * step)
        offset = (2 * (np.arange(cols) + 0.5) / cols - 1) * np.tan(fov / 2)
        self.forward_part = dist[None, :]
        self.right_part = offset[:, None] * dist[None, :]
        self.shade = (256 / (1 + dist * 0.12)).astype(np.uint16)[None, :, None]
        self.half = (cols, rows)

        n, m = PROBES
        dist = focal * 0.5 / ((np.arange(m) + 0.5) * (height // 2) / m)
        offset = (2 * (np.arange(n) + 0.5) / n - 1) * np.tan(fov / 2)
        self.probe_forward = dist[None, :]
        self.probe_right = offset[:, None] * dist[None, :]

    def zone_index(self, x, y):
        zx = np.clip((x * GRID).astype(np.int32), 0, self.limit[0] - 1)
        zy = np.clip((y * GRID).astype(np.int32), 0, self.limit[1] - 1)
        return zx, zy

    def draw(self, screen, pos, angle):
        c, s = np.cos(angle), np.sin(angle)

        def world(forward, right):
            return pos[0] + c * forward - s * right, pos[1] + s * forward + c * right

        probes = self.zone_index(*world(self.probe_forward, self.probe_right))
        if self.textured:
            x, y = world(self.forward_part, self.right_part)
            pixels = self.zone_index(x, y)
            tx = (x * TEX).astype(np.int32) & (TEX - 1)
            ty = (y * TEX).astype(np.int32) & (TEX - 1)

        parts = []
        for zones in (self.ceiling, self.floor):
            small = pygame.surfarray.make_surface(self.palette[zones[probes]])
            color = pygame.surfarray.array3d(
                pygame.transform.smoothscale(small, self.half)).astype(np.uint32)
            if self.textured:
                color = (color * self.detail[zones[pixels], tx, ty][..., None]) >> 7
                color = np.minimum(color, 255)
            parts.append(((color * self.shade) >> 8).astype(np.uint8))
        view = np.concatenate([parts[0][:, ::-1], parts[1]], axis=1)
        screen.blit(pygame.transform.scale(pygame.surfarray.make_surface(view), self.size), (0, 0))
