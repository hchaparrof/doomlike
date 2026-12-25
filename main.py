"""Raycaster estilo Wolfenstein 3D con mapas SVG."""
import math
import sys
from pathlib import Path

import numpy as np
import pygame

from svg_map import load_level

W, H = 960, 600
COLUMN = 2                    # ancho en píxeles de cada columna
FOV = math.radians(66)
RADIUS = 0.25                 # radio del jugador
FOCAL = (W / 2) / math.tan(FOV / 2)


def cross(u, v):
    return u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]


def cast_rays(level, pos, angle):
    """Devuelve distancia perpendicular e índice de pared por columna."""
    n = W // COLUMN
    forward = np.array([math.cos(angle), math.sin(angle)])
    right = np.array([-forward[1], forward[0]])
    offset = (2 * (np.arange(n) + 0.5) / n - 1) * math.tan(FOV / 2)
    rays = (forward + offset[:, None] * right)[:, None, :]   # (n, 1, 2)
    edge = level.b - level.a                                 # (m, 2)
    w = level.a - pos
    denom = cross(rays, edge)                                # (n, m)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = cross(w, edge) / denom
        u = cross(w, rays) / denom
    hit = (t > 1e-4) & (u >= 0) & (u <= 1)
    t = np.where(hit, t, np.inf)
    index = t.argmin(axis=1)
    # Como cada rayo avanza 1 en "forward", t ya es perpendicular (sin ojo de pez)
    return t[np.arange(n), index], index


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


def draw_view(screen, level, pos, angle):
    screen.fill((45, 45, 50), (0, 0, W, H // 2))
    screen.fill((90, 80, 70), (0, H // 2, W, H // 2))
    dist, index = cast_rays(level, pos, angle)
    edge = level.b - level.a
    # Las paredes se oscurecen según su orientación y la distancia
    side = 0.7 + 0.3 * np.abs(edge[:, 0]) / np.linalg.norm(edge, axis=1)
    for col, (d, i) in enumerate(zip(dist, index)):
        if not np.isfinite(d):
            continue
        height = min(int(FOCAL / d), H * 4)
        shade = side[i] / (1 + d * 0.12)
        color = (level.color[i] * shade).astype(int)
        screen.fill(color.tolist(), (col * COLUMN, (H - height) // 2, COLUMN, height))


def draw_minimap(screen, level, pos, angle):
    points = np.vstack([level.a, level.b])
    low, high = points.min(axis=0), points.max(axis=0)
    zoom = 200 / max(high - low)
    to_screen = lambda p: ((p - low) * zoom + 10).tolist()
    screen.fill((0, 0, 0), (5, 5, *((high - low) * zoom + 10)))
    for a, b, color in zip(level.a, level.b, level.color):
        pygame.draw.line(screen, color.tolist(), to_screen(a), to_screen(b), 2)
    heading = pos + 0.6 * np.array([math.cos(angle), math.sin(angle)])
    pygame.draw.line(screen, (255, 255, 0), to_screen(pos), to_screen(heading), 2)
    pygame.draw.circle(screen, (255, 255, 0), to_screen(pos), 3)


def main():
    default = Path(__file__).parent / "maps" / "nivel1.svg"
    level = load_level(sys.argv[1] if len(sys.argv) > 1 else default)
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Raycaster SVG")
    clock = pygame.time.Clock()
    pos, angle = level.start.copy(), level.angle
    minimap, running = True, True

    while running:
        dt = min(clock.tick(60) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_m:
                    minimap = not minimap

        k = pygame.key.get_pressed()
        angle += (k[pygame.K_RIGHT] - k[pygame.K_LEFT]) * 2.5 * dt
        forward = np.array([math.cos(angle), math.sin(angle)])
        right = np.array([-forward[1], forward[0]])
        step = (forward * ((k[pygame.K_w] or k[pygame.K_UP]) - (k[pygame.K_s] or k[pygame.K_DOWN]))
                + right * (k[pygame.K_d] - k[pygame.K_a]))
        if step.any():
            pos = move(level, pos, step / np.linalg.norm(step) * 3 * dt)

        draw_view(screen, level, pos, angle)
        if minimap:
            draw_minimap(screen, level, pos, angle)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
